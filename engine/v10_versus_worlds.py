"""v10 Mega Outlier Pack — Part 1: 5 High-Stakes Versus & Survival 60fps Worlds.

Directly engineered from YouTube Studio 1M-38M view Channel-Relevant Outliers:
  1. `fire_vs_water`         — Territorial cellular battle (FIRE spreads vs WATER splits) + live tug-of-war score
  2. `split_100_vs_speed`    — Vertical Split-Screen (+100 BALLS vs 2x SPEED) smashing 12 numbered HP Rainbow Floors
  3. `piano_survival`        — 4 Expressive Character Orbs surviving on 8 cracking/shattering Piano Keys ("Who is last?")
  4. `red_vs_blue_territory` — RED vs BLUE laser beam territorial takeover inside a sealing OLED arena
  5. `glass_floors_drop`     — Villain drops heavier spheres (10kg->2400kg) vs 15 rainbow glass floors protecting Seed!

All 5 feature reactive characters, 100% Public Domain stereo melody sync, mid-video Quiz Popup (on 50s),
and Winner Celebration Congrats Banner!
"""
from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np

from engine.characters import draw_character_orb
from engine.physics_modes import CX, CY, DT, FPS, H, W, _pick_color


def _update_sparks(sparks: list[list[float]], dt: float) -> list[list[float]]:
    out = []
    for p in sparks:
        p[0] += p[2] * dt
        p[1] += p[3] * dt
        p[2] *= (1.0 - 1.0 * dt)
        p[3] += 620.0 * dt
        p[4] -= dt * 1.65
        if p[4] > 0:
            out.append(p)
    return out


