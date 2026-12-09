"""v11.1 Signature World: `winding_race` — Serpentine S-Curve Obstacle Track Race!

Alternates automatically between:
  - 2 Top-Down Mini Racing Cars (RED GT vs CYAN F1, USA GT vs JAPAN F1, VIETNAM GT vs BRAZIL F1...)
  - 2 Expressive Country / Myth-Legend Marbles (USA vs JAPAN, ZEUS vs POSEIDON, DRAGON vs SHADOW...)

v11.1 Upgrades:
  - Dedicated Right-Edge LIVE RACING MINIMAP showing full S-curve layout, START/FINISH, Mega Nitro & real-time 2-racer markers + 1ST/2ND live badge (zero track overlap!)
  - Wheel-to-Wheel Slipstream & Overtake-Wave Physics: both racers stay tightly in-frame together and trade the lead repeatedly (6-12+ lead swaps on 50s, 2-4+ on 6s!)
  - 100% Pure Visual Comeback Twist (ZERO 'PLOT TWIST' text!): golden-cyan Hyper-Nitro shockwaves, lightning aura, anime speed-lines & giant twin afterburners on the surging underdog + tire-smoke puffs, fishtail skid & spinning stun-stars on the slipping leader!
  - Mid-video 2.6s Freeze-Frame Portrait Quiz (on 50s only) + Checkered Finish Line + Winner Celebration Card!
"""
from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np

from engine.characters import (
    draw_character_orb,
    draw_mini_car,
    pick_car_matchup,
    pick_faction_matchup,
)
from engine.physics_modes import CX, CY, DT, FPS, H, W, _pick_color

# Shifted slightly right so the YouTube-Shorts-safe LEFT-EDGE Live Minimap [22..148] NEVER overlaps the track!
TRACK_CX = 590.0


def _update_sparks(sparks: list[list[float]], dt: float) -> list[list[float]]:
    out = []
    for p in sparks:
        p[0] += p[2] * dt
        p[1] += p[3] * dt
        p[2] *= (1.0 - 1.1 * dt)
        p[3] += 420.0 * dt
        p[4] -= dt * 1.7
        if p[4] > 0:
            out.append(p)
    return out


def _update_smoke(puffs: list[list[float]], dt: float) -> list[list[float]]:
    """Tire-smoke / skid puffs expanding & drifting upward behind a skidding racer."""
    out = []
    for p in puffs:
        p[0] += p[2] * dt
        p[1] += p[3] * dt
        p[4] += 36.0 * dt  # grow puff radius
        p[5] -= dt * 1.45  # fade life
        if p[5] > 0:
            out.append(p)
    return out


def _update_waves(waves: list[list[float]], dt: float) -> list[list[float]]:
    """Expanding shockwave rings (x, y, r, max_r, life, cr, cg, cb)."""
    out = []
    for wv in waves:
        wv[2] += (wv[3] - wv[2]) * min(1.0, dt * 7.2)
        wv[4] -= dt * 1.45
        if wv[4] > 0:
            out.append(wv)
    return out


def _track_center(y: float, seed: int) -> float:
    """Smooth dramatic S-curve winding serpentine track centerline x(y).
    Bounded strictly inside [368..812] -> with half_w=188 road spans [180..1000], keeping LEFT Minimap [22..148] 100% clear!
    """
    ph = (seed % 7) * 0.65
    return float(TRACK_CX + 172.0 * math.sin(y * 0.0031 + ph) + 50.0 * math.cos(y * 0.0067 - ph * 0.5))


def _short_tag(name: str) -> str:
    """2-3 char crisp tag for minimap badge (e.g. 'VIETNAM GT' -> 'VN', 'USA' -> 'USA', 'BRAZIL F1' -> 'BR')."""
    up = name.upper().strip()
    special = {
        "VIETNAM": "VN", "BRAZIL": "BR", "JAPAN": "JP", "KOREA": "KR",
        "GERMANY": "DE", "FRANCE": "FR", "UNITED": "UK", "RED": "RED",
        "CYAN": "CYN", "GOLD": "GLD", "VIPER": "VPR",
    }
    first = up.split()[0]
    if first in special:
        return special[first]
    return first[:3]


