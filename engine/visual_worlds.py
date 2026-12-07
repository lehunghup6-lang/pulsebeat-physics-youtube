"""5 Completely Distinct 60fps Visual Physics Worlds for PulseBeat Physics (v7 Anti-Template Engine).

Each world has its OWN geometry, camera/motion physics, visual theme (including Light Studio mode!),
and custom OpenCV/NumPy renderer — so NO TWO SLOTS IN A DAY EVER LOOK LIKE THE SAME TEMPLATE:

  1. `plinko_race`      (6s / 50s) — Vertical Pinball/Plinko 1v1 Drop Race with spinning bars & finish line
  2. `marble_xylophone` (50s / 6s) — Bright Ivory Light-Studio Glass Xylophone Staircase Marble Run (tracking camera!)
  3. `polygon_spiro`    (6s / 50s) — Morphing Neon Polygon (Triangle -> Square -> Pentagon -> Hexagon) + Laser Web Art
  4. `brick_breaker`    (50s / 6s) — Full-Screen Arcade Pixel-Art Crystal Brick Breaker (Heart/Crown/Bolt/Diamond)
  5. `pendulum_wave`    (6s / 50s) — Hypnotic 16-Orb Harmonic Rainbow Pendulum Wave crossing a central laser beam
"""
from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np

from engine.characters import SOLO_MASCOT_SKINS, draw_character_orb, pick_faction_matchup
from engine.physics_modes import CX, CY, DT, FPS, H, W, _pick_color
from engine.v8_v9_worlds import (
    build_v8_v9_background,
    render_world_stickman,
    render_world_weapon_battle,
    simulate_stickman_parkour,
    simulate_weapon_battle,
)
from engine.v10_viral_visuals import (
    V10_WORLD_MODES,
    V10_WORLD_RENDERERS,
    build_v10_background,
)
from engine.v11_winding_race import (
    render_world_winding_race,
    simulate_winding_race,
)


# =============================================================================
# SHARED BACKGROUND GENERATORS (DISTINCT VISUAL MOODS — ZERO REPETITIVE DOTS!)
# =============================================================================
def build_world_background(bg_style: str, theme: dict[str, Any]) -> np.ndarray:
    """Create a distinct cached 1080x1920 RGB uint8 background per visual world."""
    v10_bg = build_v10_background(bg_style)
    if v10_bg is not None:
        return v10_bg
    v89_bg = build_v8_v9_background(bg_style, theme)
    if v89_bg is not None:
        return v89_bg
    if bg_style == "light_studio":
        # Bright Apple-Minimalist Ivory / Warm Pearl Studio (instant scroll-stopper vs dark feeds!)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.clip(np.sqrt(((xx - CX) / (W * 0.85)) ** 2 + ((yy - CY) / (H * 0.65)) ** 2), 0.0, 1.0)
        bg = np.zeros((H, W, 3), dtype=np.uint8)
        top_c = (252, 250, 246)
        edge_c = (232, 236, 245)
        for c in range(3):
            bg[:, :, c] = np.clip(top_c[c] * (1.0 - d) + edge_c[c] * d, 0, 255).astype(np.uint8)
        # Subtle crisp architectural studio guide lines
        for gx in range(108, W, 108):
            cv2.line(bg, (gx, 0), (gx, H), (226, 231, 242), 1)
        return bg

    if bg_style == "synthwave_grid":
        # Deep purple-navy gradient with subtle retro perspective horizon grid at bottom
        yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        bg = np.zeros((H, W, 3), dtype=np.uint8)
        c_top = (10, 8, 28)
        c_mid = (26, 12, 48)
        c_bot = (12, 6, 24)
        for c in range(3):
            col_grad = np.where(yy < 0.65, c_top[c] * (1 - yy / 0.65) + c_mid[c] * (yy / 0.65),
                                c_mid[c] * (1 - (yy - 0.65) / 0.35) + c_bot[c] * ((yy - 0.65) / 0.35))
            bg[:, :, c] = np.broadcast_to(col_grad, (H, W)).astype(np.uint8)
        # Perspective neon grid lines (subtle so gameplay pops!)
        hy = 1480
        for i in range(-8, 9):
            x_bot = CX + i * 240
            x_top = CX + i * 48
            cv2.line(bg, (x_top, hy), (x_bot, H), (52, 28, 86), 1, cv2.LINE_AA)
        for k in range(1, 10):
            yk = hy + int((H - hy) * ((k / 10.0) ** 1.7))
            cv2.line(bg, (0, yk), (W, yk), (52, 28, 86), 1, cv2.LINE_AA)
        return bg

    if bg_style == "pitch_oled":
        # Ultra-clean pure pitch-black OLED for razor-sharp laser spirograph geometry!
        bg = np.full((H, W, 3), (4, 5, 10), dtype=np.uint8)
        return bg

    if bg_style == "arcade_cabinet":
        # Dark slate-indigo chamber with subtle micro scanlines & side neon rails
        bg = np.full((H, W, 3), (9, 12, 22), dtype=np.uint8)
        bg[::6, :, :] = (13, 17, 30)
        return bg

    # "deep_starfield": Deep cosmic midnight with crisp multi-size starfield (no boring grid!)
    rng = np.random.default_rng(2026)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.clip(np.sqrt(((xx - CX) / (W * 0.78)) ** 2 + ((yy - CY) / (H * 0.55)) ** 2), 0.0, 1.0)
    bg = np.zeros((H, W, 3), dtype=np.uint8)
    for c in range(3):
        bg[:, :, c] = np.clip(theme["bg_in"][c] * 0.85 * (1.0 - d) + (4, 5, 12)[c] * d, 0, 255).astype(np.uint8)
    for _ in range(140):
        sx, sy = int(rng.integers(20, W - 20)), int(rng.integers(20, H - 20))
        br = int(rng.integers(55, 145))
        rad = 1 if br < 110 else 2
        cv2.circle(bg, (sx, sy), rad, (br, br + 8, min(255, br + 25)), -1, cv2.LINE_AA)
    return bg


def _update_sparks(sparks: list[list[float]], dt: float) -> list[list[float]]:
    out = []
    for p in sparks:
        p[0] += p[2] * dt
        p[1] += p[3] * dt
        p[2] *= (1.0 - 0.9 * dt)
        p[3] += 620.0 * dt
        p[4] -= dt * 1.45
        if p[4] > 0:
            out.append(p)
    return out


