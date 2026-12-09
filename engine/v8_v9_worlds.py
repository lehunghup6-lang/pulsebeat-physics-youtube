"""v8 & v9 Next-Generation Character Physics Worlds for PulseBeat Physics:

  - World 6 (v8): `weapon_battle` — RPG Weapon Ball Arena Battle (BLADE, HAMMER, BUZZSAW, LANCE, AEGIS)
      * Dual live RPG HP/DMG bars, rotating neon weapons, floating damage numbers, CLASH parries,
        Underdog Rage Mode (<35% HP), Sudden Overdrive (2x DMG), Reactive Faces + Squash & Stretch,
        Opening "DOUBLE TAP TO CHOOSE THE WINNER!" Quiz Popup + Finale "CONGRATS! [WINNER] WINS!" Celebration!

  - World 7 (v9): `stickman_parkour` — Articulated Neon Cyber-Runner Parkour Beat-Jumper
      * Real skeletal Stickman Hero (head with visor/eyes, torso, articulated arms & legs, flowing scarf)
        sprinting, leaping & performing 360-degree front-flip somersaults onto glowing musical rooftop beat-pads
        across a Twilight Cyber Skyline, smashing through the final crystal gate with Music Quiz + Congrats Popup!
"""
from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np

from engine.characters import (
    draw_character_orb,
    draw_rpg_vs_hud,
    draw_weapon,
    pick_weapon_duel,
)
from engine.physics_modes import CX, CY, DT, FPS, H, W, _pick_color


def _update_sparks(sparks: list[list[float]], dt: float) -> list[list[float]]:
    out = []
    for p in sparks:
        p[0] += p[2] * dt
        p[1] += p[3] * dt
        p[2] *= (1.0 - 1.1 * dt)
        p[3] += 580.0 * dt
        p[4] -= dt * 1.55
        if p[4] > 0:
            out.append(p)
    return out


