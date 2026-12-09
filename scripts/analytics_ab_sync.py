"""Stage 5: Live YouTube Analytics A/B Sync (5s vs 50s, Modes, Songs, Instruments) — Only ~2 API units!

Compares performance directly between `ultra_5s` and `full_50s` so the channel automatically
identifies which duration, physics engine, and classical song wins highest views & engagement.
"""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from config.settings import GROWTH_INSIGHTS_JSON
from scripts.plan_episode import load_registry, save_registry
from scripts.publish_youtube import _load_youtube_client, notify_telegram


def _aggregate(rows: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        k = str(r.get(key) or "unknown")
        buckets[k].append(r)
    out = []
    for k, items in buckets.items():
        n = len(items)
        tv = sum(int(x.get("views") or 0) for x in items)
        tl = sum(int(x.get("likes") or 0) for x in items)
        tc = sum(int(x.get("comments") or 0) for x in items)
        score = round((tv + 25 * tl + 60 * tc) / max(1, n), 1)
        out.append({"id": k, "videos": n, "total_views": tv, "avg_views": round(tv / max(1, n), 1), "likes": tl, "comments": tc, "composite_score": score})
    out.sort(key=lambda x: x["composite_score"], reverse=True)
    return out


def sync_ab_analytics() -> dict[str, Any]:
    yt = _load_youtube_client()
    registry = load_registry()
    uploaded = [r for r in registry if r.get("youtube_video_id")]

    # Channel snapshot (1 unit)
    ch_resp = yt.channels().list(part="snippet,statistics", mine=True).execute()
    ch = (ch_resp.get("items") or [{}])[0]
    stats = ch.get("statistics", {})

    # Batch fetch video stats (1 unit per 50 videos!)
    by_id = {r["youtube_video_id"]: r for r in uploaded}
    ids = list(by_id.keys())
    for i in range(0, len(ids), 50):
        chunk = ids[i : i + 50]
        vresp = yt.videos().list(part="statistics", id=",".join(chunk)).execute()
        for item in vresp.get("items", []):
            vid = item["id"]
            st = item.get("statistics", {})
            if vid in by_id:
                by_id[vid]["views"] = int(st.get("viewCount") or 0)
                by_id[vid]["likes"] = int(st.get("likeCount") or 0)
                by_id[vid]["comments"] = int(st.get("commentCount") or 0)

    save_registry(registry)

    insights = {
        "updated_utc": datetime.now(timezone.utc).isoformat(),
        "channel_snapshot": {
            "title": ch.get("snippet", {}).get("title", ""),
            "subscribers": int(stats.get("subscriberCount") or 0),
            "total_views": int(stats.get("viewCount") or 0),
            "video_count": int(stats.get("videoCount") or 0),
        },
        "ab_duration_5s_vs_50s": _aggregate(uploaded, "duration_tier"),
        "top_modes": _aggregate(uploaded, "mode"),
        "top_songs": _aggregate(uploaded, "song_id"),
        "top_instruments": _aggregate(uploaded, "instrument"),
        "top_videos": sorted(uploaded, key=lambda x: int(x.get("views") or 0), reverse=True)[:10],
    }
    GROWTH_INSIGHTS_JSON.write_text(json.dumps(insights, ensure_ascii=False, indent=2), encoding="utf-8")

    from scripts.run_pipeline import evaluate_view_health_brake

    brake = evaluate_view_health_brake(persist=True, notify=True)
    cadence_line = (
        f"SAFETY BRAKE 4/day [1,2,3,5] until {str(brake.get('brake_until_utc') or '')[:16]} UTC ({brake.get('reason')})"
        if brake.get("brake_active")
        else f"FULL 6/day [1..6] (last 3 mature avg={brake.get('mature_avg_3')})"
    )

    ab_lines = [f"  • {x['id']}: avg {x['avg_views']} views ({x['videos']} vids)" for x in insights["ab_duration_5s_vs_50s"]]
    summary = (
        f"PulseBeat Physics A/B Sync\n"
        f"Subs: {insights['channel_snapshot']['subscribers']} | Total Views: {insights['channel_snapshot']['total_views']}\n"
        f"Cadence: {cadence_line}\n"
        f"A/B 5s vs 50s:\n" + ("\n".join(ab_lines) or "  (no uploaded videos yet)")
    )
    print(summary)
    notify_telegram(summary)
    return insights


if __name__ == "__main__":
    sync_ab_analytics()
