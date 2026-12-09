"""Stage 2: Simulate Real Physics + Render 60fps Stereo MP4 + Update Exact SEO/AEO Metadata."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config.settings import VISUAL_THEMES
from engine.melodies import get_song_by_id
from engine.physics_modes import run_simulation
from engine.video_renderer import render_episode_video
from scripts.plan_episode import build_seo_aeo_description


def render_job(job_dir: Path) -> dict[str, Any]:
    plan_path = job_dir / "plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))

    song = get_song_by_id(plan["song_id"])
    theme = VISUAL_THEMES[plan["theme_id"]]
    sim = run_simulation(
        mode=plan["mode"],
        song=song,
        palette=theme["palette"],
        duration_tier=plan["duration_tier"],
        seed=int(plan["seed"]),
        tournament_ctx=plan.get("tournament_ctx"),
    )

    out_mp4 = job_dir / f"{plan['job_id']}.mp4"
    preview_png = job_dir / "qc_sheet_3x3.png"
    res = render_episode_video(
        sim=sim,
        song=song,
        instrument=plan["instrument"],
        theme_id=plan["theme_id"],
        out_mp4=out_mp4,
        preview_png=preview_png,
    )

    # Refresh description & SRT with exact rendered duration, note count, seed & tournament bracket!
    desc, tags, pinned, srt_text = build_seo_aeo_description(
        song=song,
        mode=plan["mode"],
        duration_tier=plan["duration_tier"],
        instrument=plan["instrument"],
        theme_id=plan["theme_id"],
        duration_sec=res["duration_sec"],
        notes_total=res["notes_total"],
        seed=int(plan["seed"]),
        tournament_ctx=plan.get("tournament_ctx"),
        winner_name=sim.get("winner_name"),
    )
    plan["description"] = desc
    plan["tags"] = tags
    plan["pinned_comment"] = pinned
    plan["duration_sec"] = res["duration_sec"]
    plan["notes_total"] = res["notes_total"]
    plan["mp4_path"] = res["mp4_path"]
    plan["preview_png"] = res["preview_png"]
    plan["cover_png"] = res["cover_png"]
    if sim.get("winner_name"):
        plan["winner_name"] = sim["winner_name"]

    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    (job_dir / "captions_en.srt").write_text(srt_text, encoding="utf-8")
    (job_dir / "caption.txt").write_text(
        f"TITLE:\n{plan['title']}\n\nDESCRIPTION:\n{desc}\n\nPINNED COMMENT:\n{pinned}\n",
        encoding="utf-8",
    )
    print(f"[Stage 2] Rendered {out_mp4.name} ({res['duration_sec']:.2f}s @ 60fps, {res['notes_total']} notes, HUD cache={res['hud_cache_entries']})")
    return plan