# =============================================================================
# NEW BACKGROUNDS FOR v8 & v9
# =============================================================================
def build_v8_v9_background(bg_style: str, theme: dict[str, Any]) -> np.ndarray | None:
    if bg_style == "battle_arena":
        # Obsidian Colosseum Arena with spotlight radial glow + subtle angled battle grid
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.clip(np.sqrt(((xx - CX) / (W * 0.72)) ** 2 + ((yy - (CY + 40)) / (H * 0.42)) ** 2), 0.0, 1.0)
        bg = np.zeros((H, W, 3), dtype=np.uint8)
        c_in = (28, 20, 44)
        c_out = (6, 7, 14)
        for c in range(3):
            bg[:, :, c] = np.clip(c_in[c] * (1.0 - d) + c_out[c] * d, 0, 255).astype(np.uint8)
        # Subtle battle floor center emblem ring
        cv2.circle(bg, (CX, 1005), 310, (40, 32, 68), 2, cv2.LINE_AA)
        cv2.circle(bg, (CX, 1005), 165, (34, 28, 58), 2, cv2.LINE_AA)
        cv2.line(bg, (95, 1005), (W - 95, 1005), (32, 26, 54), 1, cv2.LINE_AA)
        cv2.line(bg, (CX, 465), (CX, 1545), (32, 26, 54), 1, cv2.LINE_AA)
        return bg

    if bg_style == "cyber_skyline":
        # Vivid Twilight Sunset-to-Indigo Cyberpunk Skyline (warm horizon glow + silhouette towers!)
        yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        bg = np.zeros((H, W, 3), dtype=np.uint8)
        c_top = (12, 16, 42)
        c_mid = (34, 22, 68)
        c_hor = (78, 34, 72)
        c_bot = (10, 12, 28)
        for c in range(3):
            g1 = c_top[c] * (1 - yy / 0.55) + c_mid[c] * (yy / 0.55)
            g2 = c_mid[c] * (1 - (yy - 0.55) / 0.25) + c_hor[c] * ((yy - 0.55) / 0.25)
            g3 = c_hor[c] * (1 - (yy - 0.80) / 0.20) + c_bot[c] * ((yy - 0.80) / 0.20)
            col_grad = np.where(yy < 0.55, g1, np.where(yy < 0.80, g2, g3))
            bg[:, :, c] = np.broadcast_to(col_grad, (H, W)).astype(np.uint8)
        # Glowing retro twilight moon/sun disk behind skyline
        cv2.circle(bg, (CX, 1180), 215, (112, 48, 92), -1, cv2.LINE_AA)
        cv2.circle(bg, (CX, 1180), 175, (158, 72, 104), -1, cv2.LINE_AA)
        # Subtle twinkling stars in upper sky
        rng = np.random.default_rng(909)
        for _ in range(75):
            sx, sy = int(rng.integers(25, W - 25)), int(rng.integers(30, 820))
            br = int(rng.integers(90, 180))
            cv2.circle(bg, (sx, sy), 1 if br < 140 else 2, (br, br + 10, min(255, br + 35)), -1, cv2.LINE_AA)
        # Crisp distant cyber skyline silhouette towers along lower third
        bx = 0
        while bx < W:
            bw = int(rng.integers(58, 128))
            bh = int(rng.integers(260, 560))
            top_y = H - bh
            cv2.rectangle(bg, (bx, top_y), (bx + bw - 6, H), (14, 16, 34), -1)
            # Tiny glowing building windows
            for wy in range(top_y + 22, H - 180, 28):
                for wx in range(bx + 12, bx + bw - 18, 18):
                    if rng.random() < 0.34:
                        wcol = (95, 195, 255) if rng.random() < 0.6 else (255, 196, 86)
                        cv2.rectangle(bg, (wx, wy), (wx + 6, wy + 10), (wcol[0] // 2, wcol[1] // 2, wcol[2] // 2), -1)
            bx += bw
        return bg

    return None


# =============================================================================
# WORLD 6 (v8): WEAPON BALL ARENA BATTLE (RPG HP BARS + WEAPONS + QUIZ POPUP!)
# =============================================================================
def _weapon_reach(wtype: str, r: float) -> float:
    return {
        "blade": r + 96.0,
        "hammer": r + 84.0,
        "saw": r + 72.0,
        "spear": r + 108.0,
        "shield": r + 38.0,
    }.get(wtype, r + 85.0)


def _seg_point_dist(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> tuple[float, float, float]:
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-6:
        return math.hypot(px - x1, py - y1), x1, y1
    u = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    cx, cy = x1 + u * dx, y1 + u * dy
    return math.hypot(px - cx, py - cy), cx, cy


def simulate_weapon_battle(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 801,
    tournament_ctx: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """2 Expressive Character Orbs armed with spinning neon weapons battle inside an arcade colosseum!
    Every hit, parry clash, and wall rebound plays the next note of the melody until K.O.!
    """
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    if tournament_ctx:
        spec1, spec2 = dict(tournament_ctx["team_a"]), dict(tournament_ctx["team_b"])
    else:
        spec1, spec2 = pick_weapon_duel(seed)
    box_l, box_r, box_t, box_b = 136.0, float(W - 136), 510.0, 1465.0
    ball_r = 46.0
    max_hp = 96 if is_long else 28
    base_dmg = 8 if is_long else 8

    # Spawn fighters close enough on opposite sides heading inward -> instant 0.02s clash/hit!
    fighters = [
        {
            **spec1,
            "x": CX - 135.0, "y": 980.0 + float(rng.uniform(-40, 40)),
            "vx": 680.0, "vy": float(rng.uniform(-340, 340)),
            "hp": max_hp, "max_hp": max_hp, "dmg": base_dmg,
            "w_ang": 0.0, "w_omega": 7.2 if is_long else 9.6,
            "hit_cd": 0.0, "wince_t": 0.0, "squash": 0.0, "w_flash": 0.0,
            "comeback_t": 0.0, "alive": True, "trail": [],
        },
        {
            **spec2,
            "x": CX + 135.0, "y": 980.0 + float(rng.uniform(-40, 40)),
            "vx": -680.0, "vy": float(rng.uniform(-340, 340)),
            "hp": max_hp, "max_hp": max_hp, "dmg": base_dmg,
            "w_ang": math.pi, "w_omega": -(7.0 if is_long else 9.4),
            "hit_cd": 0.0, "wince_t": 0.0, "squash": 0.0, "w_flash": 0.0,
            "comeback_t": 0.0, "alive": True, "trail": [],
        },
    ]

    max_dur = 48.5 if is_long else 7.1
    max_frames = int(round(max_dur * FPS))
    finale_end_frame = max_frames
    ko_done = False
    ko_t = None
    winner_idx = 0
    overdrive = False
    comeback_done = False
    clash_cd = 0.0
    focus_idx = seed % 2
    next_swing_t = 5.5 if is_long else 1.4

    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.14 if is_long else 0.085
    shake = 0.0
    wall_flash = 0.0

    events: list[dict[str, Any]] = []
    sparks: list[list[float]] = []
    waves: list[list[float]] = []  # [x, y, r, max_r, life, cr, cg, cb]
    pop_texts: list[list[Any]] = []  # [x, y, vy, life, text, col]
    frames: list[dict[str, Any]] = []

    # Instant 0.00s battle horn / opening note so audio starts at Frame 1!
    events.append({
        "t": 0.0, "kind": "bounce", "ring": 0, "x": float(CX), "y": 980.0,
        "note": notes[0], "beat_accent": True, "finale": False,
    })
    note_idx = 1
    last_note_t = 0.0

    sub_steps = 5
    sub_dt = DT / sub_steps

    for fi in range(max_frames):
        if fi >= finale_end_frame:
            break
        t = fi * DT

        # Pure visual Sudden Overdrive (crimson arena pulse + shockwave — ZERO text banners!)
        min_hp_frac = min(f["hp"] / max(1, f["max_hp"]) for f in fighters)
        if not overdrive and not ko_done and ((is_long and (t >= 25.0 or min_hp_frac <= 0.45)) or ((not is_long) and (t >= 2.8 or min_hp_frac <= 0.45))):
            overdrive = True
            shake = 0.58
            waves.append([float(CX), 990.0, 40.0, 420.0, 0.85, 255, 76, 98])

        # Alternating momentum swing waves so fighters continually trade the HP lead back & forth!
        if (not ko_done) and t >= next_swing_t:
            next_swing_t = t + (float(rng.uniform(4.8, 6.2)) if is_long else float(rng.uniform(1.15, 1.45)))
            # Favor whichever fighter currently has lower HP so they mount a fierce counter-attack!
            focus_idx = 0 if fighters[0]["hp"] <= fighters[1]["hp"] else 1
            waves.append([fighters[focus_idx]["x"], fighters[focus_idx]["y"], 32.0, 145.0, 0.60, fighters[focus_idx]["col"][0], fighters[focus_idx]["col"][1], fighters[focus_idx]["col"][2]])

        # Late-game PURE VISUAL BERSERK AWAKENING (expanding golden shockwaves + emerald vitality burst — ZERO 'PLOT TWIST' text!)
        if (not comeback_done) and (not ko_done):
            f0_fr = fighters[0]["hp"] / max(1, fighters[0]["max_hp"])
            f1_fr = fighters[1]["hp"] / max(1, fighters[1]["max_hp"])
            low_idx = 0 if f0_fr <= f1_fr else 1
            low_f = fighters[low_idx]
            low_fr = low_f["hp"] / max(1, low_f["max_hp"])
            if (is_long and (t >= 33.5 or low_fr <= 0.24)) or ((not is_long) and (t >= 3.6 or low_fr <= 0.30)):
                comeback_done = True
                focus_idx = low_idx
                low_f["hp"] = min(low_f["max_hp"], low_f["hp"] + (20 if is_long else 10))
                low_f["comeback_t"] = 6.8 if is_long else 1.9
                low_f["w_flash"] = 1.0
                shake = 0.82
                waves.append([low_f["x"], low_f["y"], 36.0, 260.0, 0.95, 255, 214, 42])
                waves.append([low_f["x"], low_f["y"], 24.0, 175.0, 0.80, 56, 238, 152])
                events.append({
                    "t": t, "kind": "shatter", "ring": 6, "x": low_f["x"], "y": low_f["y"],
                    "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": False,
                })
                note_idx += 1
                last_note_t = t
                for k_c in range(34):
                    pa = float(rng.uniform(0, 2 * math.pi))
                    sp = float(rng.uniform(220, 640))
                    pc = (255, 218, 48) if k_c % 2 == 0 else (56, 238, 152)
                    sparks.append([low_f["x"], low_f["y"], math.cos(pa) * sp, math.sin(pa) * sp - 80, 0.95, float(rng.uniform(4.2, 8.2)), pc[0], pc[1], pc[2]])

        for _ in range(sub_steps):
            clash_cd = max(0.0, clash_cd - sub_dt)
            for idx_f, f in enumerate(fighters):
                if not f["alive"]:
                    continue
                f["hit_cd"] = max(0.0, f["hit_cd"] - sub_dt)
                cb_mul = 1.42 if f["comeback_t"] > 0.0 else (1.22 if idx_f == focus_idx else 1.0)
                rage_mul = (1.28 if (f["hp"] / max(1, f["max_hp"]) <= 0.35 or overdrive) else 1.0) * cb_mul
                f["w_ang"] += f["w_omega"] * rage_mul * sub_dt
                # Strong aggressive dueling magnet so fighters constantly clash & trade blows instead of drifting into corners!
                if not ko_done:
                    other = fighters[1 - idx_f]
                    adx, ady = other["x"] - f["x"], other["y"] - f["y"]
                    ad = max(1.0, math.hypot(adx, ady))
                    pull = (1850.0 if is_long else 3600.0) * (1.25 if overdrive else 1.0) * (1.22 if idx_f == focus_idx else 1.0)
                    f["vx"] += (adx / ad) * pull * sub_dt
                    f["vy"] += (ady / ad) * pull * sub_dt

                f["x"] += f["vx"] * sub_dt
                f["y"] += f["vy"] * sub_dt

                # Arena wall bounces
                hit_w = False
                if f["x"] - ball_r < box_l:
                    f["x"] = box_l + ball_r
                    f["vx"] = abs(f["vx"]) + 40.0
                    hit_w = True
                elif f["x"] + ball_r > box_r:
                    f["x"] = box_r - ball_r
                    f["vx"] = -abs(f["vx"]) - 40.0
                    hit_w = True
                if f["y"] - ball_r < box_t:
                    f["y"] = box_t + ball_r
                    f["vy"] = abs(f["vy"]) + 40.0
                    hit_w = True
                elif f["y"] + ball_r > box_b:
                    f["y"] = box_b - ball_r
                    f["vy"] = -abs(f["vy"]) - 40.0
                    hit_w = True

                # Keep lively brisk combat speed
                spd = math.hypot(f["vx"], f["vy"])
                tgt_spd = (760.0 if is_long else 1080.0) * (1.16 if overdrive else 1.0)
                if spd > 1e-3:
                    sf = max(0.85, min(1.18, tgt_spd / spd))
                    f["vx"] *= sf
                    f["vy"] *= sf

                if hit_w:
                    f["squash"] = max(f["squash"], 0.22)
                    wall_flash = 0.5
                    if (not ko_done) and (t - last_note_t >= min_note_gap * 1.25):
                        events.append({
                            "t": t, "kind": "bounce", "ring": 0, "x": f["x"], "y": f["y"],
                            "note": notes[note_idx % len(notes)], "beat_accent": False, "finale": False,
                        })
                        note_idx += 1
                        last_note_t = t

            if not ko_done:
                f0, f1 = fighters[0], fighters[1]
                # 1. Body-to-body elastic bounce
                dx, dy = f1["x"] - f0["x"], f1["y"] - f0["y"]
                d_bb = math.hypot(dx, dy)
                if 0.01 < d_bb < ball_r * 2.0:
                    nx, ny = dx / d_bb, dy / d_bb
                    ov = (ball_r * 2.0 - d_bb) * 0.52
                    f0["x"] -= nx * ov
                    f0["y"] -= ny * ov
                    f1["x"] += nx * ov
                    f1["y"] += ny * ov
                    vn = (f1["vx"] - f0["vx"]) * nx + (f1["vy"] - f0["vy"]) * ny
                    if vn < 0:
                        f0["vx"] += vn * nx * 1.1
                        f0["vy"] += vn * ny * 1.1
                        f1["vx"] -= vn * nx * 1.1
                        f1["vy"] -= vn * ny * 1.1
                    f0["squash"] = max(f0["squash"], 0.25)
                    f1["squash"] = max(f1["squash"], 0.25)
                    if t - last_note_t >= min_note_gap:
                        events.append({
                            "t": t, "kind": "bounce", "ring": 1, "x": (f0["x"] + f1["x"]) * 0.5, "y": (f0["y"] + f1["y"]) * 0.5,
                            "note": notes[note_idx % len(notes)], "beat_accent": False, "finale": False,
                        })
                        note_idx += 1
                        last_note_t = t

                # 2. Weapon-to-Weapon PARRY CLASH check!
                r0 = _weapon_reach(f0["weapon"], ball_r)
                r1 = _weapon_reach(f1["weapon"], ball_r)
                t0x, t0y = f0["x"] + math.cos(f0["w_ang"]) * r0, f0["y"] + math.sin(f0["w_ang"]) * r0
                t1x, t1y = f1["x"] + math.cos(f1["w_ang"]) * r1, f1["y"] + math.sin(f1["w_ang"]) * r1
                d_ww = math.hypot(t0x - t1x, t0y - t1y)
                if d_ww < 46.0 and clash_cd <= 0.0:
                    clash_cd = 0.22
                    f0["w_omega"] = -f0["w_omega"]
                    f1["w_omega"] = -f1["w_omega"]
                    f0["w_flash"] = 1.0
                    f1["w_flash"] = 1.0
                    mx, my = (t0x + t1x) * 0.5, (t0y + t1y) * 0.5
                    shake = max(shake, 0.38)
                    pop_texts.append([mx, my - 20.0, -90.0, 0.55, "CLASH!", (255, 245, 165)])
                    for _ in range(14):
                        pa = float(rng.uniform(0, 2 * math.pi))
                        sp = float(rng.uniform(220, 620))
                        sparks.append([mx, my, math.cos(pa) * sp, math.sin(pa) * sp, 0.72, float(rng.uniform(3.5, 7.0)), 255, 238, 120])
                    if t - last_note_t >= min_note_gap * 0.85:
                        events.append({
                            "t": t, "kind": "bounce", "ring": 2, "x": mx, "y": my,
                            "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": False,
                        })
                        note_idx += 1
                        last_note_t = t

                # 3. Weapon-to-Enemy-Body STRIKE check!
                for atk_i, def_i in ((0, 1), (1, 0)):
                    atk, dfn = fighters[atk_i], fighters[def_i]
                    if dfn["hit_cd"] > 0.0 or ko_done:
                        continue
                    w_len = _weapon_reach(atk["weapon"], ball_r)
                    bx1 = atk["x"] + math.cos(atk["w_ang"]) * (ball_r + 6.0)
                    by1 = atk["y"] + math.sin(atk["w_ang"]) * (ball_r + 6.0)
                    bx2 = atk["x"] + math.cos(atk["w_ang"]) * w_len
                    by2 = atk["y"] + math.sin(atk["w_ang"]) * w_len
                    dist_hit, hx, hy = _seg_point_dist(dfn["x"], dfn["y"], bx1, by1, bx2, by2)
                    hit_rad = ball_r + (30.0 if atk["weapon"] in ("hammer", "saw") else 24.0)
                    if dist_hit <= hit_rad:
                        dfn["hit_cd"] = 0.24 if is_long else 0.13
                        atk["w_flash"] = 1.0
                        dfn["wince_t"] = 0.24
                        dfn["squash"] = 0.30
                        # Dynamic Neck-and-Neck Damage Pacing: drains BOTH HP bars closely into a real <15 HP climax!
                        climax_t = 40.5 if is_long else 4.35
                        hp_lead = atk["hp"] - dfn["hp"]
                        if t < climax_t:
                            if atk_i == focus_idx or hp_lead < -4:
                                dealt = max(8, int(round(atk["dmg"] * (1.6 if atk["comeback_t"] > 0 else 1.35))))
                            elif hp_lead > 10:
                                dealt = max(3, int(round(atk["dmg"] * 0.42)))
                            else:
                                dealt = max(6, int(round(atk["dmg"] * 0.95)))
                            hp_floor = 12 if is_long else 6
                            dfn["hp"] = max(hp_floor, dfn["hp"] - dealt)
                            late_mul = 2 if (atk["comeback_t"] > 0 or dealt >= 12) else 1
                        else:
                            late_mul = 3 if atk["comeback_t"] > 0.0 else 2
                            dealt = max(12, int(round(atk["dmg"] * (2.4 if late_mul >= 3 else 1.8))))
                            dfn["hp"] = max(0, dfn["hp"] - dealt)
                        atk["dmg"] = min(18 if is_long else 14, atk["dmg"] + (1 if (note_idx % 3 == 0 or not is_long) else 0))

                        # Crisp punchy knockback (tight enough that fighters re-engage immediately!)
                        kdx, kdy = dfn["x"] - atk["x"], dfn["y"] - atk["y"]
                        kd = max(1.0, math.hypot(kdx, kdy))
                        kb = 420.0 if atk["weapon"] == "hammer" else 360.0
                        dfn["vx"] = (kdx / kd) * kb
                        dfn["vy"] = (kdy / kd) * kb
                        atk["vx"] = -(kdx / kd) * 260.0
                        atk["vy"] = -(kdy / kd) * 260.0
                        atk["w_omega"] = -atk["w_omega"]

                        is_ko = dfn["hp"] <= 0
                        pop_lbl = "K.O.!!" if is_ko else (f"-{dealt} CRIT!" if late_mul >= 2 else f"-{dealt}")
                        pop_col = (255, 224, 52) if is_ko else ((255, 86, 86) if late_mul >= 2 else (255, 255, 255))
                        pop_texts.append([dfn["x"], dfn["y"] - ball_r - 12.0, -110.0, 0.95 if is_ko else 0.55, pop_lbl, pop_col])
                        if late_mul >= 2 or is_ko:
                            waves.append([hx, hy, 18.0, 165.0 if is_ko else 105.0, 0.72, pop_col[0], pop_col[1], pop_col[2]])

                        events.append({
                            "t": t, "kind": "shatter", "ring": (note_idx % 8),
                            "x": hx, "y": hy, "note": notes[note_idx % len(notes)],
                            "beat_accent": True, "finale": is_ko,
                        })
                        note_idx += 1
                        last_note_t = t

                        if is_ko:
                            ko_done = True
                            ko_t = t
                            winner_idx = atk_i
                            dfn["alive"] = False
                            shake = 1.0
                            finale_end_frame = min(max_frames, fi + int(round((2.3 if is_long else 1.25) * FPS)))
                            for k_s in range(105):
                                pa = float(rng.uniform(0, 2 * math.pi))
                                sp = float(rng.uniform(180, 780))
                                sc = palette[k_s % len(palette)] if k_s % 2 == 0 else dfn["col"]
                                sparks.append([dfn["x"], dfn["y"], math.cos(pa) * sp, math.sin(pa) * sp - 120, 1.05, float(rng.uniform(4.5, 9.8)), sc[0], sc[1], sc[2]])
                        else:
                            shake = max(shake, 0.46)
                            if len(sparks) < 220:
                                for _ in range(14):
                                    pa = float(rng.uniform(0, 2 * math.pi))
                                    sp = float(rng.uniform(180, 480))
                                    sc = atk["col"]
                                    sparks.append([hx, hy, math.cos(pa) * sp, math.sin(pa) * sp, 0.78, float(rng.uniform(3.5, 7.2)), sc[0], sc[1], sc[2]])

        # Force dramatic sudden-death K.O. if timer reaches finale threshold so EVERY video has a real winner!
        force_ko_t = 46.2 if is_long else 5.65
        if not ko_done and t >= force_ko_t:
            winner_idx = 0 if fighters[0]["hp"] >= fighters[1]["hp"] else 1
            loser_idx = 1 - winner_idx
            fighters[loser_idx]["hp"] = 0
            fighters[loser_idx]["alive"] = False
            ko_done = True
            ko_t = t
            shake = 1.0
            finale_end_frame = min(max_frames, fi + int(round((2.3 if is_long else 1.25) * FPS)))
            events.append({
                "t": t, "kind": "shatter", "ring": 7, "x": fighters[loser_idx]["x"], "y": fighters[loser_idx]["y"],
                "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": True,
            })
            note_idx += 1
            for k_s in range(95):
                pa = float(rng.uniform(0, 2 * math.pi))
                sp = float(rng.uniform(180, 760))
                sc = palette[k_s % len(palette)]
                sparks.append([fighters[loser_idx]["x"], fighters[loser_idx]["y"], math.cos(pa) * sp, math.sin(pa) * sp - 120, 1.05, float(rng.uniform(4.5, 9.5)), sc[0], sc[1], sc[2]])

        # Update trails, decay flashes & floating combat text
        for f in fighters:
            if f["alive"]:
                f["trail"].append((f["x"], f["y"]))
                if len(f["trail"]) > 16:
                    f["trail"].pop(0)
            f["wince_t"] = max(0.0, f["wince_t"] - DT)
            f["squash"] = max(0.0, f["squash"] - DT * 2.2)
            f["w_flash"] = max(0.0, f["w_flash"] - DT * 5.0)
            f["comeback_t"] = max(0.0, f["comeback_t"] - DT)

        shake = max(0.0, shake - DT * 4.5)
        wall_flash = max(0.0, wall_flash - DT * 5.5)
        sparks = _update_sparks(sparks, DT)
        new_wv = []
        for wv in waves:
            wv[2] += (wv[3] - wv[2]) * min(1.0, DT * 7.5)
            wv[4] -= DT * 1.6
            if wv[4] > 0:
                new_wv.append(wv)
        waves = new_wv
        new_pops = []
        for pt in pop_texts:
            pt[1] += pt[2] * DT
            pt[3] -= DT
            if pt[3] > 0:
                new_pops.append(pt)
        pop_texts = new_pops

        f_snaps = []
        for idx, f in enumerate(fighters):
            if ko_done and idx == winner_idx:
                mood = "happy"
            elif f["wince_t"] > 0.0:
                mood = "hit"
            elif f["hp"] / max(1, f["max_hp"]) <= 0.35 or overdrive:
                mood = "rage"
            else:
                mood = "normal"
            f_snaps.append({
                "name": f["name"], "weapon": f["weapon"], "skin": f["skin"], "col": f["col"],
                "x": f["x"], "y": f["y"], "vx": f["vx"], "vy": f["vy"], "r": ball_r,
                "hp": f["hp"], "max_hp": f["max_hp"], "dmg": f["dmg"],
                "w_ang": f["w_ang"], "w_flash": f["w_flash"], "comeback": (f["comeback_t"] > 0.0),
                "mood": mood, "squash": f["squash"], "alive": f["alive"],
                "crown": (ko_done and idx == winner_idx) or ((not ko_done) and f["hp"] > fighters[1 - idx]["hp"]),
                "sunglasses": (ko_done and idx == winner_idx),
                "trail": list(f["trail"]),
            })

        frames.append({
            "box": (box_l, box_r, box_t, box_b),
            "wall_flash": wall_flash,
            "overdrive": overdrive,
            "fighters": f_snaps,
            "waves": [w.copy() for w in waves],
            "sparks": [s.copy() for s in sparks],
            "pop_texts": [pt.copy() for pt in pop_texts],
            "shake": shake,
            "done": ko_done,
            "t_since_done": (t - ko_t) if (ko_done and ko_t is not None) else -1.0,
            "progress_num": 7 if ko_done else min(6, int((1.0 - min_hp_frac) * 7)),
            "progress_den": 7,
            "hud_text": "",
            "hud_urgency": "gold" if ko_done else ("red" if overdrive else "normal"),
        })

    win_f = fighters[winner_idx]
    win_name = win_f["name"]
    dur_actual = len(frames) / FPS
    print(f"  [World weapon_battle] {spec1['name']} vs {spec2['name']} -> WINNER={win_name}, dur={dur_actual:.2f}s, notes={note_idx}")
    sub_act = f"S{tournament_ctx['season']} {tournament_ctx['round_label']}  •  {tournament_ctx['cup_title']}" if tournament_ctx else f"WEAPON ARENA  •  {spec1['name']} VS {spec2['name']}"
    hdr_done = (f"{win_name} WINS SEASON {tournament_ctx['season']}!" if tournament_ctx["match_code"] == "FINAL" else f"{win_name} ADVANCES BY K.O.!") if tournament_ctx else f"{win_name} WINS BY K.O.!"
    return {
        "mode": "weapon_battle",
        "world_renderer": "weapon_battle",
        "bg_style": "battle_arena",
        "hud_style": "rpg_vs",
        "ui_skin": "arcade_hud",
        "show_eq": False,
        "duration": dur_actual,
        "tournament_ctx": tournament_ctx,
        "subtitle_active": sub_act,
        "subtitle_done": f"SONG: {song['short_label']}",
        "headline": f"{spec1['name']} VS {spec2['name']} — WHO WINS?",
        "headline_done": hdr_done,
        "cta_done": f"COMMENT '{win_name}' IF YOUR PICK WON!",
        "quiz_popup": {
            "pause_badge": "PAUSED  •  CHOOSE YOUR FIGHTER!",
            "header": f"PICK YOUR WINNER:  {spec1['name']}  VS  {spec2['name']}",
            "cta": "DOUBLE TAP TO CHOOSE THE WINNER!",
            "portrait_a": {"name": spec1["name"], "skin": spec1["skin"], "col": spec1["col"]},
            "portrait_b": {"name": spec2["name"], "skin": spec2["skin"], "col": spec2["col"]},
            "col_a": spec1["col"],
            "col_b": spec2["col"],
            "show_sec": 3.2 if is_long else 2.0,
            "y_pos": 1350,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {win_name} WINS!",
            "sub": f"IF YOU CHOSE {win_name} — YOU WIN!",
            "badge": f"COMMENT 'I WON' IF YOU PICKED {win_name}!",
            "accent": win_f["col"],
            "y_pos": 1275,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
        "winner_name": win_name,
        "matchup_label": f"{spec1['name']} vs {spec2['name']}",
    }


def render_world_weapon_battle(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    S = 0.25
    bl, br, bt, bb = [int(v) for v in st["box"]]
    wf = st["wall_flash"]
    od = st["overdrive"]

    # Arena glowing cage walls (shifts crimson-gold during Sudden Overdrive!)
    if od:
        bc_box = (int(220 + wf * 35), int(75 + wf * 95), int(95 + wf * 65))
    else:
        bc_box = (int(95 + wf * 95), int(145 + wf * 95), int(235 + wf * 20))
    cv2.rectangle(glow, (int((bl + ox) * S), int((bt + oy) * S)), (int((br + ox) * S), int((bb + oy) * S)), tuple(int(v * 0.5) for v in bc_box), 3)
    cv2.rectangle(canvas, (bl + ox, bt + oy), (br + ox, bb + oy), bc_box, 6)
    # Corner neon brackets
    clen = 34
    for cx_c, cy_c, sx_c, sy_c in ((bl, bt, 1, 1), (br, bt, -1, 1), (bl, bb, 1, -1), (br, bb, -1, -1)):
        cv2.line(canvas, (cx_c + ox, cy_c + oy), (cx_c + ox + sx_c * clen, cy_c + oy), (255, 232, 120), 6)
        cv2.line(canvas, (cx_c + ox, cy_c + oy), (cx_c + ox, cy_c + oy + sy_c * clen), (255, 232, 120), 6)

    # Unique RPG Dual Health Bar HUD above arena!
    f1, f2 = st["fighters"][0], st["fighters"][1]
    draw_rpg_vs_hud(canvas, f1, f2)

    # Expanding visual shockwave rings (Overdrive / Berserk Awakening / Crit — clipped inside arena!)
    for wx_s, wy_s, r_s, _mr, life_s, cr, cg, cb in st.get("waves", []):
        sxi, syi, ri_s = int(wx_s + ox), int(wy_s + oy), max(6, int(r_s))
        if bt + ri_s <= syi <= bb - ri_s and bl + ri_s <= sxi <= br - ri_s:
            cw = (int(cr * life_s), int(cg * life_s), int(cb * life_s))
            cv2.circle(glow, (int(sxi * S), int(syi * S)), max(4, int(ri_s * S)), cw, 2, cv2.LINE_AA)
            cv2.circle(canvas, (sxi, syi), ri_s, cw, max(2, int(6 * life_s)), cv2.LINE_AA)

    # Fighter trails, rotating weapons & expressive character orbs!
    for f in st["fighters"]:
        if not f["alive"]:
            continue
        col = f["col"]
        tr = f["trail"]
        for i in range(1, len(tr)):
            a = (i / len(tr)) ** 1.6
            p1 = (int(tr[i - 1][0] + ox), int(tr[i - 1][1] + oy))
            p2 = (int(tr[i][0] + ox), int(tr[i][1] + oy))
            cv2.line(canvas, p1, p2, tuple(int(col[c] * a * 0.65) for c in range(3)), max(3, int(20 * a)), cv2.LINE_AA)
        fx, fy = f["x"] + ox, f["y"] + oy
        if f.get("comeback"):
            cv2.circle(glow, (int(fx * S), int(fy * S)), max(8, int((f["r"] + 26) * S)), (255, 214, 48), -1, cv2.LINE_AA)
            cv2.circle(canvas, (int(fx), int(fy)), int(f["r"] + 16), (255, 224, 68), 4, cv2.LINE_AA)
        draw_weapon(canvas, glow, fx, fy, f["r"], f["w_ang"], f["weapon"], col, f["w_flash"])
        draw_character_orb(
            canvas, glow, fx, fy, f["r"], col,
            vx=f["vx"], vy=f["vy"], mood=f["mood"], skin=f["skin"],
            squash=f["squash"], crown=f["crown"], sunglasses=f["sunglasses"],
        )

    # Sparks
    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py + oy)
        if 0 <= sxi < W and 0 <= syi < H:
            cv2.circle(canvas, (sxi, syi), max(2, int(psz * life)), (int(cr * life), int(cg * life), int(cb * life)), -1, cv2.LINE_AA)

    # Floating RPG combat damage numbers (-8, CRIT!, CLASH!, K.O.!! — ZERO Plot Twist text!)
    for tx, ty, _vy, life, txt, tcol in st["pop_texts"]:
        a = min(1.0, life * 1.6)
        dc = (int(tcol[0] * a), int(tcol[1] * a), int(tcol[2] * a))
        scale = 1.05 if "K.O." in txt else 0.88
        (tw, _), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_DUPLEX, scale, 3)
        px_i, py_i = int(max(44, min(W - tw - 44, tx - tw * 0.5 + ox))), int(ty + oy)
        cv2.putText(canvas, txt, (px_i + 2, py_i + 2), cv2.FONT_HERSHEY_DUPLEX, scale, (10, 12, 24), 5, cv2.LINE_AA)
        cv2.putText(canvas, txt, (px_i, py_i), cv2.FONT_HERSHEY_DUPLEX, scale, dc, 3, cv2.LINE_AA)


# =============================================================================
# WORLD 7 (v9): ARTICULATED NEON STICKMAN PARKOUR BEAT-RUNNER (CYBER SKYLINE!)
# =============================================================================
def simulate_stickman_parkour(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 901,
) -> dict[str, Any]:
    """Full articulated Neon Cyber-Runner Stickman performing athletic leaps & 360-degree front-flips
    onto glowing musical rooftop beat-pads across a scrolling Twilight Cyber Skyline!
    """
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    target_dur = 46.5 if is_long else 6.1
    hit_times = [0.02]
    t_acc = 0.02
    while t_acc < target_dur - (2.2 if is_long else 1.0):
        dt_step = float(rng.choice([0.26, 0.30, 0.34, 0.38])) if is_long else float(rng.choice([0.24, 0.28, 0.32]))
        t_acc += dt_step
        hit_times.append(t_acc)

    gravity = 2350.0
    n_pads = len(hit_times)
    # Build scrolling left-to-right musical rooftop beat-pads!
    pads: list[dict[str, Any]] = []
    wx, wy = 240.0, 1120.0
    for i in range(n_pads):
        is_fin = (i == n_pads - 1)
        pw = 250.0 if is_fin else float(rng.uniform(138, 178))
        pads.append({
            "x": wx, "y": wy, "w": pw,
            "col": (255, 214, 48) if is_fin else _pick_color(palette, i % len(palette), len(palette)),
            "hit_t": hit_times[i],
            "is_finale": is_fin,
            "do_flip": (i % 3 == 1) or (is_long and i > n_pads // 2 and i % 2 == 0),
        })
        wx += float(rng.uniform(255, 345))
        # Undulating skyline rooftop elevation inside crisp [880..1260] vertical band
        wy = max(860.0, min(1240.0, wy + float(rng.uniform(-115, 115))))

    # Solve exact parabolic jumps so runner's feet land dead-center on EVERY musical beat-pad!
    segments = []
    for i in range(n_pads - 1):
        t0, t1 = hit_times[i], hit_times[i + 1]
        dt_s = max(0.10, t1 - t0)
        x0, y0 = pads[i]["x"], pads[i]["y"]
        x1, y1 = pads[i + 1]["x"], pads[i + 1]["y"]
        vx = (x1 - x0) / dt_s
        vy0 = (y1 - y0 - 0.5 * gravity * dt_s * dt_s) / dt_s
        segments.append((t0, t1, x0, y0, vx, vy0, pads[i]["do_flip"]))

    finale_t = hit_times[-1]
    duration = finale_t + (2.3 if is_long else 1.2)
    total_frames = int(round(duration * FPS))

    events: list[dict[str, Any]] = []
    for i, ht in enumerate(hit_times):
        is_fin = (i == n_pads - 1)
        events.append({
            "t": ht,
            "kind": "shatter" if (is_fin or i % 6 == 5) else "bounce",
            "ring": i % 8,
            "x": float(CX), "y": float(CY),
            "note": notes[i % len(notes)],
            "beat_accent": (i % 4 == 0) or is_fin,
            "finale": is_fin,
        })

    sparks: list[list[float]] = []
    scarf_pts: list[tuple[float, float, tuple[int, int, int]]] = []
    frames: list[dict[str, Any]] = []
    cam_x = pads[0]["x"] - 360.0
    last_spawned = -1
    boost_mode = False

    for fi in range(total_frames):
        t = fi * DT
        done = t >= finale_t
        if is_long and not boost_mode and t >= finale_t * 0.52:
            boost_mode = True

        if t < hit_times[0]:
            rx, ry = pads[0]["x"], pads[0]["y"]
            u_seg = 0.0
            do_flip = False
            cur_pad = 0
        elif t < finale_t:
            seg_i = 0
            for idx, seg in enumerate(segments):
                if seg[0] <= t <= seg[1]:
                    seg_i = idx
                    break
            t0, t1, x0, y0, vx, vy0, do_flip = segments[seg_i]
            dt_l = t - t0
            u_seg = max(0.0, min(1.0, dt_l / max(1e-4, t1 - t0)))
            rx = x0 + vx * dt_l
            ry = y0 + vy0 * dt_l + 0.5 * gravity * dt_l * dt_l
            cur_pad = seg_i + 1
        else:
            dt_l = t - finale_t
            rx = pads[-1]["x"] + min(55.0, dt_l * 70.0)
            ry = pads[-1]["y"] - abs(math.sin(dt_l * 8.0)) * 38.0 * math.exp(-dt_l * 1.4)
            u_seg = 0.0
            do_flip = False
            cur_pad = n_pads

        while last_spawned + 1 < n_pads and t >= hit_times[last_spawned + 1]:
            last_spawned += 1
            pd = pads[last_spawned]
            cnt = 85 if pd["is_finale"] else 12
            for k_s in range(cnt):
                pa = float(rng.uniform(-math.pi, 0)) if not pd["is_finale"] else float(rng.uniform(0, 2 * math.pi))
                sp = float(rng.uniform(180, 700 if pd["is_finale"] else 390))
                pc = palette[k_s % len(palette)] if pd["is_finale"] else pd["col"]
                sparks.append([pd["x"], pd["y"] - 8.0, math.cos(pa) * sp, math.sin(pa) * sp - 110, 0.98, float(rng.uniform(3.8, 8.5)), pc[0], pc[1], pc[2]])

        target_cam = rx - 370.0
        cam_x += (target_cam - cam_x) * 0.18
        hero_col = _pick_color(palette, max(0, last_spawned) % len(palette), len(palette)) if boost_mode else (34, 224, 255)

        # Flowing neon scarf attached to runner's neck
        scarf_pts.append((rx - 8.0, ry - 86.0, hero_col))
        if len(scarf_pts) > 22:
            scarf_pts.pop(0)
        sparks = _update_sparks(sparks, DT)

        vis_pads = []
        for pd in pads:
            if cam_x - 220 <= pd["x"] <= cam_x + W + 220:
                dt_h = t - pd["hit_t"]
                if 0.0 <= dt_h <= 0.42:
                    recoil = math.exp(-dt_h * 9.0) * 16.0
                    gf = math.exp(-dt_h * 5.0)
                else:
                    recoil = 0.0
                    gf = 0.0
                vis_pads.append((pd["x"], pd["y"] + recoil, pd["w"], pd["col"], gf, pd["hit_t"] <= t, pd["is_finale"]))

        t_rem = max(0.1, (finale_t + 0.1) - t)
        hud_urg = "gold" if done else ("red" if t_rem <= 5.0 else ("gold" if (t_rem <= 10.0 or boost_mode) else "normal"))
        hud_str = f"FINISH GATE SMASHED!   |   {n_pads:03d} JUMPS" if done else (
            f"HYPER BOOST!   |   {t_rem:04.1f}s LEFT" if boost_mode else f"TIME: {t_rem:04.1f}s   |   BEAT {cur_pad:03d} / {n_pads}"
        )
        frames.append({
            "cam_x": cam_x,
            "rx": rx, "ry": ry, "u_seg": u_seg, "do_flip": do_flip,
            "hero_col": hero_col, "boost": boost_mode,
            "scarf": list(scarf_pts),
            "pads": vis_pads,
            "sparks": [s.copy() for s in sparks],
            "shake": 0.85 if (0.0 <= t - finale_t <= 0.28) else 0.0,
            "done": done,
            "t_since_done": (t - finale_t) if done else -1.0,
            "progress_num": min(7, int((cur_pad / max(1, n_pads)) * 7)),
            "progress_den": 7,
            "hud_text": hud_str,
            "hud_urgency": hud_urg,
        })

    print(f"  [World stickman_parkour] pads={n_pads}, dur={duration:.2f}s (Cyber Skyline Runner)")
    return {
        "mode": "stickman_parkour",
        "world_renderer": "stickman",
        "bg_style": "cyber_skyline",
        "show_eq": False,
        "duration": duration,
        "subtitle_active": "CYBER PARKOUR  •  GUESS SONG ???",
        "subtitle_done": f"ANSWER: {song['short_label']}",
        "headline": "WAIT FOR THE FINAL FLIP!",
        "headline_done": "EVERY BEAT LANDED PERFECTLY!",
        "cta_done": "DID YOU GUESS THE SONG? COMMENT!",
        "quiz_popup": {
            "header": "PARKOUR MUSIC QUIZ: NAME THIS SONG!",
            "cta": "DOUBLE TAP IF YOU KNOW THIS SONG!",
            "col_a": (34, 224, 255),
            "col_b": (255, 198, 42),
            "show_sec": 3.0 if is_long else 1.9,
            "y_pos": 1390,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {song['short_label']}",
            "sub": "IF YOU GUESSED IT BEFORE 0:00 — YOU WIN!",
            "badge": "COMMENT YOUR GUESS SCORE (1-10)!",
            "accent": (34, 224, 255),
            "y_pos": 1310,
        },
        "events": events,
        "frames": frames,
        "notes_total": n_pads,
    }


def _rot_pt(px: float, py: float, cx: float, cy: float, ang: float) -> tuple[int, int]:
    ca, sa = math.cos(ang), math.sin(ang)
    dx, dy = px - cx, py - cy
    return int(round(cx + dx * ca - dy * sa)), int(round(cy + dx * sa + dy * ca))


def render_world_stickman(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    """Renders glowing rooftop beat-pads, flowing neon scarf, and articulated 60fps Parkour Stickman Hero!"""
    S = 0.25
    cx_cam = st["cam_x"]
    boost = st["boost"]

    # Parallax cyber speed lines during Hyper Boost!
    if boost:
        for k in range(8):
            ly = 520 + k * 125
            lx = int(((-cx_cam * 1.45) + k * 210) % (W + 300)) - 150
            cv2.line(canvas, (lx, ly), (lx + 115, ly), (75, 125, 205), 2, cv2.LINE_AA)

    # Rooftop Musical Beat-Pads + Vertical Laser Support Pillars
    for px, py, pw, col, gf, was_hit, is_fin in st["pads"]:
        sx = int(px - cx_cam + ox)
        sy = int(py + oy)
        hw = int(pw * 0.5)
        if sx + hw < -40 or sx - hw > W + 40:
            continue
        # Subtle glowing skyline pillar under each beat-pad
        p_col = tuple(int(col[c] * 0.22) for c in range(3))
        cv2.rectangle(canvas, (sx - 10, sy + 18), (sx + 10, 1595), p_col, -1)
        # Main glowing neon beat-pad bar
        dc = tuple(min(255, int(col[c] * (0.95 if was_hit else 0.78) + (255 - col[c]) * gf * 0.65)) for c in range(3))
        gc = tuple(int(dc[c] * (0.75 if gf > 0.15 else 0.42)) for c in range(3))
        cv2.rectangle(glow, (int((sx - hw) * S), int((sy - 4) * S)), (int((sx + hw) * S), int((sy + 20) * S)), gc, -1)
        cv2.rectangle(canvas, (sx - hw, sy), (sx + hw, sy + 20), dc, -1)
        cv2.line(canvas, (sx - hw + 4, sy + 2), (sx + hw - 4, sy + 2), (250, 254, 255), 4, cv2.LINE_AA)
        # Giant glowing Finish Crystal Arch above final pad!
        if is_fin and not st["done"]:
            cv2.rectangle(glow, (int((sx - 12) * S), int((sy - 210) * S)), (int((sx + 12) * S), int(sy * S)), (255, 210, 50), -1)
            cv2.rectangle(canvas, (sx - 12, sy - 210), (sx + 12, sy), (255, 224, 88), -1)
            cv2.rectangle(canvas, (sx - 4, sy - 205), (sx + 4, sy - 4), (255, 255, 240), -1)

    # Flowing Neon Runner Scarf Ribbon!
    scarf = st["scarf"]
    for i in range(1, len(scarf)):
        a = (i / len(scarf)) ** 1.4
        p1 = (int(scarf[i - 1][0] - cx_cam + ox), int(scarf[i - 1][1] + oy))
        p2 = (int(scarf[i][0] - cx_cam + ox), int(scarf[i][1] + oy))
        sc = scarf[i][2]
        ct = tuple(int(sc[c] * a * 0.92) for c in range(3))
        cv2.line(canvas, p1, p2, ct, max(2, int(13 * a)), cv2.LINE_AA)

    # Articulated Parkour Stickman Hero!
    fx = st["rx"] - cx_cam + ox
    fy = st["ry"] + oy
    u = st["u_seg"]
    hcol = st["hero_col"]
    done = st["done"]

    # Compute front-flip rotation & dynamic knee/arm stride phase
    flip_ang = (2.0 * math.pi * min(1.0, max(0.0, (u - 0.12) / 0.72))) if (st["do_flip"] and 0.12 < u < 0.84) else 0.0
    crouch = 18.0 * max(0.0, 1.0 - abs(u - 0.04) * 8.0) if not done else 0.0
    # Center of mass for clean 360-degree flip rotation
    hip_x, hip_y = fx, fy - 46.0 + crouch
    sh_x, sh_y = hip_x + 8.0, hip_y - 36.0
    hd_x, hd_y = sh_x + 4.0, sh_y - 20.0
    pivot_x, pivot_y = hip_x, hip_y - 14.0

    # Athletic leg & arm kinematics!
    if done:
        # Victory hands-up celebration pose!
        l_knee = (hip_x - 14, hip_y + 22)
        l_foot = (hip_x - 18, fy)
        r_knee = (hip_x + 16, hip_y + 22)
        r_foot = (hip_x + 20, fy)
        l_elb = (sh_x - 26, sh_y - 18)
        l_hand = (sh_x - 36, sh_y - 44)
        r_elb = (sh_x + 26, sh_y - 18)
        r_hand = (sh_x + 36, sh_y - 44)
    elif flip_ang > 0.01:
        # Tucked 360-degree somersault pose!
        l_knee = (hip_x + 22, hip_y + 8)
        l_foot = (hip_x - 4, hip_y + 24)
        r_knee = (hip_x + 14, hip_y + 14)
        r_foot = (hip_x - 12, hip_y + 28)
        l_elb = (sh_x + 18, sh_y + 14)
        l_hand = (sh_x + 26, sh_y + 26)
        r_elb = (sh_x - 14, sh_y + 14)
        r_hand = (sh_x + 8, sh_y + 24)
    else:
        # Dynamic mid-air parkour stride!
        stride = math.sin(u * math.pi)
        l_knee = (hip_x + 24 * stride + 6, hip_y + 18 - 10 * stride)
        l_foot = (hip_x + 16 * stride + 10, hip_y + 44 - 16 * stride)
        r_knee = (hip_x - 22 * stride - 6, hip_y + 24)
        r_foot = (hip_x - 36 * stride - 10, hip_y + 42 - 6 * stride)
        l_elb = (sh_x + 22 * stride + 8, sh_y + 14)
        l_hand = (sh_x + 36 * stride + 18, sh_y - 4 * stride)
        r_elb = (sh_x - 24 * stride - 8, sh_y + 16)
        r_hand = (sh_x - 38 * stride - 14, sh_y + 8)

    # Rotate every skeleton joint around CoM during 360-degree flips!
    p_hip = _rot_pt(hip_x, hip_y, pivot_x, pivot_y, flip_ang)
    p_sh = _rot_pt(sh_x, sh_y, pivot_x, pivot_y, flip_ang)
    p_hd = _rot_pt(hd_x, hd_y, pivot_x, pivot_y, flip_ang)
    limbs = [
        (p_hip, _rot_pt(*l_knee, pivot_x, pivot_y, flip_ang), _rot_pt(*l_foot, pivot_x, pivot_y, flip_ang)),
        (p_hip, _rot_pt(*r_knee, pivot_x, pivot_y, flip_ang), _rot_pt(*r_foot, pivot_x, pivot_y, flip_ang)),
        (p_sh, _rot_pt(*l_elb, pivot_x, pivot_y, flip_ang), _rot_pt(*l_hand, pivot_x, pivot_y, flip_ang)),
        (p_sh, _rot_pt(*r_elb, pivot_x, pivot_y, flip_ang), _rot_pt(*r_hand, pivot_x, pivot_y, flip_ang)),
    ]

    # Neon bloom + crisp white-core cyber stickman limbs
    cv2.line(glow, (int(p_hip[0] * S), int(p_hip[1] * S)), (int(p_sh[0] * S), int(p_sh[1] * S)), hcol, 4, cv2.LINE_AA)
    cv2.line(canvas, p_hip, p_sh, hcol, 11, cv2.LINE_AA)
    cv2.line(canvas, p_hip, p_sh, (245, 252, 255), 4, cv2.LINE_AA)
    for j0, j1, j2 in limbs:
        cv2.line(glow, (int(j0[0] * S), int(j0[1] * S)), (int(j2[0] * S), int(j2[1] * S)), hcol, 3, cv2.LINE_AA)
        cv2.line(canvas, j0, j1, hcol, 9, cv2.LINE_AA)
        cv2.line(canvas, j1, j2, hcol, 8, cv2.LINE_AA)
        cv2.line(canvas, j0, j1, (240, 250, 255), 3, cv2.LINE_AA)
        cv2.line(canvas, j1, j2, (240, 250, 255), 3, cv2.LINE_AA)

    # Glowing Cyber-Runner Head with sleek visor + Victory Golden Crown!
    cv2.circle(glow, (int(p_hd[0] * S), int(p_hd[1] * S)), max(4, int(22 * S)), hcol, -1, cv2.LINE_AA)
    cv2.circle(canvas, p_hd, 18, hcol, -1, cv2.LINE_AA)
    cv2.circle(canvas, p_hd, 14, (22, 28, 48), -1, cv2.LINE_AA)
    # Glowing forward cyber visor eyes!
    cv2.line(canvas, (p_hd[0] + 1, p_hd[1] - 2), (p_hd[0] + 13, p_hd[1] - 2), (255, 232, 88), 5, cv2.LINE_AA)
    if done:
        cy_c = p_hd[1] - 22
        pts_c = np.array([
            [p_hd[0] - 14, cy_c], [p_hd[0] - 16, cy_c - 14], [p_hd[0] - 5, cy_c - 6],
            [p_hd[0], cy_c - 18], [p_hd[0] + 5, cy_c - 6], [p_hd[0] + 16, cy_c - 14], [p_hd[0] + 14, cy_c],
        ], dtype=np.int32)
        cv2.fillPoly(canvas, [pts_c], (255, 214, 38), cv2.LINE_AA)

    # Sparks
    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px - cx_cam + ox), int(py + oy)
        if 0 <= sxi < W and 0 <= syi < H:
            cv2.circle(canvas, (sxi, syi), max(2, int(psz * life)), (int(cr * life), int(cg * life), int(cb * life)), -1, cv2.LINE_AA)
