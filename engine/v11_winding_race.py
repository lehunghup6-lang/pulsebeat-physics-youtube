"""v11 Signature World: `winding_race` — Serpentine S-Curve Obstacle Track Race!

Alternates automatically between:
  - 2 Top-Down Mini Racing Cars (RED GT vs CYAN F1, USA GT vs JAPAN F1, VIETNAM GT vs BRAZIL F1...)
  - 2 Expressive Country / Myth-Legend Marbles (USA vs JAPAN, ZEUS vs POSEIDON, DRAGON vs SHADOW...)

Features:
  - Winding serpentine asphalt road with red-white F1 racing curbs & dashed center lane
  - 4 Track Obstacles: Rotating 4-arm Windmill Cross-Spinners, Sliding Chicane Pistons, Bumper Posts, and >>> NITRO Pads
  - Mid-video 2.6s Freeze-Frame Portrait Quiz (on 50s)
  - Dramatic Late-Game Comeback Twist ("PLOT TWIST! MEGA NITRO!") around 72% track completion
  - Checkered Finish Line + Winner Celebration Congrats Card!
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


def _track_center(y: float, seed: int) -> float:
    """Smooth dramatic S-curve winding serpentine track centerline x(y)."""
    ph = (seed % 7) * 0.65
    return float(CX + 215.0 * math.sin(y * 0.0029 + ph) + 65.0 * math.cos(y * 0.0062 - ph * 0.5))


def simulate_winding_race(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 1101,
) -> dict[str, Any]:
    """2 Mini Cars or 2 Expressive Marbles race down a winding obstacle track with late comeback twist!"""
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    use_cars = (seed % 2 == 0)
    specs = pick_car_matchup(seed // 2) if use_cars else pick_faction_matchup(seed // 2, count=2)
    half_w = 212.0
    start_y = 540.0
    track_len = 14800.0 if is_long else 2650.0
    finish_y = start_y + track_len
    racer_r = 28.0 if use_cars else 29.0

    # Populate dense, exciting winding-track obstacles!
    windmills: list[dict[str, Any]] = []
    pistons: list[dict[str, Any]] = []
    bumpers: list[dict[str, Any]] = []
    boosts: list[dict[str, Any]] = []

    y_cursor = start_y + 340.0
    obs_idx = 0
    while y_cursor < finish_y - 260.0:
        tcx = _track_center(y_cursor, seed)
        kind_i = obs_idx % 4
        col_o = _pick_color(palette, obs_idx % len(palette), len(palette))
        if kind_i == 0:
            # 4-arm rotating Windmill Cross-Spinner!
            windmills.append({
                "x": tcx + float(rng.uniform(-55, 55)),
                "y": y_cursor,
                "arm": 84.0,
                "angle": float(rng.uniform(0, math.pi)),
                "omega": float(rng.choice([-1, 1]) * rng.uniform(2.4, 3.6)),
                "col": col_o, "flash": 0.0,
            })
        elif kind_i == 1:
            # Sliding Gate Piston oscillating across the track width!
            pistons.append({
                "base_x": tcx, "y": y_cursor, "w": 115.0,
                "amp": half_w - 80.0, "freq": float(rng.uniform(2.1, 3.1)),
                "phase": float(rng.uniform(0, 2 * math.pi)),
                "col": (255, 82, 112), "flash": 0.0,
            })
        elif kind_i == 2:
            # Chicane Bumper Posts + Nitro Boost Pad on opposite lane!
            side = -1.0 if (obs_idx % 2 == 0) else 1.0
            bumpers.append({"x": tcx + side * 78.0, "y": y_cursor, "r": 26.0, "col": col_o, "flash": 0.0})
            boosts.append({"x": tcx - side * 88.0, "y": y_cursor + 25.0, "r": 46.0, "col": (34, 224, 255), "mega": False})
        else:
            # Twin staggered slalom bumpers!
            bumpers.append({"x": tcx - 88.0, "y": y_cursor - 55.0, "r": 24.0, "col": col_o, "flash": 0.0})
            bumpers.append({"x": tcx + 88.0, "y": y_cursor + 55.0, "r": 24.0, "col": _pick_color(palette, (obs_idx + 2) % len(palette), len(palette)), "flash": 0.0})
        y_cursor += 355.0 if is_long else 320.0
        obs_idx += 1

    # Add a dramatic golden MEGA NITRO pad around 76% of the track!
    mega_y = start_y + track_len * 0.76
    boosts.append({"x": _track_center(mega_y, seed), "y": mega_y, "r": 62.0, "col": (255, 212, 38), "mega": True})

    tcx0 = _track_center(start_y, seed)
    racers = []
    for i, sp in enumerate(specs):
        racers.append({
            **sp,
            "accent": sp.get("accent", (255, 240, 180)),
            "x": tcx0 + (-72.0 if i == 0 else 72.0),
            "y": start_y,
            "vx": 0.0,
            "vy": 380.0 if is_long else 520.0,
            "heading": math.pi * 0.5,
            "nitro_t": 0.0,
            "wince_t": 0.0,
            "squash": 0.0,
            "trail": [],
            "finished": False,
        })

    base_vy = 345.0 if is_long else 505.0
    max_vy = 540.0 if is_long else 780.0
    max_dur = 48.0 if is_long else 7.2
    max_frames = int(round(max_dur * FPS))
    finale_end_frame = max_frames

    winner = None
    win_t = None
    twist_triggered = False
    twist_banner_t = 0.0
    twist_text = ""
    cam_y = start_y - 540.0
    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.14 if is_long else 0.09
    next_cadence_t = 0.0
    cadence_dt = 0.25 if is_long else 0.16
    shake = 0.0

    events: list[dict[str, Any]] = []
    sparks: list[list[float]] = []
    frames: list[dict[str, Any]] = []

    sub_steps = 4
    sub_dt = DT / sub_steps

    for fi in range(max_frames):
        if fi >= finale_end_frame:
            break
        t = fi * DT

        # Continuous rhythmic racing groove + bonus notes on collisions & nitro!
        if winner is None and t >= next_cadence_t and (t - last_note_t >= cadence_dt * 0.72):
            events.append({"t": t, "kind": "bounce", "ring": note_idx % 8, "x": float(CX), "y": float(CY), "note": notes[note_idx % len(notes)], "beat_accent": (note_idx % 4 == 0), "finale": False})
            note_idx += 1
            last_note_t = t
            next_cadence_t = t + cadence_dt

        for wm in windmills:
            wm["angle"] += wm["omega"] * DT

        # Dramatic Late-Game Comeback Twist around 72% track completion on 50s!
        lead_r = max(racers, key=lambda r: r["y"])
        trail_r = min(racers, key=lambda r: r["y"])
        lead_pct = (lead_r["y"] - start_y) / max(1.0, track_len)
        if (not twist_triggered) and winner is None and ((is_long and lead_pct >= 0.70) or ((not is_long) and lead_pct >= 0.62)):
            twist_triggered = True
            twist_banner_t = 2.4 if is_long else 1.1
            twist_text = f"PLOT TWIST! {trail_r['name']} MEGA NITRO!"
            # Underdog rockets forward with MEGA NITRO while leader gets brief tire-slip!
            trail_r["nitro_t"] = 2.8 if is_long else 1.2
            trail_r["vy"] = max_vy * 1.32
            lead_r["vy"] = base_vy * 0.68
            shake = 0.55
            events.append({"t": t, "kind": "shatter", "ring": 5, "x": trail_r["x"], "y": float(CY), "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": False})
            note_idx += 1
            last_note_t = t

        for _ in range(sub_steps):
            for b in racers:
                tcx_here = _track_center(b["y"], seed)
                tcx_ahead = _track_center(b["y"] + 160.0, seed)
                # Natural steering force pulling along the winding S-curve centerline!
                steer_x = (tcx_ahead - b["x"]) * 3.8 + float(rng.uniform(-45, 45))
                b["vx"] += steer_x * sub_dt
                b["vx"] *= (1.0 - 2.2 * sub_dt)

                # Forward drive + Nitro boost multiplier
                tgt_vy = (max_vy * 1.28) if b["nitro_t"] > 0 else (base_vy * (1.08 if b is trail_r and lead_pct > 0.35 else 1.0))
                b["vy"] += (tgt_vy - b["vy"]) * 2.4 * sub_dt
                b["vy"] = max(140.0, min(max_vy * 1.4, b["vy"]))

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

                # 1. Bumper Posts
                for bp in bumpers:
                    if abs(bp["y"] - b["y"]) > 75.0:
                        continue
                    dx, dy = b["x"] - bp["x"], b["y"] - bp["y"]
                    d = math.hypot(dx, dy)
                    md = racer_r + bp["r"]
                    if 0.01 < d < md:
                        nx, ny = dx / d, dy / d
                        b["x"] = bp["x"] + nx * (md + 1.0)
                        b["y"] = bp["y"] + ny * (md + 1.0)
                        b["vx"] += nx * 360.0
                        b["vy"] = max(160.0, b["vy"] + ny * 220.0)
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

                # 2. Rotating 4-Arm Windmills
                for wm in windmills:
                    if abs(wm["y"] - b["y"]) > wm["arm"] + 45.0:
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
                            b["y"] = cy_p + ny * (racer_r + 13.0)
                            b["vx"] += nx * 380.0 - sa * wm["omega"] * 65.0
                            b["vy"] = max(140.0, b["vy"] + ny * 260.0)
                            b["wince_t"] = 0.18
                            wm["flash"] = 1.0

                # 3. Sliding Gate Pistons
                for ps in pistons:
                    if abs(ps["y"] - b["y"]) > 55.0:
                        continue
                    px = ps["base_x"] + math.sin(t * ps["freq"] + ps["phase"]) * ps["amp"]
                    hw = ps["w"] * 0.5
                    cx_c = max(px - hw, min(b["x"], px + hw))
                    cy_c = max(ps["y"] - 14.0, min(b["y"], ps["y"] + 14.0))
                    dx, dy = b["x"] - cx_c, b["y"] - cy_c
                    if dx * dx + dy * dy < racer_r * racer_r:
                        b["vy"] = max(120.0, b["vy"] * 0.55)
                        b["vx"] += (280.0 if b["x"] >= px else -280.0)
                        b["y"] = ps["y"] - 15.0 - racer_r if b["y"] < ps["y"] else ps["y"] + 15.0 + racer_r
                        b["wince_t"] = 0.18
                        ps["flash"] = 1.0

                # 4. Nitro Boost Pads!
                for bs in boosts:
                    if abs(bs["y"] - b["y"]) < 55.0 and math.hypot(b["x"] - bs["x"], b["y"] - bs["y"]) < bs["r"] + racer_r * 0.5:
                        b["nitro_t"] = max(b["nitro_t"], 1.35 if bs["mega"] else 0.75)
                        b["vy"] = min(max_vy * 1.45, b["vy"] + 260.0)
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

            # Side-by-side wheel-to-wheel racer collision!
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

        # Smooth tracking camera follows leader down the winding track!
        lead = max(racers, key=lambda r: r["y"])
        target_cam = max(start_y - 540.0, min(finish_y - 1100.0, lead["y"] - 820.0))
        cam_y += (target_cam - cam_y) * 0.16

        for b in racers:
            # Smoothly orient car nose along actual velocity vector!
            tgt_h = math.atan2(b["vy"], b["vx"])
            dh = ((tgt_h - b["heading"] + math.pi) % (2 * math.pi)) - math.pi
            b["heading"] += dh * 0.25
            b["nitro_t"] = max(0.0, b["nitro_t"] - DT)
            b["wince_t"] = max(0.0, b["wince_t"] - DT)
            b["squash"] = max(0.0, b["squash"] - DT * 2.5)
            b["trail"].append((b["x"], b["y"]))
            if len(b["trail"]) > 18:
                b["trail"].pop(0)

        for o_list in (windmills, pistons, bumpers):
            for o in o_list:
                o["flash"] = max(0.0, o["flash"] - DT * 5.0)
        twist_banner_t = max(0.0, twist_banner_t - DT)
        shake = max(0.0, shake - DT * 4.5)
        sparks = _update_sparks(sparks, DT)

        pct = min(100, max(0, int(((lead["y"] - start_y) / max(1.0, track_len)) * 100)))
        vis_wm = [(w["x"], w["y"], w["arm"], w["angle"], w["col"], w["flash"]) for w in windmills if cam_y - 160 <= w["y"] <= cam_y + H + 160]
        vis_ps = [(p["base_x"] + math.sin(t * p["freq"] + p["phase"]) * p["amp"], p["y"], p["w"], p["col"], p["flash"]) for p in pistons if cam_y - 120 <= p["y"] <= cam_y + H + 120]
        vis_bp = [(bp["x"], bp["y"], bp["r"], bp["col"], bp["flash"]) for bp in bumpers if cam_y - 100 <= bp["y"] <= cam_y + H + 100]
        vis_bs = [(bs["x"], bs["y"], bs["r"], bs["col"], bs["mega"]) for bs in boosts if cam_y - 120 <= bs["y"] <= cam_y + H + 120]

        r_snaps = []
        for b in racers:
            is_w = (winner is b)
            is_l = (winner is None and lead is b)
            mood = "happy" if is_w else ("hit" if b["wince_t"] > 0 else ("rage" if b["nitro_t"] > 0 else "normal"))
            r_snaps.append((b["x"], b["y"], racer_r, b["col"], b["accent"], b["vx"], b["vy"], b["heading"], b["skin"], mood, b["squash"], b["nitro_t"] > 0, is_w or is_l, is_w, list(b["trail"])))

        done = winner is not None
        frames.append({
            "cam_y": cam_y, "seed": seed, "half_w": half_w, "finish_y": finish_y,
            "use_cars": use_cars,
            "racers": r_snaps,
            "windmills": vis_wm, "pistons": vis_ps, "bumpers": vis_bp, "boosts": vis_bs,
            "twist_banner": twist_text if twist_banner_t > 0 else "",
            "sparks": [s.copy() for s in sparks],
            "shake": shake, "done": done,
            "t_since_done": (t - win_t) if (done and win_t is not None) else -1.0,
            "progress_num": int(pct / 100.0 * 7), "progress_den": 7,
            "hud_text": f"{winner['name']} CROSSED THE FINISH LINE!" if done else f"LEAD: {lead['name']}   |   {pct:02d}% TRACK",
            "hud_urgency": "gold" if done else ("red" if (pct >= 75 or twist_banner_t > 0) else "normal"),
        })

    win_obj = winner if winner else max(racers, key=lambda r: r["y"])
    win_name = win_obj["name"]
    names_vs = f"{specs[0]['name']} VS {specs[1]['name']}"
    dur_actual = len(frames) / FPS
    veh_tag = "CAR RACE" if use_cars else "MARBLE TRACK"
    print(f"  [World winding_race] ({veh_tag}) {names_vs} -> WINNER={win_name}, dur={dur_actual:.2f}s, notes={note_idx}")
    return {
        "mode": "winding_race",
        "world_renderer": "winding_race",
        "bg_style": "synthwave_grid",
        "show_eq": False,
        "duration": dur_actual,
        "subtitle_active": f"WINDING {veh_tag}  •  {names_vs}",
        "subtitle_done": f"SONG: {song['short_label']}",
        "headline": f"{names_vs} — WHO WINS?",
        "headline_done": f"{win_name} WINS THE TRACK!",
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


def render_world_winding_race(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    """Renders serpentine asphalt S-curve track, red-white F1 curbs, windmills, pistons, nitro pads & racers!"""
    S = 0.25
    cy_cam = st["cam_y"]
    seed = st["seed"]
    hw = st["half_w"]
    vy_top, vy_bot = 455, 1605

    # 1. Sample serpentine track ribbon cleanly across viewport [vy_top..vy_bot]!
    step_y = 26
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
        cv2.line(canvas, tuple(left_pts[i]), tuple(left_pts[i + 1]), curb_c, 11, cv2.LINE_AA)
        cv2.line(canvas, tuple(right_pts[i]), tuple(right_pts[i + 1]), curb_c, 11, cv2.LINE_AA)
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
            # Downward speed chevrons V V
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

    # 7. Racers (Mini Top-Down Sports Cars OR Expressive Country/Hero Marbles!)
    use_cars = st["use_cars"]
    for bx, by, br, bcol, bacc, bvx, bvy, bhd, bskin, bmood, bsq, bnitro, bcrown, bshades, tr in st["racers"]:
        for i in range(1, len(tr)):
            a = (i / len(tr)) ** 1.6
            y1, y2 = int(tr[i - 1][1] - cy_cam + oy), int(tr[i][1] - cy_cam + oy)
            if vy_top <= min(y1, y2) and max(y1, y2) <= vy_bot:
                x1, x2 = int(tr[i - 1][0] + ox), int(tr[i][0] + ox)
                tc = (255, 214, 52) if bnitro else bcol
                cv2.line(canvas, (x1, y1), (x2, y2), tuple(int(tc[k] * a * 0.85) for k in range(3)), max(2, int(14 * a)), cv2.LINE_AA)
        bxi, byi = int(bx + ox), int(by - cy_cam + oy)
        if vy_top + 15 <= byi <= vy_bot - 15:
            if use_cars:
                draw_mini_car(canvas, glow, float(bxi), float(byi), bhd, bcol, bacc, scale=1.08, nitro=bnitro, crown=bcrown)
            else:
                draw_character_orb(canvas, glow, float(bxi), float(byi), float(br), bcol, vx=bvx, vy=bvy, mood=bmood, skin=bskin, squash=bsq, crown=bcrown, sunglasses=bshades)

    # 8. Dramatic "PLOT TWIST! MEGA NITRO!" Banner Alert!
    tb_txt = st.get("twist_banner", "")
    if tb_txt:
        sc_b = 1.02
        (tw, th), _ = cv2.getTextSize(tb_txt, cv2.FONT_HERSHEY_DUPLEX, sc_b, 3)
        if tw > 860:
            sc_b = 0.80
            (tw, th), _ = cv2.getTextSize(tb_txt, cv2.FONT_HERSHEY_DUPLEX, sc_b, 3)
        px = CX - tw // 2 + ox
        py = 535 + oy
        cv2.rectangle(canvas, (px - 22, py - th - 14), (px + tw + 22, py + 14), (228, 38, 72), -1)
        cv2.rectangle(canvas, (px - 22, py - th - 14), (px + tw + 22, py + 14), (255, 224, 68), 3)
        cv2.putText(canvas, tb_txt, (px, py), cv2.FONT_HERSHEY_DUPLEX, sc_b, (255, 255, 255), 3, cv2.LINE_AA)

    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py - cy_cam + oy)
        if 0 <= sxi < W and vy_top <= syi <= vy_bot:
            cv2.circle(canvas, (sxi, syi), max(2, int(psz * life)), (int(cr * life), int(cg * life), int(cb * life)), -1, cv2.LINE_AA)