# =============================================================================
# WORLD 1: PLINKO / PINBALL 1v1 DROP RACE (ZERO CIRCLES — VERTICAL OBSTACLE COURSE!)
# =============================================================================
def simulate_plinko_race(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 501,
) -> dict[str, Any]:
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    # Shifted slightly right so the YouTube-Shorts-safe LEFT-EDGE Live Drop Minimap [22..132] NEVER overlaps the board!
    left_w, right_w = 158.0, float(W - 62)
    board_cx = (left_w + right_w) * 0.5
    peg_r = 15.0
    n_rows = 82 if is_long else 16
    row_dy = 178.0 if is_long else 172.0
    start_y = 540.0
    finish_y = start_y + (n_rows + 1.1) * row_dy
    drop_len = finish_y - start_y

    # Build staggered neon pegs + rotating spinner bars!
    pegs: list[dict[str, Any]] = []
    spinners: list[dict[str, Any]] = []
    for row in range(n_rows):
        ry = start_y + (row + 0.75) * row_dy
        cols = 5 if row % 2 == 0 else 4
        margin = 84.0 if row % 2 == 0 else 150.0
        span = (right_w - left_w) - 2 * margin
        col_row = _pick_color(palette, row % len(palette), len(palette))
        for ci in range(cols):
            px = left_w + margin + (span * ci / max(1, cols - 1))
            pegs.append({"x": px, "y": ry, "r": peg_r, "col": col_row, "flash": 0.0})
        if row % 3 == 1:
            spinners.append({
                "x": board_cx + float(rng.choice([-145, 0, 145])),
                "y": ry + row_dy * 0.48,
                "half_len": 98.0,
                "angle": float(rng.uniform(0, math.pi)),
                "omega": float(rng.choice([-1, 1]) * rng.uniform(2.1, 3.3)),
                "col": _pick_color(palette, (row + 3) % len(palette), len(palette)),
                "flash": 0.0,
            })

    racers_spec = pick_faction_matchup(seed, count=3 if is_long else 2)
    ball_r = 27.0
    racers = []
    for i, sp in enumerate(racers_spec):
        peg0 = pegs[min(i * 2 + (0 if len(racers_spec) == 3 else 1), len(pegs) - 1)]
        racers.append({
            "idx": i,
            "name": sp["name"],
            "tag": sp["name"][:3].upper(),
            "skin": sp["skin"],
            "col": sp["col"],
            "x": peg0["x"] + float(rng.uniform(-14, 14)),
            "y": start_y,
            "vx": float(rng.uniform(-120, 120)),
            "vy": 310.0 if is_long else 440.0,
            "trail": [],
            "finished": False,
            "hyper_t": 0.0,
            "slip_t": 0.0,
            "wince_t": 0.0,
            "squash": 0.0,
        })

    base_vy = 345.0 if is_long else 495.0
    max_vy = 520.0 if is_long else 740.0
    max_frames = int(round((49.5 if is_long else 7.2) * FPS))
    finale_end_frame = max_frames
    cam_y = start_y - 540.0

    winner = None
    win_t = None
    twist_triggered = False
    twist_flash_t = 0.0
    desired_lead = seed % len(racers)
    next_swap_t = 3.8 if is_long else 1.15
    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.11 if is_long else 0.075
    shake = 0.0

    events: list[dict[str, Any]] = []
    sparks: list[list[float]] = []
    waves: list[list[float]] = []
    frames: list[dict[str, Any]] = []

    sub_steps = 4
    sub_dt = DT / sub_steps

    for fi in range(max_frames):
        if fi >= finale_end_frame:
            break
        t = fi * DT
        for spn in spinners:
            spn["angle"] += spn["omega"] * DT

        lead_cur = max(racers, key=lambda r: r["y"])
        trail_cur = min(racers, key=lambda r: r["y"])
        lead_pct_f = (lead_cur["y"] - start_y) / max(1.0, drop_len)

        # Continuous lead-swap waves across the entire Plinko drop!
        if winner is None and (not twist_triggered) and t >= next_swap_t and lead_pct_f < (0.76 if is_long else 0.68):
            next_swap_t = t + (float(rng.uniform(3.9, 5.0)) if is_long else float(rng.uniform(1.1, 1.35)))
            desired_lead = (desired_lead + 1) % len(racers)
            atk_r = racers[desired_lead]
            waves.append([atk_r["x"], atk_r["y"], 22.0, 118.0, 0.55, atk_r["col"][0], atk_r["col"][1], atk_r["col"][2]])

        # Late-game Plinko PURE VISUAL Comeback Surge (~77% on 50s, ~68% on 6s — ZERO text!)
        if (not twist_triggered) and winner is None and ((is_long and lead_pct_f >= 0.77) or ((not is_long) and lead_pct_f >= 0.68)):
            twist_triggered = True
            twist_flash_t = 2.5 if is_long else 1.15
            desired_lead = trail_cur["idx"]
            trail_cur["hyper_t"] = 2.9 if is_long else 1.3
            trail_cur["vy"] = max_vy * 1.25
            lead_cur["slip_t"] = 1.2 if is_long else 0.45
            lead_cur["vy"] = base_vy * 0.52
            lead_cur["wince_t"] = 0.85
            shake = 0.72
            waves.append([trail_cur["x"], trail_cur["y"], 24.0, 142.0, 0.90, 255, 214, 42])
            waves.append([lead_cur["x"], lead_cur["y"], 18.0, 110.0, 0.70, 255, 76, 98])
            for _ in range(28):
                pa = float(rng.uniform(0, 2 * math.pi))
                sp = float(rng.uniform(180, 520))
                sparks.append([trail_cur["x"], trail_cur["y"], math.cos(pa) * sp, math.sin(pa) * sp - 90, 0.95, float(rng.uniform(4.5, 8.5)), 255, 218, 48])
            events.append({"t": t, "kind": "shatter", "ring": 5, "x": trail_cur["x"], "y": CY, "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": False})
            note_idx += 1
            last_note_t = t

        for _ in range(sub_steps):
            ys_now = [r["y"] for r in racers]
            y_lead_s, y_trail_s = max(ys_now), min(ys_now)
            cur_gap = y_lead_s - y_trail_s
            max_allow_gap = 195.0 if is_long else 145.0

            for b in racers:
                # Dynamic neck-and-neck drop pacing (keeps all racers inside frame & trading leads!)
                is_fav = (b["idx"] == desired_lead)
                if b["hyper_t"] > 0.0:
                    tgt_vy = base_vy * 1.32
                elif b["slip_t"] > 0.0:
                    tgt_vy = base_vy * 0.62
                elif winner is None:
                    rel_to_lead = b["y"] - y_lead_s
                    if is_fav:
                        tgt_vy = base_vy * (1.20 if rel_to_lead < 45.0 else 0.96)
                    else:
                        tgt_vy = base_vy * (0.88 if rel_to_lead > -70.0 else 1.15)
                    if (y_lead_s - b["y"]) > max_allow_gap:
                        tgt_vy = max(tgt_vy, base_vy * 1.42)
                    elif b["y"] == y_lead_s and cur_gap > max_allow_gap:
                        tgt_vy = min(tgt_vy, base_vy * 0.74)
                else:
                    tgt_vy = base_vy

                b["vy"] += (tgt_vy - b["vy"]) * 4.0 * sub_dt
                b["vy"] = max(175.0, min(max_vy * 1.25, b["vy"]))
                b["x"] += b["vx"] * sub_dt
                b["y"] += b["vy"] * sub_dt

                # Side bumper rails (also trigger musical notes!)
                hit_rail = False
                if b["x"] - ball_r < left_w:
                    b["x"] = left_w + ball_r
                    b["vx"] = abs(b["vx"]) * 0.85 + 105.0
                    hit_rail = True
                elif b["x"] + ball_r > right_w:
                    b["x"] = right_w - ball_r
                    b["vx"] = -abs(b["vx"]) * 0.85 - 105.0
                    hit_rail = True
                if hit_rail and t - last_note_t >= min_note_gap:
                    note = notes[note_idx % len(notes)]
                    events.append({"t": t, "kind": "bounce", "ring": 0, "x": b["x"], "y": CY, "note": note, "beat_accent": (note_idx % 4 == 0)})
                    note_idx += 1
                    last_note_t = t

                # Peg collisions (lively sideways pinball deflection without ever stalling a racer above a peg!)
                for pg in pegs:
                    if abs(pg["y"] - b["y"]) > 55.0:
                        continue
                    dx, dy = b["x"] - pg["x"], b["y"] - pg["y"]
                    d = math.hypot(dx, dy)
                    min_d = ball_r + pg["r"]
                    if 0.01 < d < min_d:
                        nx, ny = dx / d, dy / d
                        side_x = 1.0 if nx >= 0 else -1.0
                        b["x"] = pg["x"] + nx * (min_d + 1.0)
                        b["y"] = pg["y"] + ny * (min_d + 1.0)
                        b["vx"] = side_x * float(rng.uniform(145, 295))
                        b["vy"] = max(175.0, b["vy"] * 0.78)
                        pg["flash"] = 1.0
                        b["wince_t"] = 0.14
                        b["squash"] = 0.24
                        if t - last_note_t >= min_note_gap:
                            note = notes[note_idx % len(notes)]
                            events.append({"t": t, "kind": "bounce", "ring": 0, "x": b["x"], "y": CY, "note": note, "beat_accent": (note_idx % 4 == 0)})
                            note_idx += 1
                            last_note_t = t
                            if len(sparks) < 180:
                                for _ in range(7):
                                    pa = float(rng.uniform(0, 2 * math.pi))
                                    sp = float(rng.uniform(120, 340))
                                    sparks.append([pg["x"], pg["y"], math.cos(pa) * sp, math.sin(pa) * sp - 60, 0.75, float(rng.uniform(3.2, 6.2)), pg["col"][0], pg["col"][1], pg["col"][2]])

                # Rotating neon spinner bar collisions!
                for spn in spinners:
                    if abs(spn["y"] - b["y"]) > spn["half_len"] + 40.0:
                        continue
                    ca, sa = math.cos(spn["angle"]), math.sin(spn["angle"])
                    rx, ry = b["x"] - spn["x"], b["y"] - spn["y"]
                    proj = max(-spn["half_len"], min(spn["half_len"], rx * ca + ry * sa))
                    cx_p = spn["x"] + ca * proj
                    cy_p = spn["y"] + sa * proj
                    dx, dy = b["x"] - cx_p, b["y"] - cy_p
                    d = math.hypot(dx, dy)
                    min_d = ball_r + 10.0
                    if 0.01 < d < min_d:
                        nx, ny = dx / d, dy / d
                        b["x"] = cx_p + nx * (min_d + 1.0)
                        b["y"] = cy_p + ny * (min_d + 1.0)
                        b["vx"] = b["vx"] * 0.4 + nx * 280.0 - sa * spn["omega"] * 55.0
                        b["vy"] = max(170.0, b["vy"] * 0.76)
                        spn["flash"] = 1.0
                        if t - last_note_t >= min_note_gap:
                            note = notes[note_idx % len(notes)]
                            events.append({"t": t, "kind": "shatter", "ring": 1, "x": b["x"], "y": CY, "note": note, "finale": False})
                            note_idx += 1
                            last_note_t = t

                # Checkered finish line crossing!
                if b["y"] >= finish_y and not b["finished"]:
                    b["finished"] = True
                    if winner is None:
                        winner = b
                        win_t = t
                        extra_s = 2.2 if is_long else 1.25
                        finale_end_frame = min(max_frames, fi + int(round(extra_s * FPS)))
                        note = notes[note_idx % len(notes)]
                        events.append({"t": t, "kind": "win", "ring": n_rows, "x": b["x"], "y": CY, "note": note, "finale": True})
                        note_idx += 1
                        shake = 0.95
                        for k in range(85):
                            pa = float(rng.uniform(0, 2 * math.pi))
                            sp = float(rng.uniform(180, 720))
                            pc = palette[k % len(palette)]
                            sparks.append([b["x"], finish_y, math.cos(pa) * sp, math.sin(pa) * sp - 240, 1.0, float(rng.uniform(4.5, 9.5)), pc[0], pc[1], pc[2]])

            # Elastic racer-to-racer collisions
            for i in range(len(racers)):
                for j in range(i + 1, len(racers)):
                    bi, bj = racers[i], racers[j]
                    dx, dy = bj["x"] - bi["x"], bj["y"] - bi["y"]
                    d = math.hypot(dx, dy)
                    if 0.01 < d < ball_r * 2.0:
                        nx, ny = dx / d, dy / d
                        ov = (ball_r * 2.0 - d) * 0.5
                        bi["x"] -= nx * ov
                        bi["y"] -= ny * ov
                        bj["x"] += nx * ov
                        bj["y"] += ny * ov
                        vn = (bj["vx"] - bi["vx"]) * nx + (bj["vy"] - bi["vy"]) * ny
                        if vn < 0:
                            bi["vx"] += vn * nx
                            bi["vy"] += vn * ny
                            bj["vx"] -= vn * nx
                            bj["vy"] -= vn * ny

        # Smooth camera tracks midpoint of ALL racers so the entire pack stays visible together!
        lead = max(racers, key=lambda r: r["y"])
        trail = min(racers, key=lambda r: r["y"])
        mid_y = lead["y"] * 0.55 + trail["y"] * 0.45
        target_cam = max(start_y - 540.0, min(finish_y - 1150.0, mid_y - 800.0))
        cam_y += (target_cam - cam_y) * 0.16

        for b in racers:
            b["trail"].append((b["x"], b["y"]))
            if len(b["trail"]) > 18:
                b["trail"].pop(0)
            b["hyper_t"] = max(0.0, b["hyper_t"] - DT)
            b["slip_t"] = max(0.0, b["slip_t"] - DT)
            b["wince_t"] = max(0.0, b["wince_t"] - DT)
            b["squash"] = max(0.0, b["squash"] - DT * 2.4)
        for pg in pegs:
            if pg["flash"] > 0:
                pg["flash"] = max(0.0, pg["flash"] - DT * 5.0)
        for spn in spinners:
            if spn["flash"] > 0:
                spn["flash"] = max(0.0, spn["flash"] - DT * 5.0)
        shake = max(0.0, shake - DT * 4.5)
        twist_flash_t = max(0.0, twist_flash_t - DT)
        sparks = _update_sparks(sparks, DT)
        new_wv = []
        for wv in waves:
            wv[2] += (wv[3] - wv[2]) * min(1.0, DT * 7.2)
            wv[4] -= DT * 1.5
            if wv[4] > 0:
                new_wv.append(wv)
        waves = new_wv

        pct = min(100, max(0, int(((lead["y"] - start_y) / max(1.0, drop_len)) * 100)))
        vis_pegs = [(p["x"], p["y"], p["r"], p["col"], p["flash"]) for p in pegs if cam_y - 60 <= p["y"] <= cam_y + H + 60]
        vis_spins = [(s["x"], s["y"], s["half_len"], s["angle"], s["col"], s["flash"]) for s in spinners if cam_y - 160 <= s["y"] <= cam_y + H + 160]

        hud = f"{winner['name']} CROSSED FIRST!" if winner else f"1ST: {lead['name']}   |   {pct:02d}% TO FINISH"
        urg = "gold" if winner else ("red" if (pct >= 80 or twist_flash_t > 0) else "normal")
        ball_snaps = []
        map_markers = []
        for b in racers:
            is_win_b = (winner is b)
            is_lead_b = (winner is None and lead is b)
            mood = "happy" if is_win_b else ("hit" if (b["wince_t"] > 0.0 or b["slip_t"] > 0.0) else ("rage" if (b["hyper_t"] > 0.0 or (pct >= 55 and b is not lead and winner is None)) else "normal"))
            ball_snaps.append((b["x"], b["y"], ball_r, b["col"], list(b["trail"]), b["vx"], b["vy"], b["skin"], mood, b["squash"], is_win_b or is_lead_b, is_win_b, b["hyper_t"] > 0.0, b["slip_t"] > 0.0))
            u_m = max(0.0, min(1.0, (b["y"] - start_y) / max(1.0, drop_len)))
            map_markers.append((u_m, b["col"], b["tag"], is_win_b or is_lead_b, b["hyper_t"] > 0.0))
        frames.append({
            "cam_y": cam_y,
            "t": t,
            "left_w": left_w,
            "right_w": right_w,
            "finish_y": finish_y,
            "balls": ball_snaps,
            "map_markers": map_markers,
            "pegs": vis_pegs,
            "spinners": vis_spins,
            "waves": [w.copy() for w in waves],
            "twist_visual": twist_flash_t > 0,
            "sparks": [s.copy() for s in sparks],
            "shake": shake,
            "done": winner is not None,
            "t_since_done": (t - win_t) if (winner is not None and win_t is not None) else -1.0,
            "progress_num": int(pct / 100.0 * 7),
            "progress_den": 7,
            "hud_text": hud,
            "hud_urgency": urg,
        })

    win_obj = winner if winner else max(racers, key=lambda r: r["y"])
    win_name = win_obj["name"]
    names_vs = " VS ".join(sp["name"] for sp in racers_spec)
    dur_actual = len(frames) / FPS
    print(f"  [World plinko_race] {names_vs} -> winner={win_name}, dur={dur_actual:.2f}s, notes={note_idx}")
    return {
        "mode": "plinko_race",
        "world_renderer": "plinko",
        "bg_style": "synthwave_grid",
        "show_eq": False,
        "duration": dur_actual,
        "subtitle_active": f"PINBALL DROP  •  {names_vs}",
        "subtitle_done": f"SONG: {song['short_label']}",
        "headline": f"{names_vs} — WHO WINS?" if not is_long else "WHO REACHES THE BOTTOM?",
        "headline_done": f"{win_name} WINS THE DROP!",
        "cta_done": f"COMMENT '{win_name}' IF YOUR PICK WON!",
        "quiz_popup": {
            "pause_badge": "PAUSED  •  CHOOSE YOUR WINNER!",
            "header": f"PICK YOUR WINNER:  {names_vs}",
            "cta": "DOUBLE TAP TO CHOOSE THE WINNER!",
            "portrait_a": {"name": racers_spec[0]["name"], "skin": racers_spec[0]["skin"], "col": racers_spec[0]["col"]},
            "portrait_b": {"name": racers_spec[-1]["name"], "skin": racers_spec[-1]["skin"], "col": racers_spec[-1]["col"]},
            "col_a": racers_spec[0]["col"],
            "col_b": racers_spec[-1]["col"],
            "show_sec": 3.0 if is_long else 1.95,
            "y_pos": 1390,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {win_name} WINS!",
            "sub": f"IF YOU CHOSE {win_name} — YOU WIN!",
            "badge": f"COMMENT 'I WON' IF YOU PICKED {win_name}!",
            "accent": win_obj["col"],
            "y_pos": 1290,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
        "winner_name": win_name,
        "matchup_label": names_vs,
    }


def render_world_plinko(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    S = 0.25
    cy_cam = st["cam_y"]
    lw, rw = int(st["left_w"] + ox), int(st["right_w"] + ox)
    # Neon glowing side bumper rails (strictly framed inside safe HUD/Footer viewport!)
    vy_top, vy_bot = 455, 1605
    cv2.line(glow, (int(lw * S), int(vy_top * S)), (int(lw * S), int(vy_bot * S)), (90, 60, 180), 2, cv2.LINE_AA)
    cv2.line(glow, (int(rw * S), int(vy_top * S)), (int(rw * S), int(vy_bot * S)), (90, 60, 180), 2, cv2.LINE_AA)
    cv2.line(canvas, (lw, vy_top), (lw, vy_bot), (140, 100, 240), 5, cv2.LINE_AA)
    cv2.line(canvas, (rw, vy_top), (rw, vy_bot), (140, 100, 240), 5, cv2.LINE_AA)

    # Checkered neon finish line if visible!
    fy_scr = int(st["finish_y"] - cy_cam + oy)
    if vy_top <= fy_scr <= vy_bot - 56:
        sq = 28
        for k, xk in enumerate(range(lw, rw - sq, sq)):
            c1 = (250, 214, 38) if k % 2 == 0 else (28, 22, 48)
            c2 = (28, 22, 48) if k % 2 == 0 else (250, 214, 38)
            cv2.rectangle(canvas, (xk, fy_scr), (xk + sq, fy_scr + sq), c1, -1)
            cv2.rectangle(canvas, (xk, fy_scr + sq), (xk + sq, fy_scr + 2 * sq), c2, -1)
        cv2.line(glow, (int(lw * S), int(fy_scr * S)), (int(rw * S), int(fy_scr * S)), (220, 180, 40), 3, cv2.LINE_AA)

    # Pegs
    for px, py, pr, col, fl in st["pegs"]:
        sy = int(py - cy_cam + oy)
        if vy_top + 16 <= sy <= vy_bot - 16:
            sx = int(px + ox)
            dc = tuple(min(255, int(col[c] * 0.85 + (255 - col[c]) * fl * 0.7)) for c in range(3))
            gc = tuple(int(dc[c] * (0.75 if fl > 0.2 else 0.42)) for c in range(3))
            cv2.circle(glow, (int(sx * S), int(sy * S)), max(2, int((pr + 4) * S)), gc, -1, cv2.LINE_AA)
            cv2.circle(canvas, (sx, sy), int(pr), dc, -1, cv2.LINE_AA)
            cv2.circle(canvas, (sx, sy), max(3, int(pr * 0.45)), (245, 248, 255), -1, cv2.LINE_AA)

    # Rotating spinner bars (both ends must remain strictly inside viewport!)
    for sx0, sy0, hl, ang, col, fl in st["spinners"]:
        sy = int(sy0 - cy_cam + oy)
        sx = int(sx0 + ox)
        ca, sa = math.cos(ang), math.sin(ang)
        p1 = (int(sx - ca * hl), int(sy - sa * hl))
        p2 = (int(sx + ca * hl), int(sy + sa * hl))
        if vy_top + 10 <= min(p1[1], p2[1]) and max(p1[1], p2[1]) <= vy_bot - 10:
            dc = tuple(min(255, int(col[c] + (255 - col[c]) * fl * 0.6)) for c in range(3))
            cv2.line(glow, (int(p1[0] * S), int(p1[1] * S)), (int(p2[0] * S), int(p2[1] * S)), tuple(int(v * 0.65) for v in dc), 4, cv2.LINE_AA)
            cv2.line(canvas, p1, p2, dc, 14, cv2.LINE_AA)
            cv2.line(canvas, p1, p2, (250, 252, 255), 4, cv2.LINE_AA)
            cv2.circle(canvas, (sx, sy), 9, (255, 255, 255), -1, cv2.LINE_AA)

    # Expanding visual shockwaves (strictly clipped inside viewport [vy_top..vy_bot])
    for wx_s, wy_s, r_s, _mr, life_s, cr, cg, cb in st.get("waves", []):
        syi = int(wy_s - cy_cam + oy)
        ri_s = max(5, int(r_s))
        if vy_top + ri_s <= syi <= vy_bot - ri_s:
            sxi = int(wx_s + ox)
            cw = (int(cr * life_s), int(cg * life_s), int(cb * life_s))
            cv2.circle(glow, (int(sxi * S), int(syi * S)), max(4, int(ri_s * S)), cw, 2, cv2.LINE_AA)
            cv2.circle(canvas, (sxi, syi), ri_s, cw, max(2, int(5 * life_s)), cv2.LINE_AA)

    # Expressive Character Racers & trails
    t_now = st.get("t", 0.0)
    for b_item in st["balls"]:
        bx, by, br, bcol, tr, bvx, bvy, bskin, bmood, bsq, bcrown, bshades, bhyper, bslip = b_item
        for i in range(1, len(tr)):
            a = (i / len(tr)) ** 1.6
            y1, y2 = int(tr[i - 1][1] - cy_cam + oy), int(tr[i][1] - cy_cam + oy)
            if vy_top <= min(y1, y2) and max(y1, y2) <= vy_bot:
                x1, x2 = int(tr[i - 1][0] + ox), int(tr[i][0] + ox)
                tc_tr = (255, 214, 48) if bhyper else bcol
                ct = tuple(int(tc_tr[c] * a * 0.85) for c in range(3))
                cv2.line(canvas, (x1, y1), (x2, y2), ct, max(2, int(br * (0.85 if bhyper else 0.65) * a)), cv2.LINE_AA)
        bxi, byi = int(bx + ox), int(by - cy_cam + oy)
        if vy_top <= byi <= vy_bot:
            if bhyper:
                cv2.circle(glow, (int(bxi * S), int(byi * S)), max(5, int((br + 18) * S)), (255, 214, 42), -1, cv2.LINE_AA)
                cv2.circle(canvas, (bxi, byi), int(br + 14), (255, 224, 68), 4, cv2.LINE_AA)
            if bslip:
                for k_st in range(3):
                    ang_s = t_now * 11.0 + k_st * (2 * math.pi / 3.0)
                    cv2.circle(canvas, (int(bxi + math.cos(ang_s) * 34), int(byi - 18 + math.sin(ang_s) * 14)), 5, (255, 228, 62), -1, cv2.LINE_AA)
            draw_character_orb(
                canvas, glow, float(bxi), float(byi), float(br), bcol,
                vx=bvx, vy=bvy, mood=bmood, skin=bskin, squash=bsq,
                crown=bcrown, sunglasses=bshades,
            )

    # Pure visual golden turbo-drop speed lines when late comeback fires (ZERO text!)
    if st.get("twist_visual"):
        for lx in (lw + 16, rw - 16):
            cv2.line(glow, (int(lx * S), int(vy_top * S)), (int(lx * S), int(vy_bot * S)), (255, 214, 48), 3, cv2.LINE_AA)
            cv2.line(canvas, (lx, vy_top + 12), (lx, vy_bot - 12), (255, 224, 68), 3, cv2.LINE_AA)

    # Sparks
    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py - cy_cam + oy)
        if 145 <= sxi < W and vy_top <= syi <= vy_bot:
            cp = (int(cr * life), int(cg * life), int(cb * life))
            cv2.circle(canvas, (sxi, syi), max(2, int(psz * life)), cp, -1, cv2.LINE_AA)

    # YouTube-Shorts-Safe LEFT-EDGE LIVE DROP MINIMAP (hides cleanly when Celebration Card appears!)
    if not st["done"] and st.get("map_markers"):
        mx1, my1, mx2, my2 = 22, 492, 132, 1536
        roi = canvas[my1:my2, mx1:mx2]
        canvas[my1:my2, mx1:mx2] = np.clip(roi.astype(np.float32) * 0.28 + np.array([10, 14, 28], dtype=np.float32) * 0.72, 0, 255).astype(np.uint8)
        cv2.rectangle(canvas, (mx1, my1), (mx2, my2), (76, 106, 168), 3)
        cv2.rectangle(canvas, (mx1 + 2, my1 + 2), (mx2 - 2, my1 + 36), (24, 34, 62), -1)
        cv2.putText(canvas, "MAP", (mx1 + 28, my1 + 27), cv2.FONT_HERSHEY_DUPLEX, 0.70, (230, 240, 255), 2, cv2.LINE_AA)

        mcx = (mx1 + mx2) // 2
        iy1, iy2 = my1 + 56, my2 - 126
        cv2.line(canvas, (mcx, iy1), (mcx, iy2), (56, 70, 112), 10, cv2.LINE_AA)
        markers = st["map_markers"]
        lead_u = max(m[0] for m in markers)
        cv2.line(canvas, (mcx, iy1), (mcx, int(iy1 + lead_u * (iy2 - iy1))), (78, 198, 255), 4, cv2.LINE_AA)
        cv2.circle(canvas, (mcx, iy1), 7, (46, 232, 132), -1, cv2.LINE_AA)
        for k_c in range(6):
            cx_c = mcx - 24 + k_c * 8
            cv2.rectangle(canvas, (cx_c, iy2 - 4), (cx_c + 8, iy2 + 4), (250, 214, 38) if k_c % 2 == 0 else (20, 24, 38), -1)
            cv2.rectangle(canvas, (cx_c, iy2 + 4), (cx_c + 8, iy2 + 12), (20, 24, 38) if k_c % 2 == 0 else (250, 214, 38), -1)

        ordered = sorted(markers, key=lambda m: m[0])
        for idx_o, (u_p, col_m, tag_m, is_l_m, is_h_m) in enumerate(ordered):
            rx_m = mcx + (idx_o - (len(ordered) - 1) * 0.5) * 10
            ry_m = int(iy1 + u_p * (iy2 - iy1))
            rad_m = 10 if is_l_m else 8
            cv2.circle(glow, (int(rx_m * S), int(ry_m * S)), max(3, int((rad_m + 4) * S)), (255, 214, 42) if is_h_m else col_m, -1, cv2.LINE_AA)
            cv2.circle(canvas, (int(rx_m), ry_m), rad_m, col_m, -1, cv2.LINE_AA)
            cv2.circle(canvas, (int(rx_m), ry_m), rad_m, (255, 255, 255), 2, cv2.LINE_AA)

        by_t = my2 - 110
        cv2.line(canvas, (mx1 + 8, by_t - 6), (mx2 - 8, by_t - 6), (62, 84, 134), 2)
        for r_i, (_u, col_m, tag_m, _il, _ih) in enumerate(list(reversed(ordered))[:3]):
            ry_r = by_t + r_i * 34
            cv2.circle(canvas, (mx1 + 17, ry_r + 13), 7, col_m, -1, cv2.LINE_AA)
            cv2.putText(canvas, f"{r_i + 1}.{tag_m}", (mx1 + 29, ry_r + 19), cv2.FONT_HERSHEY_DUPLEX, 0.52, (255, 224, 72) if r_i == 0 else (200, 214, 240), 2, cv2.LINE_AA)


# =============================================================================
# WORLD 2: GLASS XYLOPHONE MARBLE RUN (BRIGHT LIGHT-STUDIO TRACKING CAMERA!)
# =============================================================================
def simulate_marble_xylophone(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 502,
) -> dict[str, Any]:
    """Exact deterministic parabolic marble run hitting colorful tilted xylophone glass tiles!
    ZERO circles, BRIGHT minimalist Apple-style Light Studio background for massive visual shock!
    """
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    # Generate rhythmic bounce times (first hit right at t=0.02s!)
    target_dur = 46.5 if is_long else 6.0
    hit_times = [0.02]
    t_acc = 0.02
    while t_acc < target_dur - (2.0 if is_long else 0.85):
        # Natural musical cadence (~0.24-0.31s per bounce, tight lively groove!)
        dt_step = float(rng.choice([0.22, 0.25, 0.27, 0.30])) if is_long else float(rng.choice([0.20, 0.23, 0.25]))
        t_acc += dt_step
        hit_times.append(t_acc)

    gravity = 1950.0
    n_hits = len(hit_times)
    # Build zigzag falling waypoints (x oscillates cleanly inside [210, 870], y steps downward!)
    waypoints: list[tuple[float, float]] = []
    cur_x = float(CX - 180)
    cur_y = 640.0
    dir_x = 1.0
    for i in range(n_hits):
        waypoints.append((cur_x, cur_y))
        step_x = float(rng.uniform(155, 260))
        nxt_x = cur_x + dir_x * step_x
        if nxt_x > W - 210 or nxt_x < 210:
            dir_x *= -1.0
            nxt_x = cur_x + dir_x * step_x
        cur_x = nxt_x
        cur_y += float(rng.uniform(135, 195))

    # Solve exact parabolic segments (vx, vy0) between every pair of waypoints so marble hits 100% dead-center!
    segments = []
    tiles: list[dict[str, Any]] = []
    for i in range(n_hits - 1):
        t0, t1 = hit_times[i], hit_times[i + 1]
        dt_s = max(0.08, t1 - t0)
        x0, y0 = waypoints[i]
        x1, y1 = waypoints[i + 1]
        vx = (x1 - x0) / dt_s
        vy0 = (y1 - y0 - 0.5 * gravity * dt_s * dt_s) / dt_s
        segments.append((t0, t1, x0, y0, vx, vy0))

        # Tile tilt reflects incoming -> outgoing velocity cleanly!
        vx_in = segments[i - 1][4] if i > 0 else -vx * 0.4
        vy_in = (segments[i - 1][5] + gravity * (segments[i - 1][1] - segments[i - 1][0])) if i > 0 else 520.0
        # Normal bisector pointing upward-ish
        mag_in = max(1.0, math.hypot(vx_in, vy_in))
        mag_out = max(1.0, math.hypot(vx, vy0))
        nx = (vx / mag_out) - (vx_in / mag_in)
        ny = (vy0 / mag_out) - (vy_in / mag_in)
        tilt = math.atan2(ny, nx) + math.pi * 0.5
        # Clamp tilt to clean readable angle (-32..+32 deg)
        tilt = max(-0.52, min(0.52, ((tilt + math.pi * 0.5) % math.pi) - math.pi * 0.5))
        tiles.append({
            "x": x0,
            "y": y0 + 26.0,
            "tilt": tilt,
            "w": 175.0,
            "col": _pick_color(palette, i % len(palette), len(palette)),
            "hit_t": t0,
            "is_finale": False,
        })

    # Final grand crystal gong tile!
    fx, fy = waypoints[-1]
    tiles.append({
        "x": fx, "y": fy + 26.0, "tilt": 0.0, "w": 260.0,
        "col": (250, 180, 20), "hit_t": hit_times[-1], "is_finale": True,
    })

    duration = hit_times[-1] + (2.0 if is_long else 0.9)
    total_frames = int(round(duration * FPS))
    events: list[dict[str, Any]] = []
    for i, ht in enumerate(hit_times):
        is_fin = (i == n_hits - 1)
        events.append({
            "t": ht,
            "kind": "shatter" if (is_fin or i % 8 == 7) else "bounce",
            "ring": i % 8,
            "x": waypoints[i][0],
            "y": CY,
            "note": notes[i % len(notes)],
            "beat_accent": (i % 4 == 0),
            "finale": is_fin,
        })

    sparks: list[list[float]] = []
    trail: list[tuple[float, float, tuple[int, int, int]]] = []
    frames: list[dict[str, Any]] = []
    cam_y = waypoints[0][1] - 780.0
    last_spawned = -1
    ball_r = 25.0
    finale_t = hit_times[-1]

    for fi in range(total_frames):
        t = fi * DT
        done = t >= finale_t
        # Compute exact marble position
        if t < hit_times[0]:
            bx, by = waypoints[0][0], waypoints[0][1] - (hit_times[0] - t) * 450.0
            cur_hit = 0
        elif t < finale_t:
            # Find active parabolic segment
            seg_i = 0
            for idx, seg in enumerate(segments):
                if seg[0] <= t <= seg[1]:
                    seg_i = idx
                    break
            t0, _t1, x0, y0, vx, vy0 = segments[seg_i]
            dt_l = t - t0
            bx = x0 + vx * dt_l
            by = y0 + vy0 * dt_l + 0.5 * gravity * dt_l * dt_l
            cur_hit = seg_i + 1
        else:
            dt_l = t - finale_t
            bx = fx + 120.0 * dt_l
            by = fy - 420.0 * dt_l + 0.5 * gravity * dt_l * dt_l
            cur_hit = n_hits

        # Spawn glass confetti sparks on each tile strike
        while last_spawned + 1 < n_hits and t >= hit_times[last_spawned + 1]:
            last_spawned += 1
            tl = tiles[last_spawned]
            cnt = 65 if tl["is_finale"] else 10
            for k in range(cnt):
                pa = float(rng.uniform(-math.pi, 0)) if not tl["is_finale"] else float(rng.uniform(0, 2 * math.pi))
                sp = float(rng.uniform(160, 620 if tl["is_finale"] else 360))
                pc = palette[k % len(palette)] if tl["is_finale"] else tl["col"]
                sparks.append([tl["x"], tl["y"] - 10, math.cos(pa) * sp, math.sin(pa) * sp - 90, 0.95, float(rng.uniform(4.0, 8.5)), pc[0], pc[1], pc[2]])

        target_cam = by - 820.0
        cam_y += (target_cam - cam_y) * 0.16
        cur_col = _pick_color(palette, max(0, last_spawned) % len(palette), len(palette))
        trail.append((bx, by, cur_col))
        if len(trail) > 20:
            trail.pop(0)
        sparks = _update_sparks(sparks, DT)

        vis_tiles = []
        for tl in tiles:
            if cam_y - 120 <= tl["y"] <= cam_y + H + 120:
                dt_hit = t - tl["hit_t"]
                # Realistic spring depression after strike!
                if 0.0 <= dt_hit <= 0.45:
                    recoil = math.sin(dt_hit * 24.0) * math.exp(-dt_hit * 8.0) * 18.0 + math.exp(-dt_hit * 10.0) * 14.0
                    glow_f = math.exp(-dt_hit * 5.0)
                else:
                    recoil = 0.0
                    glow_f = 0.0
                vis_tiles.append((tl["x"], tl["y"] + recoil, tl["tilt"], tl["w"], tl["col"], glow_f, tl["hit_t"] <= t))

        t_rem = max(0.1, (finale_t + 0.1) - t)
        hud_urg = "gold" if done else ("red" if t_rem <= 5.0 else ("gold" if t_rem <= 10.0 else "normal"))
        hud_str = f"ALL {n_hits} TILES CLEARED!" if done else f"TIME: {t_rem:04.1f}s   |   TILE {cur_hit:03d} / {n_hits}"
        frames.append({
            "cam_y": cam_y,
            "bx": bx, "by": by, "br": ball_r + 3.0, "bcol": cur_col,
            "bskin": SOLO_MASCOT_SKINS[seed % len(SOLO_MASCOT_SKINS)],
            "bmood": "happy" if done else ("hit" if (last_spawned >= 0 and (t - hit_times[last_spawned]) < 0.11) else "normal"),
            "bsquash": 0.24 if (last_spawned >= 0 and (t - hit_times[last_spawned]) < 0.08) else 0.0,
            "trail": list(trail),
            "tiles": vis_tiles,
            "sparks": [s.copy() for s in sparks],
            "shake": 0.6 if (0.0 <= t - finale_t <= 0.25) else 0.0,
            "done": done,
            "t_since_done": (t - finale_t) if done else -1.0,
            "progress_num": int((cur_hit / max(1, n_hits)) * 7),
            "progress_den": 7,
            "hud_text": hud_str,
            "hud_urgency": hud_urg,
        })

    print(f"  [World marble_xylophone] tiles={n_hits}, dur={duration:.2f}s (Light Studio Mode)")
    return {
        "mode": "marble_xylophone",
        "world_renderer": "marble",
        "bg_style": "light_studio",
        "light_ui": True,
        "show_eq": False,
        "duration": duration,
        "subtitle_active": "MARBLE XYLOPHONE  •  GUESS SONG ???",
        "subtitle_done": f"ANSWER: {song['short_label']}",
        "headline": "WAIT FOR THE FINAL DROP!",
        "headline_done": "EVERY NOTE HIT PERFECTLY!",
        "cta_done": "DID YOU GUESS THIS SONG? COMMENT!",
        "quiz_popup": {
            "header": "MUSIC QUIZ: CAN YOU NAME THIS SONG?",
            "cta": "DOUBLE TAP IF YOU KNOW THIS SONG!",
            "col_a": (255, 86, 128),
            "col_b": (34, 185, 245),
            "show_sec": 3.0 if is_long else 1.9,
            "y_pos": 1390,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {song['short_label']}",
            "sub": "IF YOU GUESSED IT BEFORE 0:00 — YOU WIN!",
            "badge": "COMMENT YOUR GUESS SCORE (1-10)!",
            "accent": (250, 178, 24),
            "y_pos": 1300,
        },
        "events": events,
        "frames": frames,
        "notes_total": n_hits,
    }


def render_world_marble(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    """Crisp Apple-Minimalist Glossy Glass Xylophone rendering on Light Ivory Studio!"""
    cy_cam = st["cam_y"]
    vy_top, vy_bot = 465, 1595
    # Horizontal scrolling architectural ruler ticks for speed sensation
    first_line = int(cy_cam // 160) * 160
    for wy in range(first_line, first_line + H + 200, 160):
        sy = int(wy - cy_cam + oy)
        if vy_top <= sy <= vy_bot:
            cv2.line(canvas, (70, sy), (W - 70, sy), (224, 229, 240), 1)

    # Glossy 3D-shaded glass xylophone tiles (strictly clipped inside safe HUD/Footer band!)
    for tx, ty, tilt, tw, col, g_f, was_hit in st["tiles"]:
        sy = int(ty - cy_cam + oy)
        if vy_top + 48 <= sy <= vy_bot - 48:
            sx = int(tx + ox)
            ca, sa = math.cos(tilt), math.sin(tilt)
            hw, hh = tw * 0.5, 16.0
            # Soft studio drop shadow underneath tile
            pts_sh = np.array([
                [sx - ca * hw + sa * hh + 6, sy - sa * hw - ca * hh + 12],
                [sx + ca * hw + sa * hh + 6, sy + sa * hw - ca * hh + 12],
                [sx + ca * hw - sa * hh + 6, sy + sa * hw + ca * hh + 12],
                [sx - ca * hw - sa * hh + 6, sy - sa * hw + ca * hh + 12],
            ], dtype=np.int32)
            cv2.fillConvexPoly(canvas, pts_sh, (206, 212, 226), cv2.LINE_AA)

            # Deep saturated jewel color (rich contrast on ivory background!)
            base_c = tuple(int(col[c] * (0.95 if was_hit else 0.80)) for c in range(3))
            dc = tuple(min(255, int(base_c[c] + (255 - base_c[c]) * g_f * 0.45)) for c in range(3))
            pts = np.array([
                [sx - ca * hw + sa * hh, sy - sa * hw - ca * hh],
                [sx + ca * hw + sa * hh, sy + sa * hw - ca * hh],
                [sx + ca * hw - sa * hh, sy + sa * hw + ca * hh],
                [sx - ca * hw - sa * hh, sy - sa * hw + ca * hh],
            ], dtype=np.int32)
            cv2.fillConvexPoly(canvas, pts, dc, cv2.LINE_AA)
            cv2.polylines(canvas, [pts], True, (255, 255, 255) if g_f > 0.2 else (30, 38, 56), 3, cv2.LINE_AA)
            # Crisp glossy top highlight strip
            p_h1 = (int(sx - ca * (hw * 0.82)), int(sy - sa * (hw * 0.82) - 5))
            p_h2 = (int(sx + ca * (hw * 0.82)), int(sy + sa * (hw * 0.82) - 5))
            cv2.line(canvas, p_h1, p_h2, (255, 255, 255), 3, cv2.LINE_AA)

    # Glossy ribbon trail (darkened slightly so it pops cleanly on light ivory!)
    tr = st["trail"]
    for i in range(1, len(tr)):
        a = (i / len(tr)) ** 1.4
        x1, y1 = int(tr[i - 1][0] + ox), int(tr[i - 1][1] - cy_cam + oy)
        x2, y2, tc = int(tr[i][0] + ox), int(tr[i][1] - cy_cam + oy), tr[i][2]
        if vy_top <= min(y1, y2) and max(y1, y2) <= vy_bot:
            ct = tuple(int(tc[c] * a + 245 * (1 - a)) for c in range(3))
            cv2.line(canvas, (x1, y1), (x2, y2), ct, max(3, int(16 * a)), cv2.LINE_AA)

    # Expressive glossy 3D character marble on Light Ivory Studio!
    bxi, byi, br = int(st["bx"] + ox), int(st["by"] - cy_cam + oy), int(st["br"])
    bcol = st["bcol"]
    if vy_top <= byi <= vy_bot:
        draw_character_orb(
            canvas, None, float(bxi), float(byi), float(br), bcol,
            vx=120.0, vy=180.0, mood=st.get("bmood", "normal"), skin=st.get("bskin", "cat"),
            squash=st.get("bsquash", 0.0), crown=st["done"], sunglasses=st["done"], light_ui=True,
        )

    # Colorful confetti sparks
    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py - cy_cam + oy)
        if 0 <= sxi < W and vy_top <= syi <= vy_bot:
            cp = (int(cr * life + 242 * (1 - life)), int(cg * life + 244 * (1 - life)), int(cb * life + 248 * (1 - life)))
            r_p = max(2, int(psz * life))
            pts = np.array([[sxi, syi - r_p], [sxi + r_p, syi], [sxi, syi + r_p], [sxi - r_p, syi]], dtype=np.int32)
            cv2.fillConvexPoly(canvas, pts, cp, cv2.LINE_AA)


# =============================================================================
# WORLD 3: MORPHING POLYGON + SACRED GEOMETRY LASER SPIROGRAPH (NO CIRCLES!)
# =============================================================================
def simulate_polygon_spiro(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 503,
) -> dict[str, Any]:
    """Ball ricochets inside a rotating sharp-edged neon POLYGON (Triangle -> Square -> Pentagon -> Hexagon -> Octagon),
    drawing a persistent glowing rainbow LASER STRING-ART WEB on every hit!
    """
    is_long = duration_tier == "full_50s"
    duration = 47.0 if is_long else 6.2
    total_frames = int(round(duration * FPS))
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    shapes = [3, 4, 5, 6, 8] if is_long else [3, 4, 5, 6]
    poly_r = 435.0
    ball_r = 21.0
    gravity = 1120.0
    finale_t = duration - (2.0 if is_long else 0.9)
    stage_dur = finale_t / len(shapes)

    # Spawn right next to edge 0 moving straight into it -> instant 0.01s first hit!
    poly_ang = -math.pi * 0.5
    bx, by = float(CX), float(CY + poly_r * 0.44)
    vx, vy = float(rng.choice([-1, 1]) * 1150.0), 1250.0

    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.115 if is_long else 0.075
    web_lines: list[tuple[float, float, float, float, tuple[int, int, int]]] = []
    last_anchor = (bx, by)
    sparks: list[list[float]] = []
    trail: list[tuple[float, float, tuple[int, int, int]]] = []
    events: list[dict[str, Any]] = []
    frames: list[dict[str, Any]] = []
    edge_flash: dict[int, float] = {}
    shattered = False
    shake = 0.0

    sub_steps = 5
    sub_dt = DT / sub_steps

    for fi in range(total_frames):
        t = fi * DT
        stage_i = min(len(shapes) - 1, int(t / max(0.1, stage_dur)))
        n_sides = shapes[stage_i]
        poly_ang += (0.55 if is_long else 0.90) * DT

        # Compute polygon vertices
        verts = [
            (CX + math.cos(poly_ang + 2 * math.pi * k / n_sides) * poly_r,
             CY + math.sin(poly_ang + 2 * math.pi * k / n_sides) * poly_r)
            for k in range(n_sides)
        ]

        for _ in range(sub_steps):
            vy += gravity * sub_dt
            bx += vx * sub_dt
            by += vy * sub_dt

            if not shattered:
                # Collide ball strictly against every polygon edge inward normal!
                for ei in range(n_sides):
                    x1, y1 = verts[ei]
                    x2, y2 = verts[(ei + 1) % n_sides]
                    ex, ey = x2 - x1, y2 - y1
                    elen = max(1e-6, math.hypot(ex, ey))
                    # Inward normal pointing toward (CX, CY)
                    nx, ny = -ey / elen, ex / elen
                    if (CX - x1) * nx + (CY - y1) * ny < 0:
                        nx, ny = -nx, -ny
                    signed_d = (bx - x1) * nx + (by - y1) * ny
                    if signed_d < ball_r:
                        bx += nx * (ball_r - signed_d + 0.8)
                        by += ny * (ball_r - signed_d + 0.8)
                        dot = vx * nx + vy * ny
                        if dot < 0:
                            vx = vx - 2.0 * dot * nx + float(rng.uniform(-40, 40))
                            vy = vy - 2.0 * dot * ny
                        # Keep lively energetic laser-weaving velocity
                        spd = math.hypot(vx, vy)
                        target_v = 1620.0 if is_long else 2100.0
                        if spd > 1e-3:
                            s_f = max(0.88, min(1.22, target_v / spd))
                            vx *= s_f
                            vy *= s_f
                        edge_flash[ei] = 1.0
                        hit_pt = (bx - nx * ball_r, by - ny * ball_r)
                        col_w = _pick_color(palette, note_idx % len(palette), len(palette))
                        # Always weave laser chord when jump is meaningful (> 110px)
                        if math.hypot(hit_pt[0] - last_anchor[0], hit_pt[1] - last_anchor[1]) > 110.0:
                            web_lines.append((last_anchor[0], last_anchor[1], hit_pt[0], hit_pt[1], col_w))
                            if len(web_lines) > 140:
                                web_lines.pop(0)
                            last_anchor = hit_pt
                        if t - last_note_t >= min_note_gap:
                            events.append({"t": t, "kind": "bounce", "ring": stage_i, "x": bx, "y": by, "note": notes[note_idx % len(notes)], "beat_accent": (note_idx % 4 == 0)})
                            note_idx += 1
                            last_note_t = t
                            if len(sparks) < 180:
                                for _ in range(7):
                                    pa = math.atan2(ny, nx) + float(rng.uniform(-0.9, 0.9))
                                    sp = float(rng.uniform(160, 420))
                                    sparks.append([hit_pt[0], hit_pt[1], math.cos(pa) * sp, math.sin(pa) * sp, 0.72, float(rng.uniform(3.2, 5.8)), col_w[0], col_w[1], col_w[2]])
            else:
                if bx < 70 or bx > W - 70:
                    vx = -vx * 0.85
                    bx = max(70.0, min(W - 70.0, bx))
                if by > 1420:
                    vy = -abs(vy) * 0.82
                    by = 1420.0

        if not shattered and t >= finale_t:
            shattered = True
            shake = 0.95
            events.append({"t": t, "kind": "shatter", "ring": len(shapes), "x": float(CX), "y": float(CY), "note": notes[note_idx % len(notes)], "finale": True})
            note_idx += 1
            for k in range(95):
                pa = float(rng.uniform(0, 2 * math.pi))
                sp = float(rng.uniform(160, 740))
                pc = palette[k % len(palette)]
                vx_s, vy_s = CX + math.cos(pa) * poly_r * 0.6, CY + math.sin(pa) * poly_r * 0.6
                sparks.append([vx_s, vy_s, math.cos(pa) * sp, math.sin(pa) * sp - 120, 1.0, float(rng.uniform(4.5, 9.5)), pc[0], pc[1], pc[2]])

        cur_col = _pick_color(palette, note_idx % len(palette), len(palette))
        trail.append((bx, by, cur_col))
        if len(trail) > 22:
            trail.pop(0)
        for k_e in list(edge_flash.keys()):
            edge_flash[k_e] = max(0.0, edge_flash[k_e] - DT * 6.0)
        shake = max(0.0, shake - DT * 4.5)
        sparks = _update_sparks(sparks, DT)

        shape_names = {3: "TRIANGLE", 4: "SQUARE", 5: "PENTAGON", 6: "HEXAGON", 8: "OCTAGON"}
        t_rem = max(0.1, (finale_t + 0.1) - t)
        hud_urg = "gold" if shattered else ("red" if t_rem <= 5.0 else ("gold" if t_rem <= 10.0 else "normal"))
        hud_str = f"WEB COMPLETE!   |   {note_idx:03d} LASERS" if shattered else f"SHAPE: {shape_names.get(n_sides, str(n_sides))}   |   {t_rem:04.1f}s LEFT"
        frames.append({
            "verts": verts if not shattered else [],
            "edge_flash": dict(edge_flash),
            "web": list(web_lines),
            "bx": bx, "by": by, "br": ball_r + 4.0, "bcol": cur_col,
            "bvx": vx, "bvy": vy,
            "bskin": SOLO_MASCOT_SKINS[seed % len(SOLO_MASCOT_SKINS)],
            "bmood": "happy" if shattered else ("hit" if (t - last_note_t) < 0.10 else "normal"),
            "trail": list(trail),
            "sparks": [s.copy() for s in sparks],
            "shake": shake,
            "done": shattered,
            "t_since_done": (t - finale_t) if shattered else -1.0,
            "progress_num": int(((stage_i + (1 if shattered else 0)) / len(shapes)) * 7),
            "progress_den": 7,
            "hud_text": hud_str,
            "hud_urgency": hud_urg,
            "poly_col": _pick_color(palette, stage_i, len(shapes)),
        })

    print(f"  [World polygon_spiro] shapes={shapes}, dur={duration:.2f}s, lasers={len(web_lines)}")
    return {
        "mode": "polygon_spiro",
        "world_renderer": "polygon",
        "bg_style": "pitch_oled",
        "show_eq": True,
        "duration": duration,
        "subtitle_active": "LASER GEOMETRY  •  GUESS SONG ???",
        "subtitle_done": f"ANSWER: {song['short_label']}",
        "headline": "WAIT FOR THE HEXAGON WEB!" if not is_long else "TRIANGLE TO OCTAGON ART!",
        "headline_done": "SACRED LASER WEB COMPLETE!",
        "cta_done": "RATE THIS GEOMETRY 1-10!",
        "quiz_popup": {
            "header": "LASER MUSIC QUIZ: NAME THIS SONG!",
            "cta": "DOUBLE TAP IF YOU KNOW THIS SONG!",
            "col_a": (255, 72, 168),
            "col_b": (34, 211, 238),
            "show_sec": 3.0 if is_long else 1.85,
            "y_pos": 1350,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {song['short_label']}",
            "sub": "DID YOU GUESS IT BEFORE THE WEB FINISHED?",
            "badge": "COMMENT YOUR RATING FROM 1 TO 10!",
            "accent": (182, 92, 255),
            "y_pos": 1245,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
    }


def render_world_polygon(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    S = 0.25
    # Persistent rainbow sacred-geometry laser web!
    web = st["web"]
    n_w = max(1, len(web))
    for i, (x1, y1, x2, y2, col) in enumerate(web):
        fade = 0.28 + 0.65 * (i / n_w)
        c_l = (int(col[0] * fade), int(col[1] * fade), int(col[2] * fade))
        p1, p2 = (int(x1 + ox), int(y1 + oy)), (int(x2 + ox), int(y2 + oy))
        cv2.line(canvas, p1, p2, c_l, 2, cv2.LINE_AA)
        if i > n_w - 12:
            cv2.line(glow, (int(p1[0] * S), int(p1[1] * S)), (int(p2[0] * S), int(p2[1] * S)), tuple(int(v * 0.55) for v in c_l), 1, cv2.LINE_AA)

    # Sharp glowing morphing polygon edges
    verts = st["verts"]
    n_v = len(verts)
    pcol = st["poly_col"]
    ef = st["edge_flash"]
    for ei in range(n_v):
        p1 = (int(verts[ei][0] + ox), int(verts[ei][1] + oy))
        p2 = (int(verts[(ei + 1) % n_v][0] + ox), int(verts[(ei + 1) % n_v][1] + oy))
        fl = ef.get(ei, 0.0)
        dc = tuple(min(255, int(pcol[c] + (255 - pcol[c]) * fl * 0.7)) for c in range(3))
        cv2.line(glow, (int(p1[0] * S), int(p1[1] * S)), (int(p2[0] * S), int(p2[1] * S)), tuple(int(v * 0.72) for v in dc), 3, cv2.LINE_AA)
        cv2.line(canvas, p1, p2, dc, 9 if fl > 0.2 else 7, cv2.LINE_AA)
        cv2.circle(canvas, p1, 7, (255, 255, 255), -1, cv2.LINE_AA)

    # Ball & comet trail
    tr = st["trail"]
    for i in range(1, len(tr)):
        a = (i / len(tr)) ** 1.6
        p1, p2, tc = (int(tr[i - 1][0] + ox), int(tr[i - 1][1] + oy)), (int(tr[i][0] + ox), int(tr[i][1] + oy)), tr[i][2]
        ct = tuple(int(tc[c] * a * 0.85) for c in range(3))
        cv2.line(canvas, p1, p2, ct, max(2, int(14 * a)), cv2.LINE_AA)
    bxi, byi, br = int(st["bx"] + ox), int(st["by"] + oy), int(st["br"])
    bcol = st["bcol"]
    draw_character_orb(
        canvas, glow, float(bxi), float(byi), float(br), bcol,
        vx=st.get("bvx", 0.0), vy=st.get("bvy", 0.0), mood=st.get("bmood", "normal"),
        skin=st.get("bskin", "cyber"), crown=st["done"], sunglasses=st["done"],
    )

    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py + oy)
        if 0 <= sxi < W and 0 <= syi < H:
            cp = (int(cr * life), int(cg * life), int(cb * life))
            cv2.circle(canvas, (sxi, syi), max(2, int(psz * life)), cp, -1, cv2.LINE_AA)


# =============================================================================
# WORLD 4: NEON ARCADE PIXEL-ART BRICK BREAKER (FULL RECTANGULAR CHAMBER!)
# =============================================================================
_PIXEL_PATTERNS = {
    "crown": [
        "100010001",
        "110111011",
        "111111111",
        "111111111",
        "011111110",
        "011111110",
    ],
    "heart": [
        "011000110",
        "111101111",
        "111111111",
        "011111110",
        "001111100",
        "000111000",
        "000010000",
    ],
    "bolt": [
        "000111100",
        "001111000",
        "011111110",
        "000111100",
        "001111000",
        "011110000",
        "011000000",
    ],
    "diamond": [
        "000010000",
        "000111000",
        "001111100",
        "011111110",
        "111111111",
        "011111110",
        "001111100",
        "000111000",
    ],
}


def simulate_brick_breaker(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 504,
) -> dict[str, Any]:
    """Full rectangular neon arcade chamber packed with colorful crystal pixel-art bricks!
    Every brick smash plays the next note of the song + showers glowing pixel glass shards!
    """
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    box_l, box_r, box_t, box_b = 78.0, float(W - 78), 445.0, 1580.0
    pat_keys = list(_PIXEL_PATTERNS.keys())
    pat_name = pat_keys[seed % len(pat_keys)]
    grid = _PIXEL_PATTERNS[pat_name]
    rows, cols = len(grid), len(grid[0])

    # Build colorful beveled bricks centered in upper 60% of the arcade chamber
    pad_x, pad_y = 10.0, 10.0
    bw = (box_r - box_l - 60.0 - (cols - 1) * pad_x) / cols
    bh = 62.0 if is_long else 72.0
    gx0 = box_l + 30.0
    gy0 = box_t + 55.0

    bricks: list[dict[str, Any]] = []
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "1":
                bx1 = gx0 + c * (bw + pad_x)
                by1 = gy0 + r * (bh + pad_y)
                hp = 2 if is_long else 1
                bricks.append({
                    "x1": bx1, "y1": by1, "x2": bx1 + bw, "y2": by1 + bh,
                    "col": _pick_color(palette, (r + c) % len(palette), len(palette)),
                    "hp": hp, "max_hp": hp, "alive": True,
                })
    total_bricks = len(bricks)

    ball_r = 20.0
    # Start ball right beneath the lowest brick heading straight UP -> hits Brick #1 in 0.02s!
    low_b = max(bricks, key=lambda bk: bk["y2"])
    balls = [{
        "x": (low_b["x1"] + low_b["x2"]) * 0.5,
        "y": low_b["y2"] + ball_r + 5.0,
        "vx": float(rng.choice([-1, 1]) * 420.0),
        "vy": -920.0,
        "col": (34, 211, 238),
        "trail": [],
    }]
    if not is_long:
        # 6s blitz uses 3 high-speed balls so the whole pixel art shatters in ~5.5s!
        for k_b in range(2):
            bk = bricks[(k_b * 7) % len(bricks)]
            balls.append({
                "x": (bk["x1"] + bk["x2"]) * 0.5,
                "y": low_b["y2"] + 40.0 + k_b * 30.0,
                "vx": float(rng.choice([-1, 1]) * rng.uniform(520, 760)),
                "vy": -1150.0,
                "col": _pick_color(palette, k_b + 2, len(palette)),
                "trail": [],
            })

    max_dur = 49.0 if is_long else 6.8
    max_frames = int(round(max_dur * FPS))
    finale_end_frame = max_frames
    split_done = False
    triple_done = False
    paddle_x = float(CX)
    paddle_w = 210.0
    paddle_flash = 0.0

    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.13 if is_long else 0.08
    cleared = False
    clear_t = None
    shake = 0.0
    wall_flash = 0.0

    events: list[dict[str, Any]] = []
    sparks: list[list[float]] = []
    frames: list[dict[str, Any]] = []
    sub_steps = 5
    sub_dt = DT / sub_steps

    for fi in range(max_frames):
        if fi >= finale_end_frame:
            break
        t = fi * DT
        alive_cnt = sum(1 for bk in bricks if bk["alive"])

        # Mid-video twist on 50s: 2x ball at 50% bricks (or 23s), 3x turbo ball at 8 bricks left (or 37s)!
        if is_long and (not split_done) and (alive_cnt <= total_bricks * 0.50 or t >= 23.0) and alive_cnt > 0:
            split_done = True
            b0 = balls[0]
            balls.append({
                "x": b0["x"], "y": b0["y"],
                "vx": -b0["vx"] * 0.95, "vy": -abs(b0["vy"]),
                "col": (255, 86, 128), "trail": [],
            })
        if is_long and (not triple_done) and (alive_cnt <= 8 or t >= 37.0) and alive_cnt > 0:
            triple_done = True
            b0 = balls[0]
            balls.append({
                "x": CX, "y": box_b - 65.0,
                "vx": 560.0, "vy": -1100.0,
                "col": (250, 204, 21), "trail": [],
            })

        # Smooth auto-tracking glowing neon paddle along bottom rail
        lowest_ball = max(balls, key=lambda b: b["y"])
        tgt_px = max(box_l + paddle_w * 0.5 + 10.0, min(box_r - paddle_w * 0.5 - 10.0, lowest_ball["x"]))
        paddle_x += (tgt_px - paddle_x) * 0.35

        for _ in range(sub_steps):
            for b in balls:
                b["x"] += b["vx"] * sub_dt
                b["y"] += b["vy"] * sub_dt

                # Chamber walls + bottom neon paddle
                hit_wall = False
                hit_paddle = False
                if b["x"] - ball_r < box_l:
                    b["x"] = box_l + ball_r
                    b["vx"] = abs(b["vx"])
                    hit_wall = True
                elif b["x"] + ball_r > box_r:
                    b["x"] = box_r - ball_r
                    b["vx"] = -abs(b["vx"])
                    hit_wall = True
                if b["y"] - ball_r < box_t:
                    b["y"] = box_t + ball_r
                    b["vy"] = abs(b["vy"])
                    hit_wall = True
                elif b["y"] + ball_r > box_b - 28.0:
                    b["y"] = box_b - 28.0 - ball_r
                    paddle_x = max(box_l + paddle_w * 0.5 + 10.0, min(box_r - paddle_w * 0.5 - 10.0, b["x"]))
                    paddle_flash = 1.0
                    hit_paddle = True
                    # Homing paddle shot toward remaining brick so it NEVER stalls!
                    rem_b = [bk for bk in bricks if bk["alive"]]
                    if rem_b:
                        tgt = rem_b[int(rng.integers(0, len(rem_b)))]
                        tx, ty = (tgt["x1"] + tgt["x2"]) * 0.5, (tgt["y1"] + tgt["y2"]) * 0.5
                        ang_t = math.atan2(ty - b["y"], tx - b["x"]) + float(rng.uniform(-0.10, 0.10))
                        spd_b = 1220.0 if is_long else 2080.0
                        b["vx"] = math.cos(ang_t) * spd_b
                        b["vy"] = -abs(math.sin(ang_t) * spd_b)
                    else:
                        b["vy"] = -abs(b["vy"])
                    hit_wall = True

                if hit_wall:
                    wall_flash = 0.65
                    # Keep speed brisk & lively
                    spd = math.hypot(b["vx"], b["vy"])
                    tgt_v = 1220.0 if is_long else 2050.0
                    if spd > 1e-3:
                        b["vx"] *= tgt_v / spd
                        b["vy"] *= tgt_v / spd
                    # Wall & paddle bounces keep the melody continuous with zero silent gaps!
                    if (not cleared) and (t - last_note_t >= (min_note_gap * (1.2 if not hit_paddle else 1.0))):
                        events.append({
                            "t": t,
                            "kind": "bounce",
                            "ring": 0,
                            "x": b["x"],
                            "y": b["y"],
                            "note": notes[note_idx % len(notes)],
                            "beat_accent": hit_paddle and (note_idx % 4 == 0),
                            "finale": False,
                        })
                        note_idx += 1
                        last_note_t = t
                        if hit_paddle and len(sparks) < 220:
                            for _ in range(5):
                                pa = float(rng.uniform(-math.pi * 0.85, -math.pi * 0.15))
                                sp = float(rng.uniform(140, 340))
                                sparks.append([b["x"], box_b - 28.0, math.cos(pa) * sp, math.sin(pa) * sp, 0.65, 4.0, 56, 228, 255])

                # AABB Brick collisions!
                for bk in bricks:
                    if not bk["alive"]:
                        continue
                    cx_c = max(bk["x1"], min(b["x"], bk["x2"]))
                    cy_c = max(bk["y1"], min(b["y"], bk["y2"]))
                    dx, dy = b["x"] - cx_c, b["y"] - cy_c
                    if dx * dx + dy * dy <= ball_r * ball_r:
                        if abs(dx) > abs(dy):
                            b["vx"] = -b["vx"]
                            b["x"] = cx_c + (ball_r + 0.5 if dx >= 0 else -(ball_r + 0.5))
                        else:
                            b["vy"] = -b["vy"]
                            b["y"] = cy_c + (ball_r + 0.5 if dy >= 0 else -(ball_r + 0.5))
                        bk["hp"] -= 1
                        if bk["hp"] <= 0:
                            bk["alive"] = False
                            alive_cnt -= 1
                        b["col"] = bk["col"]
                        is_fin = (alive_cnt <= 0 and not cleared)
                        if t - last_note_t >= min_note_gap or is_fin:
                            events.append({
                                "t": t,
                                "kind": "shatter" if (is_fin or bk["hp"] <= 0) else "bounce",
                                "ring": (total_bricks - alive_cnt) % 8,
                                "x": (bk["x1"] + bk["x2"]) * 0.5,
                                "y": (bk["y1"] + bk["y2"]) * 0.5,
                                "note": notes[note_idx % len(notes)],
                                "beat_accent": (note_idx % 4 == 0),
                                "finale": is_fin,
                            })
                            note_idx += 1
                            last_note_t = t
                        # Burst crystal pixel shards!
                        bc = bk["col"]
                        bx_m, by_m = (bk["x1"] + bk["x2"]) * 0.5, (bk["y1"] + bk["y2"]) * 0.5
                        if len(sparks) < 220 or is_fin:
                            for k_s in range(60 if is_fin else 10):
                                pa = float(rng.uniform(0, 2 * math.pi))
                                sp = float(rng.uniform(140, 680 if is_fin else 420))
                                sc = palette[k_s % len(palette)] if is_fin else bc
                                sparks.append([bx_m, by_m, math.cos(pa) * sp, math.sin(pa) * sp - 90, 0.95, float(rng.uniform(4.5, 9.0)), sc[0], sc[1], sc[2]])
                        if is_fin:
                            cleared = True
                            clear_t = t
                            shake = 1.0
                            finale_end_frame = min(max_frames, fi + int(round((2.0 if is_long else 0.95) * FPS)))
                        else:
                            shake = min(0.45, shake + 0.16)
                        break

        for b in balls:
            b["trail"].append((b["x"], b["y"], b["col"]))
            if len(b["trail"]) > 16:
                b["trail"].pop(0)
        shake = max(0.0, shake - DT * 5.0)
        wall_flash = max(0.0, wall_flash - DT * 6.0)
        paddle_flash = max(0.0, paddle_flash - DT * 7.0)
        sparks = _update_sparks(sparks, DT)

        broken_cnt = total_bricks - alive_cnt
        hud_urg = "gold" if cleared else ("red" if alive_cnt <= 5 else ("gold" if alive_cnt <= 12 else "normal"))
        hud_str = f"BOARD CLEARED!   |   {note_idx:03d} NOTES" if cleared else f"BRICKS LEFT: {alive_cnt:02d} / {total_bricks}   |   {len(balls)}x BALL"
        frames.append({
            "box": (box_l, box_r, box_t, box_b),
            "wall_flash": wall_flash,
            "paddle": (paddle_x, paddle_w, paddle_flash),
            "bricks": [(bk["x1"], bk["y1"], bk["x2"], bk["y2"], bk["col"], bk["hp"]) for bk in bricks if bk["alive"]],
            "balls": [(b["x"], b["y"], ball_r + 5.0, b["col"], list(b["trail"]), b["vx"], b["vy"]) for b in balls],
            "bskin": SOLO_MASCOT_SKINS[seed % len(SOLO_MASCOT_SKINS)],
            "sparks": [s.copy() for s in sparks],
            "shake": shake,
            "done": cleared,
            "t_since_done": (t - clear_t) if (cleared and clear_t is not None) else -1.0,
            "progress_num": int((broken_cnt / max(1, total_bricks)) * 7),
            "progress_den": 7,
            "hud_text": hud_str,
            "hud_urgency": hud_urg,
        })

    dur_actual = len(frames) / FPS
    print(f"  [World brick_breaker] pattern={pat_name}, bricks={total_bricks}, cleared={cleared}, dur={dur_actual:.2f}s")
    return {
        "mode": "brick_breaker",
        "world_renderer": "bricks",
        "bg_style": "arcade_cabinet",
        "show_eq": False,
        "duration": dur_actual,
        "subtitle_active": f"ARCADE {pat_name.upper()}  •  GUESS SONG ???",
        "subtitle_done": f"ANSWER: {song['short_label']}",
        "headline": "WAIT FOR THE LAST BRICK!",
        "headline_done": "100% BOARD SHATTERED!",
        "cta_done": "DID YOU GUESS THE SONG? COMMENT!",
        "quiz_popup": {
            "header": "ARCADE MUSIC QUIZ: NAME THIS SONG!",
            "cta": "DOUBLE TAP IF YOU KNOW THIS SONG!",
            "col_a": (250, 204, 21),
            "col_b": (34, 211, 238),
            "show_sec": 3.0 if is_long else 1.9,
            "y_pos": 1350,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {song['short_label']}",
            "sub": "100% CLEARED — DID YOU GUESS IT?",
            "badge": "COMMENT 'I GUESSED IT' IF YOU KNEW!",
            "accent": (250, 204, 21),
            "y_pos": 1275,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
    }


def render_world_bricks(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    S = 0.25
    bl, br, bt, bb = [int(v) for v in st["box"]]
    wf = st["wall_flash"]
    bc_box = (int(65 + wf * 90), int(125 + wf * 90), int(215 + wf * 40))
    cv2.rectangle(glow, (int((bl + ox) * S), int((bt + oy) * S)), (int((br + ox) * S), int((bb + oy) * S)), tuple(int(v * 0.45) for v in bc_box), 2)
    cv2.rectangle(canvas, (bl + ox, bt + oy), (br + ox, bb + oy), bc_box, 5)

    # Sleek glowing Neon Arcade Paddle along bottom rail!
    px, pw, pfl = st["paddle"]
    py_bar = bb - 24 + oy
    px1, px2 = int(px - pw * 0.5 + ox), int(px + pw * 0.5 + ox)
    pcol = (min(255, int(45 + pfl * 210)), min(255, int(225 + pfl * 30)), 255)
    cv2.line(glow, (int(px1 * S), int(py_bar * S)), (int(px2 * S), int(py_bar * S)), pcol, 5, cv2.LINE_AA)
    cv2.line(canvas, (px1, py_bar), (px2, py_bar), pcol, 16, cv2.LINE_AA)
    cv2.line(canvas, (px1 + 8, py_bar - 3), (px2 - 8, py_bar - 3), (245, 252, 255), 5, cv2.LINE_AA)

    # 3D beveled glowing crystal bricks!
    for x1, y1, x2, y2, col, hp in st["bricks"]:
        p1, p2 = (int(x1 + ox), int(y1 + oy)), (int(x2 + ox), int(y2 + oy))
        gc = tuple(int(col[c] * 0.42) for c in range(3))
        cv2.rectangle(glow, (int(p1[0] * S), int(p1[1] * S)), (int(p2[0] * S), int(p2[1] * S)), gc, -1)
        cv2.rectangle(canvas, p1, p2, col, -1)
        # Bright top-left bevel & dark bottom-right bevel for tactile arcade crystal look!
        hi = tuple(min(255, int(col[c] + 75)) for c in range(3))
        lo = tuple(int(col[c] * 0.45) for c in range(3))
        cv2.line(canvas, p1, (p2[0], p1[1]), hi, 4)
        cv2.line(canvas, p1, (p1[0], p2[1]), hi, 4)
        cv2.line(canvas, (p1[0], p2[1]), p2, lo, 4)
        cv2.line(canvas, (p2[0], p1[1]), p2, lo, 4)
        if hp >= 2:
            # Inner armored crystal shine dot
            cx_b, cy_b = (p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2
            cv2.rectangle(canvas, (cx_b - 10, cy_b - 5), (cx_b + 10, cy_b + 5), (255, 255, 255), -1)

    # Expressive Energy Character Orbs & trails
    bskin = st.get("bskin", "cyber")
    for idx_b, (bx, by, brad, bcol, tr, bvx, bvy) in enumerate(st["balls"]):
        for i in range(1, len(tr)):
            a = (i / len(tr)) ** 1.5
            p1, p2, tc = (int(tr[i - 1][0] + ox), int(tr[i - 1][1] + oy)), (int(tr[i][0] + ox), int(tr[i][1] + oy)), tr[i][2]
            cv2.line(canvas, p1, p2, tuple(int(tc[c] * a * 0.85) for c in range(3)), max(2, int(14 * a)), cv2.LINE_AA)
        bxi, byi = int(bx + ox), int(by + oy)
        draw_character_orb(
            canvas, glow, float(bxi), float(byi), float(brad), bcol,
            vx=bvx, vy=bvy, mood="happy" if st["done"] else ("rage" if len(st["balls"]) >= 3 else "normal"),
            skin=bskin, crown=(st["done"] and idx_b == 0), sunglasses=st["done"],
        )

    # Square pixel crystal shards!
    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py + oy)
        if 0 <= sxi < W and 0 <= syi < H:
            cp = (int(cr * life), int(cg * life), int(cb * life))
            s_r = max(3, int(psz * life))
            cv2.rectangle(canvas, (sxi - s_r, syi - s_r), (sxi + s_r, syi + s_r), cp, -1)


# =============================================================================
# WORLD 5: 16-ORB HYPNOTIC HARMONIC PENDULUM WAVE (NO BOUNCING WALLS AT ALL!)
# =============================================================================
def simulate_pendulum_wave(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 505,
) -> dict[str, Any]:
    """16 luminous rainbow crystal orbs swinging on harmonic arched strings across a glowing
    center laser beam! Self-organizes into double-helix, snake waves, and full unison alignment!
    """
    is_long = duration_tier == "full_50s"
    cycle_t = 44.0 if is_long else 5.4
    duration = cycle_t + (2.0 if is_long else 0.9)
    total_frames = int(round(duration * FPS))
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    n_orbs = 16
    anchor_x, anchor_y = float(CX), 430.0
    min_len, max_len = 220.0, 1110.0
    max_ang = 0.43  # ~25 deg so all 16 orbs stay 100% inside 1080px vertical frame!

    # Real MIT Pendulum Wave math: orb i completes (base_k + i) half-oscillations in `cycle_t` -> ALL 16 sync at t=cycle_t!
    base_half_cycles = 16 if is_long else 4
    orbs = []
    for i in range(n_orbs):
        frac = i / (n_orbs - 1)
        length = min_len + frac * (max_len - min_len)
        omega = math.pi * (base_half_cycles + i) / cycle_t
        orbs.append({
            "len": length,
            "omega": omega,
            "col": _pick_color(palette, i, n_orbs),
            "prev_sin": 0.0,
            "flash": 0.0,
            "r": 20.0 + frac * 7.0,
        })

    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.13 if is_long else 0.09
    beam_flash = 0.0
    synced = False
    shake = 0.0

    events: list[dict[str, Any]] = []
    sparks: list[list[float]] = []
    ripples: list[list[float]] = []  # [x, y, r, life, r_c, g_c, b_c]
    frames: list[dict[str, Any]] = []

    for fi in range(total_frames):
        t = fi * DT
        # Start slightly offset so Orb #15 crosses the center laser beam right at t=0.01s -> instant Note #1!
        t_eff = t + 0.015
        orb_states = []
        crossed_now = []

        for i, ob in enumerate(orbs):
            # Cosine phase shifted by pi/2 so ALL orbs cross center (angle=0) at t=0 AND t=cycle_t!
            val_sin = math.sin(ob["omega"] * t_eff)
            ang = max_ang * val_sin
            ox_p = anchor_x + math.sin(ang) * ob["len"]
            oy_p = anchor_y + math.cos(ang) * ob["len"]

            # Detect zero-crossing across the glowing center laser beam!
            if fi == 0 and i == n_orbs - 1:
                crossed_now.append((i, ob, ox_p, oy_p))
            elif fi > 0 and ((ob["prev_sin"] < 0 <= val_sin) or (ob["prev_sin"] > 0 >= val_sin)):
                crossed_now.append((i, ob, ox_p, oy_p))
            ob["prev_sin"] = val_sin
            ob["flash"] = max(0.0, ob["flash"] - DT * 5.0)
            orb_states.append((ox_p, oy_p, ob["r"], ob["col"], ob["flash"]))

        if (not synced) and t >= cycle_t - 0.03:
            synced = True
            beam_flash = 1.0
            shake = 0.85
            events.append({"t": t, "kind": "shatter", "ring": 7, "x": anchor_x, "y": CY, "note": notes[note_idx % len(notes)], "finale": True})
            note_idx += 1
            for i, ob in enumerate(orbs):
                ob["flash"] = 1.0
                oy_p = anchor_y + ob["len"]
                ripples.append([anchor_x, oy_p, 16.0, 1.0, ob["col"][0], ob["col"][1], ob["col"][2]])
                for _ in range(5):
                    pa = float(rng.uniform(0, 2 * math.pi))
                    sp = float(rng.uniform(160, 560))
                    sparks.append([anchor_x, oy_p, math.cos(pa) * sp, math.sin(pa) * sp, 0.95, float(rng.uniform(4.0, 8.0)), ob["col"][0], ob["col"][1], ob["col"][2]])
        elif crossed_now:
            beam_flash = min(1.0, beam_flash + 0.55)
            for _i, ob, ox_p, oy_p in crossed_now:
                ob["flash"] = 1.0
                ripples.append([anchor_x, oy_p, 12.0, 0.78, ob["col"][0], ob["col"][1], ob["col"][2]])
            if t - last_note_t >= min_note_gap:
                _i0, ob0, _x0, y0 = crossed_now[-1]
                events.append({"t": t, "kind": "bounce", "ring": _i0 % 8, "x": anchor_x, "y": y0, "note": notes[note_idx % len(notes)], "beat_accent": (note_idx % 4 == 0)})
                note_idx += 1
                last_note_t = t
                if len(sparks) < 180:
                    for _ in range(6):
                        pa = float(rng.uniform(-0.6, 0.6)) + (0.0 if rng.random() < 0.5 else math.pi)
                        sp = float(rng.uniform(150, 380))
                        sparks.append([anchor_x, y0, math.cos(pa) * sp, math.sin(pa) * sp, 0.75, float(rng.uniform(3.2, 5.8)), ob0["col"][0], ob0["col"][1], ob0["col"][2]])

        beam_flash = max(0.0, beam_flash - DT * 5.0)
        shake = max(0.0, shake - DT * 4.5)
        sparks = _update_sparks(sparks, DT)
        new_rp = []
        for rp in ripples:
            rp[2] += 260.0 * DT
            rp[3] -= DT * 2.2
            if rp[3] > 0:
                new_rp.append(rp)
        ripples = new_rp

        t_rem = max(0.1, (cycle_t + 0.1) - t)
        hud_urg = "gold" if synced else ("red" if t_rem <= 3.0 else ("gold" if t_rem <= 8.0 else "normal"))
        hud_str = f"100% HARMONIC SYNC!   |   {note_idx:03d} NOTES" if synced else f"FULL SYNC IN: {t_rem:04.1f}s   |   16 ORBS"
        frames.append({
            "anchor": (anchor_x, anchor_y),
            "orbs": orb_states,
            "beam_flash": beam_flash,
            "ripples": [rp.copy() for rp in ripples],
            "sparks": [s.copy() for s in sparks],
            "shake": shake,
            "done": synced,
            "t_since_done": (t - cycle_t) if synced else -1.0,
            "progress_num": min(7, int((min(t, cycle_t) / cycle_t) * 7)),
            "progress_den": 7,
            "hud_text": hud_str,
            "hud_urgency": hud_urg,
        })

    print(f"  [World pendulum_wave] orbs={n_orbs}, cycle={cycle_t:.1f}s, dur={duration:.2f}s, notes={note_idx}")
    return {
        "mode": "pendulum_wave",
        "world_renderer": "pendulum",
        "bg_style": "deep_starfield",
        "show_eq": False,
        "duration": duration,
        "subtitle_active": "16-ORB PENDULUM  •  GUESS SONG ???",
        "subtitle_done": f"ANSWER: {song['short_label']}",
        "headline": "WAIT FOR ALL 16 TO SYNC!",
        "headline_done": "100% PERFECT HARMONIC SYNC!",
        "cta_done": "SO HYPNOTIC! RATE 1-10!",
        "quiz_popup": {
            "header": "HARMONIC QUIZ: CAN YOU NAME THIS SONG?",
            "cta": "DOUBLE TAP IF YOU KNOW THIS SONG!",
            "col_a": (34, 211, 238),
            "col_b": (244, 114, 182),
            "show_sec": 3.0 if is_long else 1.85,
            "y_pos": 1390,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {song['short_label']}",
            "sub": "100% HARMONIC SYNC REACHED!",
            "badge": "RATE THIS SYNC FROM 1 TO 10 BELOW!",
            "accent": (56, 218, 255),
            "y_pos": 1300,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
    }


def render_world_pendulum(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    S = 0.25
    ax, ay = int(st["anchor"][0] + ox), int(st["anchor"][1] + oy)
    bf = st["beam_flash"]

    # Glowing vertical center laser trigger beam!
    beam_col = (int(90 + 165 * bf), int(185 + 70 * bf), 255)
    cv2.line(glow, (int(ax * S), int((ay + 120) * S)), (int(ax * S), int((ay + 1180) * S)), tuple(int(v * (0.45 + 0.45 * bf)) for v in beam_col), 3, cv2.LINE_AA)
    cv2.line(canvas, (ax, ay + 120), (ax, ay + 1180), beam_col, 3 if bf < 0.4 else 5, cv2.LINE_AA)

    # Expanding trigger ripples on center beam
    for rx, ry, rr, life, cr, cg, cb in st["ripples"]:
        c_r = (int(cr * life * 0.8), int(cg * life * 0.8), int(cb * life * 0.8))
        cv2.circle(canvas, (int(rx + ox), int(ry + oy)), int(rr), c_r, max(1, int(3 * life)), cv2.LINE_AA)

    # Luminous strings + wave spine connecting adjacent orbs (creates breathtaking double-helix ribbons!)
    orbs = st["orbs"]
    for i, (px, py, _r, col, fl) in enumerate(orbs):
        p_o = (int(px + ox), int(py + oy))
        str_c = (int(col[0] * 0.34), int(col[1] * 0.34), int(col[2] * 0.34))
        cv2.line(canvas, (ax, ay), p_o, str_c, 2, cv2.LINE_AA)
        if i > 0:
            prev_p = (int(orbs[i - 1][0] + ox), int(orbs[i - 1][1] + oy))
            rib_c = (int(col[0] * 0.65), int(col[1] * 0.65), int(col[2] * 0.65))
            cv2.line(canvas, prev_p, p_o, rib_c, 3, cv2.LINE_AA)

    # Anchor jewel pivot
    cv2.circle(canvas, (ax, ay), 12, (235, 245, 255), -1, cv2.LINE_AA)

    # Glowing crystal rainbow pendulum orbs
    for px, py, r_o, col, fl in orbs:
        pxi, pyi, ri = int(px + ox), int(py + oy), int(r_o)
        dc = tuple(min(255, int(col[c] + (255 - col[c]) * fl * 0.65)) for c in range(3))
        cv2.circle(glow, (int(pxi * S), int(pyi * S)), max(4, int((ri + 8) * S)), tuple(int(v * (0.75 if fl > 0.2 else 0.45)) for v in dc), -1, cv2.LINE_AA)
        cv2.circle(canvas, (pxi, pyi), ri, dc, -1, cv2.LINE_AA)
        cv2.circle(canvas, (pxi, pyi), max(4, int(ri * 0.55)), (252, 254, 255), -1, cv2.LINE_AA)

    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py + oy)
        if 0 <= sxi < W and 0 <= syi < H:
            cv2.circle(canvas, (sxi, syi), max(2, int(psz * life)), (int(cr * life), int(cg * life), int(cb * life)), -1, cv2.LINE_AA)


# =============================================================================
# DISPATCH REGISTRY FOR NEW WORLDS
# =============================================================================
NEW_WORLD_MODES = {
    "plinko_race": simulate_plinko_race,
    "marble_xylophone": simulate_marble_xylophone,
    "polygon_spiro": simulate_polygon_spiro,
    "brick_breaker": simulate_brick_breaker,
    "pendulum_wave": simulate_pendulum_wave,
    "weapon_battle": simulate_weapon_battle,
    "stickman_parkour": simulate_stickman_parkour,
    "winding_race": simulate_winding_race,
    **V10_WORLD_MODES,
}

WORLD_RENDERERS = {
    "plinko": render_world_plinko,
    "marble": render_world_marble,
    "polygon": render_world_polygon,
    "bricks": render_world_bricks,
    "pendulum": render_world_pendulum,
    "weapon_battle": render_world_weapon_battle,
    "stickman": render_world_stickman,
    "winding_race": render_world_winding_race,
    **V10_WORLD_RENDERERS,
}
