"""v10 Mega Outlier Pack — Part 2: 5 Viral Visual, Math, Flag-Sound & Emotional Story 60fps Worlds.

Directly engineered from YouTube Studio 1M-38M view Channel-Relevant Outliers:
  6.  `flag_sound_scanner`  (38M views • >100x) — Laser sound scanner sweeps 6 famous vector country flags + oscilloscope
  7.  `exponential_rays`    (9.7M views • >100x) — Every bounce multiplies rainbow laser rays x5 (1 -> 5 -> ... -> 3,125)
  8.  `side_stealer_morph`  (1.1M views • 83x)  — Bright PASTEL PINK studio! Inner triangle steals 1 side/hit until shapes SWAP!
  9.  `sierpinski_fractal`  (4.3M views • 46x)  — 1 Glowing Triangle recursively flips & splits into 59,049 rainbow triangles!
  10. `emotional_xylophone` (2.1M views • 40x)  — Warm CREAM PASTEL studio! 7 expressive bars; cracked bar #7 heals on final note!
"""
from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np

from engine.characters import draw_character_orb
from engine.physics_modes import CX, CY, DT, FPS, H, W, _pick_color
from engine.v10_versus_worlds import (
    render_world_fire_water,
    render_world_glass_drop,
    render_world_piano_survival,
    render_world_red_blue,
    render_world_split_speed,
    simulate_fire_vs_water,
    simulate_glass_floors_drop,
    simulate_piano_survival,
    simulate_red_vs_blue_territory,
    simulate_split_100_vs_speed,
)


def _update_sparks(sparks: list[list[float]], dt: float) -> list[list[float]]:
    out = []
    for p in sparks:
        p[0] += p[2] * dt
        p[1] += p[3] * dt
        p[2] *= (1.0 - 1.0 * dt)
        p[3] += 540.0 * dt
        p[4] -= dt * 1.55
        if p[4] > 0:
            out.append(p)
    return out


# =============================================================================
# NEW BRIGHT PASTEL BACKGROUNDS FOR MASSIVE FEED CONTRAST
# =============================================================================
def build_v10_background(bg_style: str) -> np.ndarray | None:
    if bg_style == "pastel_pink":
        # Viral Pink Simulations aesthetic (warm blush rose pastel — pops like crazy on dark Shorts feeds!)
        yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        bg = np.zeros((H, W, 3), dtype=np.uint8)
        c1, c2 = (255, 224, 236), (250, 202, 222)
        for c in range(3):
            bg[:, :, c] = np.broadcast_to(c1[c] * (1 - yy) + c2[c] * yy, (H, W)).astype(np.uint8)
        return bg

    if bg_style == "cream_pastel":
        # Warm joyful storybook cream-yellow canvas for Emotional Xylophone!
        yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        bg = np.zeros((H, W, 3), dtype=np.uint8)
        c1, c2 = (255, 250, 236), (248, 236, 212)
        for c in range(3):
            bg[:, :, c] = np.broadcast_to(c1[c] * (1 - yy) + c2[c] * yy, (H, W)).astype(np.uint8)
        return bg

    return None


# =============================================================================
# WORLD 6: FAMOUS FLAGS SOUND SCANNER (38 MILLION VIEWS FORMAT!)
# =============================================================================
_FLAG_ROSTER = [
    {
        "code": "JPN", "name": "JAPAN", "skin": "flag_jpn", "accent": (232, 36, 62),
        "tune": "SAKURA FOLK", "inst": "koto_harp", "inst_lbl": "KOTO HARP", "bass": 45,
        # Traditional Sakura Sakura (Japanese Hirajoshi pentatonic: A4-B4-C5-E5-F5!)
        "notes": [69, 69, 71, 69, 69, 71, 69, 71, 72, 71, 69, 71, 69, 65, 64, 62, 64, 65, 65, 64, 62, 69, 71, 72, 71, 69, 65, 64],
        "step_s": 0.24,
    },
    {
        "code": "VNM", "name": "VIETNAM", "skin": "flag_vnm", "accent": (232, 38, 44),
        "tune": "TRONG COM FOLK", "inst": "oud_kalimba", "inst_lbl": "DAN TRANH", "bass": 43,
        # Traditional Vietnamese Trong Com (bright joyful G-A-C-D-E pentatonic!)
        "notes": [67, 69, 72, 74, 72, 69, 67, 62, 67, 69, 72, 69, 67, 74, 72, 69, 67, 64, 62, 67, 69, 72, 74, 76, 74, 72, 69, 67],
        "step_s": 0.22,
    },
    {
        "code": "MEX", "name": "MEXICO", "skin": "flag_mex", "accent": (24, 168, 86),
        "tune": "HAT DANCE", "inst": "mariachi_pluck", "inst_lbl": "MARIACHI", "bass": 48,
        # Jarabe Tapatio (Mexican Hat Dance — festive rapid bounce!)
        "notes": [79, 76, 72, 79, 76, 72, 79, 76, 72, 74, 76, 77, 74, 71, 67, 79, 77, 74, 79, 77, 74, 79, 77, 74, 76, 77, 79, 76, 72],
        "step_s": 0.19,
    },
    {
        "code": "USA", "name": "USA", "skin": "flag_usa", "accent": (52, 118, 245),
        "tune": "YANKEE DOODLE", "inst": "brass_fanfare", "inst_lbl": "BRASS HORN", "bass": 48,
        # Yankee Doodle (1755 Public Domain march fanfare!)
        "notes": [72, 72, 74, 76, 72, 76, 74, 67, 72, 72, 74, 76, 72, 71, 72, 72, 74, 76, 77, 76, 74, 72, 71, 67, 69, 71, 72, 72],
        "step_s": 0.21,
    },
    {
        "code": "BRA", "name": "BRAZIL", "skin": "flag_bra", "accent": (32, 188, 92),
        "tune": "SAMBA GROOVE", "inst": "mariachi_pluck", "inst_lbl": "SAMBA MARIMBA", "bass": 45,
        # Tico-Tico no Fuba (1917 Public Domain energetic Brazilian choro/samba!)
        "notes": [76, 75, 76, 77, 76, 72, 69, 72, 76, 79, 77, 74, 71, 74, 76, 75, 76, 77, 76, 72, 69, 71, 72, 74, 76, 77, 76, 74, 72],
        "step_s": 0.18,
    },
    {
        "code": "KOR", "name": "SOUTH KOREA", "skin": "flag_kor", "accent": (56, 122, 238),
        "tune": "ARIRANG FOLK", "inst": "koto_harp", "inst_lbl": "GAYAGEUM", "bass": 43,
        # Traditional Korean Arirang (soulful pentatonic waltz!)
        "notes": [67, 69, 67, 69, 72, 74, 76, 74, 72, 74, 76, 74, 72, 69, 67, 76, 76, 76, 74, 72, 74, 72, 69, 67, 69, 72, 74, 72],
        "step_s": 0.25,
    },
    {
        "code": "FRA", "name": "FRANCE", "skin": "flag_fra", "accent": (42, 92, 224),
        "tune": "MARSEILLAISE", "inst": "brass_fanfare", "inst_lbl": "ORCHESTRA", "bass": 43,
        # La Marseillaise (1792 Public Domain triumphant fanfare!)
        "notes": [62, 67, 67, 69, 69, 74, 71, 67, 67, 71, 67, 64, 72, 69, 66, 67, 69, 71, 71, 71, 72, 71, 71, 69, 69, 74, 72, 71],
        "step_s": 0.23,
    },
    {
        "code": "GER", "name": "GERMANY", "skin": "flag_ger", "accent": (248, 198, 24),
        "tune": "ODE TO JOY", "inst": "grand_piano", "inst_lbl": "GRAND PIANO", "bass": 48,
        # Beethoven Symphony No. 9 (1824 Public Domain!)
        "notes": [64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 64, 62, 62, 64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 62, 60],
        "step_s": 0.23,
    },
    {
        "code": "UK", "name": "UNITED KINGDOM", "skin": "flag_uk", "accent": (38, 86, 212),
        "tune": "GREENSLEEVES", "inst": "celestial_harp", "inst_lbl": "CELTIC HARP", "bass": 45,
        # Greensleeves (1580 Traditional English Folk!)
        "notes": [69, 72, 74, 76, 77, 76, 74, 71, 67, 69, 71, 72, 69, 69, 68, 69, 71, 68, 64, 69, 72, 74, 76, 77, 76, 74, 71, 69],
        "step_s": 0.24,
    },
    {
        "code": "ITA", "name": "ITALY", "skin": "flag_ita", "accent": (32, 178, 88),
        "tune": "TARANTELLA", "inst": "mariachi_pluck", "inst_lbl": "MANDOLIN", "bass": 45,
        # Tarantella Napoletana (fast festive Italian folk dance!)
        "notes": [69, 72, 76, 77, 76, 74, 72, 71, 69, 72, 76, 81, 79, 77, 76, 74, 72, 71, 69, 71, 72, 74, 76, 77, 76, 74, 72, 69],
        "step_s": 0.17,
    },
    {
        "code": "EGY", "name": "EGYPT", "skin": "flag_egy", "accent": (232, 178, 36),
        "tune": "HIJAZ MAQAM", "inst": "oud_kalimba", "inst_lbl": "DESERT OUD", "bass": 38,
        # Authentic Egyptian Hijaz Phrygian Dominant scale (D-Eb-F#-G-A-Bb-C#-D!)
        "notes": [62, 63, 66, 67, 69, 70, 73, 74, 73, 70, 69, 67, 66, 63, 62, 66, 67, 69, 70, 69, 67, 66, 63, 62, 66, 69, 74, 73],
        "step_s": 0.22,
    },
    {
        "code": "CAN", "name": "CANADA", "skin": "flag_can", "accent": (235, 42, 54),
        "tune": "O CANADA", "inst": "brass_fanfare", "inst_lbl": "FANFARE", "bass": 48,
        # O Canada (1880 Public Domain melody!)
        "notes": [64, 67, 67, 60, 62, 64, 65, 67, 69, 62, 64, 66, 67, 69, 71, 71, 69, 69, 67, 62, 64, 65, 64, 62, 64, 67, 72, 67],
        "step_s": 0.24,
    },
]


