"""Stage 4: YouTube Data API v3 Publisher + Playlist Manager + Brand Uploader + Telegram Notifier.

Supports:
  - `--auth-api`:       One-time local OAuth login -> saves state/yt_oauth_token.json + .b64
  - `--upload-brand`:   Uploads Banner (2560x1440) & Watermark (150x150) directly via API
  - `publish_job(...)`: Chunked resilient upload with selfDeclaredMadeForKids=False,
                        containsSyntheticMedia=False, playlist assignment, SRT caption upload,
                        registry update, and optional Telegram report.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from config.settings import (
    BRAND_DIR,
    MADE_FOR_KIDS,
    PLAYLIST_CACHE_JSON,
    STATE_DIR,
    YT_CATEGORY_ID,
)
from scripts.plan_episode import load_registry, save_registry

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]
TOKEN_JSON = STATE_DIR / "yt_oauth_token.json"
TOKEN_B64 = STATE_DIR / "yt_oauth_token.b64"
CLIENT_SECRETS = STATE_DIR / "client_secrets.json"


def _load_youtube_client():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = None
    b64_env = os.environ.get("YT_OAUTH_TOKEN_B64", "").strip()
    if b64_env:
        raw = base64.b64decode(b64_env).decode("utf-8")
        creds = Credentials.from_authorized_user_info(json.loads(raw), SCOPES)
    elif TOKEN_JSON.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_JSON), SCOPES)

    if not creds:
        raise RuntimeError("No YouTube OAuth token found. Run: python -m scripts.04_publish_youtube --auth-api")
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        if TOKEN_JSON.exists() and not b64_env:
            TOKEN_JSON.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def run_oauth_login() -> None:
    from google_auth_oauthlib.flow import InstalledAppFlow

    if not CLIENT_SECRETS.exists():
        raise FileNotFoundError(f"Place Google Cloud OAuth client_secrets.json at: {CLIENT_SECRETS}")
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS), SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent")
    js = creds.to_json()
    TOKEN_JSON.write_text(js, encoding="utf-8")
    TOKEN_B64.write_text(base64.b64encode(js.encode("utf-8")).decode("ascii"), encoding="utf-8")
    print(f"OAuth saved: {TOKEN_JSON}")
    print(f"GitHub Secret YT_OAUTH_TOKEN_B64 saved at: {TOKEN_B64}")


def _ensure_playlist(yt, title: str) -> str | None:
    cache: dict[str, str] = {}
    if PLAYLIST_CACHE_JSON.exists():
        try:
            cache = json.loads(PLAYLIST_CACHE_JSON.read_text(encoding="utf-8"))
        except Exception:
            cache = {}
    if title in cache:
        return cache[title]

    # Query existing playlists (1 unit)
    resp = yt.playlists().list(part="snippet", mine=True, maxResults=50).execute()
    for item in resp.get("items", []):
        if (item.get("snippet", {}).get("title") or "").strip().lower() == title.lower():
            cache[title] = item["id"]
            PLAYLIST_CACHE_JSON.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
            return item["id"]

    # Create new playlist (50 units)
    created = yt.playlists().insert(
        part="snippet,status",
        body={
            "snippet": {
                "title": title,
                "description": f"60fps Stereo Musical Physics Simulations — {title} (100% Public Domain Classics).",
                "defaultLanguage": "en",
            },
            "status": {"privacyStatus": "public"},
        },
    ).execute()
    pid = created.get("id")
    if pid:
        cache[title] = pid
        PLAYLIST_CACHE_JSON.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    return pid


def notify_telegram(text: str, photo_path: Path | None = None) -> None:
    tok = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    cid = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not (tok and cid):
        return
    try:
        if photo_path and photo_path.exists():
            with open(photo_path, "rb") as fh:
                requests.post(
                    f"https://api.telegram.org/bot{tok}/sendPhoto",
                    data={"chat_id": cid, "caption": text[:1000]},
                    files={"photo": fh},
                    timeout=25,
                )
        else:
            requests.post(
                f"https://api.telegram.org/bot{tok}/sendMessage",
                json={"chat_id": cid, "text": text[:3900]},
                timeout=20,
            )
    except Exception as exc:
        print(f"[Telegram] Non-fatal notify error: {exc}")


def publish_job(job_dir: Path, backend: str = "dry-run", publish_mode: str = "public") -> dict[str, Any]:
    plan = json.loads((job_dir / "plan.json").read_text(encoding="utf-8"))
    qc = json.loads((job_dir / "qc_report.json").read_text(encoding="utf-8"))
    if not qc.get("passed"):
        raise RuntimeError(f"QC Gate BLOCKED upload! Score={qc.get('score')}, blockers={qc.get('blockers')}")

    video_id = ""
    video_url = ""
    status = "ready_dry_run"

    if backend == "api":
        from googleapiclient.http import MediaFileUpload

        yt = _load_youtube_client()
        body: dict[str, Any] = {
            "snippet": {
                "title": plan["title"],
                "description": plan["description"],
                "tags": plan["tags"],
                "categoryId": YT_CATEGORY_ID,
                "defaultLanguage": "en",
                "defaultAudioLanguage": "en",
            },
            "status": {
                "privacyStatus": "unlisted" if publish_mode == "unlisted" else "public",
                "selfDeclaredMadeForKids": MADE_FOR_KIDS,
                "containsSyntheticMedia": False,
            },
        }
        media = MediaFileUpload(plan["mp4_path"], mimetype="video/mp4", chunksize=4 * 1024 * 1024, resumable=True)
        req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
        resp = None
        retries = 0
        while resp is None:
            try:
                _st, resp = req.next_chunk()
            except Exception as exc:
                retries += 1
                if retries > 4:
                    raise
                time.sleep(2 ** retries)
                print(f"[Upload retry {retries}] {exc}")

        video_id = resp["id"]
        video_url = f"https://youtube.com/shorts/{video_id}"
        status = "uploaded"
        print(f"[Stage 4] Uploaded: {video_url}")

        # Defer playlist assignment by default (saves 50u x 6 = 300u/day for Priority Comment Replies!).
        # Leftover daily quota automatically backfills playlists in scripts/engage_and_playlists.py!
        playlist_added = False
        if os.environ.get("PULSE_ATTACH_PLAYLIST_ON_UPLOAD", "0").strip() == "1":
            try:
                pid = _ensure_playlist(yt, plan["playlist"])
                if pid:
                    yt.playlistItems().insert(
                        part="snippet",
                        body={"snippet": {"playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": video_id}}},
                    ).execute()
                    playlist_added = True
            except Exception as exc:
                print(f"[Playlist] Non-fatal warning: {exc}")

        # Upload English SRT caption for full SEO/AEO search indexing (400 units -> optional via env PULSE_UPLOAD_SRT=1)
        if os.environ.get("PULSE_UPLOAD_SRT", "0") == "1" and (job_dir / "captions_en.srt").exists():
            try:
                cap_media = MediaFileUpload(str(job_dir / "captions_en.srt"), mimetype="application/octet-stream")
                yt.captions().insert(
                    part="snippet",
                    body={"snippet": {"videoId": video_id, "language": "en", "name": "English", "isDraft": False}},
                    media_body=cap_media,
                ).execute()
            except Exception as exc:
                print(f"[Captions] Non-fatal warning: {exc}")

        # Advance live Knockout Tournament Bracket ONLY after a real API upload succeeds!
        t_ctx = plan.get("tournament_ctx")
        if t_ctx and plan.get("winner_name"):
            try:
                from engine.tournament import record_match_winner

                record_match_winner(t_ctx["cup_id"], t_ctx["match_code"], plan["winner_name"])
            except Exception as exc:
                print(f"[Tournament] Non-fatal state update warning: {exc}")
    else:
        print(f"[Stage 4] DRY-RUN complete -> {plan['mp4_path']}")

    # Persist to anti-dup registry
    registry = load_registry()
    rec = {
        "job_id": plan["job_id"],
        "slot": plan["slot"],
        "duration_tier": plan["duration_tier"],
        "duration_sec": plan.get("duration_sec"),
        "mode": plan["mode"],
        "song_id": plan["song_id"],
        "song_title": plan["song_title"],
        "instrument": plan["instrument"],
        "theme_id": plan["theme_id"],
        "title": plan["title"],
        "thumb_text": plan["thumb_text"],
        "playlist": plan.get("playlist", ""),
        "playlist_added": bool(playlist_added) if backend == "api" else False,
        "winner_name": plan.get("winner_name") or "",
        "qc_score": qc["score"],
        "lufs": qc["tech_qc"]["lufs"],
        "youtube_video_id": video_id,
        "youtube_url": video_url,
        "status": status,
        "views": 0,
        "likes": 0,
        "comments": 0,
        "created_utc": datetime.now(timezone.utc).isoformat(),
    }
    registry.append(rec)
    save_registry(registry)

    msg = (
        f"PulseBeat Physics [{status.upper()}]\n"
        f"Tier: {plan['duration_tier']} ({plan.get('duration_sec', 0):.1f}s @ 60fps)\n"
        f"Mode: {plan['mode']} | Song: {plan['song_title']} ({plan['instrument']})\n"
        f"QC: {qc['score']}/100 | {qc['tech_qc']['lufs']} LUFS\n"
        f"Title: {plan['title']}\n"
        f"{video_url or plan['mp4_path']}"
    )
    notify_telegram(msg, Path(plan["cover_png"]) if plan.get("cover_png") else None)
    return rec


def upload_brand_assets() -> None:
    from googleapiclient.http import MediaFileUpload

    yt = _load_youtube_client()
    ch = yt.channels().list(part="id,brandingSettings", mine=True).execute()["items"][0]
    cid = ch["id"]
    banner = BRAND_DIR / "banner_2560x1440.png"
    wm = BRAND_DIR / "watermark_150x150.png"
    if banner.exists():
        b_resp = yt.channelBanners().insert(media_body=MediaFileUpload(str(banner), mimetype="image/png")).execute()
        yt.channels().update(
            part="brandingSettings",
            body={"id": cid, "brandingSettings": {"image": {"bannerExternalUrl": b_resp["url"]}}},
        ).execute()
        print("Uploaded Channel Banner (2560x1440)!")
    if wm.exists():
        yt.watermarks().set(
            channelId=cid,
            body={"timing": {"type": "offsetFromStart", "offsetMs": 0}, "position": {"type": "corner", "cornerPosition": "bottomRight"}},
            media_body=MediaFileUpload(str(wm), mimetype="image/png"),
        ).execute()
        print("Uploaded Channel Watermark (150x150)!")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--auth-api", action="store_true")
    ap.add_argument("--upload-brand", action="store_true")
    args = ap.parse_args()
    if args.auth_api:
        run_oauth_login()
    elif args.upload_brand:
        upload_brand_assets()