# =============================================================================
# WORLD 1: FIRE vs WATER TERRITORY WAR ("It came down to ONE flame!")
# =============================================================================
def simulate_fire_vs_water(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 1001,
) -> dict[str, Any]:
    """FIRE (blazing ember cells) vs WATER (electric aqua cells) battle for territory on a glowing grid!
    Built-in dramatic underdog surge so tension stays sky-high right up to the final tile!
    """
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    rows, cols = (14, 12) if is_long else (9, 8)
    total_cells = rows * cols
    # 1 = FIRE (bottom half), 2 = WATER (top half)
    grid = np.ones((rows, cols), dtype=np.int8)
    grid[: rows // 2, :] = 2

    # Decide dramatic final winner deterministically from seed; add authentic underdog comeback twist on 50s!
    final_winner = 1 if (seed % 2 == 0) else 2
    target_dur = 44.5 if is_long else 5.2
    end_pad = 2.2 if is_long else 1.15
    total_frames = int(round((target_dur + end_pad) * FPS))

    step_interval = 0.085 if is_long else 0.048
    next_step_t = 0.0
    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.13 if is_long else 0.085

    box_l, box_r, box_t, box_b = 96.0, float(W - 96), 458.0, 1460.0
    cell_w = (box_r - box_l) / cols
    cell_h = (box_b - box_t) / rows

    sparks: list[list[float]] = []
    waves: list[list[float]] = []  # [x, y, r, max_r, life, cr, cg, cb]
    events: list[dict[str, Any]] = []
    frames: list[dict[str, Any]] = []
    done = False
    done_t = None
    shake = 0.0
    comeback_triggered = False
    wave_phase_prev = -1
    recent_flips: list[tuple[int, int, float]] = []

    for fi in range(total_frames):
        t = fi * DT
        prog = min(1.0, t / max(1.0, target_dur))

        # Advance territorial battle front on frontier border cells!
        while (not done) and t >= next_step_t:
            next_step_t += step_interval
            fire_c = int(np.sum(grid == 1))
            water_c = total_cells - fire_c
            if fire_c == 0 or water_c == 0:
                done = True
                done_t = t
                break

            # Multi-wave Tug-of-War curve: 5+ thrilling momentum swings -> winner pushed to 5-8 cells (near death!) -> explosive visual comeback!
            win_c = fire_c if final_winner == 1 else water_c
            if is_long:
                if prog < 0.16:
                    p_win, ph_id = 0.72, 0
                elif prog < 0.30:
                    p_win, ph_id = 0.28, 1
                elif prog < 0.44:
                    p_win, ph_id = 0.74, 2
                elif prog < 0.56:
                    p_win, ph_id = 0.26, 3
                elif prog < 0.71:
                    # Push final_winner right to the brink of extinction (just 5-9 tiles left!)
                    p_win = 0.14 if win_c > max(5, int(total_cells * 0.055)) else 0.54
                    ph_id = 4
                else:
                    ph_id = 5
                    if not comeback_triggered:
                        comeback_triggered = True
                        shake = 0.85
                        ys_w, xs_w = np.where(grid == final_winner)
                        ex = box_l + (float(np.mean(xs_w)) + 0.5) * cell_w if len(xs_w) else float(CX)
                        ey = box_t + (float(np.mean(ys_w)) + 0.5) * cell_h if len(ys_w) else (box_t + box_b) * 0.5
                        wc = (255, 168, 36) if final_winner == 1 else (36, 226, 255)
                        waves.append([ex, ey, 28.0, 390.0, 1.0, wc[0], wc[1], wc[2]])
                        waves.append([ex, ey, 16.0, 260.0, 0.85, 255, 240, 140])
                        for _ in range(36):
                            pa = float(rng.uniform(0, 2 * math.pi))
                            sp = float(rng.uniform(220, 620))
                            sparks.append([ex, ey, math.cos(pa) * sp, math.sin(pa) * sp - 60, 0.95, float(rng.uniform(4.5, 8.5)), wc[0], wc[1], wc[2]])
                    p_win = 0.82 + 0.17 * ((prog - 0.71) / 0.29)
                if ph_id != wave_phase_prev and ph_id in (1, 2, 3):
                    wave_phase_prev = ph_id
                    wc_p = (255, 128, 38) if (ph_id % 2 == 0 and final_winner == 1) or (ph_id % 2 == 1 and final_winner == 2) else (36, 218, 255)
                    waves.append([float(CX), (box_t + box_b) * 0.5, 24.0, 220.0, 0.65, wc_p[0], wc_p[1], wc_p[2]])
            else:
                if prog < 0.28:
                    p_win = 0.76
                elif prog < 0.58:
                    p_win = 0.16 if win_c > max(4, int(total_cells * 0.10)) else 0.52
                else:
                    if not comeback_triggered:
                        comeback_triggered = True
                        shake = 0.75
                        wc = (255, 168, 36) if final_winner == 1 else (36, 226, 255)
                        waves.append([float(CX), (box_t + box_b) * 0.5, 24.0, 340.0, 0.95, wc[0], wc[1], wc[2]])
                    p_win = 0.92
            attacker_pre = final_winner if rng.random() < p_win else (3 - final_winner)
            if prog < 0.82 and ((attacker_pre == 1 and water_c <= 5) or (attacker_pre == 2 and fire_c <= 5)):
                attacker = 3 - attacker_pre
            else:
                attacker = attacker_pre
            defender = 3 - attacker

            # Gather defender cells touching an attacker neighbor
            border = []
            for r in range(rows):
                for c in range(cols):
                    if grid[r, c] != defender:
                        continue
                    has_nb = False
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < rows and 0 <= nc < cols and grid[nr, nc] == attacker:
                            has_nb = True
                            break
                    if has_nb:
                        border.append((r, c))

            if border:
                if is_long:
                    flips_n = 2 if prog < 0.71 else (3 if prog < 0.86 else 5)
                else:
                    flips_n = 2 if prog < 0.60 else 4
                if t >= target_dur - 0.45:
                    flips_n = len(border)
                rng.shuffle(border)
                for r, c in border[:flips_n]:
                    grid[r, c] = attacker
                    recent_flips.append((r, c, 1.0))
                    cx_p = box_l + (c + 0.5) * cell_w
                    cy_p = box_t + (r + 0.5) * cell_h
                    sc = (255, 132, 38) if attacker == 1 else (38, 218, 255)
                    if len(sparks) < 180:
                        for _ in range(4):
                            pa = float(rng.uniform(0, 2 * math.pi))
                            sp = float(rng.uniform(110, 320))
                            sparks.append([cx_p, cy_p, math.cos(pa) * sp, math.sin(pa) * sp - 70, 0.72, float(rng.uniform(3.2, 6.2)), sc[0], sc[1], sc[2]])

                fire_c = int(np.sum(grid == 1))
                water_c = total_cells - fire_c
                is_fin = (fire_c == 0 or water_c == 0)
                if t - last_note_t >= min_note_gap or is_fin:
                    events.append({
                        "t": t, "kind": "shatter" if is_fin else "bounce",
                        "ring": attacker, "x": float(CX), "y": float(CY),
                        "note": notes[note_idx % len(notes)],
                        "beat_accent": (note_idx % 4 == 0) or is_fin, "finale": is_fin,
                    })
                    note_idx += 1
                    last_note_t = t
                if is_fin:
                    done = True
                    done_t = t
                    shake = 1.0
                    win_col = (255, 110, 36) if fire_c > 0 else (34, 214, 255)
                    for k_s in range(90):
                        pa = float(rng.uniform(0, 2 * math.pi))
                        sp = float(rng.uniform(180, 740))
                        pc = palette[k_s % len(palette)] if k_s % 2 == 0 else win_col
                        sparks.append([float(CX), (box_t + box_b) * 0.5, math.cos(pa) * sp, math.sin(pa) * sp - 120, 1.0, float(rng.uniform(4.5, 9.2)), pc[0], pc[1], pc[2]])

        # Guarantee crisp finish if timer reached target_dur
        if (not done) and t >= target_dur:
            grid[:, :] = final_winner
            done = True
            done_t = t
            shake = 1.0
            events.append({
                "t": t, "kind": "shatter", "ring": 7, "x": float(CX), "y": float(CY),
                "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": True,
            })
            note_idx += 1

        fire_c = int(np.sum(grid == 1))
        water_c = total_cells - fire_c
        new_flips = [(r, c, fl - DT * 4.5) for r, c, fl in recent_flips if fl - DT * 4.5 > 0]
        recent_flips = new_flips
        shake = max(0.0, shake - DT * 4.5)
        sparks = _update_sparks(sparks, DT)
        new_wv = []
        for wv in waves:
            wv[2] += (wv[3] - wv[2]) * min(1.0, DT * 6.5)
            wv[4] -= DT * 1.45
            if wv[4] > 0:
                new_wv.append(wv)
        waves = new_wv

        win_name = "FIRE" if fire_c >= water_c else "WATER"
        lead_name = "FIRE" if fire_c >= water_c else "WATER"
        min_side = min(fire_c, water_c)
        urg = "gold" if done else ("red" if min_side <= max(8, total_cells // 8) else "normal")
        hud = f"{win_name} CONQUERED 100%!" if done else f"FIRE: {fire_c:03d}   VS   WATER: {water_c:03d}"
        frames.append({
            "box": (box_l, box_r, box_t, box_b),
            "grid": grid.copy(),
            "flips": list(recent_flips),
            "fire_c": fire_c,
            "water_c": water_c,
            "waves": [w.copy() for w in waves],
            "t": t,
            "sparks": [s.copy() for s in sparks],
            "shake": shake,
            "done": done,
            "t_since_done": (t - done_t) if (done and done_t is not None) else -1.0,
            "progress_num": 7 if done else min(6, int(prog * 7)),
            "progress_den": 7,
            "hud_text": hud,
            "hud_urgency": urg,
        })
        if done and done_t is not None and (t - done_t) >= end_pad:
            break

    win_name = "FIRE" if final_winner == 1 else "WATER"
    win_col = (255, 108, 38) if final_winner == 1 else (34, 214, 255)
    dur_actual = len(frames) / FPS
    print(f"  [World fire_vs_water] WINNER={win_name}, dur={dur_actual:.2f}s, notes={note_idx}")
    return {
        "mode": "fire_vs_water",
        "world_renderer": "fire_water",
        "bg_style": "pitch_oled",
        "show_eq": False,
        "duration": dur_actual,
        "subtitle_active": "TERRITORY WAR  •  FIRE VS WATER",
        "subtitle_done": f"SONG: {song['short_label']}",
        "headline": "FIRE OR WATER — WHO SURVIVES?",
        "headline_done": f"{win_name} TAKES OVER 100%!",
        "cta_done": f"COMMENT '{win_name}' IF YOUR SIDE WON!",
        "quiz_popup": {
            "pause_badge": "PAUSED  •  CHOOSE YOUR WINNER!",
            "header": "PICK YOUR WINNER:  FIRE  VS  WATER",
            "cta": "DOUBLE TAP TO CHOOSE THE WINNER!",
            "portrait_a": {"name": "FIRE", "skin": "flame", "col": (255, 102, 36)},
            "portrait_b": {"name": "WATER", "skin": "frost", "col": (34, 214, 255)},
            "col_a": (255, 102, 36),
            "col_b": (34, 214, 255),
            "y_pos": 1350,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {win_name} WINS!",
            "sub": f"IF YOU CHOSE {win_name} — YOU WIN!",
            "badge": f"COMMENT 'I WON' IF YOU PICKED {win_name}!",
            "accent": win_col,
            "y_pos": 1275,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
        "winner_name": win_name,
    }


def render_world_fire_water(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    S = 0.25
    bl, br, bt, bb = st["box"]
    grid = st["grid"]
    rows, cols = grid.shape
    cw = (br - bl) / cols
    ch = (bb - bt) / rows
    t = st["t"]
    flip_map = {(r, c): fl for r, c, fl in st["flips"]}

    # Draw blazing FIRE vs electric WATER territory cells with subtle organic shimmer!
    for r in range(rows):
        for c in range(cols):
            val = int(grid[r, c])
            x1 = int(bl + c * cw + ox) + 2
            y1 = int(bt + r * ch + oy) + 2
            x2 = int(bl + (c + 1) * cw + ox) - 2
            y2 = int(bt + (r + 1) * ch + oy) - 2
            wave = 0.5 + 0.5 * math.sin(t * 6.5 + r * 0.7 + c * 0.9)
            fl = flip_map.get((r, c), 0.0)
            if val == 1:
                col = (int(235 + 20 * wave), int(78 + 72 * wave), int(22 + 24 * wave))
            else:
                col = (int(18 + 26 * wave), int(150 + 68 * wave), int(232 + 23 * wave))
            if fl > 0.05:
                col = tuple(min(255, int(col[k] + (255 - col[k]) * fl * 0.75)) for k in range(3))
            cv2.rectangle(canvas, (x1, y1), (x2, y2), col, -1)
            # Glossy inner bevel highlight
            hi = tuple(min(255, int(col[k] + 55)) for k in range(3))
            cv2.line(canvas, (x1, y1), (x2, y1), hi, 2)
            if fl > 0.25:
                cv2.rectangle(glow, (int(x1 * S), int(y1 * S)), (int(x2 * S), int(y2 * S)), col, -1)

    cv2.rectangle(canvas, (int(bl + ox), int(bt + oy)), (int(br + ox), int(bb + oy)), (215, 226, 245), 5)

    # Expanding pure-visual comeback shockwave rings clipped cleanly inside grid!
    for wx_s, wy_s, r_s, _mr, life_s, cr, cg, cb in st.get("waves", []):
        sxi, syi, ri_s = int(wx_s + ox), int(wy_s + oy), max(6, int(r_s))
        cw_s = (int(cr * life_s), int(cg * life_s), int(cb * life_s))
        if bt + ri_s <= syi <= bb - ri_s and bl + ri_s <= sxi <= br - ri_s:
            cv2.circle(glow, (int(sxi * S), int(syi * S)), max(4, int(ri_s * S)), cw_s, 3, cv2.LINE_AA)
            cv2.circle(canvas, (sxi, syi), ri_s, cw_s, max(2, int(7 * life_s)), cv2.LINE_AA)

    # Tug-of-war live progress bar right underneath arena!
    fc, wc = st["fire_c"], st["water_c"]
    tot = max(1, fc + wc)
    bar_y1, bar_y2 = int(bb + 28 + oy), int(bb + 76 + oy)
    mid_x = int(bl + (br - bl) * (fc / tot) + ox)
    cv2.rectangle(canvas, (int(bl + ox), bar_y1), (mid_x, bar_y2), (255, 102, 34), -1)
    cv2.rectangle(canvas, (mid_x, bar_y1), (int(br + ox), bar_y2), (32, 206, 255), -1)
    cv2.rectangle(canvas, (int(bl + ox), bar_y1), (int(br + ox), bar_y2), (245, 248, 255), 3)
    cv2.putText(canvas, f"FIRE {fc}", (int(bl + 18 + ox), bar_y2 - 12), cv2.FONT_HERSHEY_DUPLEX, 0.92, (255, 255, 255), 2, cv2.LINE_AA)
    w_lbl = f"WATER {wc}"
    (tw_w, _), _ = cv2.getTextSize(w_lbl, cv2.FONT_HERSHEY_DUPLEX, 0.92, 2)
    cv2.putText(canvas, w_lbl, (int(br - tw_w - 18 + ox), bar_y2 - 12), cv2.FONT_HERSHEY_DUPLEX, 0.92, (12, 24, 42), 2, cv2.LINE_AA)

    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py + oy)
        if 0 <= sxi < W and 0 <= syi < H:
            cv2.circle(canvas, (sxi, syi), max(2, int(psz * life)), (int(cr * life), int(cg * life), int(cb * life)), -1, cv2.LINE_AA)


# =============================================================================
# WORLD 2: SPLIT-SCREEN +100 BALLS vs 2x SPEED (12 NUMBERED HP RAINBOW FLOORS!)
# =============================================================================
def simulate_split_100_vs_speed(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 1002,
) -> dict[str, Any]:
    """Left Lane: +100 SWARM BALLS vs Right Lane: 2x TURBO SPEED BALL smashing 12 Rainbow HP Floors!"""
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    n_floors = 12 if is_long else 6
    base_hps = [int(65 * (1.28 ** i)) for i in range(n_floors)] if is_long else [int(14 * (1.30 ** i)) for i in range(n_floors)]
    l_box = (64.0, CX - 18.0, 480.0, 1510.0)
    r_box = (CX + 18.0, float(W - 64), 480.0, 1510.0)
    floor_h = 62.0 if is_long else 115.0
    floor_top_y = 740.0 if is_long else 780.0

    # Build identical HP floors for Left (SWARM) and Right (SPEED)
    def _make_floors(bx1: float, bx2: float) -> list[dict[str, Any]]:
        out = []
        for i in range(n_floors):
            fy = floor_top_y + i * floor_h
            out.append({
                "x1": bx1 + 8, "x2": bx2 - 8, "y1": fy, "y2": fy + floor_h - 6,
                "hp": base_hps[i], "max_hp": base_hps[i],
                "col": _pick_color(palette, i % len(palette), len(palette)),
                "flash": 0.0, "alive": True,
            })
        return out

    l_floors = _make_floors(l_box[0], l_box[1])
    r_floors = _make_floors(r_box[0], r_box[1])

    # Left lane starts with 5 balls and spawns more on EVERY broken floor (+6..+10 -> up to 95 balls!)
    l_balls = [
        {"x": (l_box[0] + l_box[1]) * 0.5 + (i - 2.0) * 42, "y": 640.0, "vx": float(rng.uniform(-260, 260)), "vy": 520.0}
        for i in range(5)
    ]
    # Right lane has 1 blazing Turbo Hero Ball whose speed & damage multiply on every broken floor!
    r_ball = {
        "x": (r_box[0] + r_box[1]) * 0.5, "y": 640.0,
        "vx": 420.0, "vy": 920.0, "speed_mult": 1.65, "dmg": 14 if is_long else 7, "trail": [],
    }
    speed_boost = 1.24 if is_long else 1.28

    max_dur = 48.0 if is_long else 6.8
    max_frames = int(round(max_dur * FPS))
    finale_end_frame = max_frames
    winner = None
    win_t = None
    final_winner_side = 0 if (seed % 2 == 0) else 1  # 0=SWARM, 1=2X SPEED
    desired_side = 1 - final_winner_side
    next_swing_t = 4.2 if is_long else 1.15
    late_surge_done = False
    l_surge_t = 0.0
    r_surge_t = 0.0
    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.12 if is_long else 0.08
    shake = 0.0
    sparks: list[list[float]] = []
    waves: list[list[float]] = []
    events: list[dict[str, Any]] = []
    frames: list[dict[str, Any]] = []
    gravity = 1320.0
    br_l = 12.0
    br_r = 25.0

    # Instant Frame-0 hit
    events.append({"t": 0.0, "kind": "bounce", "ring": 0, "x": float(CX), "y": float(CY), "note": notes[0], "beat_accent": True, "finale": False})
    note_idx = 1
    last_note_t = 0.0

    sub_steps = 4
    sub_dt = DT / sub_steps

    for fi in range(max_frames):
        if fi >= finale_end_frame:
            break
        t = fi * DT
        target_finish_t = 44.5 if is_long else 5.8
        prog = min(1.0, t / max(1.0, target_finish_t))

        l_top_idx = next((i for i, fl in enumerate(l_floors) if fl["alive"]), n_floors)
        r_top_idx = next((i for i, fl in enumerate(r_floors) if fl["alive"]), n_floors)

        # Alternating lead-swap momentum surges so SWARM & 2X SPEED constantly overtake each other down to Floor #12!
        if winner is None:
            if (not late_surge_done) and prog >= 0.78:
                late_surge_done = True
                desired_side = final_winner_side
                if desired_side == 0:
                    l_surge_t = 4.5 if is_long else 1.2
                    waves.append([(l_box[0] + l_box[1]) * 0.5, l_floors[min(l_top_idx, n_floors - 1)]["y1"], 24.0, 210.0, 0.92, 34, 224, 255])
                else:
                    r_surge_t = 4.5 if is_long else 1.2
                    waves.append([r_ball["x"], r_ball["y"], 24.0, 210.0, 0.92, 255, 214, 48])
                shake = 0.72
            elif (not late_surge_done) and t >= next_swing_t:
                next_swing_t = t + (float(rng.uniform(4.4, 5.6)) if is_long else float(rng.uniform(1.05, 1.30)))
                desired_side = 0 if l_top_idx <= r_top_idx else 1
                if desired_side == 0:
                    l_surge_t = 2.6 if is_long else 0.75
                    waves.append([(l_box[0] + l_box[1]) * 0.5, l_floors[min(l_top_idx, n_floors - 1)]["y1"], 20.0, 150.0, 0.65, 34, 214, 255])
                else:
                    r_surge_t = 2.6 if is_long else 0.75
                    waves.append([r_ball["x"], r_ball["y"], 20.0, 150.0, 0.65, 255, 118, 152])

        # Adaptive real-time damage scaling so BOTH sides reach Floor #12 neck-and-neck around target_finish_t!
        exp_floor = prog * (n_floors - 0.15)
        l_behind = exp_floor - l_top_idx
        r_behind = exp_floor - r_top_idx
        l_mul = 1.0 + max(-0.55, min(2.4, l_behind * 0.95)) + (0.65 if desired_side == 0 else -0.25)
        r_mul = 1.0 + max(-0.55, min(2.4, r_behind * 0.95)) + (0.65 if desired_side == 1 else -0.25)
        if l_top_idx >= r_top_idx + 2:
            l_mul *= 0.35
            r_mul *= 1.65
        elif r_top_idx >= l_top_idx + 2:
            r_mul *= 0.35
            l_mul *= 1.65
        # Keep Floor #12 dramatic until at least 86% target time!
        if prog < 0.86:
            if l_top_idx >= n_floors - 1:
                l_mul = 0.12
            if r_top_idx >= n_floors - 1:
                r_mul = 0.12

        for _ in range(sub_steps):
            # --- LEFT LANE: SWARM BALLS ---
            l_cur = l_floors[l_top_idx] if l_top_idx < n_floors else None
            for b in l_balls:
                b["vy"] = min(980.0, b["vy"] + gravity * sub_dt)
                b["x"] += b["vx"] * sub_dt
                b["y"] += b["vy"] * sub_dt
                if b["x"] - br_l < l_box[0]:
                    b["x"] = l_box[0] + br_l
                    b["vx"] = abs(b["vx"])
                elif b["x"] + br_l > l_box[1]:
                    b["x"] = l_box[1] - br_l
                    b["vx"] = -abs(b["vx"])
                if b["y"] - br_l < l_box[2]:
                    b["y"] = l_box[2] + br_l
                    b["vy"] = abs(b["vy"])
                floor_y = l_cur["y1"] if l_cur is not None else l_box[3]
                if b["y"] + br_l >= floor_y:
                    b["y"] = floor_y - br_l
                    b["vy"] = -float(rng.uniform(440, 660))
                    b["vx"] += float(rng.uniform(-90, 90))
                    if l_cur is not None and l_cur["alive"]:
                        dmg_l = max(1, int(round(1.6 * l_mul)))
                        if l_top_idx == n_floors - 1 and prog < 0.88:
                            l_cur["hp"] = max(25, l_cur["hp"] - dmg_l)
                        else:
                            l_cur["hp"] -= dmg_l
                        l_cur["flash"] = 1.0
                        if l_cur["hp"] <= 0:
                            l_cur["alive"] = False
                            add_n = min(10, 95 - len(l_balls))
                            for _ in range(max(0, add_n)):
                                l_balls.append({
                                    "x": float(rng.uniform(l_box[0] + 24, l_box[1] - 24)),
                                    "y": l_cur["y1"] - 16.0,
                                    "vx": float(rng.uniform(-340, 340)),
                                    "vy": -float(rng.uniform(360, 620)),
                                })
                            l_top_idx += 1
                            l_cur = l_floors[l_top_idx] if l_top_idx < n_floors else None
                            shake = max(shake, 0.42)
                            if t - last_note_t >= min_note_gap * 0.7 or l_top_idx >= n_floors:
                                is_w = (l_top_idx >= n_floors and winner is None)
                                events.append({"t": t, "kind": "shatter", "ring": l_top_idx % 8, "x": (l_box[0] + l_box[1]) * 0.5, "y": floor_y, "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": is_w})
                                note_idx += 1
                                last_note_t = t
                                if is_w:
                                    winner = "SWARM"
                                    win_t = t
                                    shake = 1.0
                                    finale_end_frame = min(max_frames, fi + int(round((2.2 if is_long else 1.2) * FPS)))
                        elif t - last_note_t >= min_note_gap:
                            events.append({"t": t, "kind": "bounce", "ring": 0, "x": b["x"], "y": floor_y, "note": notes[note_idx % len(notes)], "beat_accent": False, "finale": False})
                            note_idx += 1
                            last_note_t = t

            # --- RIGHT LANE: 2x TURBO SPEED BALL ---
            r_cur = r_floors[r_top_idx] if r_top_idx < n_floors else None
            sm = min(4.6, r_ball["speed_mult"] * (1.28 if r_surge_t > 0 else 1.0))
            r_ball["vy"] = min(1950.0, r_ball["vy"] + gravity * sm * sub_dt)
            r_ball["x"] += r_ball["vx"] * sub_dt
            r_ball["y"] += r_ball["vy"] * sub_dt
            if r_ball["x"] - br_r < r_box[0]:
                r_ball["x"] = r_box[0] + br_r
                r_ball["vx"] = abs(r_ball["vx"])
            elif r_ball["x"] + br_r > r_box[1]:
                r_ball["x"] = r_box[1] - br_r
                r_ball["vx"] = -abs(r_ball["vx"])
            if r_ball["y"] - br_r < r_box[2]:
                r_ball["y"] = r_box[2] + br_r
                r_ball["vy"] = abs(r_ball["vy"])
            rf_y = r_cur["y1"] if r_cur is not None else r_box[3]
            if r_ball["y"] + br_r >= rf_y:
                r_ball["y"] = rf_y - br_r
                r_ball["vy"] = -min(1380.0, 560.0 * sm)
                if r_cur is not None and r_cur["alive"]:
                    dmg_r = max(3, int(round(r_ball["dmg"] * r_mul)))
                    if r_top_idx == n_floors - 1 and prog < 0.88:
                        r_cur["hp"] = max(25, r_cur["hp"] - dmg_r)
                    else:
                        r_cur["hp"] -= dmg_r
                    r_cur["flash"] = 1.0
                    if len(sparks) < 180:
                        for _ in range(5):
                            pa = float(rng.uniform(-math.pi, 0))
                            sp = float(rng.uniform(140, 380))
                            sc = r_cur["col"]
                            sparks.append([r_ball["x"], rf_y, math.cos(pa) * sp, math.sin(pa) * sp, 0.72, 4.5, sc[0], sc[1], sc[2]])
                    if r_cur["hp"] <= 0:
                        r_cur["alive"] = False
                        r_ball["speed_mult"] = min(64.0, r_ball["speed_mult"] * speed_boost)
                        r_ball["dmg"] = min(180, int(round(r_ball["dmg"] * 1.32)) + 3)
                        r_top_idx += 1
                        r_cur = r_floors[r_top_idx] if r_top_idx < n_floors else None
                        shake = max(shake, 0.45)
                        is_w = (r_top_idx >= n_floors and winner is None)
                        if t - last_note_t >= min_note_gap * 0.7 or is_w:
                            events.append({"t": t, "kind": "shatter", "ring": r_top_idx % 8, "x": r_ball["x"], "y": rf_y, "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": is_w})
                            note_idx += 1
                            last_note_t = t
                        if is_w:
                            winner = "2X SPEED"
                            win_t = t
                            shake = 1.0
                            finale_end_frame = min(max_frames, fi + int(round((2.2 if is_long else 1.2) * FPS)))
                    elif t - last_note_t >= min_note_gap:
                        events.append({"t": t, "kind": "bounce", "ring": 1, "x": r_ball["x"], "y": rf_y, "note": notes[note_idx % len(notes)], "beat_accent": (note_idx % 4 == 0), "finale": False})
                        note_idx += 1
                        last_note_t = t

        # Escalate naturally if nearing max_dur so EVERY race finishes cleanly on Floor #12!
        if winner is None and t >= (45.2 if is_long else 5.85):
            winner = "SWARM" if final_winner_side == 0 else "2X SPEED"
            if winner == "SWARM":
                for fl in l_floors:
                    fl["alive"] = False
            else:
                for fl in r_floors:
                    fl["alive"] = False
            win_t = t
            shake = 1.0
            finale_end_frame = min(max_frames, fi + int(round((2.2 if is_long else 1.2) * FPS)))
            events.append({"t": t, "kind": "shatter", "ring": 7, "x": float(CX), "y": float(CY), "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": True})
            note_idx += 1

        r_ball["trail"].append((r_ball["x"], r_ball["y"]))
        if len(r_ball["trail"]) > 16:
            r_ball["trail"].pop(0)
        for fl in l_floors + r_floors:
            fl["flash"] = max(0.0, fl["flash"] - DT * 6.0)
        l_surge_t = max(0.0, l_surge_t - DT)
        r_surge_t = max(0.0, r_surge_t - DT)
        shake = max(0.0, shake - DT * 4.5)
        sparks = _update_sparks(sparks, DT)
        new_wv = []
        for wv in waves:
            wv[2] += (wv[3] - wv[2]) * min(1.0, DT * 7.2)
            wv[4] -= DT * 1.55
            if wv[4] > 0:
                new_wv.append(wv)
        waves = new_wv

        done = winner is not None
        frames.append({
            "l_box": l_box, "r_box": r_box,
            "l_floors": [(fl["x1"], fl["y1"], fl["x2"], fl["y2"], fl["hp"], fl["col"], fl["flash"]) for fl in l_floors if fl["alive"]],
            "r_floors": [(fl["x1"], fl["y1"], fl["x2"], fl["y2"], fl["hp"], fl["col"], fl["flash"]) for fl in r_floors if fl["alive"]],
            "l_balls": [(b["x"], b["y"]) for b in l_balls],
            "r_ball": (r_ball["x"], r_ball["y"], r_ball["vx"], r_ball["vy"], r_ball["speed_mult"], list(r_ball["trail"]), r_surge_t > 0),
            "l_cnt": len(l_balls),
            "l_surge": l_surge_t > 0,
            "waves": [w.copy() for w in waves],
            "sparks": [s.copy() for s in sparks],
            "shake": shake,
            "done": done,
            "winner": winner,
            "t_since_done": (t - win_t) if (done and win_t is not None) else -1.0,
            "progress_num": min(7, int((max(l_top_idx, r_top_idx) / max(1, n_floors)) * 7)),
            "progress_den": 7,
            "hud_text": f"{winner} SMASHED ALL {n_floors} FLOORS!" if done else f"SWARM: {l_top_idx:02d}/{n_floors}   |   SPEED: {r_top_idx:02d}/{n_floors}",
            "hud_urgency": "gold" if done else ("red" if max(l_top_idx, r_top_idx) >= n_floors - 2 else "normal"),
        })

    win_name = winner or "SWARM"
    win_col = (34, 214, 255) if win_name == "SWARM" else (255, 86, 128)
    dur_actual = len(frames) / FPS
    print(f"  [World split_100_vs_speed] WINNER={win_name}, dur={dur_actual:.2f}s, notes={note_idx}")
    return {
        "mode": "split_100_vs_speed",
        "world_renderer": "split_speed",
        "bg_style": "arcade_cabinet",
        "show_eq": False,
        "duration": dur_actual,
        "subtitle_active": "100 BALLS VS 2X SPEED  •  12 FLOORS",
        "subtitle_done": f"SONG: {song['short_label']}",
        "headline": "+100 BALLS VS 2X SPEED!",
        "headline_done": f"{win_name} BREAKS FLOOR #12!",
        "cta_done": f"COMMENT '{win_name}' IF YOUR SIDE WON!",
        "quiz_popup": {
            "pause_badge": "PAUSED  •  WHICH SIDE WINS?",
            "header": "PICK YOUR WINNER:  +100 BALLS  VS  2X SPEED",
            "cta": "DOUBLE TAP TO CHOOSE THE WINNER!",
            "portrait_a": {"name": "+100 BALLS", "skin": "cyber", "col": (34, 214, 255)},
            "portrait_b": {"name": "2X SPEED", "skin": "flame", "col": (255, 86, 128)},
            "col_a": (34, 214, 255),
            "col_b": (255, 86, 128),
            "y_pos": 1350,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {win_name} WINS!",
            "sub": f"IF YOU CHOSE {win_name} — YOU WIN!",
            "badge": f"COMMENT 'I WON' IF YOU PICKED {win_name}!",
            "accent": win_col,
            "y_pos": 1275,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
        "winner_name": win_name,
    }


def render_world_split_speed(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    S = 0.25
    lb, rb = st["l_box"], st["r_box"]
    # Dual split-screen chambers + glowing surge border & top lane headers
    lc_box = (255, 224, 68) if st.get("l_surge") else (38, 195, 245)
    rx, ry, rvx, rvy, sm, rtr, r_sur = st["r_ball"]
    rc_box = (255, 224, 68) if r_sur else (255, 82, 128)
    cv2.rectangle(canvas, (int(lb[0] + ox), int(lb[2] + oy)), (int(lb[1] + ox), int(lb[3] + oy)), lc_box, 5 if st.get("l_surge") else 4)
    cv2.rectangle(canvas, (int(rb[0] + ox), int(rb[2] + oy)), (int(rb[1] + ox), int(rb[3] + oy)), rc_box, 5 if r_sur else 4)
    cv2.putText(canvas, f"+{st['l_cnt']} BALLS", (int(lb[0] + 105 + ox), int(lb[2] - 14 + oy)), cv2.FONT_HERSHEY_DUPLEX, 0.92, (82, 228, 255), 2, cv2.LINE_AA)
    cv2.putText(canvas, f"{int(round(sm))}x SPEED", (int(rb[0] + 115 + ox), int(rb[2] - 14 + oy)), cv2.FONT_HERSHEY_DUPLEX, 0.92, (255, 118, 152), 2, cv2.LINE_AA)

    # Numbered Rainbow HP Floors in both chambers!
    for fl_list in (st["l_floors"], st["r_floors"]):
        for x1, y1, x2, y2, hp, col, fl in fl_list:
            dc = tuple(min(255, int(col[k] + (255 - col[k]) * fl * 0.7)) for k in range(3))
            p1, p2 = (int(x1 + ox), int(y1 + oy)), (int(x2 + ox), int(y2 + oy))
            cv2.rectangle(canvas, p1, p2, dc, -1)
            cv2.rectangle(canvas, p1, p2, (245, 250, 255), 2)
            txt = str(max(1, int(hp)))
            (tw, th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_DUPLEX, 0.85, 2)
            cv2.putText(canvas, txt, ((p1[0] + p2[0] - tw) // 2, (p1[1] + p2[1] + th) // 2), cv2.FONT_HERSHEY_DUPLEX, 0.85, (14, 18, 32), 3, cv2.LINE_AA)
            cv2.putText(canvas, txt, ((p1[0] + p2[0] - tw) // 2, (p1[1] + p2[1] + th) // 2), cv2.FONT_HERSHEY_DUPLEX, 0.85, (255, 255, 255), 2, cv2.LINE_AA)

    # Left Swarm Balls
    for bx, by in st["l_balls"]:
        bxi, byi = int(bx + ox), int(by + oy)
        cv2.circle(glow, (int(bxi * S), int(byi * S)), 4, (34, 214, 255), -1)
        cv2.circle(canvas, (bxi, byi), 11, (34, 214, 255), -1, cv2.LINE_AA)
        cv2.circle(canvas, (bxi, byi), 5, (240, 252, 255), -1, cv2.LINE_AA)

    # Right Expressive 2x Speed Hero Ball + surge shockwaves!
    for wx_s, wy_s, r_s, _mr, life_s, cr, cg, cb in st.get("waves", []):
        sxi, syi, ri_s = int(wx_s + ox), int(wy_s + oy), max(6, int(r_s))
        cw_s = (int(cr * life_s), int(cg * life_s), int(cb * life_s))
        if 480 + ri_s <= syi <= 1510 - ri_s:
            cv2.circle(canvas, (sxi, syi), ri_s, cw_s, max(2, int(5 * life_s)), cv2.LINE_AA)
    for i in range(1, len(rtr)):
        a = (i / len(rtr)) ** 1.5
        tc_r = (255, 218, 52) if r_sur else (255, 92, 132)
        cv2.line(canvas, (int(rtr[i - 1][0] + ox), int(rtr[i - 1][1] + oy)), (int(rtr[i][0] + ox), int(rtr[i][1] + oy)), (int(tc_r[0] * a), int(tc_r[1] * a), int(tc_r[2] * a)), max(3, int(18 * a)), cv2.LINE_AA)
    if r_sur:
        cv2.circle(glow, (int((rx + ox) * S), int((ry + oy) * S)), max(6, int(44 * S)), (255, 214, 48), -1, cv2.LINE_AA)
        cv2.circle(canvas, (int(rx + ox), int(ry + oy)), 38, (255, 224, 68), 4, cv2.LINE_AA)
    draw_character_orb(
        canvas, glow, rx + ox, ry + oy, 26.0, (255, 86, 128),
        vx=rvx, vy=rvy, mood="happy" if st["winner"] == "2X SPEED" else ("rage" if (sm >= 2.2 or r_sur) else "normal"),
        skin="flame", crown=(st["winner"] == "2X SPEED"), sunglasses=(st["winner"] == "2X SPEED"),
    )

    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py + oy)
        if 0 <= sxi < W and 0 <= syi < H:
            cv2.circle(canvas, (sxi, syi), max(2, int(psz * life)), (int(cr * life), int(cg * life), int(cb * life)), -1, cv2.LINE_AA)


# =============================================================================
# WORLD 3: CRACKING PIANO SURVIVAL ("The Piano Keeps Cracking — Which Color Is Last?")
# =============================================================================
def simulate_piano_survival(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 1003,
) -> dict[str, Any]:
    """4 Expressive Character Orbs bounce across 8 glossy Piano Keys that crack & shatter until 1 survivor remains!"""
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    n_keys = 8
    box_l, box_r = 78.0, float(W - 78)
    key_w = (box_r - box_l) / n_keys
    key_y = 1230.0
    key_h = 265.0
    max_khp = 6 if is_long else 2
    keys = [
        {"i": i, "x1": box_l + i * key_w + 4, "x2": box_l + (i + 1) * key_w - 4, "hp": max_khp, "max_hp": max_khp, "alive": True, "flash": 0.0, "col": _pick_color(palette, i, n_keys)}
        for i in range(n_keys)
    ]

    specs = [
        {"name": "CYAN", "skin": "cyber", "col": (34, 214, 255)},
        {"name": "GOLD", "skin": "dog", "col": (250, 204, 28)},
        {"name": "CORAL", "skin": "cat", "col": (255, 86, 128)},
        {"name": "MINT", "skin": "star", "col": (48, 228, 152)},
    ]
    ball_r = 28.0
    racers = []
    for idx, sp in enumerate(specs):
        kx = box_l + (idx * 2 + 1) * key_w
        racers.append({
            **sp, "x": kx, "y": key_y - ball_r - 22.0 - idx * 35.0,
            "vx": float(rng.choice([-1, 1]) * rng.uniform(180, 320)),
            "vy": 260.0, "alive": True, "wince_t": 0.0, "squash": 0.0, "trail": [],
        })

    gravity = 1350.0
    max_dur = 48.0 if is_long else 6.8
    max_frames = int(round(max_dur * FPS))
    finale_end_frame = max_frames
    winner = None
    win_t = None
    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.13 if is_long else 0.085
    # Scheduled escalating key shatter timeline -> guarantees nail-biting 44-47s finale on 50s (and 5.5-6.5s on 6s)!
    shatter_schedule = [7.0, 13.5, 20.0, 26.5, 33.0, 39.2, 44.2] if is_long else [0.85, 1.65, 2.45, 3.25, 4.05, 4.75, 5.35]
    elim_unlock_times = [15.5, 29.0, 42.8] if is_long else [2.1, 3.7, 5.15]
    shake = 0.0
    sparks: list[list[float]] = []
    waves: list[list[float]] = []
    events: list[dict[str, Any]] = []
    frames: list[dict[str, Any]] = []

    sub_steps = 4
    sub_dt = DT / sub_steps

    for fi in range(max_frames):
        if fi >= finale_end_frame:
            break
        t = fi * DT
        alive_racers = [b for b in racers if b["alive"]]
        alive_keys = [k for k in keys if k["alive"]]
        eliminated_cnt = 4 - len(alive_racers)
        keys_broken = n_keys - len(alive_keys)
        can_break_key = keys_broken < len(shatter_schedule) and t >= shatter_schedule[keys_broken]
        can_elim_now = eliminated_cnt < len(elim_unlock_times) and t >= elim_unlock_times[eliminated_cnt]

        for _ in range(sub_steps):
            for b in racers:
                if not b["alive"]:
                    continue
                b["vy"] = min(1100.0, b["vy"] + gravity * sub_dt)
                # Smart survival steering: characters frantically dodge broken gaps toward remaining piano keys!
                if alive_keys and b["y"] > 960.0 and (not can_elim_now or len(alive_racers) == 1):
                    near_k = min(alive_keys, key=lambda kk: abs(((kk["x1"] + kk["x2"]) * 0.5) - b["x"]))
                    kx_tgt = (near_k["x1"] + near_k["x2"]) * 0.5
                    b["vx"] += (kx_tgt - b["x"]) * 3.8 * sub_dt
                    b["vx"] = max(-420.0, min(420.0, b["vx"]))
                b["x"] += b["vx"] * sub_dt
                b["y"] += b["vy"] * sub_dt
                if b["x"] - ball_r < box_l:
                    b["x"] = box_l + ball_r
                    b["vx"] = abs(b["vx"])
                elif b["x"] + ball_r > box_r:
                    b["x"] = box_r - ball_r
                    b["vx"] = -abs(b["vx"])

                # Check landing on an alive piano key!
                if b["vy"] > 0 and key_y - ball_r <= b["y"] <= key_y + 28.0:
                    ki = max(0, min(n_keys - 1, int((b["x"] - box_l) / key_w)))
                    k_obj = keys[ki]
                    if k_obj["alive"]:
                        b["y"] = key_y - ball_r
                        b["vy"] = -float(rng.uniform(760, 900))
                        # Bounce toward another alive key (or dramatic edge duel when only 2 keys left!)
                        if alive_keys:
                            pick_k = alive_keys[int(rng.integers(0, len(alive_keys)))]
                            kx_t = (pick_k["x1"] + pick_k["x2"]) * 0.5
                            b["vx"] = max(-380.0, min(380.0, (kx_t - b["x"]) * 1.15 + float(rng.uniform(-110, 110))))
                        else:
                            b["vx"] = float(rng.uniform(-320, 320))
                        b["squash"] = 0.25
                        b["wince_t"] = 0.12
                        k_obj["flash"] = 1.0
                        # Crack keys smoothly; only allow actual shatter once schedule unlocks (prevents premature 20s ending!)
                        if winner is None and len([kk for kk in keys if kk["alive"]]) > 1:
                            if can_break_key:
                                k_obj["hp"] -= 1
                                if k_obj["hp"] <= 0:
                                    k_obj["alive"] = False
                                    can_break_key = False
                                    shake = max(shake, 0.58)
                                    kx_m = (k_obj["x1"] + k_obj["x2"]) * 0.5
                                    waves.append([kx_m, key_y + 40.0, 20.0, 165.0, 0.78, 255, 76, 98])
                                    for _ in range(22):
                                        pa = float(rng.uniform(0, 2 * math.pi))
                                        sp = float(rng.uniform(140, 500))
                                        sc = k_obj["col"]
                                        sparks.append([kx_m, key_y + 50, math.cos(pa) * sp, math.sin(pa) * sp - 120, 0.9, float(rng.uniform(4.5, 9.0)), sc[0], sc[1], sc[2]])
                            elif k_obj["hp"] > 1 and rng.random() < 0.22:
                                # Visually pre-crack keys down to 1 HP (glowing danger state!) before snapping!
                                k_obj["hp"] -= 1
                        if t - last_note_t >= min_note_gap:
                            events.append({"t": t, "kind": "bounce", "ring": ki, "x": b["x"], "y": key_y, "note": notes[note_idx % len(notes)], "beat_accent": (note_idx % 4 == 0), "finale": False})
                            note_idx += 1
                            last_note_t = t

                # Eliminated if falling past shattered piano keys! (Rescue-bounce if before next scheduled elim window!)
                if b["y"] > 1520.0 and winner is None:
                    if not can_elim_now and alive_keys:
                        # Dramatic last-millisecond ledge save back onto surviving piano key!
                        safe_k = alive_keys[0]
                        b["y"] = key_y - ball_r - 10.0
                        b["vy"] = -860.0
                        b["vx"] = (((safe_k["x1"] + safe_k["x2"]) * 0.5) - b["x"]) * 1.4
                        b["wince_t"] = 0.25
                    else:
                        b["alive"] = False
                        can_elim_now = False
                        shake = max(shake, 0.65)
                        waves.append([b["x"], 1490.0, 20.0, 155.0, 0.80, b["col"][0], b["col"][1], b["col"][2]])
                        alive_now = [r_b for r_b in racers if r_b["alive"]]
                        if len(alive_now) == 1:
                            winner = alive_now[0]
                            win_t = t
                            shake = 1.0
                            finale_end_frame = min(max_frames, fi + int(round((2.2 if is_long else 1.2) * FPS)))
                            events.append({"t": t, "kind": "shatter", "ring": 7, "x": winner["x"], "y": winner["y"], "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": True})
                            note_idx += 1
                            for k_s in range(85):
                                pa = float(rng.uniform(0, 2 * math.pi))
                                sp = float(rng.uniform(180, 740))
                                pc = palette[k_s % len(palette)]
                                sparks.append([winner["x"], winner["y"], math.cos(pa) * sp, math.sin(pa) * sp - 140, 1.0, float(rng.uniform(4.5, 9.0)), pc[0], pc[1], pc[2]])

            # Lively mid-air bumping between survivors fighting for shrinking piano real estate!
            alive_list = [r_b for r_b in racers if r_b["alive"]]
            for i_a in range(len(alive_list)):
                for j_a in range(i_a + 1, len(alive_list)):
                    ba, bb_r = alive_list[i_a], alive_list[j_a]
                    dx, dy = bb_r["x"] - ba["x"], bb_r["y"] - ba["y"]
                    d_ab = math.hypot(dx, dy)
                    if 0.01 < d_ab < ball_r * 2.0:
                        nx, ny = dx / d_ab, dy / d_ab
                        ov = (ball_r * 2.0 - d_ab) * 0.52
                        ba["x"] -= nx * ov
                        bb_r["x"] += nx * ov
                        ba["vx"] -= nx * 240.0
                        bb_r["vx"] += nx * 240.0
                        ba["squash"] = 0.22
                        bb_r["squash"] = 0.22

        # Force dramatic final-key elimination if >1 survivor remains near end of 50s/6s
        if winner is None and t >= (44.8 if is_long else 5.45):
            alive_now = [r_b for r_b in racers if r_b["alive"]]
            winner = alive_now[seed % len(alive_now)] if alive_now else racers[0]
            for r_b in racers:
                if r_b is not winner:
                    r_b["alive"] = False
            win_t = t
            shake = 1.0
            finale_end_frame = min(max_frames, fi + int(round((2.2 if is_long else 1.2) * FPS)))
            events.append({"t": t, "kind": "shatter", "ring": 7, "x": winner["x"], "y": winner["y"], "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": True})
            note_idx += 1

        for b in racers:
            if b["alive"]:
                b["trail"].append((b["x"], b["y"]))
                if len(b["trail"]) > 14:
                    b["trail"].pop(0)
            b["wince_t"] = max(0.0, b["wince_t"] - DT)
            b["squash"] = max(0.0, b["squash"] - DT * 2.5)
        for k_obj in keys:
            k_obj["flash"] = max(0.0, k_obj["flash"] - DT * 6.0)
        shake = max(0.0, shake - DT * 4.5)
        sparks = _update_sparks(sparks, DT)
        new_wv = []
        for wv in waves:
            wv[2] += (wv[3] - wv[2]) * min(1.0, DT * 7.2)
            wv[4] -= DT * 1.55
            if wv[4] > 0:
                new_wv.append(wv)
        waves = new_wv

        done = winner is not None
        alive_cnt = sum(1 for r_b in racers if r_b["alive"])
        keys_left = sum(1 for kk in keys if kk["alive"])
        b_snaps = []
        for b in racers:
            if not b["alive"]:
                continue
            is_w = (winner is b)
            mood = "happy" if is_w else ("hit" if b["wince_t"] > 0 else ("rage" if keys_left <= 3 else "normal"))
            b_snaps.append((b["x"], b["y"], ball_r, b["col"], b["vx"], b["vy"], b["skin"], mood, b["squash"], is_w, is_w, list(b["trail"])))

        frames.append({
            "keys": [(k["x1"], k["x2"], key_y, key_h, k["hp"], k["max_hp"], k["col"], k["flash"]) for k in keys if k["alive"]],
            "balls": b_snaps,
            "waves": [w.copy() for w in waves],
            "t": t,
            "sparks": [s.copy() for s in sparks],
            "shake": shake,
            "done": done,
            "t_since_done": (t - win_t) if (done and win_t is not None) else -1.0,
            "progress_num": 7 if done else min(6, int(((4 - alive_cnt) / 3.0) * 7)),
            "progress_den": 7,
            "hud_text": f"{winner['name']} IS THE LAST SURVIVOR!" if done else f"SURVIVORS: {alive_cnt}/4   |   KEYS LEFT: {keys_left}/8",
            "hud_urgency": "gold" if done else ("red" if alive_cnt <= 2 else "normal"),
        })

    win_name = winner["name"] if winner else "CYAN"
    win_col = winner["col"] if winner else (34, 214, 255)
    dur_actual = len(frames) / FPS
    print(f"  [World piano_survival] WINNER={win_name}, dur={dur_actual:.2f}s, notes={note_idx}")
    return {
        "mode": "piano_survival",
        "world_renderer": "piano_survival",
        "bg_style": "deep_starfield",
        "show_eq": False,
        "duration": dur_actual,
        "subtitle_active": "CRACKING PIANO  •  4 COLORS SURVIVAL",
        "subtitle_done": f"SONG: {song['short_label']}",
        "headline": "PIANO KEYS CRACKING — WHO SURVIVES?",
        "headline_done": f"{win_name} SURVIVED LAST!",
        "cta_done": f"COMMENT '{win_name}' IF YOUR COLOR WON!",
        "quiz_popup": {
            "pause_badge": "PAUSED  •  WHO SURVIVES LAST?",
            "header": "WHO SURVIVES LAST?  CYAN • GOLD • CORAL • MINT",
            "cta": "DOUBLE TAP TO CHOOSE THE WINNER!",
            "portrait_a": {"name": "CYAN", "skin": "cyber", "col": (34, 214, 255)},
            "portrait_b": {"name": "CORAL", "skin": "cat", "col": (255, 86, 128)},
            "col_a": (34, 214, 255),
            "col_b": (255, 86, 128),
            "y_pos": 1365,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {win_name} WINS!",
            "sub": f"IF YOU CHOSE {win_name} — YOU WIN!",
            "badge": f"COMMENT 'I WON' IF YOU PICKED {win_name}!",
            "accent": win_col,
            "y_pos": 1275,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
        "winner_name": win_name,
    }


def render_world_piano_survival(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    S = 0.25
    # Glossy white/colored Piano Keys with crimson danger pulse & jagged cracks when nearing break!
    t_now = st.get("t", 0.0)
    for x1, x2, ky, kh, hp, mhp, col, fl in st["keys"]:
        p1, p2 = (int(x1 + ox), int(ky + oy)), (int(x2 + ox), int(ky + kh + oy))
        danger = (hp <= 1) and (not st["done"])
        pulse_r = 0.5 + 0.5 * math.sin(t_now * 16.0) if danger else 0.0
        base = (255, int(195 - 55 * pulse_r), int(195 - 55 * pulse_r)) if danger else ((242, 246, 255) if fl < 0.15 else tuple(min(255, int(col[k] * 0.7 + 75)) for k in range(3)))
        cv2.rectangle(canvas, p1, p2, base, -1)
        cv2.rectangle(canvas, (p1[0], p2[1] - 32), p2, (245, 52, 72) if danger else col, -1)
        cv2.rectangle(canvas, p1, p2, (255, 72, 88) if danger else (28, 36, 56), 4 if danger else 3)
        dmg_ratio = 1.0 - (hp / max(1, mhp))
        if dmg_ratio > 0.15:
            mx = (p1[0] + p2[0]) // 2
            pts = [(mx, p1[1]), (mx - 14, p1[1] + 55), (mx + 12, p1[1] + 115)]
            if dmg_ratio > 0.55:
                pts.extend([(mx - 16, p1[1] + 175), (mx + 10, p2[1] - 35)])
            for i in range(1, len(pts)):
                cv2.line(canvas, pts[i - 1], pts[i], (220, 32, 62), 4, cv2.LINE_AA)
        if fl > 0.2 or danger:
            cv2.rectangle(glow, (int(p1[0] * S), int(p1[1] * S)), (int(p2[0] * S), int(p2[1] * S)), (255, 68, 86) if danger else col, -1)

    for wx_s, wy_s, r_s, _mr, life_s, cr, cg, cb in st.get("waves", []):
        sxi, syi, ri_s = int(wx_s + ox), int(wy_s + oy), max(6, int(r_s))
        cv2.circle(canvas, (sxi, syi), ri_s, (int(cr * life_s), int(cg * life_s), int(cb * life_s)), max(2, int(5 * life_s)), cv2.LINE_AA)

    for bx, by, br, bcol, bvx, bvy, bskin, bmood, bsq, bcrown, bshades, tr in st["balls"]:
        for i in range(1, len(tr)):
            a = (i / len(tr)) ** 1.5
            cv2.line(canvas, (int(tr[i - 1][0] + ox), int(tr[i - 1][1] + oy)), (int(tr[i][0] + ox), int(tr[i][1] + oy)), tuple(int(bcol[k] * a * 0.75) for k in range(3)), max(2, int(14 * a)), cv2.LINE_AA)
        draw_character_orb(canvas, glow, bx + ox, by + oy, br, bcol, vx=bvx, vy=bvy, mood=bmood, skin=bskin, squash=bsq, crown=bcrown, sunglasses=bshades)

    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py + oy)
        if 0 <= sxi < W and 0 <= syi < H:
            cv2.rectangle(canvas, (sxi - 4, syi - 4), (sxi + 4, syi + 4), (int(cr * life), int(cg * life), int(cb * life)), -1)


# =============================================================================
# WORLD 4: RED vs BLUE — NO ROOM LEFT (LASER TERRITORY SEALING ARENA!)
# =============================================================================
def simulate_red_vs_blue_territory(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 1004,
) -> dict[str, Any]:
    """2 Expressive Orbs (RED vs BLUE) fire persistent laser rays from their home pole on every bounce until NO ROOM LEFT!"""
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    arena_r = 435.0
    ball_r = 25.0
    target_dur = 45.0 if is_long else 5.2
    end_pad = 2.2 if is_long else 1.1
    total_frames = int(round((target_dur + end_pad) * FPS))

    racers = [
        {"name": "RED", "skin": "flame", "col": (255, 62, 78), "pole": (CX - arena_r, float(CY)), "x": CX - 120.0, "y": CY - 80.0, "vx": 920.0, "vy": 780.0, "rays": [], "wince": 0.0, "hyper_t": 0.0},
        {"name": "BLUE", "skin": "frost", "col": (38, 178, 255), "pole": (CX + arena_r, float(CY)), "x": CX + 120.0, "y": CY + 80.0, "vx": -890.0, "vy": -810.0, "rays": [], "wince": 0.0, "hyper_t": 0.0},
    ]
    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.12 if is_long else 0.08
    done = False
    shake = 0.0
    final_win_idx = seed % 2
    hyper_idx = 1 - final_win_idx
    next_wave_t = 4.2 if is_long else 1.25
    late_twist_done = False
    sparks: list[list[float]] = []
    waves: list[list[float]] = []
    events: list[dict[str, Any]] = []
    frames: list[dict[str, Any]] = []

    events.append({"t": 0.0, "kind": "bounce", "ring": 0, "x": float(CX), "y": float(CY), "note": notes[0], "beat_accent": True, "finale": False})
    note_idx = 1
    last_note_t = 0.0

    for fi in range(total_frames):
        t = fi * DT
        prog = min(1.0, t / max(1.0, target_dur))
        if not done and t >= target_dur:
            done = True
            shake = 0.95
            events.append({"t": t, "kind": "shatter", "ring": 7, "x": float(CX), "y": float(CY), "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": True})
            note_idx += 1

        # Alternating Hyper-Fire Momentum Waves -> guarantees 5-8 thrilling lead swaps + razor-close late comeback!
        if not done:
            r_now, b_now = len(racers[0]["rays"]), len(racers[1]["rays"])
            # Auto-cut hyper early once surging orb pulls cleanly ahead so control trades rapidly back & forth!
            lead_cap = 7 if is_long else 3
            if racers[0]["hyper_t"] > 0 and (r_now - b_now) >= lead_cap and prog < 0.85:
                racers[0]["hyper_t"] = 0.0
            if racers[1]["hyper_t"] > 0 and (b_now - r_now) >= lead_cap and prog < 0.85:
                racers[1]["hyper_t"] = 0.0

            if (not late_twist_done) and prog >= 0.78:
                late_twist_done = True
                trail_i = 0 if r_now <= b_now else 1
                hyper_idx = trail_i
                racers[1 - trail_i]["hyper_t"] = 0.0
                racers[trail_i]["hyper_t"] = 5.5 if is_long else 1.25
                shake = 0.72
                tc_h = racers[trail_i]["col"]
                waves.append([racers[trail_i]["x"], racers[trail_i]["y"], 24.0, 230.0, 0.95, 255, 218, 48])
                waves.append([racers[trail_i]["x"], racers[trail_i]["y"], 16.0, 165.0, 0.80, tc_h[0], tc_h[1], tc_h[2]])
            elif (not late_twist_done) and t >= next_wave_t:
                next_wave_t = t + (float(rng.uniform(3.6, 4.6)) if is_long else float(rng.uniform(0.95, 1.15)))
                hyper_idx = 0 if r_now <= b_now else 1
                racers[1 - hyper_idx]["hyper_t"] = 0.0
                racers[hyper_idx]["hyper_t"] = 3.4 if is_long else 1.05
                tc_h = racers[hyper_idx]["col"]
                waves.append([racers[hyper_idx]["x"], racers[hyper_idx]["y"], 22.0, 155.0, 0.65, tc_h[0], tc_h[1], tc_h[2]])

            for idx, b in enumerate(racers):
                is_hyper = b["hyper_t"] > 0.0
                b["x"] += b["vx"] * DT
                b["y"] += b["vy"] * DT
                dx, dy = b["x"] - CX, b["y"] - CY
                d = math.hypot(dx, dy)
                if d + ball_r >= arena_r:
                    nx, ny = dx / max(1e-5, d), dy / max(1e-5, d)
                    b["x"] = CX + nx * (arena_r - ball_r - 1.0)
                    b["y"] = CY + ny * (arena_r - ball_r - 1.0)
                    dot = b["vx"] * nx + b["vy"] * ny
                    b["vx"] = b["vx"] - 2.0 * dot * nx + float(rng.uniform(-90, 90))
                    b["vy"] = b["vy"] - 2.0 * dot * ny + float(rng.uniform(-90, 90))
                    spd = math.hypot(b["vx"], b["vy"])
                    base_s = 1620.0 if is_long else 2100.0
                    tgt = base_s * (1.36 if is_hyper else 0.90)
                    if spd > 1e-3:
                        b["vx"] *= tgt / spd
                        b["vy"] *= tgt / spd
                    hit_pt = (CX + nx * arena_r, CY + ny * arena_r)
                    b["rays"].append((b["pole"][0], b["pole"][1], hit_pt[0], hit_pt[1]))
                    if is_hyper:
                        ang_h = math.atan2(ny, nx) + float(rng.choice([-0.14, 0.14]))
                        b["rays"].append((b["pole"][0], b["pole"][1], CX + math.cos(ang_h) * arena_r, CY + math.sin(ang_h) * arena_r))
                    b["wince"] = 0.14
                    if t - last_note_t >= min_note_gap:
                        events.append({"t": t, "kind": "bounce", "ring": idx, "x": hit_pt[0], "y": hit_pt[1], "note": notes[note_idx % len(notes)], "beat_accent": (note_idx % 4 == 0), "finale": False})
                        note_idx += 1
                        last_note_t = t
                    if len(sparks) < 160:
                        for _ in range(5):
                            pa = math.atan2(-ny, -nx) + float(rng.uniform(-0.8, 0.8))
                            sp = float(rng.uniform(160, 420))
                            sparks.append([hit_pt[0], hit_pt[1], math.cos(pa) * sp, math.sin(pa) * sp, 0.65, 4.0, b["col"][0], b["col"][1], b["col"][2]])

        r_cnt, b_cnt = len(racers[0]["rays"]), len(racers[1]["rays"])
        if done and r_cnt == b_cnt:
            racers[seed % 2]["rays"].append((racers[seed % 2]["pole"][0], racers[seed % 2]["pole"][1], float(CX), CY - arena_r))
            r_cnt, b_cnt = len(racers[0]["rays"]), len(racers[1]["rays"])
        win_idx = 0 if r_cnt >= b_cnt else 1
        win_name = racers[win_idx]["name"]
        for b in racers:
            b["wince"] = max(0.0, b["wince"] - DT)
            b["hyper_t"] = max(0.0, b["hyper_t"] - DT)
        shake = max(0.0, shake - DT * 4.5)
        sparks = _update_sparks(sparks, DT)
        new_wv = []
        for wv in waves:
            wv[2] += (wv[3] - wv[2]) * min(1.0, DT * 7.2)
            wv[4] -= DT * 1.55
            if wv[4] > 0:
                new_wv.append(wv)
        waves = new_wv

        frames.append({
            "arena_r": arena_r,
            "red_rays": list(racers[0]["rays"]),
            "blue_rays": list(racers[1]["rays"]),
            "r_cnt": r_cnt, "b_cnt": b_cnt,
            "waves": [w.copy() for w in waves],
            "balls": [
                (b["x"], b["y"], ball_r, b["col"], b["vx"], b["vy"], b["skin"], "happy" if (done and i == win_idx) else ("hit" if b["wince"] > 0 else ("rage" if b["hyper_t"] > 0 else "normal")), (done and i == win_idx) or ((not done) and i == win_idx), b["hyper_t"] > 0)
                for i, b in enumerate(racers)
            ],
            "sparks": [s.copy() for s in sparks],
            "shake": shake,
            "done": done,
            "t_since_done": (t - target_dur) if done else -1.0,
            "progress_num": 7 if done else min(6, int((t / target_dur) * 7)),
            "progress_den": 7,
            "hud_text": f"{win_name} WINS ({max(r_cnt, b_cnt)} vs {min(r_cnt, b_cnt)})!" if done else f"RED RAYS: {r_cnt:03d}   VS   BLUE RAYS: {b_cnt:03d}",
            "hud_urgency": "gold" if done else ("red" if t >= target_dur - 5.0 else "normal"),
        })

    win_idx = 0 if len(racers[0]["rays"]) >= len(racers[1]["rays"]) else 1
    win_name = racers[win_idx]["name"]
    win_col = racers[win_idx]["col"]
    dur_actual = len(frames) / FPS
    print(f"  [World red_vs_blue_territory] WINNER={win_name} ({len(racers[0]['rays'])} vs {len(racers[1]['rays'])}), dur={dur_actual:.2f}s")
    return {
        "mode": "red_vs_blue_territory",
        "world_renderer": "red_blue",
        "bg_style": "pitch_oled",
        "show_eq": False,
        "duration": dur_actual,
        "subtitle_active": "NO ROOM LEFT  •  RED VS BLUE",
        "subtitle_done": f"SONG: {song['short_label']}",
        "headline": "RED VS BLUE — NO ROOM LEFT!",
        "headline_done": f"{win_name} CLAIMS THE ARENA!",
        "cta_done": f"COMMENT '{win_name}' IF YOUR SIDE WON!",
        "quiz_popup": {
            "pause_badge": "PAUSED  •  CHOOSE YOUR COLOR!",
            "header": "PICK YOUR WINNER:  RED  VS  BLUE",
            "cta": "DOUBLE TAP TO CHOOSE THE WINNER!",
            "portrait_a": {"name": "RED", "skin": "flame", "col": (255, 62, 78)},
            "portrait_b": {"name": "BLUE", "skin": "frost", "col": (38, 178, 255)},
            "col_a": (255, 62, 78),
            "col_b": (38, 178, 255),
            "y_pos": 1390,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {win_name} WINS!",
            "sub": f"IF YOU CHOSE {win_name} — YOU WIN!",
            "badge": f"COMMENT 'I WON' IF YOU PICKED {win_name}!",
            "accent": win_col,
            "y_pos": 1290,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
        "winner_name": win_name,
    }


def render_world_red_blue(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    S = 0.25
    ar = int(st["arena_r"])
    for rays, col in ((st["red_rays"], (255, 58, 76)), (st["blue_rays"], (38, 178, 255))):
        for x1, y1, x2, y2 in rays:
            cv2.line(canvas, (int(x1 + ox), int(y1 + oy)), (int(x2 + ox), int(y2 + oy)), (int(col[0] * 0.72), int(col[1] * 0.72), int(col[2] * 0.72)), 2, cv2.LINE_AA)
        for x1, y1, x2, y2 in rays[-6:]:
            cv2.line(glow, (int((x1 + ox) * S), int((y1 + oy) * S)), (int((x2 + ox) * S), int((y2 + oy) * S)), col, 1, cv2.LINE_AA)
    cv2.circle(canvas, (CX + ox, CY + oy), ar, (235, 242, 255), 6, cv2.LINE_AA)
    for wx_s, wy_s, r_s, _mr, life_s, cr, cg, cb in st.get("waves", []):
        sxi, syi, ri_s = int(wx_s + ox), int(wy_s + oy), max(6, int(r_s))
        cw_s = (int(cr * life_s), int(cg * life_s), int(cb * life_s))
        cv2.circle(glow, (int(sxi * S), int(syi * S)), max(4, int(ri_s * S)), cw_s, 2, cv2.LINE_AA)
        cv2.circle(canvas, (sxi, syi), ri_s, cw_s, max(2, int(6 * life_s)), cv2.LINE_AA)
    for bx, by, br, bcol, bvx, bvy, bskin, bmood, is_w, is_hy in st["balls"]:
        if is_hy:
            cv2.circle(glow, (int((bx + ox) * S), int((by + oy) * S)), max(6, int((br + 18) * S)), (255, 214, 48), -1, cv2.LINE_AA)
            cv2.circle(canvas, (int(bx + ox), int(by + oy)), int(br + 12), (255, 224, 68), 4, cv2.LINE_AA)
        draw_character_orb(canvas, glow, bx + ox, by + oy, br, bcol, vx=bvx, vy=bvy, mood=bmood, skin=bskin, crown=is_w, sunglasses=(st["done"] and is_w))

    # Live Red vs Blue Tug-of-War Score Bar directly below the circular arena!
    rc, bc = st.get("r_cnt", len(st["red_rays"])), st.get("b_cnt", len(st["blue_rays"]))
    tot = max(1, rc + bc)
    bl_t, br_t = 96 + ox, W - 96 + ox
    by1, by2 = 1488 + oy, 1534 + oy
    mid_x = int(bl_t + (br_t - bl_t) * (rc / tot))
    cv2.rectangle(canvas, (bl_t, by1), (mid_x, by2), (255, 58, 76), -1)
    cv2.rectangle(canvas, (mid_x, by1), (br_t, by2), (38, 178, 255), -1)
    cv2.rectangle(canvas, (bl_t, by1), (br_t, by2), (245, 248, 255), 3)
    cv2.putText(canvas, f"RED {rc}", (bl_t + 18, by2 - 11), cv2.FONT_HERSHEY_DUPLEX, 0.88, (255, 255, 255), 2, cv2.LINE_AA)
    b_lbl = f"BLUE {bc}"
    (tw_b, _), _ = cv2.getTextSize(b_lbl, cv2.FONT_HERSHEY_DUPLEX, 0.88, 2)
    cv2.putText(canvas, b_lbl, (br_t - tw_b - 18, by2 - 11), cv2.FONT_HERSHEY_DUPLEX, 0.88, (12, 24, 42), 2, cv2.LINE_AA)
    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py + oy)
        if 0 <= sxi < W and 0 <= syi < H:
            cv2.circle(canvas, (sxi, syi), max(2, int(psz * life)), (int(cr * life), int(cg * life), int(cb * life)), -1, cv2.LINE_AA)


# =============================================================================
# WORLD 5: HEAVY DROP vs 15 GLASS FLOORS ("Can 15 Glass Floors Save Seed?")
# =============================================================================
def simulate_glass_floors_drop(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 1005,
) -> dict[str, Any]:
    """Villain drops progressively heavier giant neon spheres (10kg -> 2400kg) smashing 15 Rainbow Glass Floors
    protecting little trembling mascot SEED at the bottom!"""
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    n_floors = 15 if is_long else 7
    weights = [10, 25, 60, 120, 250, 500, 900, 1400, 2000, 2400] if is_long else [50, 250, 800, 2400]
    n_tries = len(weights)
    seed_survives = (seed % 2 == 0)

    box_l, box_r = 128.0, float(W - 128)
    floor_bot = 1435.0
    floor_step = 42.0 if is_long else 76.0
    floors = [
        {"y": floor_bot - (n_floors - 1 - i) * floor_step, "col": _pick_color(palette, i % len(palette), len(palette)), "alive": True, "flash": 0.0}
        for i in range(n_floors)
    ]

    # Distribute total floor breaks smoothly across all drops!
    target_breaks = (n_floors - 1) if seed_survives else n_floors
    breaks_per_try = [0] * n_tries
    rem_b = target_breaks
    for ti in range(n_tries):
        if ti == n_tries - 1:
            breaks_per_try[ti] = rem_b
        else:
            share = max(1, int(round(rem_b / max(1, n_tries - ti))))
            share = min(rem_b, share)
            breaks_per_try[ti] = share
            rem_b -= share

    try_dur = (43.5 / n_tries) if is_long else (5.0 / n_tries)
    end_pad = 2.4 if is_long else 1.25
    total_dur = n_tries * try_dur + end_pad
    total_frames = int(round(total_dur * FPS))

    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.11 if is_long else 0.075
    next_cadence_t = 0.0
    cadence_dt = 0.27 if is_long else 0.18
    sparks: list[list[float]] = []
    events: list[dict[str, Any]] = []
    frames: list[dict[str, Any]] = []
    shake = 0.0
    broken_so_far = 0
    done = False
    done_t = None

    for fi in range(total_frames):
        t = fi * DT
        # Continuous suspense melody groove during heavy drops (zero silent gaps!)
        if (not done) and t >= next_cadence_t and t - last_note_t >= cadence_dt * 0.7:
            events.append({"t": t, "kind": "bounce", "ring": note_idx % 8, "x": float(CX), "y": float(CY), "note": notes[note_idx % len(notes)], "beat_accent": (note_idx % 4 == 0), "finale": False})
            note_idx += 1
            last_note_t = t
            next_cadence_t = t + cadence_dt
        ti = min(n_tries - 1, int(t / try_dur))
        local_t = t - ti * try_dur
        u = min(1.0, local_t / try_dur)

        # Ball size & weight grow visibly on every try!
        w_kg = weights[ti]
        b_rad = 34.0 + (ti / max(1, n_tries - 1)) * 74.0
        b_col = _pick_color(palette, (ti * 2) % len(palette), len(palette))
        drop_start_y = 540.0

        # Active floor level before this try
        first_alive = next((idx for idx, fl in enumerate(floors) if fl["alive"]), n_floors)
        # How many floors this drop should smash through before bouncing up
        try_target_break_total = sum(breaks_per_try[: ti + 1])
        stop_idx = min(n_floors - 1, try_target_break_total)
        impact_y = (floors[stop_idx]["y"] - b_rad) if stop_idx < n_floors else (floor_bot + 30.0 - b_rad)

        if t < n_tries * try_dur:
            # Final 2400kg drop adds nail-biting 0.28s suspense hesitation strain right on the last rainbow glass floor!
            is_final_drop = (ti == n_tries - 1)
            if is_final_drop and 0.54 <= u <= 0.72:
                # Trembling strain right on the final glass pane before either rescue-bounce or shatter!
                by = impact_y + math.sin(t * 75.0) * 5.0
                shake = max(shake, 0.42)
                if len(sparks) < 190 and fi % 2 == 0:
                    sparks.append([float(CX + rng.uniform(-70, 70)), impact_y + b_rad, float(rng.uniform(-340, 340)), -float(rng.uniform(80, 220)), 0.55, 5.0, 255, 224, 68])
            elif u < (0.54 if is_final_drop else 0.62):
                f_u = (u / (0.54 if is_final_drop else 0.62)) ** 2.0
                by = drop_start_y + (impact_y - drop_start_y) * f_u
            else:
                b_u = (u - (0.72 if is_final_drop else 0.62)) / (0.28 if is_final_drop else 0.38)
                by = impact_y - math.sin(b_u * math.pi) * (210.0 if (is_final_drop and seed_survives) else 145.0)
            bx = float(CX)

            # Break floors dynamically as ball passes their Y!
            while broken_so_far < try_target_break_total and broken_so_far < n_floors:
                fl_obj = floors[broken_so_far]
                if by + b_rad >= fl_obj["y"]:
                    fl_obj["alive"] = False
                    broken_so_far += 1
                    shake = max(shake, 0.55)
                    is_last_b = (broken_so_far >= target_breaks and ti == n_tries - 1)
                    if t - last_note_t >= min_note_gap or is_last_b:
                        events.append({"t": t, "kind": "shatter", "ring": broken_so_far % 8, "x": float(CX), "y": fl_obj["y"], "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": False})
                        note_idx += 1
                        last_note_t = t
                    for _ in range(18):
                        pa = float(rng.uniform(0, 2 * math.pi))
                        sp = float(rng.uniform(160, 520))
                        sc = fl_obj["col"]
                        sparks.append([float(rng.uniform(box_l + 40, box_r - 40)), fl_obj["y"], math.cos(pa) * sp, math.sin(pa) * sp - 90, 0.85, float(rng.uniform(4.5, 9.0)), sc[0], sc[1], sc[2]])
                else:
                    break
            # Bounce melody note at peak impact on surviving floor
            if 0.60 <= u <= 0.64 and t - last_note_t >= min_note_gap:
                events.append({"t": t, "kind": "bounce", "ring": ti % 8, "x": float(CX), "y": impact_y, "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": False})
                note_idx += 1
                last_note_t = t
                if stop_idx < n_floors and floors[stop_idx]["alive"]:
                    floors[stop_idx]["flash"] = 1.0
        else:
            bx, by = float(CX), impact_y - 30.0
            if not done:
                done = True
                done_t = t
                shake = 1.0
                events.append({"t": t, "kind": "shatter", "ring": 7, "x": float(CX), "y": floor_bot, "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": True})
                note_idx += 1
                for k_s in range(90):
                    pa = float(rng.uniform(0, 2 * math.pi))
                    sp = float(rng.uniform(180, 740))
                    pc = palette[k_s % len(palette)]
                    sparks.append([float(CX), floor_bot + 40, math.cos(pa) * sp, math.sin(pa) * sp - 140, 1.0, float(rng.uniform(4.5, 9.5)), pc[0], pc[1], pc[2]])

        for fl in floors:
            fl["flash"] = max(0.0, fl["flash"] - DT * 6.0)
        shake = max(0.0, shake - DT * 4.5)
        sparks = _update_sparks(sparks, DT)

        floors_left = sum(1 for fl in floors if fl["alive"])
        seed_mood = "happy" if (done and seed_survives) else ("hit" if (done and not seed_survives) else ("rage" if floors_left <= 4 else "normal"))
        frames.append({
            "box": (box_l, box_r, 455.0, 1555.0),
            "floors": [(fl["y"], fl["col"], fl["flash"]) for fl in floors if fl["alive"]],
            "ball": (bx, by, b_rad, b_col, w_kg, ti == n_tries - 1),
            "seed_alive": seed_survives or not done,
            "seed_mood": seed_mood,
            "seed_panic": (floors_left <= 4) and (not done),
            "t": t,
            "sparks": [s.copy() for s in sparks],
            "shake": shake,
            "done": done,
            "t_since_done": (t - done_t) if (done and done_t is not None) else -1.0,
            "progress_num": 7 if done else min(6, int((ti / max(1, n_tries)) * 7)),
            "progress_den": 7,
            "hud_text": ("SEED SURVIVED WITH 1 FLOOR LEFT!" if seed_survives else "2,400 KG SMASHED ALL FLOORS!") if done else f"DROP {ti+1:02d}/{n_tries} ({w_kg} KG)   |   FLOORS: {floors_left:02d}",
            "hud_urgency": "gold" if done else ("red" if floors_left <= 4 else "normal"),
        })

    win_name = "SEED SURVIVED" if seed_survives else "2400KG BALL"
    win_col = (52, 224, 148) if seed_survives else (255, 86, 118)
    dur_actual = len(frames) / FPS
    print(f"  [World glass_floors_drop] OUTCOME={win_name}, dur={dur_actual:.2f}s, notes={note_idx}")
    return {
        "mode": "glass_floors_drop",
        "world_renderer": "glass_drop",
        "bg_style": "arcade_cabinet",
        "show_eq": False,
        "duration": dur_actual,
        "subtitle_active": f"HEAVY DROP  •  CAN {n_floors} FLOORS SAVE SEED?",
        "subtitle_done": f"SONG: {song['short_label']}",
        "headline": f"CAN {n_floors} GLASS FLOORS SAVE SEED?",
        "headline_done": "SEED SURVIVED BY 1 FLOOR!" if seed_survives else "ALL GLASS FLOORS SHATTERED!",
        "cta_done": "DID SEED SURVIVE YOUR GUESS? COMMENT!",
        "quiz_popup": {
            "pause_badge": "PAUSED  •  WILL SEED SURVIVE?",
            "header": f"WILL SEED SURVIVE {weights[-1]} KG?  YES  VS  NO",
            "cta": "DOUBLE TAP TO LOCK YOUR GUESS!",
            "portrait_a": {"name": "SEED", "skin": "cat", "col": (52, 224, 148)},
            "portrait_b": {"name": f"{weights[-1]}KG", "skin": "horns", "col": (255, 86, 118)},
            "col_a": (52, 224, 148),
            "col_b": (255, 86, 118),
            "y_pos": 1350,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {win_name}!",
            "sub": f"IF YOU GUESSED {'YES' if seed_survives else 'NO'} — YOU WIN!",
            "badge": "COMMENT 'I WON' IF YOU CALLED IT!",
            "accent": win_col,
            "y_pos": 1270,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
        "winner_name": win_name,
    }


def render_world_glass_drop(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    S = 0.25
    bl, br, bt, bb = [int(v) for v in st["box"]]
    cv2.rectangle(canvas, (bl + ox, bt + oy), (br + ox, bb + oy), (88, 128, 205), 4)

    # Mischievous Villain Dropper perched at top!
    draw_character_orb(canvas, glow, float(CX + ox), float(bt + 36 + oy), 26.0, (255, 76, 98), vx=0, vy=200, mood="rage", skin="horns")

    # Cute Mascot SEED trembling with animated panic sweat-drops when <= 4 floors remain!
    t_now = st.get("t", 0.0)
    if st["seed_alive"]:
        sh_x = math.sin(t_now * 48.0) * 6.0 if st.get("seed_panic") else 0.0
        sx_seed, sy_seed = float(CX + ox + sh_x), float(bb - 44 + oy)
        if st["done"] and st["seed_mood"] == "happy":
            cv2.circle(glow, (int(sx_seed * S), int(sy_seed * S)), max(8, int(68 * S)), (52, 238, 152), -1, cv2.LINE_AA)
            cv2.circle(canvas, (int(sx_seed), int(sy_seed)), 54, (52, 238, 152), 4, cv2.LINE_AA)
        draw_character_orb(
            canvas, glow, sx_seed, sy_seed, 32.0, (52, 224, 148),
            vx=0, vy=-200, mood=st["seed_mood"], skin="cat",
            crown=(st["done"] and st["seed_mood"] == "happy"), sunglasses=(st["done"] and st["seed_mood"] == "happy"),
        )
        if st.get("seed_panic"):
            for side_sw in (-1, 1):
                sw_ph = (t_now * 3.0 + (0.0 if side_sw < 0 else 0.5)) % 1.0
                swx = int(sx_seed + side_sw * (36 + sw_ph * 20))
                swy = int(sy_seed - 22 + sw_ph * 26)
                cv2.circle(canvas, (swx, swy), 5, (72, 212, 255), -1, cv2.LINE_AA)

    # Stacked Rainbow Crystal Glass Floors
    for fy, col, fl in st["floors"]:
        fyi = int(fy + oy)
        dc = tuple(min(255, int(col[k] + (255 - col[k]) * fl * 0.7)) for k in range(3))
        cv2.rectangle(glow, (int((bl + 12 + ox) * S), int(fyi * S)), (int((br - 12 + ox) * S), int((fyi + 16) * S)), tuple(int(v * 0.5) for v in dc), -1)
        cv2.rectangle(canvas, (bl + 12 + ox, fyi), (br - 12 + ox, fyi + 18), dc, -1)
        cv2.line(canvas, (bl + 16 + ox, fyi + 3), (br - 16 + ox, fyi + 3), (255, 255, 255), 3)

    # Giant Heavy Falling Sphere with crimson danger aura on the 2400kg boss drop!
    bx, by, brad, bcol, w_kg, is_boss = st["ball"]
    bxi, byi, ri = int(bx + ox), int(by + oy), int(brad)
    if is_boss and not st["done"]:
        cv2.circle(glow, (int(bxi * S), int(byi * S)), max(8, int((ri + 26) * S)), (255, 58, 76), -1, cv2.LINE_AA)
        cv2.circle(canvas, (bxi, byi), ri + 10, (255, 76, 98), 4, cv2.LINE_AA)
    cv2.circle(glow, (int(bxi * S), int(byi * S)), max(5, int((ri + 10) * S)), bcol, -1, cv2.LINE_AA)
    cv2.circle(canvas, (bxi, byi), ri, (245, 250, 255), -1, cv2.LINE_AA)
    cv2.circle(canvas, (bxi, byi), max(8, ri - 4), bcol, -1, cv2.LINE_AA)
    lbl = f"{w_kg}kg"
    sc = 0.65 if ri < 55 else 0.92
    (tw, th), _ = cv2.getTextSize(lbl, cv2.FONT_HERSHEY_DUPLEX, sc, 2)
    cv2.putText(canvas, lbl, (bxi - tw // 2, byi + th // 2), cv2.FONT_HERSHEY_DUPLEX, sc, (14, 18, 28), 4, cv2.LINE_AA)
    cv2.putText(canvas, lbl, (bxi - tw // 2, byi + th // 2), cv2.FONT_HERSHEY_DUPLEX, sc, (255, 255, 255), 2, cv2.LINE_AA)

    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py + oy)
        if 0 <= sxi < W and 0 <= syi < H:
            cv2.rectangle(canvas, (sxi - 4, syi - 4), (sxi + 4, syi + 4), (int(cr * life), int(cg * life), int(cb * life)), -1)
