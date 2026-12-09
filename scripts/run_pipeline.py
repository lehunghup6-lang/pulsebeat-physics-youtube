"""End-to-End Pipeline Orchestrator for PulseBeat Physics.

Usage:
  python -m scripts.run_pipeline --slot 1 --backend dry-run
  python -m scripts.run_pipeline --slot 2 --duration ultra_5s --mode color_race --song turkish_march --backend dry-run
  python -m scripts.run_pipeline --slot 1 --backend api --publish-mode public
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
import sys
from typing import Any

from config.settings import GROWTH_INSIGHTS_JSON, WARMUP_ACTIVE_SLOTS, WARMUP_STATE_JSON
from scripts.plan_episode import load_registry, plan_episode
from scripts.render_video import render_job
from scripts.qc_gate import audit_job
from scripts.publish_youtube import notify_telegram, publish_job

MIN_UPLOAD_GAP_MINUTES = int(os.environ.get("PULSE_MIN_UPLOAD_GAP_MIN", "120"))
BRAKE_DURATION_HOURS = 48
BRAKE_MATURE_AGE_HOURS = 24
BRAKE_MIN_AVG_VIEWS = 150.0
BRAKE_LOW_VIEW_THRESHOLD = 50


def _parse_iso_utc(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _load_warmup_state() -> dict[str, Any]:
    if WARMUP_STATE_JSON.exists():
        try:
            data = json.loads(WARMUP_STATE_JSON.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {"brake_active": False, "brake_until_utc": None, "reason": "", "last_checked_utc": None}


def _save_warmup_state(state: dict[str, Any]) -> None:
    WARMUP_STATE_JSON.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def evaluate_view_health_brake(
    now_utc: datetime | None = None,
    persist: bool = True,
    notify: bool = False,
) -> dict[str, Any]:
    """Automatic 48h View-Health Safety Brake for Full 6-Shorts/day ceiling.

    Runs at full 6/day (`[1..6]`) whenever the channel is healthy.
    Steps down to `brake4` (`[1, 2, 3, 5]` = 4/day) for 48h ONLY if the last 3
    mature uploads (>= 24h old at latest analytics sync) average < 150 views
    OR >= 2 of the 3 stalled below 50 views. Zero false triggers on fresh uploads!
    """
    now = now_utc or datetime.now(timezone.utc)
    state = _load_warmup_state()

    if os.environ.get("PULSE_VIEW_BRAKE", "1").strip() == "0":
        return {"brake_active": False, "stage_override": None, "reason": "disabled_by_env", "mature_sample": []}

    # Determine when live YouTube view telemetry was last synced
    sync_dt: datetime | None = None
    if GROWTH_INSIGHTS_JSON.exists():
        try:
            gi = json.loads(GROWTH_INSIGHTS_JSON.read_text(encoding="utf-8"))
            sync_dt = _parse_iso_utc(gi.get("updated_utc"))
        except Exception:
            sync_dt = None

    reg = load_registry()
    mature: list[tuple[datetime, int, str]] = []
    if sync_dt is not None:
        for r in reg:
            if r.get("status") != "uploaded":
                continue
            c_dt = _parse_iso_utc(r.get("created_utc"))
            if c_dt is None:
                continue
            age_at_sync_h = (sync_dt - c_dt).total_seconds() / 3600.0
            age_now_days = (now - c_dt).total_seconds() / 86400.0
            if age_at_sync_h >= BRAKE_MATURE_AGE_HOURS and age_now_days <= 10.0:
                mature.append((c_dt, int(r.get("views") or 0), str(r.get("mode") or "")))
    mature.sort(key=lambda x: x[0], reverse=True)
    recent3 = mature[:3]

    unhealthy = False
    reason = "healthy"
    avg3 = None
    low_cnt = 0
    if len(recent3) >= 3:
        views3 = [x[1] for x in recent3]
        avg3 = round(sum(views3) / 3.0, 1)
        low_cnt = sum(1 for v in views3 if v < BRAKE_LOW_VIEW_THRESHOLD)
        if avg3 < BRAKE_MIN_AVG_VIEWS or low_cnt >= 2:
            unhealthy = True
            reason = f"last3_mature_views={views3} (avg={avg3}, <50_cnt={low_cnt})"

    prev_active = bool(state.get("brake_active"))
    prev_until = _parse_iso_utc(state.get("brake_until_utc"))
    still_in_window = bool(prev_active and prev_until is not None and now < prev_until)

    new_active = still_in_window
    new_until = prev_until
    transition = None

    if unhealthy:
        if not still_in_window:
            new_active = True
            new_until = now + timedelta(hours=BRAKE_DURATION_HOURS)
            transition = "activated"
        else:
            new_active = True
    elif prev_active and not still_in_window:
        new_active = False
        new_until = None
        transition = "recovered"

    out_state = {
        "brake_active": new_active,
        "stage_override": "brake4" if new_active else None,
        "brake_until_utc": new_until.isoformat() if (new_active and new_until) else None,
        "reason": reason if (new_active or unhealthy) else "healthy",
        "mature_avg_3": avg3,
        "mature_sample": [{"created_utc": x[0].isoformat(), "views": x[1], "mode": x[2]} for x in recent3],
        "last_checked_utc": now.isoformat(),
    }
    if persist and (transition is not None or state.get("brake_active") != new_active or not WARMUP_STATE_JSON.exists()):
        _save_warmup_state(out_state)

    if notify and transition == "activated":
        notify_telegram(
            f"[PulseBeat Safety Brake] Auto stepped down 6 -> 4 Shorts/day [1,2,3,5] for 48h.\n"
            f"Reason: {reason}\nAuto-resumes 6/day after {out_state['brake_until_utc'][:16]} UTC once healthy."
        )
    elif notify and transition == "recovered":
        notify_telegram(
            f"[PulseBeat Safety Brake] Views recovered (last 3 mature avg={avg3}).\n"
            f"Automatically restored FULL 6 Shorts/day ceiling [1,2,3,4,5,6]!"
        )
    return out_state


def _check_anti_burst_cooldown() -> tuple[bool, float]:
    """Hard lock: NEVER allow two live YouTube uploads within MIN_UPLOAD_GAP_MINUTES (default 120m)!"""
    reg = load_registry()
    uploaded = [r for r in reg if r.get("status") == "uploaded" and r.get("created_utc")]
    if not uploaded:
        return True, 9999.0
    latest_dt = None
    for r in uploaded:
        try:
            dt = datetime.fromisoformat(r["created_utc"].replace("Z", "+00:00"))
            if latest_dt is None or dt > latest_dt:
                latest_dt = dt
        except Exception:
            continue
    if latest_dt is None:
        return True, 9999.0
    elapsed_min = (datetime.now(timezone.utc) - latest_dt).total_seconds() / 60.0
    return (elapsed_min >= MIN_UPLOAD_GAP_MINUTES), elapsed_min


def main() -> int:
    ap = argparse.ArgumentParser(description="PulseBeat Physics 60fps Automated Pipeline")
    ap.add_argument("--slot", type=int, default=1, choices=[1, 2, 3, 4, 5, 6])
    ap.add_argument("--duration", choices=["ultra_5s", "full_50s"], default=None)
    ap.add_argument(
        "--mode",
        choices=[
            "winding_race", "weapon_battle", "stickman_parkour",
            "fire_vs_water", "split_100_vs_speed", "piano_survival",
            "red_vs_blue_territory", "glass_floors_drop",
            "flag_sound_scanner", "exponential_rays", "side_stealer_morph",
            "sierpinski_fractal", "emotional_xylophone",
            "shatter_rings", "plinko_race", "marble_xylophone", "polygon_spiro",
            "brick_breaker", "pendulum_wave", "growing_ball", "color_race", "duplicating_balls",
        ],
        default=None,
    )
    ap.add_argument("--song", default=None, help="Song ID from engine/melodies.py")
    ap.add_argument("--instrument", default=None)
    ap.add_argument("--theme", default=None)
    ap.add_argument("--backend", choices=["dry-run", "api"], default="dry-run")
    ap.add_argument("--publish-mode", choices=["public", "unlisted"], default="public")
    ap.add_argument("--ignore-warmup", action="store_true")
    args = ap.parse_args()

    # Enforce Full 6-Slot Ceiling + Automatic 48h View-Health Safety Brake (if views stall!)
    stage = os.environ.get("PULSE_WARMUP_STAGE", "full").strip().lower()
    effective_stage = stage
    if not args.ignore_warmup and stage in ("full", "max6"):
        brake = evaluate_view_health_brake(persist=(args.backend == "api"), notify=(args.backend == "api"))
        if brake.get("brake_active"):
            effective_stage = brake.get("stage_override") or "brake4"
            print(
                f"[View-Health Brake] ACTIVE until {str(brake.get('brake_until_utc') or '')[:16]} UTC "
                f"({brake.get('reason')}) -> temporary stage='{effective_stage}'"
            )
    active_slots = WARMUP_ACTIVE_SLOTS.get(effective_stage, WARMUP_ACTIVE_SLOTS["full"])
    if not args.ignore_warmup and args.slot not in active_slots:
        print(f"[Warm-up Guard] Stage='{effective_stage}' skips Slot #{args.slot} (active slots={active_slots}). Exiting cleanly.")
        return 0

    # HARD ANTI-BURST LOCK: Never upload 2 videos back-to-back (< 2 hours apart)!
    if args.backend == "api":
        ok_gap, mins_ago = _check_anti_burst_cooldown()
        if not ok_gap:
            print(
                f"[Anti-Burst Guard] Last live upload was only {mins_ago:.1f}m ago "
                f"(< {MIN_UPLOAD_GAP_MINUTES}m minimum cooldown). Skipping upload to protect Shorts Feed reach!"
            )
            return 0

    job_dir = plan_episode(
        slot=args.slot,
        duration_tier=args.duration,
        mode=args.mode,
        song_id=args.song,
        instrument=args.instrument,
        theme_id=args.theme,
    )
    render_job(job_dir)
    qc = audit_job(job_dir)
    if not qc["passed"]:
        print(f"[PIPELINE ABORT] QC failed ({qc['score']}/100): {qc['blockers']}")
        return 1

    publish_job(job_dir, backend=args.backend, publish_mode=args.publish_mode)
    return 0


if __name__ == "__main__":
    sys.exit(main())
