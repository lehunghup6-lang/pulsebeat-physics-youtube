"""End-to-End Pipeline Orchestrator for PulseBeat Physics.

Usage:
  python -m scripts.run_pipeline --slot 1 --backend dry-run
  python -m scripts.run_pipeline --slot 2 --duration ultra_5s --mode color_race --song turkish_march --backend dry-run
  python -m scripts.run_pipeline --slot 1 --backend api --publish-mode public
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import os
import sys

from config.settings import WARMUP_ACTIVE_SLOTS
from scripts.plan_episode import load_registry, plan_episode
from scripts.render_video import render_job
from scripts.qc_gate import audit_job
from scripts.publish_youtube import publish_job

MIN_UPLOAD_GAP_MINUTES = int(os.environ.get("PULSE_MIN_UPLOAD_GAP_MIN", "120"))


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

    # Enforce Warm-up ramp cleanly when running scheduled on GitHub Actions
    stage = os.environ.get("PULSE_WARMUP_STAGE", "full").strip().lower()
    active_slots = WARMUP_ACTIVE_SLOTS.get(stage, WARMUP_ACTIVE_SLOTS["full"])
    if not args.ignore_warmup and args.slot not in active_slots:
        print(f"[Warm-up Guard] Stage='{stage}' skips Slot #{args.slot} (active slots={active_slots}). Exiting cleanly.")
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
