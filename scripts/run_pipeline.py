"""End-to-End Pipeline Orchestrator for PulseBeat Physics.

Usage:
  python -m scripts.run_pipeline --slot 1 --backend dry-run
  python -m scripts.run_pipeline --slot 2 --duration ultra_5s --mode color_race --song turkish_march --backend dry-run
  python -m scripts.run_pipeline --slot 1 --backend api --publish-mode public
"""
from __future__ import annotations

import argparse
import os
import sys

from config.settings import WARMUP_ACTIVE_SLOTS
from scripts.plan_episode import plan_episode
from scripts.render_video import render_job
from scripts.qc_gate import audit_job
from scripts.publish_youtube import publish_job


def main() -> int:
    ap = argparse.ArgumentParser(description="PulseBeat Physics 60fps Automated Pipeline")
    ap.add_argument("--slot", type=int, default=1, choices=[1, 2, 3, 4, 5, 6])
    ap.add_argument("--duration", choices=["ultra_5s", "full_50s"], default=None)
    ap.add_argument("--mode", choices=["shatter_rings", "growing_ball", "color_race", "duplicating_balls"], default=None)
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