def simulate_winding_race(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 1101,
    tournament_ctx: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """2 Mini Cars or 2 Expressive Marbles duel wheel-to-wheel with continuous lead swaps, minimap & visual twist!"""
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    if tournament_ctx:
        use_cars = bool(tournament_ctx.get("use_cars", True))
        specs = [dict(tournament_ctx["team_a"]), dict(tournament_ctx["team_b"])]
    else:
        use_cars = (seed % 2 == 0)
        specs = pick_car_matchup(seed // 2) if use_cars else pick_faction_matchup(seed // 2, count=2)
    half_w = 188.0
    start_y = 540.0
    track_len = 16400.0 if is_long else 2950.0
    finish_y = start_y + track_len
    racer_r = 27.0 if use_cars else 28.0

    # Populate dense, exciting winding-track obstacles + alternating left/right Nitro pads!
    windmills: list[dict[str, Any]] = []
    pistons: list[dict[str, Any]] = []
    bumpers: list[dict[str, Any]] = []
    boosts: list[dict[str, Any]] = []

    y_cursor = start_y + 330.0
    obs_idx = 0
    while y_cursor < finish_y - 260.0:
        tcx = _track_center(y_cursor, seed)
        kind_i = obs_idx % 4
        col_o = _pick_color(palette, obs_idx % len(palette), len(palette))
        if kind_i == 0:
            # 4-arm rotating Windmill Cross-Spinner!
            windmills.append({
                "x": tcx + float(rng.uniform(-46, 46)),
                "y": y_cursor,
                "arm": 78.0,
                "angle": float(rng.uniform(0, math.pi)),
                "omega": float(rng.choice([-1, 1]) * rng.uniform(2.5, 3.7)),
                "col": col_o, "flash": 0.0,
            })
        elif kind_i == 1:
            # Sliding Gate Piston oscillating across track width!
            pistons.append({
                "base_x": tcx, "y": y_cursor, "w": 106.0,
                "amp": half_w - 76.0, "freq": float(rng.uniform(2.2, 3.2)),
                "phase": float(rng.uniform(0, 2 * math.pi)),
                "col": (255, 82, 112), "flash": 0.0,
            })
        elif kind_i == 2:
            # Chicane Bumper Post + Nitro Boost Pad on opposite lane!
            side = -1.0 if (obs_idx % 2 == 0) else 1.0
            bumpers.append({"x": tcx + side * 72.0, "y": y_cursor, "r": 25.0, "col": col_o, "flash": 0.0})
            boosts.append({"x": tcx - side * 82.0, "y": y_cursor + 24.0, "r": 44.0, "col": (34, 224, 255), "mega": False})
        else:
            # Twin staggered slalom bumpers + center-side Nitro pad!
            bumpers.append({"x": tcx - 82.0, "y": y_cursor - 52.0, "r": 23.0, "col": col_o, "flash": 0.0})
            bumpers.append({"x": tcx + 82.0, "y": y_cursor + 52.0, "r": 23.0, "col": _pick_color(palette, (obs_idx + 2) % len(palette), len(palette)), "flash": 0.0})
            boosts.append({"x": tcx + (55.0 if obs_idx % 8 == 3 else -55.0), "y": y_cursor + 115.0, "r": 42.0, "col": (34, 224, 255), "mega": False})
        y_cursor += 345.0 if is_long else 305.0
        obs_idx += 1

    # Golden MEGA NITRO pad at ~76% of the track (visually triggers final showdown!)
    mega_frac = 0.76
    mega_y = start_y + track_len * mega_frac
    boosts.append({"x": _track_center(mega_y, seed), "y": mega_y, "r": 58.0, "col": (255, 212, 38), "mega": True})

    # Pre-sample normalized S-curve waypoints for the Live Minimap (0..1 x, 0..1 y)
    map_samples: list[tuple[float, float]] = []
    for k_m in range(64):
        u_m = k_m / 63.0
        wy_m = start_y + u_m * track_len
        cx_m = _track_center(wy_m, seed)
        nx_m = (cx_m - (TRACK_CX - 235.0)) / 470.0  # cleanly normalized ~0.0..1.0
        map_samples.append((max(0.08, min(0.92, nx_m)), u_m))

    tcx0 = _track_center(start_y, seed)
    racers = []
    for i, sp in enumerate(specs):
        racers.append({
            **sp,
            "idx": i,
            "tag": _short_tag(sp["name"]),
            "accent": sp.get("accent", (255, 240, 180)),
            "x": tcx0 + (-64.0 if i == 0 else 64.0),
            "y": start_y,
            "vx": 0.0,
            "vy": 370.0 if is_long else 520.0,
            "heading": math.pi * 0.5,
            "nitro_t": 0.0,
            "hyper_t": 0.0,      # Late-game golden-cyan Hyper-Nitro surge (pure visual!)
            "slip_t": 0.0,       # Leader tire-skid / EMP spinout stumble (pure visual!)
            "surge_t": 0.0,      # Mid-race Slipstream Overtake Burst so racers continuously swap 1ST/2ND!
            "slipstream": 0.0,   # Visual slipstream wind-lines intensity [0..1]
            "wince_t": 0.0,
            "squash": 0.0,
            "lane_bias": -58.0 if i == 0 else 58.0,
            "trail": [],
            "finished": False,
        })

    base_vy = 365.0 if is_long else 515.0
    max_vy = 560.0 if is_long else 780.0
    max_dur = 49.5 if is_long else 7.2
    max_frames = int(round(max_dur * FPS))
    finale_end_frame = max_frames

    winner = None
    win_t = None
    twist_triggered = False
    twist_flash_t = 0.0
    desired_lead = seed % 2
    next_swap_t = 3.6 if is_long else 1.15
    prev_lead_idx = -1
    lead_changes = 0
    max_gap_seen = 0.0

    cam_y = start_y - 540.0
    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.14 if is_long else 0.09
    next_cadence_t = 0.0
    cadence_dt = 0.25 if is_long else 0.16
    shake = 0.0

    events: list[dict[str, Any]] = []
    sparks: list[list[float]] = []
    smoke: list[list[float]] = []
    waves: list[list[float]] = []
    frames: list[dict[str, Any]] = []

    sub_steps = 4
    sub_dt = DT / sub_steps

    for fi in range(max_frames):
        if fi >= finale_end_frame:
            break
        t = fi * DT

        # Continuous rhythmic racing groove + bonus notes on collisions & overtakes!
        if winner is None and t >= next_cadence_t and (t - last_note_t >= cadence_dt * 0.72):
            events.append({"t": t, "kind": "bounce", "ring": note_idx % 8, "x": float(TRACK_CX), "y": float(CY), "note": notes[note_idx % len(notes)], "beat_accent": (note_idx % 4 == 0), "finale": False})
            note_idx += 1
            last_note_t = t
            next_cadence_t = t + cadence_dt

        for wm in windmills:
            wm["angle"] += wm["omega"] * DT

        # Track live lead, gap & lead changes!
        lead_r = max(racers, key=lambda r: r["y"])
        trail_r = min(racers, key=lambda r: r["y"])
        gap = max(0.0, lead_r["y"] - trail_r["y"])
        max_gap_seen = max(max_gap_seen, gap)
        if prev_lead_idx != -1 and lead_r["idx"] != prev_lead_idx and winner is None and gap > 6.0:
            lead_changes += 1
            # Subtle celebratory overtake spark burst right between the two racers!
            mx_ov = (lead_r["x"] + trail_r["x"]) * 0.5
            my_ov = lead_r["y"]
            waves.append([lead_r["x"], lead_r["y"], 24.0, 118.0, 0.55, lead_r["col"][0], lead_r["col"][1], lead_r["col"][2]])
            if len(sparks) < 180:
                for _ in range(8):
                    pa = float(rng.uniform(0, 2 * math.pi))
                    sp = float(rng.uniform(140, 360))
                    sparks.append([mx_ov, my_ov, math.cos(pa) * sp, math.sin(pa) * sp, 0.65, 4.5, lead_r["col"][0], lead_r["col"][1], lead_r["col"][2]])
        if gap > 6.0 or prev_lead_idx == -1:
            prev_lead_idx = lead_r["idx"]

        lead_pct = (lead_r["y"] - start_y) / max(1.0, track_len)

        # DYNAMIC WHEEL-TO-WHEEL OVERTAKE WAVES: guarantees continuous thrilling lead swaps across the ENTIRE track!
        if winner is None and (not twist_triggered) and t >= next_swap_t and lead_pct < (0.76 if is_long else 0.68):
            next_swap_t = t + (float(rng.uniform(3.8, 4.9)) if is_long else float(rng.uniform(1.10, 1.35)))
            desired_lead = 1 - desired_lead
            attacker = racers[desired_lead]
            defender = racers[1 - desired_lead]
            attacker["surge_t"] = 2.4 if is_long else 0.85
            attacker["nitro_t"] = max(attacker["nitro_t"], 1.45 if is_long else 0.55)
            # Aim into the opposite lane from defender so the pass is visually crisp side-by-side!
            def_side = 1.0 if (defender["x"] >= _track_center(defender["y"], seed)) else -1.0
            attacker["lane_bias"] = -def_side * 68.0
            defender["lane_bias"] = def_side * 56.0
            waves.append([attacker["x"], attacker["y"], 22.0, 130.0, 0.55, 56, 228, 255])

        # PURE VISUAL LATE-GAME COMEBACK TWIST (~78% track on 50s, ~70% on 6s — ZERO TEXT!)
        if (not twist_triggered) and winner is None and ((is_long and lead_pct >= 0.78) or ((not is_long) and lead_pct >= 0.70)):
            twist_triggered = True
            twist_flash_t = 2.6 if is_long else 1.15
            desired_lead = trail_r["idx"]
            # Underdog ignites HYPER-NITRO (gold-cyan twin shockwaves, lightning aura, massive jet flames!)
            trail_r["hyper_t"] = 3.1 if is_long else 1.35
            trail_r["nitro_t"] = 3.1 if is_long else 1.35
            trail_r["vy"] = max_vy * 1.25
            # Leader hits a dramatic tire-skid / EMP stumble (smoke puffs + stun stars + wobble!)
            lead_r["slip_t"] = 1.35 if is_long else 0.52
            lead_r["wince_t"] = 1.15 if is_long else 0.48
            lead_r["vy"] = base_vy * 0.62
            lead_r["vx"] += float(rng.choice([-240.0, 240.0]))
            shake = 0.78
            # Expanding double shockwave on the surging underdog + EMP burst ring on the skidding leader!
            waves.append([trail_r["x"], trail_r["y"], 26.0, 148.0, 0.92, 255, 214, 42])
            waves.append([trail_r["x"], trail_r["y"], 16.0, 108.0, 0.78, 56, 232, 255])
            waves.append([lead_r["x"], lead_r["y"], 18.0, 110.0, 0.68, 255, 76, 98])
            for _ in range(32):
                pa = float(rng.uniform(0, 2 * math.pi))
                sp = float(rng.uniform(180, 540))
                pc = (255, 218, 48) if rng.random() < 0.6 else (56, 232, 255)
                sparks.append([trail_r["x"], trail_r["y"], math.cos(pa) * sp, math.sin(pa) * sp, 0.9, float(rng.uniform(4.0, 8.0)), pc[0], pc[1], pc[2]])
            for _ in range(14):
                smoke.append([lead_r["x"] + float(rng.uniform(-22, 22)), lead_r["y"] + float(rng.uniform(-14, 14)), float(rng.uniform(-75, 75)), -float(rng.uniform(60, 150)), float(rng.uniform(12, 22)), 0.95])
            events.append({"t": t, "kind": "shatter", "ring": 5, "x": trail_r["x"], "y": float(CY), "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": False})
            note_idx += 1
            last_note_t = t

        for _ in range(sub_steps):
            # Re-evaluate live lead/trail inside substep for tight wheel-to-wheel pacing!
            r0, r1 = racers[0], racers[1]
            cur_gap = abs(r0["y"] - r1["y"])
            lead_sub = r0 if r0["y"] >= r1["y"] else r1
            trail_sub = r1 if lead_sub is r0 else r0
            max_allow_gap = 185.0 if is_long else 145.0

            for b in racers:
                other = r1 if b is r0 else r0
                tcx_here = _track_center(b["y"], seed)
                tcx_ahead = _track_center(b["y"] + 150.0, seed)
                target_x = tcx_ahead + b["lane_bias"] * 0.72
                for bp in bumpers:
                    dy_bp = bp["y"] - b["y"]
                    if 15.0 < dy_bp < 155.0 and abs(bp["x"] - b["x"]) < 62.0:
                        target_x += 75.0 if b["x"] >= bp["x"] else -75.0
                steer_x = (target_x - b["x"]) * 4.1 + float(rng.uniform(-38, 38))
                if b["slip_t"] > 0.0:
                    steer_x += math.sin(t * 36.0) * 620.0
                b["vx"] += steer_x * sub_dt
                b["vx"] *= (1.0 - 2.3 * sub_dt)

                # Dynamic Wheel-to-Wheel Overtake & Tether Speed Engine:
                #   - Active overtake wave smoothly pulls desired_lead ~65-115px ahead, then trades back!
                #   - Tight elastic tether prevents either car from EVER running away off-screen!
                rel_y = b["y"] - other["y"]  # positive = ahead, negative = behind
                is_fav = (b["idx"] == desired_lead)
                if b["hyper_t"] > 0.0:
                    tgt_vy = base_vy * 1.30 if rel_y < 110.0 else base_vy * 1.05
                elif b["slip_t"] > 0.0:
                    tgt_vy = base_vy * 0.66
                else:
                    if winner is None:
                        target_offset = 82.0 if is_long else 64.0
                        if is_fav:
                            if rel_y < target_offset:
                                tgt_vy = base_vy * (1.24 if b["surge_t"] > 0 else 1.14)
                            else:
                                tgt_vy = base_vy * 0.94
                        else:
                            if rel_y > -target_offset:
                                tgt_vy = base_vy * 0.87
                            else:
                                tgt_vy = base_vy * 1.12
                        if b["nitro_t"] > 0.0:
                            tgt_vy *= 1.08
                        # Hard elastic rubber-band if gap ever exceeds max_allow_gap!
                        if b is trail_sub and cur_gap > max_allow_gap:
                            tgt_vy = max(tgt_vy, other["vy"] + 230.0)
                        elif b is lead_sub and cur_gap > max_allow_gap:
                            tgt_vy = min(tgt_vy, base_vy * 0.78)
                    else:
                        tgt_vy = base_vy

                b["vy"] += (tgt_vy - b["vy"]) * 4.2 * sub_dt
                b["vy"] = max(210.0, min(max_vy * 1.28, b["vy"]))

                b["x"] += b["vx"] * sub_dt
                b["y"] += b["vy"] * sub_dt

                # Winding Left & Right F1 Curb Wall Collisions!
                left_wall = tcx_here - half_w
                right_wall = tcx_here + half_w
                if b["x"] - racer_r < left_wall:
                    b["x"] = left_wall + racer_r
                    b["vx"] = abs(b["vx"]) * 0.72 + 125.0
                    b["squash"] = 0.22
                elif b["x"] + racer_r > right_wall:
                    b["x"] = right_wall - racer_r
                    b["vx"] = -abs(b["vx"]) * 0.72 - 125.0
                    b["squash"] = 0.22

                # 1. Bumper Posts (punchy side deflection without ever trapping a car!)
                for bp in bumpers:
                    if abs(bp["y"] - b["y"]) > 72.0:
                        continue
                    dx, dy = b["x"] - bp["x"], b["y"] - bp["y"]
                    d = math.hypot(dx, dy)
                    md = racer_r + bp["r"]
                    if 0.01 < d < md:
                        nx, ny = dx / d, dy / d
                        side_push = 1.0 if nx >= 0 else -1.0
                        b["x"] = bp["x"] + side_push * (md + 2.0)
                        b["vx"] += side_push * 340.0
                        b["vy"] = max(235.0, b["vy"] * 0.88)
                        b["wince_t"] = 0.16
                        b["squash"] = 0.25
                        bp["flash"] = 1.0
                        if len(sparks) < 180:
                            for _ in range(6):
                                pa = float(rng.uniform(0, 2 * math.pi))
                                sp = float(rng.uniform(140, 360))
                                sparks.append([bp["x"], bp["y"], math.cos(pa) * sp, math.sin(pa) * sp, 0.7, 4.5, bp["col"][0], bp["col"][1], bp["col"][2]])
                        if t - last_note_t >= min_note_gap:
                            events.append({"t": t, "kind": "bounce", "ring": 1, "x": b["x"], "y": float(CY), "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": False})
                            note_idx += 1
                            last_note_t = t

                # 2. Rotating 4-Arm Windmills (glancing sparks + lane kick, zero trap!)
                for wm in windmills:
                    if abs(wm["y"] - b["y"]) > wm["arm"] + 42.0:
                        continue
                    for arm_off in (0.0, math.pi * 0.5):
                        ang = wm["angle"] + arm_off
                        ca, sa = math.cos(ang), math.sin(ang)
                        rx, ry = b["x"] - wm["x"], b["y"] - wm["y"]
                        proj = max(-wm["arm"], min(wm["arm"], rx * ca + ry * sa))
                        cx_p, cy_p = wm["x"] + ca * proj, wm["y"] + sa * proj
                        dx, dy = b["x"] - cx_p, b["y"] - cy_p
                        d = math.hypot(dx, dy)
                        if 0.01 < d < racer_r + 12.0:
                            nx, ny = dx / d, dy / d
                            b["x"] = cx_p + nx * (racer_r + 13.0)
                            b["vx"] += nx * 360.0 - sa * wm["omega"] * 60.0
                            b["vy"] = max(230.0, b["vy"] * 0.86)
                            b["wince_t"] = 0.18
                            wm["flash"] = 1.0

                # 3. Sliding Gate Pistons (deflect sideways cleanly around the gate, zero stall!)
                for ps in pistons:
                    if abs(ps["y"] - b["y"]) > 52.0:
                        continue
                    px = ps["base_x"] + math.sin(t * ps["freq"] + ps["phase"]) * ps["amp"]
                    hw = ps["w"] * 0.5
                    cx_c = max(px - hw, min(b["x"], px + hw))
                    cy_c = max(ps["y"] - 14.0, min(b["y"], ps["y"] + 14.0))
                    dx, dy = b["x"] - cx_c, b["y"] - cy_c
                    if dx * dx + dy * dy < racer_r * racer_r:
                        side_p = 1.0 if b["x"] >= px else -1.0
                        b["vy"] = max(225.0, b["vy"] * 0.78)
                        b["vx"] += side_p * 340.0
                        b["x"] += side_p * 18.0
                        b["wince_t"] = 0.18
                        ps["flash"] = 1.0

                # 4. Nitro Boost Pads!
                for bs in boosts:
                    if abs(bs["y"] - b["y"]) < 54.0 and math.hypot(b["x"] - bs["x"], b["y"] - bs["y"]) < bs["r"] + racer_r * 0.5:
                        b["nitro_t"] = max(b["nitro_t"], 1.35 if bs["mega"] else 0.72)
                        if bs["mega"] and not bs.get("used"):
                            bs["used"] = True
                            b["hyper_t"] = max(b["hyper_t"], 1.55)
                            waves.append([b["x"], b["y"], 22.0, 138.0, 0.78, 255, 214, 42])
                        b["vy"] = min(max_vy * 1.42, b["vy"] + 230.0)
                        if len(sparks) < 180:
                            for _ in range(5):
                                sparks.append([b["x"], b["y"], float(rng.uniform(-180, 180)), -float(rng.uniform(140, 340)), 0.65, 5.0, 255, 224, 64])

                # Checkered Finish Line Crossing!
                if b["y"] >= finish_y and not b["finished"]:
                    b["finished"] = True
                    if winner is None:
                        winner = b
                        win_t = t
                        shake = 1.0
                        finale_end_frame = min(max_frames, fi + int(round((2.3 if is_long else 1.25) * FPS)))
                        events.append({"t": t, "kind": "win", "ring": 7, "x": b["x"], "y": float(CY), "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": True})
                        note_idx += 1
                        for k_s in range(95):
                            pa = float(rng.uniform(0, 2 * math.pi))
                            sp = float(rng.uniform(180, 740))
                            pc = palette[k_s % len(palette)]
                            sparks.append([b["x"], finish_y, math.cos(pa) * sp, math.sin(pa) * sp - 200, 1.05, float(rng.uniform(4.5, 9.5)), pc[0], pc[1], pc[2]])

            # Side-by-side wheel-to-wheel racer rubbing collision!
            b0, b1 = racers[0], racers[1]
            dx, dy = b1["x"] - b0["x"], b1["y"] - b0["y"]
            d = math.hypot(dx, dy)
            if 0.01 < d < racer_r * 2.0:
                nx, ny = dx / d, dy / d
                ov = (racer_r * 2.0 - d) * 0.52
                b0["x"] -= nx * ov
                b0["y"] -= ny * ov
                b1["x"] += nx * ov
                b1["y"] += ny * ov
                b0["vx"] -= nx * 160.0
                b1["vx"] += nx * 160.0
                if len(sparks) < 180:
                    sparks.append([(b0["x"] + b1["x"]) * 0.5, (b0["y"] + b1["y"]) * 0.5, float(rng.uniform(-160, 160)), -float(rng.uniform(80, 220)), 0.45, 4.0, 255, 240, 160])

        # Smooth camera follows MIDPOINT of BOTH racers so wheel-to-wheel action ALWAYS fills the screen!
        lead = max(racers, key=lambda r: r["y"])
        trail = min(racers, key=lambda r: r["y"])
        mid_y = lead["y"] * 0.54 + trail["y"] * 0.46
        target_cam = max(start_y - 540.0, min(finish_y - 1100.0, mid_y - 800.0))
        cam_y += (target_cam - cam_y) * 0.16

        for b in racers:
            # Smoothly orient car nose along velocity (+ visual skid wobble when slipping!)
            tgt_h = math.atan2(b["vy"], b["vx"])
            if b["slip_t"] > 0.0:
                tgt_h += math.sin(t * 28.0) * 0.48
                if fi % 2 == 0 and len(smoke) < 42:
                    smoke.append([b["x"] + float(rng.uniform(-16, 16)), b["y"] - 18.0, float(rng.uniform(-50, 50)), -float(rng.uniform(70, 140)), float(rng.uniform(11, 18)), 0.85])
            dh = ((tgt_h - b["heading"] + math.pi) % (2 * math.pi)) - math.pi
            b["heading"] += dh * 0.28
            # Slipstream draft visual intensity for trailing racer!
            b["slipstream"] = min(1.0, max(0.0, ((lead["y"] - b["y"]) - 35.0) / 160.0)) if (b is trail and winner is None) else 0.0
            if b["hyper_t"] > 0.0 and fi % 2 == 0 and len(sparks) < 190:
                sparks.append([b["x"] + float(rng.uniform(-22, 22)), b["y"] - 22.0, float(rng.uniform(-90, 90)), -float(rng.uniform(180, 360)), 0.55, 5.2, 255, 218, 48])
            b["nitro_t"] = max(0.0, b["nitro_t"] - DT)
            b["hyper_t"] = max(0.0, b["hyper_t"] - DT)
            b["slip_t"] = max(0.0, b["slip_t"] - DT)
            b["surge_t"] = max(0.0, b["surge_t"] - DT)
            b["wince_t"] = max(0.0, b["wince_t"] - DT)
            b["squash"] = max(0.0, b["squash"] - DT * 2.5)
            b["trail"].append((b["x"], b["y"]))
            if len(b["trail"]) > 20:
                b["trail"].pop(0)

        for o_list in (windmills, pistons, bumpers):
            for o in o_list:
                o["flash"] = max(0.0, o["flash"] - DT * 5.0)
        twist_flash_t = max(0.0, twist_flash_t - DT)
        shake = max(0.0, shake - DT * 4.5)
        sparks = _update_sparks(sparks, DT)
        smoke = _update_smoke(smoke, DT)
        waves = _update_waves(waves, DT)

        pct = min(100, max(0, int(((lead["y"] - start_y) / max(1.0, track_len)) * 100)))
        vis_wm = [(w["x"], w["y"], w["arm"], w["angle"], w["col"], w["flash"]) for w in windmills if cam_y - 160 <= w["y"] <= cam_y + H + 160]
        vis_ps = [(p["base_x"] + math.sin(t * p["freq"] + p["phase"]) * p["amp"], p["y"], p["w"], p["col"], p["flash"]) for p in pistons if cam_y - 120 <= p["y"] <= cam_y + H + 120]
        vis_bp = [(bp["x"], bp["y"], bp["r"], bp["col"], bp["flash"]) for bp in bumpers if cam_y - 100 <= bp["y"] <= cam_y + H + 100]
        vis_bs = [(bs["x"], bs["y"], bs["r"], bs["col"], bs["mega"]) for bs in boosts if cam_y - 120 <= bs["y"] <= cam_y + H + 120]

        r_snaps = []
        map_markers = []
        for b in racers:
            is_w = (winner is b)
            is_l = (winner is None and lead is b)
            mood = "happy" if is_w else ("hit" if (b["wince_t"] > 0 or b["slip_t"] > 0) else ("rage" if (b["nitro_t"] > 0 or b["hyper_t"] > 0) else "normal"))
            r_snaps.append((
                b["x"], b["y"], racer_r, b["col"], b["accent"], b["vx"], b["vy"],
                b["heading"], b["skin"], mood, b["squash"],
                b["nitro_t"] > 0, b["hyper_t"] > 0, b["slip_t"] > 0, b["slipstream"],
                is_w or is_l, is_w, list(b["trail"]),
            ))
            u_prog = max(0.0, min(1.0, (b["y"] - start_y) / max(1.0, track_len)))
            cx_m = _track_center(b["y"], seed)
            nx_m = max(0.08, min(0.92, (cx_m - (TRACK_CX - 235.0)) / 470.0))
            map_markers.append((nx_m, u_prog, b["col"], b["tag"], is_w or is_l, b["hyper_t"] > 0))

        done = winner is not None
        frames.append({
            "cam_y": cam_y, "seed": seed, "half_w": half_w, "finish_y": finish_y,
            "t": t, "use_cars": use_cars,
            "racers": r_snaps,
            "map_samples": map_samples,
            "map_markers": map_markers,
            "mega_frac": mega_frac,
            "windmills": vis_wm, "pistons": vis_ps, "bumpers": vis_bp, "boosts": vis_bs,
            "waves": [w.copy() for w in waves],
            "smoke": [sm.copy() for sm in smoke],
            "sparks": [s.copy() for s in sparks],
            "hyper_screen": twist_flash_t > 0.0,
            "shake": shake, "done": done,
            "t_since_done": (t - win_t) if (done and win_t is not None) else -1.0,
            "progress_num": int(pct / 100.0 * 7), "progress_den": 7,
            "hud_text": f"{winner['name']} CROSSED THE FINISH LINE!" if done else f"1ST: {lead['name']}   |   {pct:02d}% TRACK",
            "hud_urgency": "gold" if done else ("red" if (pct >= 75 or twist_flash_t > 0) else "normal"),
        })

    win_obj = winner if winner else max(racers, key=lambda r: r["y"])
    win_name = win_obj["name"]
    names_vs = f"{specs[0]['name']} VS {specs[1]['name']}"
    dur_actual = len(frames) / FPS
    veh_tag = "CAR RACE" if use_cars else "MARBLE TRACK"
    print(f"  [World winding_race] ({veh_tag}) {names_vs} -> WINNER={win_name}, dur={dur_actual:.2f}s, swaps={lead_changes}, max_gap={max_gap_seen:.0f}px, notes={note_idx}")
    sub_act = f"S{tournament_ctx['season']} {tournament_ctx['round_label']}  •  {tournament_ctx['cup_title']}" if tournament_ctx else f"WINDING {veh_tag}  •  {names_vs}"
    hdr_done = (f"{win_name} WINS SEASON {tournament_ctx['season']}!" if tournament_ctx["match_code"] == "FINAL" else f"{win_name} ADVANCES TO NEXT ROUND!") if tournament_ctx else f"{win_name} WINS THE TRACK!"
    return {
        "mode": "winding_race",
        "world_renderer": "winding_race",
        "bg_style": "synthwave_grid",
        "ui_skin": "broadcast_sport",
        "show_eq": False,
        "duration": dur_actual,
        "lead_changes": lead_changes,
        "max_gap_px": max_gap_seen,
        "tournament_ctx": tournament_ctx,
        "subtitle_active": sub_act,
        "subtitle_done": f"SONG: {song['short_label']}",
        "headline": f"{names_vs} — WHO WINS?",
        "headline_done": hdr_done,
        "cta_done": f"COMMENT '{win_name}' IF YOUR RACER WON!",
        "quiz_popup": {
            "pause_badge": "PAUSED  •  WHO WINS THIS RACE?",
            "header": f"{names_vs}",
            "cta": "DOUBLE TAP TO CHOOSE THE WINNER!",
            "portrait_a": {"name": specs[0]["name"], "skin": specs[0]["skin"], "col": specs[0]["col"], "accent": specs[0].get("accent", (255, 240, 180))},
            "portrait_b": {"name": specs[1]["name"], "skin": specs[1]["skin"], "col": specs[1]["col"], "accent": specs[1].get("accent", (255, 240, 180))},
            "col_a": specs[0]["col"],
            "col_b": specs[1]["col"],
        },
        "celebration_popup": {
            "title": f"CONGRATS! {win_name} WINS!",
            "sub": f"IF YOU CHOSE {win_name} — YOU WIN!",
            "badge": f"COMMENT 'I WON' IF YOU PICKED {win_name}!",
            "accent": win_obj["col"],
            "y_pos": 1280,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
        "winner_name": win_name,
    }


def _draw_live_minimap(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any]) -> None:
    """Draws a crisp vertical F1/Arcade LIVE MINIMAP along the YouTube-Shorts-safe LEFT edge [x=22..148, y=492..1536]
    (completely clear of YouTube's right-side Like/Comment/Share buttons AND clear of the track [180..1000]!)
    """
    S = 0.25
    mx1, my1, mx2, my2 = 22, 492, 148, 1536
    # Translucent dark glass backing panel
    roi = canvas[my1:my2, mx1:mx2]
    canvas[my1:my2, mx1:mx2] = np.clip(roi.astype(np.float32) * 0.28 + np.array([10, 14, 28], dtype=np.float32) * 0.72, 0, 255).astype(np.uint8)
    cv2.rectangle(canvas, (mx1, my1), (mx2, my2), (76, 106, 168), 3)

    # Top "MAP" header bar + green START dot
    cv2.rectangle(canvas, (mx1 + 2, my1 + 2), (mx2 - 2, my1 + 36), (24, 34, 62), -1)
    cv2.putText(canvas, "MAP", (mx1 + 36, my1 + 27), cv2.FONT_HERSHEY_DUPLEX, 0.72, (230, 240, 255), 2, cv2.LINE_AA)

    pad_x, pad_top, pad_bot = 16, 56, 104
    ix1, ix2 = mx1 + pad_x, mx2 - pad_x
    iy1, iy2 = my1 + pad_top, my2 - pad_bot
    iw, ih = ix2 - ix1, iy2 - iy1

    # Convert normalized S-curve waypoints to minimap pixel coordinates
    samples = st["map_samples"]
    pts = np.array([[int(ix1 + nx * iw), int(iy1 + ny * ih)] for nx, ny in samples], dtype=np.int32)
    cv2.polylines(canvas, [pts], False, (52, 66, 104), 10, cv2.LINE_AA)
    cv2.polylines(canvas, [pts], False, (124, 146, 196), 2, cv2.LINE_AA)

    # Highlight completed section up to leading racer in bright cyan-gold
    markers = st["map_markers"]
    lead_u = max(m[1] for m in markers)
    lead_k = max(1, min(len(pts) - 1, int(lead_u * (len(pts) - 1))))
    cv2.polylines(canvas, [pts[: lead_k + 1]], False, (78, 198, 255), 4, cv2.LINE_AA)

    # START marker (emerald green pill) & FINISH mini checkered bar!
    sx0, sy0 = int(pts[0][0]), int(pts[0][1])
    cv2.circle(canvas, (sx0, sy0), 7, (46, 232, 132), -1, cv2.LINE_AA)
    fx0, fy0 = int(pts[-1][0]), int(pts[-1][1])
    for k_c in range(6):
        cx_c = fx0 - 24 + k_c * 8
        c1 = (250, 214, 38) if k_c % 2 == 0 else (20, 24, 38)
        c2 = (20, 24, 38) if k_c % 2 == 0 else (250, 214, 38)
        cv2.rectangle(canvas, (cx_c, fy0 - 4), (cx_c + 8, fy0 + 4), c1, -1)
        cv2.rectangle(canvas, (cx_c, fy0 + 4), (cx_c + 8, fy0 + 12), c2, -1)

    # Golden Mega Nitro landmark dot on minimap!
    mega_k = min(len(pts) - 1, int(st["mega_frac"] * (len(pts) - 1)))
    mgx, mgy = int(pts[mega_k][0]), int(pts[mega_k][1])
    cv2.circle(canvas, (mgx, mgy), 7, (255, 214, 38), -1, cv2.LINE_AA)
    cv2.circle(canvas, (mgx, mgy), 9, (255, 250, 210), 1, cv2.LINE_AA)

    # Draw 2 LIVE RACER DOTS on minimap (trailing first, leader on top so NEVER hidden!)
    ordered = sorted(markers, key=lambda m: m[1])
    for idx_ord, (nx_m, u_p, col_m, tag_m, is_lead_m, is_hyper_m) in enumerate(ordered):
        rx_m = int(ix1 + nx_m * iw) + (-4 if idx_ord == 0 else 4)
        ry_m = int(iy1 + u_p * ih)
        rad_m = 11 if is_lead_m else 9
        cv2.circle(glow, (int(rx_m * S), int(ry_m * S)), max(3, int((rad_m + 5) * S)), (255, 214, 42) if is_hyper_m else col_m, -1, cv2.LINE_AA)
        if is_hyper_m:
            cv2.circle(canvas, (rx_m, ry_m), rad_m + 5, (255, 224, 52), 2, cv2.LINE_AA)
        cv2.circle(canvas, (rx_m, ry_m), rad_m, col_m, -1, cv2.LINE_AA)
        cv2.circle(canvas, (rx_m, ry_m), rad_m, (255, 255, 255), 2, cv2.LINE_AA)
        if is_lead_m:
            # Tiny golden leader crown chevron above 1ST dot!
            pts_cr = np.array([[rx_m - 7, ry_m - rad_m - 3], [rx_m, ry_m - rad_m - 10], [rx_m + 7, ry_m - rad_m - 3]], dtype=np.int32)
            cv2.polylines(canvas, [pts_cr], False, (255, 218, 48), 2, cv2.LINE_AA)

    # Bottom Live 1ST / 2ND Position Pill Box inside Minimap footer!
    by_top = my2 - 84
    cv2.line(canvas, (mx1 + 8, by_top - 6), (mx2 - 8, by_top - 6), (62, 84, 134), 2)
    rank_desc = list(reversed(ordered))
    for r_i, (_nx, _u, col_m, tag_m, _il, _ih) in enumerate(rank_desc[:2]):
        ry_row = by_top + r_i * 38
        cv2.circle(canvas, (mx1 + 20, ry_row + 15), 8, col_m, -1, cv2.LINE_AA)
        cv2.circle(canvas, (mx1 + 20, ry_row + 15), 8, (245, 250, 255), 1, cv2.LINE_AA)
        lbl = f"{r_i + 1}. {tag_m}"
        txt_c = (255, 224, 72) if r_i == 0 else (200, 214, 240)
        cv2.putText(canvas, lbl, (mx1 + 35, ry_row + 22), cv2.FONT_HERSHEY_DUPLEX, 0.58, txt_c, 2, cv2.LINE_AA)


def render_world_winding_race(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    """Renders serpentine S-curve track, obstacles, wheel-to-wheel racers, pure visual twist FX & Live Minimap!"""
    S = 0.25
    cy_cam = st["cam_y"]
    seed = st["seed"]
    hw = st["half_w"]
    t = st["t"]
    vy_top, vy_bot = 455, 1605

    # 1. Sample serpentine track ribbon cleanly across viewport [vy_top..vy_bot]!
    step_y = 24
    left_pts, right_pts, mid_pts = [], [], []
    for sy in range(vy_top, vy_bot + step_y, step_y):
        wy = sy + cy_cam
        cx_w = _track_center(wy, seed)
        left_pts.append([int(cx_w - hw + ox), min(vy_bot, sy + oy)])
        right_pts.append([int(cx_w + hw + ox), min(vy_bot, sy + oy)])
        mid_pts.append([int(cx_w + ox), min(vy_bot, sy + oy)])

    # Dark racing asphalt polygon
    road_poly = np.array(left_pts + right_pts[::-1], dtype=np.int32)
    cv2.fillPoly(canvas, [road_poly], (24, 28, 44), cv2.LINE_AA)

    # Dashed center lane markings + Red/White Formula-1 alternating racing curbs!
    for i in range(len(left_pts) - 1):
        wy_seg = vy_top + i * step_y + cy_cam
        curb_c = (238, 48, 66) if (int(wy_seg // 52) % 2 == 0) else (244, 248, 255)
        cv2.line(canvas, tuple(left_pts[i]), tuple(left_pts[i + 1]), curb_c, 10, cv2.LINE_AA)
        cv2.line(canvas, tuple(right_pts[i]), tuple(right_pts[i + 1]), curb_c, 10, cv2.LINE_AA)
        if int(wy_seg // 60) % 2 == 0:
            cv2.line(canvas, tuple(mid_pts[i]), tuple(mid_pts[i + 1]), (82, 96, 138), 4, cv2.LINE_AA)

    # 2. Checkered Finish Line on the asphalt!
    fy_scr = int(st["finish_y"] - cy_cam + oy)
    if vy_top <= fy_scr <= vy_bot - 52:
        fcx = int(_track_center(st["finish_y"], seed) + ox)
        sq = 24
        for k, xk in enumerate(range(int(fcx - hw + 8), int(fcx + hw - sq - 8), sq)):
            c1 = (250, 214, 38) if k % 2 == 0 else (18, 20, 32)
            c2 = (18, 20, 32) if k % 2 == 0 else (250, 214, 38)
            cv2.rectangle(canvas, (xk, fy_scr), (xk + sq, fy_scr + sq), c1, -1)
            cv2.rectangle(canvas, (xk, fy_scr + sq), (xk + sq, fy_scr + 2 * sq), c2, -1)

    # 3. Glowing Chevron >>> NITRO Boost Pads!
    for bx, by, br, bcol, is_mega in st["boosts"]:
        sy = int(by - cy_cam + oy)
        if vy_top + 45 <= sy <= vy_bot - 45:
            sx = int(bx + ox)
            ri = int(br)
            cv2.circle(glow, (int(sx * S), int(sy * S)), max(4, int(ri * S)), bcol, -1, cv2.LINE_AA)
            cv2.circle(canvas, (sx, sy), ri, (32, 42, 68), -1, cv2.LINE_AA)
            cv2.circle(canvas, (sx, sy), ri, bcol, 4, cv2.LINE_AA)
            for dy_c in (-12, 8):
                pts_v = np.array([[sx - 18, sy + dy_c - 6], [sx, sy + dy_c + 12], [sx + 18, sy + dy_c - 6]], dtype=np.int32)
                cv2.polylines(canvas, [pts_v], False, (255, 255, 255) if is_mega else bcol, 5, cv2.LINE_AA)

    # 4. Bouncy Chicane Bumper Posts
    for px, py, pr, col, fl in st["bumpers"]:
        sy = int(py - cy_cam + oy)
        if vy_top + 28 <= sy <= vy_bot - 28:
            sx = int(px + ox)
            dc = tuple(min(255, int(col[k] + (255 - col[k]) * fl * 0.7)) for k in range(3))
            cv2.circle(glow, (int(sx * S), int(sy * S)), max(3, int((pr + 6) * S)), dc, -1, cv2.LINE_AA)
            cv2.circle(canvas, (sx, sy), int(pr), dc, -1, cv2.LINE_AA)
            cv2.circle(canvas, (sx, sy), max(6, int(pr * 0.5)), (250, 252, 255), -1, cv2.LINE_AA)

    # 5. Sliding Gate Pistons
    for px, py, pw, col, fl in st["pistons"]:
        sy = int(py - cy_cam + oy)
        if vy_top + 24 <= sy <= vy_bot - 24:
            sx, hwp = int(px + ox), int(pw * 0.5)
            dc = tuple(min(255, int(col[k] + (255 - col[k]) * fl * 0.7)) for k in range(3))
            cv2.rectangle(canvas, (sx - hwp, sy - 13), (sx + hwp, sy + 13), dc, -1)
            cv2.rectangle(canvas, (sx - hwp, sy - 13), (sx + hwp, sy + 13), (255, 232, 120), 3)

    # 6. Rotating 4-Arm Windmill Cross-Spinners
    for wx, wy, arm, ang, col, fl in st["windmills"]:
        sy = int(wy - cy_cam + oy)
        if vy_top + arm + 10 <= sy <= vy_bot - arm - 10:
            sx = int(wx + ox)
            dc = tuple(min(255, int(col[k] + (255 - col[k]) * fl * 0.65)) for k in range(3))
            for ao in (0.0, math.pi * 0.5):
                ca, sa = math.cos(ang + ao), math.sin(ang + ao)
                p1 = (int(sx - ca * arm), int(sy - sa * arm))
                p2 = (int(sx + ca * arm), int(sy + sa * arm))
                cv2.line(glow, (int(p1[0] * S), int(p1[1] * S)), (int(p2[0] * S), int(p2[1] * S)), dc, 3, cv2.LINE_AA)
                cv2.line(canvas, p1, p2, dc, 12, cv2.LINE_AA)
                cv2.line(canvas, p1, p2, (250, 254, 255), 3, cv2.LINE_AA)
            cv2.circle(canvas, (sx, sy), 12, (255, 255, 255), -1, cv2.LINE_AA)

    # 7. Tire-Smoke Puffs behind a skidding leader (pure visual stumble!)
    for sx_p, sy_p, _vx, _vy, srad, slife in st["smoke"]:
        syi = int(sy_p - cy_cam + oy)
        if vy_top <= syi <= vy_bot:
            sxi = int(sx_p + ox)
            v = int(175 * slife + 55)
            cv2.circle(canvas, (sxi, syi), max(4, int(srad)), (v, v, min(255, v + 12)), -1, cv2.LINE_AA)

    # 8. Expanding Visual Shockwave Rings (strictly clipped inside track viewport [vy_top..vy_bot] — ZERO HUD bleed!)
    for wx_s, wy_s, r_s, _mr, life_s, cr, cg, cb in st["waves"]:
        syi = int(wy_s - cy_cam + oy)
        ri_s = max(5, int(r_s))
        if vy_top + ri_s <= syi <= vy_bot - ri_s:
            sxi = int(wx_s + ox)
            c_w = (int(cr * life_s), int(cg * life_s), int(cb * life_s))
            cv2.circle(glow, (int(sxi * S), int(syi * S)), max(4, int(ri_s * S)), c_w, 2, cv2.LINE_AA)
            cv2.circle(canvas, (sxi, syi), ri_s, c_w, max(2, int(6 * life_s)), cv2.LINE_AA)

    # 9. Anime Speed-Lines framing the track during Hyper-Nitro Comeback Surge (100% Pure Visual!)
    if st.get("hyper_screen"):
        for k_l in range(10):
            lx = 166 + (k_l % 2) * 880 + int(math.sin(t * 25.0 + k_l * 1.9) * 12)
            ly1 = vy_top + int(((t * 1400.0 + k_l * 125.0) % (vy_bot - vy_top - 140)))
            ly2 = min(vy_bot - 10, ly1 + 115)
            lc = (255, 224, 72) if k_l % 2 == 0 else (72, 232, 255)
            cv2.line(canvas, (lx, ly1), (lx, ly2), lc, 4, cv2.LINE_AA)

    # 10. Racers (Mini Top-Down Sports Cars OR Expressive Country/Hero Marbles!)
    use_cars = st["use_cars"]
    for item in st["racers"]:
        bx, by, br, bcol, bacc, bvx, bvy, bhd, bskin, bmood, bsq, bnitro, bhyper, bslip, bdraft, bcrown, bshades, tr = item
        for i in range(1, len(tr)):
            a = (i / len(tr)) ** 1.6
            y1, y2 = int(tr[i - 1][1] - cy_cam + oy), int(tr[i][1] - cy_cam + oy)
            if vy_top <= min(y1, y2) and max(y1, y2) <= vy_bot:
                x1, x2 = int(tr[i - 1][0] + ox), int(tr[i][0] + ox)
                tc = (255, 214, 48) if bhyper else ((56, 228, 255) if bnitro else bcol)
                th = max(2, int((22 if bhyper else 14) * a))
                cv2.line(canvas, (x1, y1), (x2, y2), tuple(int(tc[k] * a * 0.88) for k in range(3)), th, cv2.LINE_AA)

        bxi, byi = int(bx + ox), int(by - cy_cam + oy)
        if vy_top + 15 <= byi <= vy_bot - 15:
            # Visual Slipstream Draft wind-streaks around trailing racer!
            if bdraft > 0.25 and not bhyper:
                for side_w in (-1, 1):
                    wx_d = bxi + side_w * 34
                    cv2.line(canvas, (wx_d, byi - 36), (wx_d, byi + 18), (168, 234, 255), 2, cv2.LINE_AA)
            # Visual Golden Lightning Aura Ring during Hyper-Nitro Surge!
            if bhyper:
                rr_h = int(48 + math.sin(t * 28.0) * 6)
                cv2.circle(glow, (int(bxi * S), int(byi * S)), max(6, int((rr_h + 10) * S)), (255, 214, 42), -1, cv2.LINE_AA)
                cv2.circle(canvas, (bxi, byi), rr_h, (255, 224, 64), 4, cv2.LINE_AA)
                cv2.circle(canvas, (bxi, byi), rr_h - 8, (72, 232, 255), 2, cv2.LINE_AA)
            # Visual Jagged Red-Yellow Electric Skid Sparks + Orbiting Stun-Stars on slipping leader!
            if bslip:
                for k_st in range(3):
                    ang_st = t * 11.0 + k_st * (2 * math.pi / 3.0)
                    stx = int(bxi + math.cos(ang_st) * 38)
                    sty = int(byi - 18 + math.sin(ang_st) * 16)
                    cv2.circle(canvas, (stx, sty), 6, (255, 228, 62), -1, cv2.LINE_AA)
                    cv2.circle(canvas, (stx, sty), 3, (255, 255, 255), -1, cv2.LINE_AA)

            if use_cars:
                draw_mini_car(canvas, glow, float(bxi), float(byi), bhd, bcol, bacc, scale=1.08, nitro=bnitro, crown=bcrown, hyper=bhyper)
            else:
                draw_character_orb(canvas, glow, float(bxi), float(byi), float(br), bcol, vx=bvx, vy=bvy, mood=bmood, skin=bskin, squash=bsq, crown=bcrown, sunglasses=bshades)

    # 11. Sparks (clipped clear of Left Minimap!)
    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py - cy_cam + oy)
        if 155 <= sxi < W and vy_top <= syi <= vy_bot:
            cv2.circle(canvas, (sxi, syi), max(2, int(psz * life)), (int(cr * life), int(cg * life), int(cb * life)), -1, cv2.LINE_AA)

    # 12. Dedicated YouTube-Shorts-Safe LEFT-EDGE LIVE RACING MINIMAP (hides cleanly when Celebration Card pops up!)
    if not st["done"]:
        _draw_live_minimap(canvas, glow, st)
