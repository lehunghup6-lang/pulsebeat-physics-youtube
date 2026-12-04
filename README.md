# PulseBeat Physics — Automated 60fps Musical Physics YouTube Shorts Studio

Automated 24/7 global non-verbal YouTube Shorts production pipeline for **PulseBeat Physics** (`@PulseBeatPhysics` — Channel ID `UCZGLbsHNOb1oZgu5m3rxFjA`), alternating between **~50s full escalation Shorts** and **~6s ultra-short blitz Shorts** for continuous A/B retention optimization.

## Core Architecture
- **100% Genuine 60fps Real-Time Physics (`engine/physics_modes.py`):** 4 modes (*Shatter Rings, Growing Ball Escalation, Color Ball Race, Duplicating Balls Chaos*) with strict geometric gap-only collision checks (zero wall pass-through) and Monte-Carlo golden retention pacing.
- **100% Copyright-Safe Public Domain Music (`engine/melodies.py` & `engine/audio_synth.py`):** 24 iconic classical/folk masterpieces (all composers deceased before 1930) synthesized procedurally in 48kHz stereo NumPy across 5 instruments (`Grand Piano`, `Woody Marimba`, `Crystal Kalimba`, `Celestial Harp`, `Neon Synth Pluck`) with legato sustain, chord-following pad, and 12-tap Butterworth reverb.
- **5 Full 8-Color OLED Prism Themes (`config/settings.py`):** Distinct jewel/neon spectrum palettes with velvety non-glaring bloom, multicolor ring-shatter VFX (localized portal plasma ring, directional laser streaks, spinning dual-layer shards, diamond confetti), and reactive 36-band FFT EQ.
- **SEO + AEO 5-Layer Compliance & 100-Point QC Gate (`scripts/plan_episode.py`, `scripts/qc_gate.py`):** Direct Answer Lead, structured key facts, exact `00:00` timestamps, 3-question FAQ block, English `.srt` captions, compound title-thumbnail non-duplication, `selfDeclaredMadeForKids: false`, `containsSyntheticMedia: false`, `-14 LUFS` stereo broadcast audio.

## Daily 6-Slot Alternating Schedule (`9,900 / 10,000` API Units)
| Slot | UTC | GMT+7 (VN) | Tier | Mode |
| :---: | :---: | :---: | :---: | :--- |
| 1 | `12:30` | `19:30` | `full_50s` | `shatter_rings` (8 OLED rings) |
| 2 | `15:30` | `22:30` | `ultra_5s` | `color_race` (2-ball 1v1 blitz) |
| 3 | `18:30` | `01:30` | `full_50s` | `growing_ball` |
| 4 | `21:00` | `04:00` | `ultra_5s` | `shatter_rings` (4-ring blitz) |
| 5 | `23:30` | `06:30` | `full_50s` | `duplicating_balls` (12-ball chaos) |
| 6 | `02:00` | `09:00` | `ultra_5s` | `growing_ball` (6s blitz) |

Controlled via Repository Variable `PULSE_WARMUP_STAGE`: `warmup1` (Slots 1–2) → `warmup2` (Slots 1–4) → `full` (Slots 1–6).