def _draw_rect_flag(canvas: np.ndarray, x1: int, y1: int, x2: int, y2: int, code: str) -> None:
    """Renders super-crisp vector national flag clipped strictly inside [x1..x2, y1..y2]."""
    w, h = max(1, x2 - x1), max(1, y2 - y1)
    ch, cw = canvas.shape[:2]
    if x2 <= 0 or y2 <= 0 or x1 >= cw or y1 >= ch:
        return
    patch = np.zeros((h, w, 3), dtype=np.uint8)
    cx, cy = w // 2, h // 2
    if code == "JPN":
        patch[:, :] = (248, 250, 255)
        cv2.circle(patch, (cx, cy), int(h * 0.30), (224, 28, 52), -1, cv2.LINE_AA)
    elif code == "CAN":
        t1, t2 = w // 4, w - w // 4
        patch[:, :t1] = (226, 32, 46)
        patch[:, t1:t2] = (250, 250, 255)
        patch[:, t2:] = (226, 32, 46)
        mr = int(h * 0.24)
        pts = np.array([
            [cx, cy - mr], [cx + mr // 3, cy - mr // 3], [cx + mr, cy - mr // 4],
            [cx + mr // 2, cy + mr // 5], [cx + int(mr * 0.7), cy + int(mr * 0.65)],
            [cx, cy + mr // 2], [cx - int(mr * 0.7), cy + int(mr * 0.65)],
            [cx - mr // 2, cy + mr // 5], [cx - mr, cy - mr // 4], [cx - mr // 3, cy - mr // 3],
        ], dtype=np.int32)
        cv2.fillPoly(patch, [pts], (226, 32, 46), cv2.LINE_AA)
    elif code == "USA":
        sh = max(2, h // 11)
        for i in range(12):
            col = (218, 36, 54) if i % 2 == 0 else (248, 249, 255)
            cv2.rectangle(patch, (0, i * sh), (w, min(h, (i + 1) * sh)), col, -1)
        cw_u, ch_u = int(w * 0.44), int(h * 0.54)
        cv2.rectangle(patch, (0, 0), (cw_u, ch_u), (24, 56, 158), -1)
        for r_s in range(3):
            for c_s in range(4):
                sx = int((c_s + 0.5) * cw_u / 4)
                sy = int((r_s + 0.5) * ch_u / 3)
                cv2.circle(patch, (sx, sy), max(2, h // 32), (255, 255, 255), -1, cv2.LINE_AA)
    elif code == "BRA":
        patch[:, :] = (22, 168, 76)
        pts = np.array([[cx, int(h * 0.14)], [w - int(w * 0.12), cy], [cx, h - int(h * 0.14)], [int(w * 0.12), cy]], dtype=np.int32)
        cv2.fillConvexPoly(patch, pts, (252, 214, 24), cv2.LINE_AA)
        cv2.circle(patch, (cx, cy), int(h * 0.22), (22, 62, 168), -1, cv2.LINE_AA)
        cv2.line(patch, (cx - int(h * 0.21), cy - 4), (cx + int(h * 0.21), cy + 6), (250, 252, 255), max(2, h // 36), cv2.LINE_AA)
    elif code == "VNM":
        patch[:, :] = (222, 32, 38)
        star = []
        for k in range(10):
            ang = -math.pi * 0.5 + k * math.pi / 5.0
            rr = h * (0.31 if k % 2 == 0 else 0.125)
            star.append([int(cx + math.cos(ang) * rr), int(cy + math.sin(ang) * rr)])
        cv2.fillPoly(patch, [np.array(star, dtype=np.int32)], (255, 224, 34), cv2.LINE_AA)
    elif code == "MEX":
        t1, t2 = w // 3, (2 * w) // 3
        patch[:, :t1] = (18, 148, 74)
        patch[:, t1:t2] = (250, 250, 255)
        patch[:, t2:] = (218, 36, 48)
        cv2.circle(patch, (cx, cy), int(h * 0.15), (156, 108, 52), -1, cv2.LINE_AA)
    elif code == "FRA":
        t1, t2 = w // 3, (2 * w) // 3
        patch[:, :t1] = (28, 74, 204)
        patch[:, t1:t2] = (250, 250, 255)
        patch[:, t2:] = (228, 42, 56)
    elif code == "ITA":
        t1, t2 = w // 3, (2 * w) // 3
        patch[:, :t1] = (22, 152, 74)
        patch[:, t1:t2] = (250, 250, 255)
        patch[:, t2:] = (224, 38, 52)
    elif code == "EGY":
        t1, t2 = h // 3, (2 * h) // 3
        patch[:t1, :] = (218, 32, 42)
        patch[t1:t2, :] = (250, 250, 255)
        patch[t2:, :] = (24, 26, 34)
        # Golden Eagle of Saladin emblem
        cv2.circle(patch, (cx, cy), max(5, int(h * 0.11)), (218, 172, 38), -1, cv2.LINE_AA)
    elif code == "GER":
        t1, t2 = h // 3, (2 * h) // 3
        patch[:t1, :] = (26, 28, 36)
        patch[t1:t2, :] = (222, 34, 46)
        patch[t2:, :] = (252, 204, 24)
    elif code == "KOR":
        patch[:, :] = (250, 250, 255)
        cv2.ellipse(patch, (cx, cy), (int(h * 0.24), int(h * 0.24)), 0, 180, 360, (224, 38, 54), -1, cv2.LINE_AA)
        cv2.ellipse(patch, (cx, cy), (int(h * 0.24), int(h * 0.24)), 0, 0, 180, (28, 76, 198), -1, cv2.LINE_AA)
    else:  # UK — strictly clipped inside patch!
        patch[:, :] = (22, 54, 158)
        cv2.line(patch, (0, 0), (w, h), (250, 250, 255), max(4, h // 7), cv2.LINE_AA)
        cv2.line(patch, (w, 0), (0, h), (250, 250, 255), max(4, h // 7), cv2.LINE_AA)
        cv2.line(patch, (0, 0), (w, h), (222, 32, 48), max(2, h // 15), cv2.LINE_AA)
        cv2.line(patch, (w, 0), (0, h), (222, 32, 48), max(2, h // 15), cv2.LINE_AA)
        cv2.line(patch, (cx, 0), (cx, h), (250, 250, 255), max(6, h // 5), cv2.LINE_AA)
        cv2.line(patch, (0, cy), (w, cy), (250, 250, 255), max(6, h // 5), cv2.LINE_AA)
        cv2.line(patch, (cx, 0), (cx, h), (222, 32, 48), max(4, h // 9), cv2.LINE_AA)
        cv2.line(patch, (0, cy), (w, cy), (222, 32, 48), max(4, h // 9), cv2.LINE_AA)

    sx1, sy1 = max(0, -x1), max(0, -y1)
    dx1, dy1 = max(0, x1), max(0, y1)
    dx2, dy2 = min(cw, x2), min(ch, y2)
    canvas[dy1:dy2, dx1:dx2] = patch[sy1 : sy1 + (dy2 - dy1), sx1 : sx1 + (dx2 - dx1)]


def simulate_flag_sound_scanner(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 1006,
) -> dict[str, Any]:
    """Sweeps a blazing neon sound-scanner laser across 6 iconic Country Flags (38M-view format!),
    each playing its OWN authentic traditional Public-Domain folk melody & native cultural timbre!"""
    is_long = duration_tier == "full_50s"
    n_flags = 6 if is_long else 3
    start_i = abs(seed) % len(_FLAG_ROSTER)
    flags = [_FLAG_ROSTER[(start_i + k) % len(_FLAG_ROSTER)] for k in range(n_flags)]

    flag_dur = 7.2 if is_long else 1.85
    end_pad = 2.0 if is_long else 0.9
    total_dur = n_flags * flag_dur + end_pad
    total_frames = int(round(total_dur * FPS))

    # Build authentic country-by-country melodic events (per-country native scale + native cultural instrument!)
    events: list[dict[str, Any]] = []
    note_idx = 0
    for f_i, fl in enumerate(flags):
        t0 = f_i * flag_dur
        t_end = (f_i + 1) * flag_dur
        f_notes = fl["notes"]
        step = float(fl["step_s"]) if is_long else max(0.14, float(fl["step_s"]) * 0.72)
        t_cur = t0
        k_n = 0
        while t_cur < t_end - 0.08:
            is_sw = (k_n == 0)
            events.append({
                "t": t_cur,
                "kind": "shatter" if is_sw else "bounce",
                "ring": f_i % 8,
                "x": float(CX),
                "y": float(CY),
                "note": f_notes[k_n % len(f_notes)],
                "instrument": fl["inst"],
                "bass_midi": fl["bass"],
                "beat_accent": (k_n % 4 == 0) or is_sw,
                "finale": False,
            })
            note_idx += 1
            k_n += 1
            t_cur += step

    # Triumphant finale chord on the final featured country's native instrument & root!
    last_fl = flags[-1]
    b_fin = last_fl["bass"]
    events.append({
        "t": n_flags * flag_dur,
        "kind": "shatter",
        "ring": 7,
        "x": float(CX),
        "y": float(CY),
        "note": last_fl["notes"][0],
        "instrument": last_fl["inst"],
        "bass_midi": b_fin,
        "finale_chord": [b_fin + 12, b_fin + 19, b_fin + 24, b_fin + 28, b_fin + 31],
        "beat_accent": True,
        "finale": True,
    })
    note_idx += 1

    frames: list[dict[str, Any]] = []
    for fi in range(total_frames):
        t = fi * DT
        done = t >= n_flags * flag_dur
        f_idx = min(n_flags - 1, int(t / flag_dur))
        u_scan = 1.0 if done else ((t - f_idx * flag_dur) / flag_dur)
        cur_flag = flags[f_idx]
        frames.append({
            "flags": flags,
            "active_i": f_idx,
            "u_scan": u_scan,
            "t": t,
            "shake": 0.35 if (0.0 <= (t - f_idx * flag_dur) <= 0.14 and not done) else 0.0,
            "done": done,
            "t_since_done": (t - n_flags * flag_dur) if done else -1.0,
            "progress_num": 7 if done else min(6, int(((f_idx + u_scan) / n_flags) * 7)),
            "progress_den": 7,
            "hud_text": f"ALL {n_flags} NATIONAL FOLK TUNES PLAYED!" if done else f"#{f_idx+1}/{n_flags} {cur_flag['name']}  •  {cur_flag['tune']}",
            "hud_urgency": "gold" if done else ("red" if f_idx == n_flags - 1 else "normal"),
        })

    last_f = flags[-1]["name"]
    print(f"  [World flag_sound_scanner] flags={[f['code'] + ':' + f['inst'] for f in flags]}, dur={total_dur:.2f}s, notes={note_idx}")
    return {
        "mode": "flag_sound_scanner",
        "world_renderer": "flag_scanner",
        "bg_style": "pitch_oled",
        "skip_chord_pad": True,
        "show_eq": False,
        "duration": total_dur,
        "subtitle_active": f"NATIONAL FOLK SOUNDS  •  WAIT FOR {last_f}!",
        "subtitle_done": f"FINALE: {last_f} ({last_fl['tune']})",
        "headline": f"WAIT FOR {last_f}'S SOUND!",
        "headline_done": "WHICH COUNTRY SOUNDED BEST?",
        "cta_done": "COMMENT YOUR COUNTRY FOR PART 2!",
        "quiz_popup": {
            "pause_badge": "PAUSED  •  WHICH COUNTRY SOUNDS BEST?",
            "header": f"{flags[0]['name']}  VS  {last_f}",
            "cta": "DOUBLE TAP TO PICK YOUR FAVORITE FLAG!",
            "portrait_a": {"name": flags[0]["name"], "skin": flags[0]["skin"], "col": flags[0]["accent"]},
            "portrait_b": {"name": last_f, "skin": last_fl["skin"], "col": last_fl["accent"]},
            "col_a": flags[0]["accent"],
            "col_b": last_fl["accent"],
        },
        "celebration_popup": {
            "title": "CONGRATS! WORLD TOUR COMPLETE!",
            "sub": f"FINALE: {last_f} — {last_fl['tune']}",
            "badge": "COMMENT YOUR COUNTRY FOR PART 2!",
            "accent": last_fl["accent"],
            "y_pos": 1290,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
    }


def render_world_flag_scanner(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    S = 0.25
    flags = st["flags"]
    ai = st["active_i"]
    u = st["u_scan"]
    t = st["t"]
    cur = flags[ai]

    # Top mini flag preview strip ("WAIT FOR MEXICO/VIETNAM!")
    n_f = len(flags)
    mw, mh = 116, 72
    gap = 20
    tot_w = n_f * mw + (n_f - 1) * gap
    sx0 = (W - tot_w) // 2
    sy0 = 468
    for i, fl in enumerate(flags):
        fx1 = sx0 + i * (mw + gap) + ox
        fy1 = sy0 + oy
        _draw_rect_flag(canvas, fx1, fy1, fx1 + mw, fy1 + mh, fl["code"])
        if i == ai:
            cv2.rectangle(canvas, (fx1 - 4, fy1 - 4), (fx1 + mw + 4, fy1 + mh + 4), (255, 224, 52), 4)
        else:
            # Dim non-active preview flags slightly
            roi = canvas[fy1 : fy1 + mh, fx1 : fx1 + mw]
            canvas[fy1 : fy1 + mh, fx1 : fx1 + mw] = (roi.astype(np.float32) * 0.45).astype(np.uint8)

    # Giant Center Crisp Vector Flag!
    fx1, fy1, fx2, fy2 = 110 + ox, 610 + oy, W - 110 + ox, 1130 + oy
    _draw_rect_flag(canvas, fx1, fy1, fx2, fy2, cur["code"])
    cv2.rectangle(canvas, (fx1, fy1), (fx2, fy2), (245, 248, 255), 4)

    # Blazing Vertical Sound Scanner Laser Sweeping Left -> Right across Flag!
    scan_x = int(fx1 + (fx2 - fx1) * u)
    if not st["done"]:
        cv2.line(glow, (int(scan_x * S), int((fy1 - 24) * S)), (int(scan_x * S), int((fy2 + 24) * S)), cur["accent"], 5, cv2.LINE_AA)
        cv2.line(canvas, (scan_x, fy1 - 20), (scan_x, fy2 + 20), (255, 255, 255), 5, cv2.LINE_AA)
        cv2.circle(canvas, (scan_x, (fy1 + fy2) // 2), 14, cur["accent"], -1, cv2.LINE_AA)

    # Big Crisp Country Name + Authentic Folk Song & Native Instrument Label (pure ASCII for cv2!)
    cname = cur["name"]
    c_sc = 1.85 if len(cname) <= 10 else 1.45
    (tw, _), _ = cv2.getTextSize(cname, cv2.FONT_HERSHEY_DUPLEX, c_sc, 3)
    cv2.putText(canvas, cname, (CX - tw // 2 + ox, 1208 + oy), cv2.FONT_HERSHEY_DUPLEX, c_sc, (255, 255, 255), 3, cv2.LINE_AA)
    sub_folk = f"{cur.get('tune', '')}  |  {cur.get('inst_lbl', '')}"
    (tw_s, _), _ = cv2.getTextSize(sub_folk, cv2.FONT_HERSHEY_SIMPLEX, 0.92, 2)
    cv2.putText(canvas, sub_folk, (CX - tw_s // 2 + ox, 1255 + oy), cv2.FONT_HERSHEY_SIMPLEX, 0.92, (255, 224, 96), 2, cv2.LINE_AA)

    # Live Colored Audio Oscilloscope Waveform reacting to the scan!
    wy_mid = 1365 + oy
    pts = []
    for k in range(64):
        px = 110 + ox + int((W - 220) * (k / 63.0))
        env = math.sin((k / 63.0) * math.pi)
        amp = (78.0 if not st["done"] else 24.0) * env
        wv = math.sin(k * 0.55 + t * 18.0 + ai * 1.7) * 0.65 + math.sin(k * 1.35 - t * 24.0) * 0.35
        pts.append([px, int(wy_mid + wv * amp)])
    arr = np.array(pts, dtype=np.int32)
    cv2.polylines(glow, [(arr * S).astype(np.int32)], False, cur["accent"], 3, cv2.LINE_AA)
    cv2.polylines(canvas, [arr], False, cur["accent"], 5, cv2.LINE_AA)
    cv2.polylines(canvas, [arr], False, (255, 255, 255), 2, cv2.LINE_AA)


# =============================================================================
# WORLD 7: EXPONENTIAL LASER RAYS (9.7 MILLION VIEWS FORMAT: 1 -> 5 -> ... -> 3,125!)
# =============================================================================
def simulate_exponential_rays(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 1007,
) -> dict[str, Any]:
    """Every wall bounce multiplies rainbow laser rays x5 (1 -> 5 -> 25 -> 125 -> 625 -> 3,125)
    weaving an iridescent 3D rocket/prism sculpture on Pitch-Black OLED!"""
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    box_l, box_r, box_t, box_b = 105.0, float(W - 105), 495.0, 1545.0
    bx, by = float(CX), 980.0
    vx, vy = float(rng.choice([-1, 1]) * (980.0 if is_long else 1680.0)), (1180.0 if is_long else 1980.0)
    ball_r = 22.0
    target_dur = 45.0 if is_long else 5.2
    end_pad = 2.0 if is_long else 1.0
    total_dur = target_dur + end_pad
    total_frames = int(round(total_dur * FPS))

    # Anchors accumulate rapidly up to 420 crisp rendered lines while mathematical counter hits 3,125 -> 15,625!
    anchors: list[tuple[float, float, tuple[int, int, int]]] = [(box_l, box_t, palette[0])]
    ray_count = 1
    bounces = 0
    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.13 if is_long else 0.085
    done = False
    shake = 0.0
    events: list[dict[str, Any]] = []
    frames: list[dict[str, Any]] = []

    events.append({"t": 0.0, "kind": "bounce", "ring": 0, "x": bx, "y": by, "note": notes[0], "beat_accent": True, "finale": False})
    note_idx = 1
    last_note_t = 0.0

    for fi in range(total_frames):
        t = fi * DT
        if not done and t >= target_dur:
            done = True
            shake = 0.9
            events.append({"t": t, "kind": "shatter", "ring": 7, "x": bx, "y": by, "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": True})
            note_idx += 1

        if not done:
            bx += vx * DT
            by += vy * DT
            hit_pt = None
            if bx - ball_r < box_l:
                bx = box_l + ball_r
                vx = abs(vx)
                hit_pt = (box_l, by)
            elif bx + ball_r > box_r:
                bx = box_r - ball_r
                vx = -abs(vx)
                hit_pt = (box_r, by)
            if by - ball_r < box_t:
                by = box_t + ball_r
                vy = abs(vy)
                hit_pt = (bx, box_t)
            elif by + ball_r > box_b:
                by = box_b - ball_r
                vy = -abs(vy)
                hit_pt = (bx, box_b)

            if hit_pt is not None:
                bounces += 1
                col_a = _pick_color(palette, bounces % len(palette), len(palette))
                # Exponential visual multiplication capped at 360 crisp GPU-fast lines while logical count climbs cleanly!
                ray_count = min(15625 if is_long else 3125, ray_count * 5 if bounces <= 6 else ray_count + 250)
                add_vis = min(22, max(2, 4 if bounces <= 3 else 14))
                for k_r in range(add_vis):
                    if len(anchors) < 360:
                        jitter_x = max(box_l, min(box_r, hit_pt[0] + float(rng.uniform(-55, 55))))
                        jitter_y = max(box_t, min(box_b, hit_pt[1] + float(rng.uniform(-55, 55))))
                        anchors.append((jitter_x, jitter_y, _pick_color(palette, (bounces + k_r) % len(palette), len(palette))))
                shake = min(0.45, shake + 0.14)
                if t - last_note_t >= min_note_gap:
                    events.append({"t": t, "kind": "bounce", "ring": bounces % 8, "x": bx, "y": by, "note": notes[note_idx % len(notes)], "beat_accent": (note_idx % 4 == 0), "finale": False})
                    note_idx += 1
                    last_note_t = t

        shake = max(0.0, shake - DT * 5.0)
        frames.append({
            "box": (box_l, box_r, box_t, box_b),
            "bx": bx, "by": by, "vx": vx, "vy": vy, "br": ball_r,
            "bcol": _pick_color(palette, bounces % len(palette), len(palette)),
            "anchors": list(anchors),
            "ray_count": ray_count,
            "shake": shake,
            "done": done,
            "t_since_done": (t - target_dur) if done else -1.0,
            "progress_num": 7 if done else min(6, int((t / target_dur) * 7)),
            "progress_den": 7,
            "hud_text": f"TOTAL RAYS: {ray_count:,}!" if done else f"x5 EVERY BOUNCE   |   RAYS: {ray_count:,}",
            "hud_urgency": "gold" if done else ("red" if ray_count >= 3125 else "normal"),
        })

    print(f"  [World exponential_rays] rays={ray_count:,}, dur={total_dur:.2f}s, notes={note_idx}")
    return {
        "mode": "exponential_rays",
        "world_renderer": "exp_rays",
        "bg_style": "pitch_oled",
        "show_eq": False,
        "duration": total_dur,
        "subtitle_active": "EXPONENTIAL LASERS  •  GUESS SONG ???",
        "subtitle_done": f"ANSWER: {song['short_label']}",
        "headline": "EVERY BOUNCE = 5x MORE LINES!",
        "headline_done": f"{ray_count:,} NEON RAYS REACHED!",
        "cta_done": "HOW MANY RAYS DID YOU EXPECT? COMMENT!",
        "quiz_popup": {
            "header": "LASER MUSIC QUIZ: CAN YOU NAME THIS SONG?",
            "cta": "DOUBLE TAP IF YOU KNOW THIS SONG!",
            "col_a": (255, 78, 178),
            "col_b": (34, 214, 255),
            "y_pos": 1380,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {song['short_label']}",
            "sub": f"{ray_count:,} RAINBOW RAYS WOVEN!",
            "badge": "RATE THIS LASER ART 1-10 BELOW!",
            "accent": (217, 70, 239),
            "y_pos": 1280,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
    }


def render_world_exp_rays(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    S = 0.25
    bl, br, bt, bb = [int(v) for v in st["box"]]
    bxi, byi = int(st["bx"] + ox), int(st["by"] + oy)
    anchors = st["anchors"]
    n_a = max(1, len(anchors))
    # Draw radiant fan of rainbow laser rays connecting EVERY wall anchor to the live moving orb!
    for idx, (ax, ay, col) in enumerate(anchors):
        fade = 0.28 + 0.52 * (idx / n_a)
        lc = (int(col[0] * fade), int(col[1] * fade), int(col[2] * fade))
        cv2.line(canvas, (int(ax + ox), int(ay + oy)), (bxi, byi), lc, 1, cv2.LINE_AA)
    for ax, ay, col in anchors[-12:]:
        cv2.line(glow, (int((ax + ox) * S), int((ay + oy) * S)), (int(bxi * S), int(byi * S)), tuple(int(v * 0.55) for v in col), 1, cv2.LINE_AA)
    cv2.rectangle(canvas, (bl + ox, bt + oy), (br + ox, bb + oy), (215, 224, 245), 4)
    # Huge live Ray Counter right inside top of frame!
    rc_txt = f"{st['ray_count']:,}"
    (tw, _), _ = cv2.getTextSize(rc_txt, cv2.FONT_HERSHEY_DUPLEX, 1.9, 4)
    cv2.putText(canvas, rc_txt, (CX - tw // 2 + ox, bt + 78 + oy), cv2.FONT_HERSHEY_DUPLEX, 1.9, (255, 255, 255), 4, cv2.LINE_AA)
    draw_character_orb(canvas, glow, float(bxi), float(byi), float(st["br"] + 4), st["bcol"], vx=st["vx"], vy=st["vy"], skin="star", crown=st["done"], sunglasses=st["done"])


# =============================================================================
# WORLD 8: SIDE-STEALER MORPH (1.1M VIEWS • 83x — BRIGHT PASTEL PINK STUDIO!)
# =============================================================================
def simulate_side_stealer_morph(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 1008,
) -> dict[str, Any]:
    """Bright Pastel Pink Studio! Outer Wall starts at 48 sides (Circle), Inner Thief starts at 3 sides (Triangle).
    Every bounce STEALS 1 side from Wall -> Thief until they completely SWAP PLACES!"""
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    total_steals = 97 if is_long else 16
    wall_start = 3 + total_steals
    wall_sides = wall_start
    thief_sides = 3
    outer_r = 415.0
    thief_r = 128.0
    bx, by = float(CX), float(CY - 60.0)
    vx, vy = float(rng.choice([-1, 1]) * 960.0), 1080.0

    max_dur = 48.0 if is_long else 6.8
    max_frames = int(round(max_dur * FPS))
    finale_end_frame = max_frames
    done = False
    done_t = None
    note_idx = 0
    last_note_t = -1.0
    min_note_gap = 0.22 if is_long else 0.13
    shake = 0.0
    outer_ang = -math.pi * 0.5
    thief_ang = 0.0
    events: list[dict[str, Any]] = []
    frames: list[dict[str, Any]] = []

    for fi in range(max_frames):
        if fi >= finale_end_frame:
            break
        t = fi * DT
        outer_ang += 0.35 * DT
        thief_ang -= 1.2 * DT

        if not done:
            bx += vx * DT
            by += vy * DT
            dx, dy = bx - CX, by - CY
            d = math.hypot(dx, dy)
            # Effective inscribed radius of outer polygon (shrinks gently as sides decrease!)
            eff_r = outer_r * math.cos(math.pi / max(3, wall_sides))
            lim = max(140.0, eff_r - thief_r * 0.85)
            if d >= lim:
                nx, ny = dx / max(1e-5, d), dy / max(1e-5, d)
                bx = CX + nx * (lim - 2.0)
                by = CY + ny * (lim - 2.0)
                dot = vx * nx + vy * ny
                vx = vx - 2.0 * dot * nx + float(rng.uniform(-70, 70))
                vy = vy - 2.0 * dot * ny + float(rng.uniform(-70, 70))
                spd = math.hypot(vx, vy)
                tgt = 980.0 if is_long else 1420.0
                if spd > 1e-3:
                    vx *= tgt / spd
                    vy *= tgt / spd
                if t - last_note_t >= min_note_gap and wall_sides > 3:
                    wall_sides -= 1
                    thief_sides += 1
                    is_fin = (wall_sides <= 3)
                    events.append({"t": t, "kind": "shatter" if is_fin else "bounce", "ring": thief_sides % 8, "x": bx, "y": by, "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": is_fin})
                    note_idx += 1
                    last_note_t = t
                    shake = 0.85 if is_fin else 0.22
                    if is_fin:
                        done = True
                        done_t = t
                        finale_end_frame = min(max_frames, fi + int(round((2.4 if is_long else 1.25) * FPS)))

        if not done and t >= (44.8 if is_long else 5.5):
            wall_sides = 3
            thief_sides = wall_start
            done = True
            done_t = t
            shake = 0.9
            finale_end_frame = min(max_frames, fi + int(round((2.4 if is_long else 1.25) * FPS)))
            events.append({"t": t, "kind": "shatter", "ring": 7, "x": float(CX), "y": float(CY), "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": True})
            note_idx += 1

        shake = max(0.0, shake - DT * 5.0)
        stolen = thief_sides - 3
        frames.append({
            "wall_sides": wall_sides,
            "thief_sides": thief_sides,
            "outer_r": outer_r,
            "thief_r": thief_r,
            "outer_ang": outer_ang,
            "thief_ang": thief_ang,
            "bx": bx, "by": by, "vx": vx, "vy": vy,
            "shake": shake,
            "done": done,
            "t_since_done": (t - done_t) if (done and done_t is not None) else -1.0,
            "progress_num": min(7, int((stolen / max(1, total_steals)) * 7)),
            "progress_den": 7,
            "hud_text": f"SHAPES SWAPPED! ({total_steals} SIDES STOLEN)" if done else f"WALL: {wall_sides:02d} SIDES   |   THIEF: {thief_sides:02d} SIDES",
            "hud_urgency": "gold" if done else ("red" if wall_sides <= 8 else "normal"),
        })

    dur_actual = len(frames) / FPS
    print(f"  [World side_stealer_morph] steals={total_steals}, dur={dur_actual:.2f}s (Pastel Pink Studio)")
    return {
        "mode": "side_stealer_morph",
        "world_renderer": "side_stealer",
        "bg_style": "pastel_pink",
        "light_ui": True,
        "show_eq": False,
        "duration": dur_actual,
        "subtitle_active": "SIDE STEALER  •  WAIT FOR THE SWAP!",
        "subtitle_done": f"ANSWER: {song['short_label']}",
        "headline": "EVERY HIT STEALS 1 SIDE!",
        "headline_done": "THEY COMPLETELY SWAPPED SHAPES!",
        "cta_done": "MIND BLOWN? RATE THIS 1-10!",
        "quiz_popup": {
            "header": "MUSIC QUIZ: CAN YOU NAME THIS SONG?",
            "cta": "DOUBLE TAP IF YOU KNOW THIS SONG!",
            "col_a": (232, 38, 128),
            "col_b": (42, 118, 245),
            "y_pos": 1390,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {song['short_label']}",
            "sub": f"{total_steals} STOLEN SIDES — SHAPES SWAPPED!",
            "badge": "COMMENT 'SWAPPED' IF YOU WATCHED TO 0:00!",
            "accent": (232, 42, 128),
            "y_pos": 1300,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
    }


def render_world_side_stealer(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    ws, ts = st["wall_sides"], st["thief_sides"]
    orad, trad = st["outer_r"], st["thief_r"]
    oa, ta = st["outer_ang"], st["thief_ang"]
    # Outer Rainbow Polygon Wall (high-contrast jewel colors on bright pastel pink!)
    w_pts = np.array([
        [int(CX + ox + math.cos(oa + 2 * math.pi * k / ws) * orad), int(CY + oy + math.sin(oa + 2 * math.pi * k / ws) * orad)]
        for k in range(ws)
    ], dtype=np.int32)
    cv2.polylines(canvas, [w_pts], True, (28, 34, 56), 14, cv2.LINE_AA)
    for k in range(ws):
        p1, p2 = tuple(w_pts[k]), tuple(w_pts[(k + 1) % ws])
        hue = int((k / max(1, ws)) * 180)
        bgr = cv2.cvtColor(np.uint8([[[hue, 220, 235]]]), cv2.COLOR_HSV2RGB)[0, 0]
        cv2.line(canvas, p1, p2, (int(bgr[0]), int(bgr[1]), int(bgr[2])), 8, cv2.LINE_AA)

    # Inner Side-Thief Polygon + Cute Mischievous Face!
    bx, by = st["bx"] + ox, st["by"] + oy
    t_pts = np.array([
        [int(bx + math.cos(ta + 2 * math.pi * k / ts) * trad), int(by + math.sin(ta + 2 * math.pi * k / ts) * trad)]
        for k in range(ts)
    ], dtype=np.int32)
    cv2.polylines(canvas, [t_pts], True, (24, 30, 50), 12, cv2.LINE_AA)
    cv2.polylines(canvas, [t_pts], True, (238, 42, 138), 7, cv2.LINE_AA)
    draw_character_orb(canvas, None, bx, by, 34.0, (255, 72, 148), vx=st["vx"], vy=st["vy"], mood="happy" if st["done"] else "normal", skin="cyber", crown=st["done"], sunglasses=st["done"], light_ui=True)

    # Crisp dark bold counters right underneath arena!
    lbl_w = f"WALL: {ws}-GON"
    lbl_t = f"THIEF: {ts}-GON"
    cv2.putText(canvas, lbl_w, (125 + ox, 1495 + oy), cv2.FONT_HERSHEY_DUPLEX, 1.05, (28, 38, 68), 3, cv2.LINE_AA)
    (tw_t, _), _ = cv2.getTextSize(lbl_t, cv2.FONT_HERSHEY_DUPLEX, 1.05, 3)
    cv2.putText(canvas, lbl_t, (W - 125 - tw_t + ox, 1495 + oy), cv2.FONT_HERSHEY_DUPLEX, 1.05, (212, 24, 110), 3, cv2.LINE_AA)


# =============================================================================
# WORLD 9: SIERPINSKI BEAT FRACTAL (4.3M VIEWS • 46x: 1 -> 59,049 TRIANGLES!)
# =============================================================================
def simulate_sierpinski_fractal(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 1009,
) -> dict[str, Any]:
    """1 Glowing Rainbow Triangle recursively flips & splits x3 on musical milestones up to 59,049 triangles!"""
    is_long = duration_tier == "full_50s"
    notes = song["notes"]

    # Build clean fractal triangle generations 0..6 (render crisp up to depth 6 = 729 sharp triangles + sparkle cascade up to 59,049!)
    top = (float(CX), 560.0)
    bl = (120.0, 1420.0)
    br = (float(W - 120), 1420.0)

    def _subdivide(tris: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]]):
        out = []
        for a, b, c in tris:
            ab = ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5)
            bc = ((b[0] + c[0]) * 0.5, (b[1] + c[1]) * 0.5)
            ca = ((c[0] + a[0]) * 0.5, (c[1] + a[1]) * 0.5)
            out.extend([(a, ab, ca), (ab, b, bc), (ca, bc, c)])
        return out

    gens = [[(top, bl, br)]]
    for _ in range(6):
        gens.append(_subdivide(gens[-1]))

    stages = [1, 3, 9, 27, 81, 243, 729, 2187, 6561, 19683, 59049] if is_long else [1, 3, 9, 27, 81, 243, 729, 59049]
    n_stages = len(stages)
    stage_dur = (43.5 / n_stages) if is_long else (5.1 / n_stages)
    end_pad = 2.2 if is_long else 1.1
    total_dur = n_stages * stage_dur + end_pad
    total_frames = int(round(total_dur * FPS))

    events: list[dict[str, Any]] = []
    frames: list[dict[str, Any]] = []
    note_idx = 0
    note_step = 0.25 if is_long else 0.16
    next_note_t = 0.0

    for fi in range(total_frames):
        t = fi * DT
        done = t >= n_stages * stage_dur
        si = min(n_stages - 1, int(t / stage_dur))
        local_u = 1.0 if done else ((t - si * stage_dur) / stage_dur)
        cnt_lbl = stages[si]
        gen_i = min(6, si)
        # Progressive reveal inside each stage!
        tris_all = gens[gen_i]
        vis_n = max(1, int(round(len(tris_all) * min(1.0, local_u * 1.15)))) if not done else len(tris_all)

        while (not done) and t >= next_note_t:
            is_st = abs(next_note_t - si * stage_dur) < note_step
            events.append({"t": next_note_t, "kind": "shatter" if is_st else "bounce", "ring": si % 8, "x": float(CX), "y": float(CY), "note": notes[note_idx % len(notes)], "beat_accent": (note_idx % 4 == 0) or is_st, "finale": False})
            note_idx += 1
            next_note_t += note_step

        if done and (not events or not events[-1].get("finale")):
            events.append({"t": t, "kind": "shatter", "ring": 7, "x": float(CX), "y": float(CY), "note": notes[note_idx % len(notes)], "beat_accent": True, "finale": True})
            note_idx += 1

        frames.append({
            "tris": tris_all[:vis_n],
            "count": cnt_lbl,
            "stage_i": si,
            "palette": palette,
            "t": t,
            "shake": 0.45 if (local_u < 0.08 and si > 0 and not done) else 0.0,
            "done": done,
            "t_since_done": (t - n_stages * stage_dur) if done else -1.0,
            "progress_num": 7 if done else min(6, int((si / max(1, n_stages - 1)) * 7)),
            "progress_den": 7,
            "hud_text": f"59,049 FRACTAL TRIANGLES COMPLETE!" if done else f"LEVEL {si+1}/{n_stages}   |   {cnt_lbl:,} TRIANGLES",
            "hud_urgency": "gold" if done else ("red" if si >= n_stages - 2 else "normal"),
        })

    print(f"  [World sierpinski_fractal] max=59,049, dur={total_dur:.2f}s, notes={note_idx}")
    return {
        "mode": "sierpinski_fractal",
        "world_renderer": "fractal",
        "bg_style": "deep_starfield",
        "show_eq": False,
        "duration": total_dur,
        "subtitle_active": "FRACTAL MUSIC  •  GUESS SONG ???",
        "subtitle_done": f"ANSWER: {song['short_label']}",
        "headline": "1 TRIANGLE SPLITS INTO 59,049!",
        "headline_done": "59,049 RAINBOW TRIANGLES!",
        "cta_done": "HOW HYPNOTIC WAS THIS? RATE 1-10!",
        "quiz_popup": {
            "header": "FRACTAL MUSIC QUIZ: NAME THIS SONG!",
            "cta": "DOUBLE TAP IF YOU KNOW THIS SONG!",
            "col_a": (255, 78, 178),
            "col_b": (56, 218, 255),
            "y_pos": 1390,
        },
        "celebration_popup": {
            "title": f"CONGRATS! {song['short_label']}",
            "sub": "ALL 59,049 TRIANGLES ALIGNED!",
            "badge": "COMMENT YOUR RATING 1-10 BELOW!",
            "accent": (178, 92, 255),
            "y_pos": 1300,
        },
        "events": events,
        "frames": frames,
        "notes_total": note_idx,
    }


def render_world_fractal(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    S = 0.25
    tris = st["tris"]
    pal = st["palette"]
    n_t = max(1, len(tris))
    t = st["t"]
    thick = 4 if n_t <= 27 else (2 if n_t <= 243 else 1)
    for i, (a, b, c) in enumerate(tris):
        col = pal[(i + int(t * 4)) % len(pal)]
        pts = np.array([[int(a[0] + ox), int(a[1] + oy)], [int(b[0] + ox), int(b[1] + oy)], [int(c[0] + ox), int(c[1] + oy)]], dtype=np.int32)
        if n_t >= 243:
            cv2.fillConvexPoly(canvas, pts, col, cv2.LINE_AA)
        else:
            cv2.polylines(canvas, [pts], True, col, thick, cv2.LINE_AA)
            cv2.polylines(glow, [(pts * S).astype(np.int32)], True, col, 2, cv2.LINE_AA)

    # Big Crisp Live Counter at Top Center!
    txt = f"{st['count']:,} TRIANGLES"
    (tw, _), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_DUPLEX, 1.35, 3)
    cv2.putText(canvas, txt, (CX - tw // 2 + ox, 515 + oy), cv2.FONT_HERSHEY_DUPLEX, 1.35, (255, 240, 140), 3, cv2.LINE_AA)


# =============================================================================
# WORLD 10: EMOTIONAL XYLOPHONE STORY (2.1M VIEWS • 40x — WARM CREAM PASTEL!)
# =============================================================================
def simulate_emotional_xylophone(
    song: dict[str, Any],
    palette: list[tuple[int, int, int]],
    duration_tier: str,
    seed: int = 1010,
) -> dict[str, Any]:
    """Warm Cream Pastel Studio! 7 colorful cartoon Xylophone Bars with expressive faces!
    Bars #1-6 laugh happily when struck; Bar #7 at the bottom has a crack + white bandage & cries T_T
    until the final note heals it into a giant joyful rainbow smile!"""
    is_long = duration_tier == "full_50s"
    notes = song["notes"]
    rng = np.random.default_rng(seed)

    bar_cols = [
        (168, 92, 246),   # Purple
        (68, 138, 255),   # Blue
        (46, 206, 152),   # Mint
        (98, 214, 72),    # Green
        (252, 208, 42),   # Yellow
        (255, 138, 52),   # Orange
        (255, 78, 108),   # Coral (Bar #7 — the cracked bar waiting to be played!)
    ]
    n_bars = 7
    y_start = 520.0
    bar_h = 112.0
    bar_gap = 22.0
    bar_widths = [540, 590, 640, 690, 740, 790, 840]

    target_dur = 44.5 if is_long else 5.2
    end_pad = 2.6 if is_long else 1.25
    step_dt = 0.27 if is_long else 0.19
    hit_times = []
    ta = 0.02
    while ta < target_dur - step_dt * 1.5:
        hit_times.append(ta)
        ta += step_dt
    hit_times.append(target_dur)  # Final magical healing strike on Bar #7!
    n_hits = len(hit_times)

    # Map every note BEFORE the last one ONLY to bars 0..5 so Bar #7 waits sadly until the very end!
    hit_bars = [int(notes[i % len(notes)] % 6) for i in range(n_hits - 1)] + [6]
    total_dur = target_dur + end_pad
    total_frames = int(round(total_dur * FPS))

    events: list[dict[str, Any]] = []
    for i, ht in enumerate(hit_times):
        is_fin = (i == n_hits - 1)
        events.append({
            "t": ht, "kind": "shatter" if is_fin else "bounce",
            "ring": hit_bars[i], "x": float(CX), "y": y_start + hit_bars[i] * (bar_h + bar_gap),
            "note": notes[i % len(notes)], "beat_accent": (i % 4 == 0) or is_fin, "finale": is_fin,
        })

    sparks: list[list[float]] = []
    frames: list[dict[str, Any]] = []
    bar_flash = [0.0] * n_bars
    bar_happy = [0.0] * n_bars
    last_i = -1
    healed = False

    for fi in range(total_frames):
        t = fi * DT
        while last_i + 1 < n_hits and t >= hit_times[last_i + 1]:
            last_i += 1
            bi = hit_bars[last_i]
            bar_flash[bi] = 1.0
            bar_happy[bi] = 1.2 if bi < 6 else 5.0
            by_hit = y_start + bi * (bar_h + bar_gap) + bar_h * 0.5
            if bi == 6:
                healed = True
                for k_s in range(95):
                    pa = float(rng.uniform(0, 2 * math.pi))
                    sp = float(rng.uniform(180, 740))
                    pc = bar_cols[k_s % n_bars]
                    sparks.append([float(CX), by_hit, math.cos(pa) * sp, math.sin(pa) * sp - 160, 1.15, float(rng.uniform(5.0, 10.0)), pc[0], pc[1], pc[2]])
            else:
                for _ in range(10):
                    pa = float(rng.uniform(-math.pi, 0))
                    sp = float(rng.uniform(150, 380))
                    pc = bar_cols[bi]
                    sparks.append([float(CX + rng.uniform(-160, 160)), by_hit - 30, math.cos(pa) * sp, math.sin(pa) * sp, 0.78, float(rng.uniform(4.0, 7.5)), pc[0], pc[1], pc[2]])

        # Smooth bouncy mallet orb jumping cleanly between active bars!
        cur_bi = hit_bars[max(0, last_i)]
        nxt_bi = hit_bars[min(n_hits - 1, last_i + 1)]
        if last_i < 0:
            my = y_start - 40
            mx = float(CX)
        elif last_i >= n_hits - 1:
            dt_end = t - hit_times[-1]
            my = y_start + 6 * (bar_h + bar_gap) - abs(math.sin(dt_end * 5.0)) * 55.0 * math.exp(-dt_end * 1.2)
            mx = float(CX)
        else:
            u = max(0.0, min(1.0, (t - hit_times[last_i]) / max(1e-4, hit_times[last_i + 1] - hit_times[last_i])))
            y0 = y_start + cur_bi * (bar_h + bar_gap) + bar_h * 0.35
            y1 = y_start + nxt_bi * (bar_h + bar_gap) + bar_h * 0.35
            my = y0 * (1 - u) + y1 * u - math.sin(u * math.pi) * 65.0
            mx = float(CX) + math.sin(u * math.pi) * (150.0 if last_i % 2 == 0 else -150.0)

        for i in range(n_bars):
            bar_flash[i] = max(0.0, bar_flash[i] - DT * 5.0)
            bar_happy[i] = max(0.0, bar_happy[i] - DT)
        sparks = _update_sparks(sparks, DT)

        frames.append({
            "bars": [
                (y_start + i * (bar_h + bar_gap), bar_h, bar_widths[i], bar_cols[i], bar_flash[i], bar_happy[i], i == 6 and not healed)
                for i in range(n_bars)
            ],
            "mallet": (mx, my),
            "healed": healed,
            "t": t,
            "sparks": [s.copy() for s in sparks],
            "shake": 0.7 if (healed and 0.0 <= t - target_dur <= 0.25) else 0.0,
            "done": healed,
            "t_since_done": (t - target_dur) if healed else -1.0,
            "progress_num": 7 if healed else min(6, int((t / target_dur) * 7)),
            "progress_den": 7,
            "hud_text": "BAR #7 FINALLY PLAYED & HEALED!" if healed else f"BAR #7 STILL WAITING...   |   NOTE {max(0, last_i):03d}",
            "hud_urgency": "gold" if healed else ("red" if t >= target_dur - 6.0 else "normal"),
        })

    print(f"  [World emotional_xylophone] hits={n_hits}, dur={total_dur:.2f}s (Warm Cream Story)")
    return {
        "mode": "emotional_xylophone",
        "world_renderer": "emo_xylo",
        "bg_style": "cream_pastel",
        "light_ui": True,
        "show_eq": False,
        "duration": total_dur,
        "subtitle_active": "THE BROKEN BAR  •  WAIT FOR THE END",
        "subtitle_done": f"SONG: {song['short_label']}",
        "headline": "THE BROKEN BAR NOBODY PLAYS...",
        "headline_done": "IT FINALLY GOT PLAYED!!",
        "cta_done": "COMMENT A HEART FOR BAR #7!",
        "quiz_popup": {
            "header": "WILL BAR #7 EVER GET PLAYED?  YES  VS  NO",
            "cta": "DOUBLE TAP TO CHEER FOR BAR #7!",
            "col_a": (255, 78, 108),
            "col_b": (252, 198, 36),
            "y_pos": 1410,
        },
        "celebration_popup": {
            "title": "CONGRATS! BAR #7 HEALED!",
            "sub": f"MELODY: {song['short_label']}",
            "badge": "COMMENT A HEART IF THAT MADE YOU SMILE!",
            "accent": (255, 78, 108),
            "y_pos": 1300,
        },
        "events": events,
        "frames": frames,
        "notes_total": n_hits,
    }


def render_world_emo_xylo(canvas: np.ndarray, glow: np.ndarray, st: dict[str, Any], ox: int, oy: int) -> None:
    t = st["t"]
    for idx, (by, bh, bw, col, fl, happy, is_broken) in enumerate(st["bars"]):
        recoil = int(fl * 10)
        x1 = int(CX - bw * 0.5 + ox)
        x2 = int(CX + bw * 0.5 + ox)
        y1 = int(by + recoil + oy)
        y2 = int(by + bh + recoil + oy)
        # Soft storybook drop shadow
        cv2.rectangle(canvas, (x1 + 8, y1 + 10), (x2 + 8, y2 + 10), (222, 210, 188), -1)
        dc = tuple(min(255, int(col[k] + (255 - col[k]) * fl * 0.5)) for k in range(3))
        cv2.rectangle(canvas, (x1, y1), (x2, y2), dc, -1)
        cv2.rectangle(canvas, (x1, y1), (x2, y2), (34, 38, 56), 5)
        # Brass xylophone screw pins left & right
        cv2.circle(canvas, (x1 + 38, (y1 + y2) // 2), 11, (255, 245, 220), -1, cv2.LINE_AA)
        cv2.circle(canvas, (x2 - 38, (y1 + y2) // 2), 11, (255, 245, 220), -1, cv2.LINE_AA)
        cv2.circle(canvas, (x1 + 38, (y1 + y2) // 2), 11, (34, 38, 56), 3, cv2.LINE_AA)
        cv2.circle(canvas, (x2 - 38, (y1 + y2) // 2), 11, (34, 38, 56), 3, cv2.LINE_AA)

        # Cute Cartoon Face centered on EVERY xylophone bar!
        fx, fy = CX + ox, (y1 + y2) // 2
        if is_broken:
            # Sad teary eyes + white bandage plaster + jagged crack!
            for sgn in (-1, 1):
                cv2.circle(canvas, (fx + sgn * 48, fy - 10), 17, (255, 255, 255), -1, cv2.LINE_AA)
                cv2.circle(canvas, (fx + sgn * 48, fy - 10), 17, (28, 32, 46), 3, cv2.LINE_AA)
                cv2.circle(canvas, (fx + sgn * 48, fy - 6), 8, (28, 32, 46), -1, cv2.LINE_AA)
                # Animated falling blue teardrop!
                tear_y = fy + 10 + int(((t * 32 + idx * 10) % 26))
                cv2.circle(canvas, (fx + sgn * 56, tear_y), 7, (78, 198, 255), -1, cv2.LINE_AA)
            cv2.ellipse(canvas, (fx, fy + 26), (22, 12), 0, 200, 340, (28, 32, 46), 4, cv2.LINE_AA)
            # Jagged crack & white bandage plaster on right side of bar #7!
            cv2.line(canvas, (fx + 140, y1), (fx + 122, fy), (28, 32, 46), 5, cv2.LINE_AA)
            cv2.line(canvas, (fx + 122, fy), (fx + 148, y2), (28, 32, 46), 5, cv2.LINE_AA)
            pts_b = np.array([[fx + 105, fy - 24], [fx + 175, fy - 6], [fx + 168, fy + 22], [fx + 98, fy + 4]], dtype=np.int32)
            cv2.fillConvexPoly(canvas, pts_b, (255, 248, 236), cv2.LINE_AA)
            cv2.polylines(canvas, [pts_b], True, (34, 38, 56), 3, cv2.LINE_AA)
        elif happy > 0.05:
            # Joyful laughing eyes ^ ^ + wide happy open grin!
            for sgn in (-1, 1):
                cv2.ellipse(canvas, (fx + sgn * 48, fy - 4), (18, 14), 0, 195, 345, (28, 32, 46), 5, cv2.LINE_AA)
            cv2.ellipse(canvas, (fx, fy + 10), (28, 22), 0, 0, 180, (28, 32, 46), -1, cv2.LINE_AA)
            cv2.ellipse(canvas, (fx, fy + 20), (16, 10), 0, 0, 180, (255, 118, 148), -1, cv2.LINE_AA)
        else:
            # Cute alert eyes waiting for next beat!
            for sgn in (-1, 1):
                cv2.circle(canvas, (fx + sgn * 48, fy - 8), 16, (255, 255, 255), -1, cv2.LINE_AA)
                cv2.circle(canvas, (fx + sgn * 48, fy - 8), 16, (28, 32, 46), 3, cv2.LINE_AA)
                cv2.circle(canvas, (fx + sgn * 48, fy - 8), 8, (28, 32, 46), -1, cv2.LINE_AA)
                cv2.circle(canvas, (fx + sgn * 45, fy - 11), 3, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.ellipse(canvas, (fx, fy + 16), (18, 10), 0, 15, 165, (28, 32, 46), 4, cv2.LINE_AA)

    # Bouncy Golden Mallet Orb jumping between bars!
    mx, my = int(st["mallet"][0] + ox), int(st["mallet"][1] + oy)
    cv2.circle(canvas, (mx + 4, my + 6), 24, (200, 188, 168), -1, cv2.LINE_AA)
    cv2.circle(canvas, (mx, my), 24, (28, 34, 52), -1, cv2.LINE_AA)
    cv2.circle(canvas, (mx, my), 19, (255, 212, 48), -1, cv2.LINE_AA)
    cv2.circle(canvas, (mx - 6, my - 6), 6, (255, 255, 255), -1, cv2.LINE_AA)

    for px, py, _vx, _vy, life, psz, cr, cg, cb in st["sparks"]:
        sxi, syi = int(px + ox), int(py + oy)
        if 0 <= sxi < W and 0 <= syi < H:
            cv2.circle(canvas, (sxi, syi), max(3, int(psz * life)), (int(cr), int(cg), int(cb)), -1, cv2.LINE_AA)


# =============================================================================
# V10 REGISTRIES FOR CLEAN IMPORT INTO visual_worlds.py
# =============================================================================
V10_WORLD_MODES = {
    "fire_vs_water": simulate_fire_vs_water,
    "split_100_vs_speed": simulate_split_100_vs_speed,
    "piano_survival": simulate_piano_survival,
    "red_vs_blue_territory": simulate_red_vs_blue_territory,
    "glass_floors_drop": simulate_glass_floors_drop,
    "flag_sound_scanner": simulate_flag_sound_scanner,
    "exponential_rays": simulate_exponential_rays,
    "side_stealer_morph": simulate_side_stealer_morph,
    "sierpinski_fractal": simulate_sierpinski_fractal,
    "emotional_xylophone": simulate_emotional_xylophone,
}

V10_WORLD_RENDERERS = {
    "fire_water": render_world_fire_water,
    "split_speed": render_world_split_speed,
    "piano_survival": render_world_piano_survival,
    "red_blue": render_world_red_blue,
    "glass_drop": render_world_glass_drop,
    "flag_scanner": render_world_flag_scanner,
    "exp_rays": render_world_exp_rays,
    "side_stealer": render_world_side_stealer,
    "fractal": render_world_fractal,
    "emo_xylo": render_world_emo_xylo,
}
