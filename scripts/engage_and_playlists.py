"""Daily Smart Quota Arbitrage: Priority Comment Replies (Yesterday + Recent) -> Leftover Playlist Backfill.

Quota Architecture on 1 Free GCP Project (10,000 units/day, resets 00:00 PT / 08:00 UTC):
  - 6 Shorts uploads (playlist deferred) : 6 x 1,600 = 9,600 units
  - Daily Analytics Sync                 :                 2 units
  - Comment scan (50 threads)            :                 1 unit
  - Smart Engagement Pool (DEFAULT 350u) :   <= 7 actions x 50 units = 350 units
  - Total max daily spend                :           9,953 / 10,000 units (47u safety buffer!)

Execution Priority inside the 350-unit pool:
  1. PRIORITY 1 — Reply to yesterday's & recent (<44h) genuine viewer comments (50u each, max 7/day)
     using an authentic solo indie-dev / physics-nerd creator persona (zero AI bot clichés!).
  2. PRIORITY 2 — Spend ALL leftover budget (`(budget - used) // 50` actions) attaching cached
     playlists (`0u` lookup + `50u` insert) to uploaded videos with `playlist_added == False`!
     -> Quiet comment day (0 comments) => automatically backfills up to 7 videos into playlists!
     -> Busy comment day (4 comments)  => replies to 4 comments + backfills 3 playlists!
     -> Viral comment day (7+ comments)=> prioritizes top 7 best comments; playlists wait for a quieter day!

Usage:
  python -m scripts.engage_and_playlists --dry-run          # Test comment filtering + Gemini tone (uses 1 read unit only!)
  python -m scripts.engage_and_playlists                    # Live run (used daily in weekly_analytics.yml @ 11:30 UTC / 18:30 VN)
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Any

import requests

from config.settings import (
    CHANNEL_ID,
    MODE_PLAYLISTS,
    PLAYLIST_CACHE_JSON,
    REPLIED_COMMENTS_JSON,
)
from scripts.plan_episode import load_registry, save_registry
from scripts.publish_youtube import SCOPES, _ensure_playlist, _load_youtube_client, notify_telegram

# Budget defaults (1 GCP project: 350u = 7 actions of 50u; 2nd project YT_ENGAGEMENT_OAUTH_B64 unlocks 2,500u!)
DEFAULT_BUDGET_1_PROJECT = 350
DEFAULT_BUDGET_2_PROJECT = 2500
ACTION_COST_UNITS = 50
MAX_COMMENT_AGE_HOURS = float(os.environ.get("PULSE_COMMENT_WINDOW_HOURS", "44"))

# Gemini Free-Tier model cascade (verified stable 200 OK)
GEMINI_MODELS = (
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-3-flash-preview",
    "gemini-2.5-flash",
)

# Hard anti-spam / abuse skip filters (save 50u quota for genuine viewers!)
TOXIC_RX = re.compile(
    r"\b(fuck|fucking|fck|shit|bitch|asshole|cunt|retard|kys|kill yourself|die|stfu|sucked|garbage channel|trash channel)\b",
    re.IGNORECASE,
)
SPAM_URL_RX = re.compile(r"(https?://|www\.|t\.me/|whatsapp|telegram|crypto|forex|sub4sub|check my channel)", re.IGNORECASE)
THROW_AWAY_SET = {
    "first", "1st", "second", "2nd", "early", "hi", "hello", "hey", "ok", "okay", "k",
    "bruh", "bro", "lol", "lmao", "nice", "cool", "good", "yes", "no", "wow", "w", "l", ".", "..", "...",
}

# Hard output anti-bot banlist — rejects any corporate / LLM-sounding reply!
BOT_REPLY_BANLIST = (
    "thank you so much",
    "thanks for watching",
    "thanks for commenting",
    "thanks for your comment",
    "great comment",
    "awesome comment",
    "glad you enjoyed",
    "stay tuned",
    "don't forget to subscribe",
    "subscribe for more",
    "check out more",
    "appreciate your support",
    "means a lot",
    "keep watching",
    "fascinating",
    "delve",
    "testament",
    "as an ai",
    "i'm glad you liked",
    "thank you for sharing",
    "erika",
    "nazi",
    "hitler",
    "wehrmacht",
    "disney",
    "nintendo",
    "tetris",
)

EMOJI_RX = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "]",
    flags=re.UNICODE,
)


def _load_engagement_youtube_client():
    """Uses optional 2nd GCP Project OAuth (`YT_ENGAGEMENT_OAUTH_B64`) if configured, else main OAuth."""
    b64_alt = os.environ.get("YT_ENGAGEMENT_OAUTH_B64", "").strip()
    if b64_alt:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        raw = base64.b64decode(b64_alt).decode("utf-8")
        creds = Credentials.from_authorized_user_info(json.loads(raw), SCOPES)
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        return build("youtube", "v3", credentials=creds), True
    return _load_youtube_client(), False


def _parse_iso_utc(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _load_replied_log() -> dict[str, Any]:
    if REPLIED_COMMENTS_JSON.exists():
        try:
            data = json.loads(REPLIED_COMMENTS_JSON.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("entries"), list):
                return data
        except Exception:
            pass
    return {"entries": []}


def _save_replied_log(log: dict[str, Any]) -> None:
    # Keep newest 500 entries so state file stays compact forever
    log["entries"] = (log.get("entries") or [])[-500:]
    REPLIED_COMMENTS_JSON.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")


def _is_pure_emojis_or_empty(text: str) -> bool:
    stripped = EMOJI_RX.sub("", text).strip()
    stripped = re.sub(r"[\s\W_]+", "", stripped)
    return len(stripped) < 2


def _score_comment(text: str, likes: int, age_hours: float) -> tuple[bool, int, str]:
    """Filters spam/abuse/noise and scores genuine viewer comments so best ones get replied first."""
    clean = " ".join(text.split()).strip()
    low = clean.lower()
    if len(clean) < 3 or _is_pure_emojis_or_empty(clean):
        return False, 0, "empty_or_emoji_only"
    if SPAM_URL_RX.search(clean):
        return False, 0, "spam_link"
    if TOXIC_RX.search(clean) and not any(k in low for k in ("note", "timing", "physics", "side", "speed", "sound", "music")):
        return False, 0, "pure_profanity"
    if low.strip("!?., ") in THROW_AWAY_SET:
        return False, 0, "throwaway_one_word"

    score = 10
    # Priority boost for yesterday's comments (12h..38h old) while still catching today's fresh comments
    if 8.0 <= age_hours <= 38.0:
        score += 18
    elif age_hours < 8.0:
        score += 12

    # High-value questions & dev curiosity
    if "?" in clean or any(w in low for w in ("how ", "why ", "explain", "what software", "what app", "what song", "which song", "is this ", "where's ", "wheres ")):
        score += 32
    # Country / song / matchup requests
    if any(w in low for w in ("please", "pls", "add ", "next", "flag", "country", "part 2", "do ", "make ")):
        score += 26
    # Winner predictions, music nerd references & specific gameplay observations
    if any(w in low for w in ("i won", "picked", "pick", "reminds me", "beethoven", "mozart", "steals", "speed", "damage", "bar 7", "bar #7", "nitro", "blade", "hammer", "vietnam", "brazil", "japan", "mexico", "korea", "france")):
        score += 22
    # Constructive roast / AI skepticism (great opportunity for humble dev reply!)
    if any(w in low for w in ("ai slop", "slop", "not even playing", "correct notes", "proceeds to go")):
        score += 14

    score += min(15, likes * 3)
    if len(clean) >= 22:
        score += 10
    return True, score, "eligible"


def _validate_reply_tone(reply: str, recent_replies: list[str]) -> tuple[bool, str]:
    """Strict Anti-Bot & Anti-Truncation Linter: guarantees complete, short, human creator replies."""
    r = " ".join(reply.split()).strip().strip('"').strip("'")
    if not r:
        return False, "empty"
    if len(r) < 18 or len(r) > 185:
        return False, f"length={len(r)}"
    words = r.split()
    if len(words) < 5 or len(words) > 30:
        return False, f"word_count={len(words)}"
    if r[-1] in (",", ":", ";", "-", "—", "(", "[", "/"):
        return False, "truncated_ending"
    if "**" in r or "__" in r or r.startswith("#"):
        return False, "markdown_formatting"
    low = r.lower()
    for banned in BOT_REPLY_BANLIST:
        if banned in low:
            return False, f"bot_phrase={banned}"
    if r.count("!") > 2:
        return False, "too_many_exclamations"
    if len(EMOJI_RX.findall(r)) > 1:
        return False, "too_many_emojis"
    if "http://" in low or "https://" in low:
        return False, "contains_url"
    for prev in recent_replies[-12:]:
        if SequenceMatcher(None, low, prev.lower()).ratio() >= 0.68:
            return False, "too_similar_to_recent_reply"
    return True, "ok"


def _generate_gemini_reply(
    comment_text: str,
    author: str,
    video_ctx: dict[str, Any],
    recent_replies: list[str],
    api_key: str,
) -> str | None:
    """Calls Gemini Free Tier with PulseBeat Physics Indie-Dev Voice Bible + live video context."""
    mode = video_ctx.get("mode", "physics_simulation")
    song = video_ctx.get("song_title", "a classical piece")
    title = video_ctx.get("title", "")
    winner = video_ctx.get("winner_name", "")
    inst = video_ctx.get("instrument", "")

    avoid_block = "\n".join(f"- {r}" for r in recent_replies[-6:]) if recent_replies else "(none yet)"

    system_prompt = (
        "You are the solo indie developer behind the YouTube Shorts channel 'PulseBeat Physics'. "
        "You code custom 60fps 2D Python physics + live synthesized stereo audio simulations from scratch (ZERO AI video).\n\n"
        "VOICE & TONE RULES (STRICT):\n"
        "1. Write like a chill, sharp, witty human dev chatting casually in YouTube comments — humble, nerdy, slightly playful, NEVER corporate, NEVER defensive.\n"
        "2. Match the EXACT language of the viewer's comment (English -> natural casual US English; Portuguese -> casual Brazilian Portuguese; Vietnamese -> tự nhiên kiểu anh em; Spanish/Japanese/Korean -> casual native tone).\n"
        "3. LENGTH: 1 short punchy sentence (or 2 tiny clauses), STRICTLY 8 to 22 words, max 150 characters. Casual lowercase start is totally fine when it fits.\n"
        "4. REACT SPECIFICALLY to what they said using the video context below:\n"
        "   - If they ask how a mechanic works (speed damage, bouncing, rests, software): answer accurately in plain dev terms (e.g. 'custom python physics + live synth audio', 'kinetic velocity scales damage on impact', 'bounces trigger each note in real time').\n"
        "   - If they catch a quirky physics bug (e.g. 'goes from 6 to 3'): laugh it off honestly ('good catch — double corner hit in 1 frame steals 2 sides, patching that!').\n"
        "   - If they accuse it of being 'AI slop' or 'wrong notes': stay 100% cool & self-aware, NEVER argue ('no AI video here, pure python collision math — still tuning the note timing though, fair ear!').\n"
        "   - If they reference a game/song (Undyne, Dandy's World, Triforce, Beethoven): vibe with the reference and mention the real track naturally.\n"
        "   - If they praise a country flag or ask for a country/song: reply warmly and ask 1 tiny follow-up about which tune or matchup to build next.\n"
        "5. STRICTLY FORBIDDEN: 'Thank you so much', 'Thanks for watching', 'Great comment', 'Glad you enjoyed', 'Stay tuned', 'Don't forget to subscribe', 'Awesome!', more than 1 emoji (0 emojis is great!), more than 1 exclamation mark, or sounding like ChatGPT.\n"
        "6. BRAND SAFETY: NEVER promise to make or cover political, military/WWII (like Erika), offensive, or copyrighted/trademarked tracks — simply name the actual Public Domain classical melody cleanly.\n"
        "7. Do NOT repeat phrasing from your recent replies:\n"
        f"{avoid_block}\n\n"
        "Return ONLY the raw reply text — no quotes, no prefixes, no explanations."
    )

    user_prompt = (
        f"Video Title: {title}\n"
        f"Physics Mode: {mode} | Track: {song} | Synth: {inst}"
        + (f" | Winner: {winner}" if winner else "")
        + f"\nViewer ({author}): {comment_text}\n\nYour authentic 1-sentence creator reply:"
    )

    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.80,
            "topP": 0.92,
            "maxOutputTokens": 512,
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }

    for model in GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        try:
            resp = requests.post(url, json=payload, timeout=18)
            if resp.status_code != 200:
                # Some legacy models don't accept thinkingConfig -> retry once without thinkingConfig
                if resp.status_code == 400 and "thinkingConfig" in resp.text:
                    p2 = dict(payload)
                    gc2 = dict(payload["generationConfig"])
                    gc2.pop("thinkingConfig", None)
                    p2["generationConfig"] = gc2
                    resp = requests.post(url, json=p2, timeout=18)
                if resp.status_code != 200:
                    continue
            data = resp.json()
            cands = data.get("candidates") or []
            if not cands:
                continue
            cand0 = cands[0]
            if cand0.get("finishReason") == "MAX_TOKENS":
                print(f"    [Tone Linter rejected {model}]: truncated MAX_TOKENS")
                continue
            parts = (cand0.get("content") or {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
            text = text.strip().strip('"').strip("'").replace("\n", " ").strip()
            ok, reason = _validate_reply_tone(text, recent_replies)
            if ok:
                return text
            print(f"    [Tone Linter rejected {model}]: {reason} -> {text!r}")
        except Exception as exc:
            print(f"    [Gemini {model} error]: {exc}")
            continue
    return None


def _fallback_rule_reply(comment_text: str, video_ctx: dict[str, Any], recent_replies: list[str]) -> str:
    """Context-aware human-sounding fallback if Gemini API is unavailable."""
    low = comment_text.lower()
    song = (video_ctx.get("song_title") or "this track").split("(")[0].strip()
    mode = video_ctx.get("mode", "")

    if any(k in low for k in ("slop", "ai ", "wrong note", "not even playing")):
        pool = [
            "fair ear — zero AI video here, coded the python physics + synth myself and still tweaking the bounce timing",
            "honest feedback, appreciate it — built the physics loop in python from scratch and tightening the note rests in the next update",
        ]
    elif "?" in comment_text or any(k in low for k in ("how ", "explain", "software", "what app", "code")):
        pool = [
            f"coded the whole 60fps physics loop and {song} synth in python from scratch — each collision calculates velocity & pitch live",
            "everything runs on custom python 2D physics + synthesized audio, so impact speed directly drives the hit strength and bounce",
        ]
    elif any(k in low for k in ("flag", "country", "japan", "mexico", "vietnam", "brazil", "korea", "france", "add ", "next")):
        pool = [
            "glad that lineup hit right — drop a country + folk tune you want scanned in the next round!",
            "putting that on the list for the next world tour — which country do you want facing off next?",
        ]
    elif any(k in low for k in ("reminds me", "beethoven", "mozart", "joplin", "theme", "song", "melody")):
        pool = [
            f"good ear! the actual melody driving the bounces here is {song} — what classic piece should we code next?",
            f"now I hear that resemblance too haha — this one is running {song}, drop your next track request!",
        ]
    elif mode in ("winding_race", "weapon_battle", "plinko_race"):
        pool = [
            "that finish nearly broke my physics script haha — who are you backing for the next bracket match?",
            "closest comeback I've seen the sim throw all week — drop who you want matched up next!",
        ]
    else:
        pool = [
            f"appreciate the sharp eye — still dialing in these 60fps physics sims on {song}, what rule twist should I code next?",
            "good catch — tuning these bounce rules in python is half the fun, any matchup or melody you want next?",
        ]

    for cand in pool:
        ok, _ = _validate_reply_tone(cand, recent_replies)
        if ok:
            return cand
    return pool[0]


def run_daily_engage_and_playlists(dry_run: bool = False, budget_override: int | None = None, window_hours: float | None = None) -> dict[str, Any]:
    yt, has_second_project = _load_engagement_youtube_client()
    default_budget = DEFAULT_BUDGET_2_PROJECT if has_second_project else DEFAULT_BUDGET_1_PROJECT
    budget_units = budget_override if budget_override is not None else int(os.environ.get("PULSE_ENGAGE_BUDGET_UNITS", str(default_budget)))
    win_h = window_hours if window_hours is not None else MAX_COMMENT_AGE_HOURS

    api_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
    now = datetime.now(timezone.utc)

    registry = load_registry()
    reg_by_vid = {r.get("youtube_video_id"): r for r in registry if r.get("youtube_video_id")}
    rep_log = _load_replied_log()
    replied_ids = {e.get("thread_id") for e in rep_log.get("entries", []) if e.get("thread_id")}
    recent_replies = [e.get("reply_text", "") for e in rep_log.get("entries", []) if e.get("reply_text")]

    print(f"=== PulseBeat Daily Quota Arbitrage (budget={budget_units}u, window={win_h:.0f}h, dry_run={dry_run}, gemini={'ON' if api_key else 'FALLBACK'}) ===")

    # --- STEP 1: Fetch recent channel comment threads (1 API unit!) ---
    candidates: list[dict[str, Any]] = []
    try:
        resp = yt.commentThreads().list(
            part="snippet,replies",
            allThreadsRelatedToChannelId=CHANNEL_ID,
            maxResults=50,
            order="time",
            textFormat="plainText",
        ).execute()
        for it in resp.get("items", []):
            tid = it["id"]
            if tid in replied_ids:
                continue
            sn = it.get("snippet", {})
            vid = sn.get("videoId", "")
            top = (sn.get("topLevelComment") or {}).get("snippet") or {}
            author_ch = (top.get("authorChannelId") or {}).get("value", "")
            if author_ch == CHANNEL_ID:
                continue
            existing_replies = (it.get("replies") or {}).get("comments") or []
            if any(((r.get("snippet") or {}).get("authorChannelId") or {}).get("value") == CHANNEL_ID for r in existing_replies):
                continue

            pub_dt = _parse_iso_utc(top.get("publishedAt"))
            if pub_dt is None:
                continue
            age_h = (now - pub_dt).total_seconds() / 3600.0
            if age_h > win_h:
                continue

            txt = top.get("textDisplay", "").strip()
            likes = int(top.get("likeCount") or 0)
            ok, sc, why = _score_comment(txt, likes, age_h)
            if not ok:
                continue

            candidates.append({
                "thread_id": tid,
                "video_id": vid,
                "author": top.get("authorDisplayName", "viewer"),
                "text": txt,
                "likes": likes,
                "age_hours": round(age_h, 1),
                "score": sc,
                "video_ctx": reg_by_vid.get(vid, {"title": "", "mode": "physics_simulation", "song_title": ""}),
            })
    except Exception as exc:
        print(f"[Comments] Failed to scan threads: {exc}")

    candidates.sort(key=lambda c: (c["score"], -c["age_hours"]), reverse=True)
    max_actions = max(0, budget_units // ACTION_COST_UNITS)
    print(f"[Priority 1 — Comments] Found {len(candidates)} eligible comments in last {win_h:.0f}h (max actions={max_actions})")

    # --- STEP 2: PRIORITY 1 — Reply to eligible comments (50 units each!) ---
    replies_sent: list[dict[str, Any]] = []
    units_used = 0
    for c in candidates:
        if units_used + ACTION_COST_UNITS > budget_units:
            break
        reply_text = None
        if api_key:
            reply_text = _generate_gemini_reply(c["text"], c["author"], c["video_ctx"], recent_replies, api_key)
        if not reply_text:
            reply_text = _fallback_rule_reply(c["text"], c["video_ctx"], recent_replies)

        print(f"  -> [{c['age_hours']}h | score={c['score']}] {c['author']}: {c['text'][:85]!r}")
        print(f"     REPLY: {reply_text!r}")

        if not dry_run:
            try:
                yt.comments().insert(
                    part="snippet",
                    body={"snippet": {"parentId": c["thread_id"], "textOriginal": reply_text}},
                ).execute()
                units_used += ACTION_COST_UNITS
                recent_replies.append(reply_text)
                entry = {
                    "thread_id": c["thread_id"],
                    "video_id": c["video_id"],
                    "author": c["author"],
                    "comment_text": c["text"][:240],
                    "reply_text": reply_text,
                    "replied_utc": now.isoformat(),
                }
                rep_log["entries"].append(entry)
                replies_sent.append(entry)
            except Exception as exc:
                print(f"     [Reply API error]: {exc}")
                if "quotaExceeded" in str(exc):
                    break
        else:
            units_used += ACTION_COST_UNITS
            recent_replies.append(reply_text)
            replies_sent.append({"thread_id": c["thread_id"], "author": c["author"], "comment_text": c["text"], "reply_text": reply_text})

    # --- STEP 3: PRIORITY 2 — Spend ALL leftover budget attaching Playlists to unassigned videos! ---
    leftover_units = max(0, budget_units - units_used)
    playlist_slots = leftover_units // ACTION_COST_UNITS
    pending_vids = [
        r for r in reversed(registry)
        if r.get("status") == "uploaded"
        and r.get("youtube_video_id")
        and r.get("playlist_added") is False
    ]
    print(f"\n[Priority 2 — Playlist Backfill] Leftover budget={leftover_units}u ({playlist_slots} slots) | Pending unassigned videos={len(pending_vids)}")

    playlists_attached: list[dict[str, str]] = []
    cache: dict[str, str] = {}
    if PLAYLIST_CACHE_JSON.exists():
        try:
            cache = json.loads(PLAYLIST_CACHE_JSON.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    for rec in pending_vids[:playlist_slots]:
        vid = rec["youtube_video_id"]
        pl_name = rec.get("playlist") or MODE_PLAYLISTS.get(rec.get("mode", ""), "")
        if not pl_name:
            continue
        pid = cache.get(pl_name)
        if not pid and not dry_run:
            try:
                pid = _ensure_playlist(yt, pl_name)
                if pid:
                    cache[pl_name] = pid
            except Exception as exc:
                print(f"  [Playlist lookup warn] {pl_name}: {exc}")
                continue
        print(f"  -> Attach vid={vid} ({rec.get('mode')}) -> Playlist {pl_name!r}")
        if not dry_run and pid:
            try:
                yt.playlistItems().insert(
                    part="snippet",
                    body={"snippet": {"playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": vid}}},
                ).execute()
                rec["playlist_added"] = True
                units_used += ACTION_COST_UNITS
                playlists_attached.append({"video_id": vid, "playlist": pl_name})
            except Exception as exc:
                print(f"     [Playlist API error]: {exc}")
                if "quotaExceeded" in str(exc):
                    break
        else:
            units_used += ACTION_COST_UNITS
            playlists_attached.append({"video_id": vid, "playlist": pl_name})

    if not dry_run:
        if replies_sent:
            _save_replied_log(rep_log)
        if playlists_attached:
            save_registry(registry)

    remaining_pending = sum(
        1 for r in registry
        if r.get("status") == "uploaded" and r.get("youtube_video_id") and r.get("playlist_added") is False
    )
    summary = (
        f"PulseBeat Daily Quota Arbitrage ({units_used}/{budget_units}u)\n"
        f"• Comment Replies (Priority 1): {len(replies_sent)}/{len(candidates)} eligible\n"
        f"• Playlists Backfilled (Priority 2): {len(playlists_attached)} (pending queue: {remaining_pending})"
    )
    print("\n" + summary)
    if not dry_run and (replies_sent or playlists_attached):
        notify_telegram(summary)

    return {
        "dry_run": dry_run,
        "budget_units": budget_units,
        "units_used": units_used,
        "eligible_comments": len(candidates),
        "replies_sent": replies_sent,
        "playlists_attached": playlists_attached,
        "pending_playlists": remaining_pending,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Priority Comment Replies + Leftover Playlist Backfill")
    ap.add_argument("--dry-run", action="store_true", help="Scan comments (1 API unit) & preview replies without posting")
    ap.add_argument("--budget", type=int, default=None, help="Override quota unit budget (default 350u = 7 actions)")
    ap.add_argument("--window-hours", type=float, default=None, help="Comment lookback window in hours (default 44h)")
    args = ap.parse_args()
    run_daily_engage_and_playlists(dry_run=args.dry_run, budget_override=args.budget, window_hours=args.window_hours)
