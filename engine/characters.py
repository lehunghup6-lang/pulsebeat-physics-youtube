"""Procedural 60fps Expressive Characters, Weapons, Faction Skins & Interactive Quiz/Winner Popups.

Zero external assets, 100% original crisp vector math (OpenCV + Pillow cached typography):
  - Reactive Expressive Faces (eyes track velocity, >_< impact wince, angry rage brows, cool winner shades + crown)
  - Elastic Squash & Stretch on collisions
  - Rotating Faction / Nation / Animal / Weapon skins (0% copyright, 0% COPPA)
  - Sleek animated "DOUBLE TAP TO CHOOSE THE WINNER!" Quiz Popup at start (0.0s-2.4s)
  - Celebratory "CONGRATS! [WINNER] WINS!" Popup + Crown at end
"""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from config.settings import find_font_path
from engine.physics_modes import H, W

# =============================================================================
# 1. CLEAN ORIGINAL CHARACTER MATCHUPS (0% COPYRIGHT, HIGH GLOBAL ENGAGEMENT)
# =============================================================================
WEAPON_LOADOUTS: list[dict[str, Any]] = [
    {"id": "blade", "name": "BLADE", "weapon": "blade", "skin": "cyber", "col": (34, 211, 238), "accent": (180, 248, 255)},
    {"id": "hammer", "name": "HAMMER", "weapon": "hammer", "skin": "flame", "col": (250, 195, 28), "accent": (255, 240, 165)},
    {"id": "saw", "name": "BUZZSAW", "weapon": "saw", "skin": "horns", "col": (255, 76, 118), "accent": (255, 195, 210)},
    {"id": "spear", "name": "LANCE", "weapon": "spear", "skin": "star", "col": (178, 102, 255), "accent": (235, 205, 255)},
    {"id": "shield", "name": "AEGIS", "weapon": "shield", "skin": "frost", "col": (52, 224, 148), "accent": (195, 255, 228)},
]

FACTION_MATCHUPS_2P: list[list[dict[str, Any]]] = [
    [
        {"name": "USA", "skin": "flag_usa", "col": (66, 145, 255)},
        {"name": "JAPAN", "skin": "flag_jpn", "col": (255, 78, 98)},
    ],
    [
        {"name": "ZEUS", "skin": "star", "col": (255, 208, 38)},
        {"name": "POSEIDON", "skin": "frost", "col": (34, 214, 255)},
    ],
    [
        {"name": "VIETNAM", "skin": "flag_vnm", "col": (245, 58, 62)},
        {"name": "BRAZIL", "skin": "flag_bra", "col": (46, 214, 118)},
    ],
    [
        {"name": "DRAGON", "skin": "flame", "col": (255, 92, 46)},
        {"name": "SHADOW", "skin": "horns", "col": (188, 72, 255)},
    ],
    [
        {"name": "CAT", "skin": "cat", "col": (255, 110, 168)},
        {"name": "DOG", "skin": "dog", "col": (250, 196, 48)},
    ],
    [
        {"name": "KOREA", "skin": "flag_kor", "col": (255, 96, 128)},
        {"name": "GERMANY", "skin": "flag_ger", "col": (250, 204, 28)},
    ],
    [
        {"name": "SAMURAI", "skin": "cyber", "col": (56, 218, 248)},
        {"name": "SPARTAN", "skin": "flame", "col": (255, 78, 86)},
    ],
    [
        {"name": "FRANCE", "skin": "flag_fra", "col": (82, 138, 255)},
        {"name": "UK", "skin": "flag_uk", "col": (255, 78, 108)},
    ],
    [
        {"name": "BLAZE", "skin": "flame", "col": (255, 92, 62)},
        {"name": "FROST", "skin": "frost", "col": (38, 214, 255)},
    ],
    [
        {"name": "TITAN", "skin": "star", "col": (255, 196, 36)},
        {"name": "NINJA", "skin": "horns", "col": (232, 78, 255)},
    ],
]

CAR_MATCHUPS_2P: list[list[dict[str, Any]]] = [
    [
        {"name": "RED GT", "skin": "car", "col": (255, 62, 78), "accent": (255, 224, 110)},
        {"name": "CYAN F1", "skin": "car", "col": (34, 214, 255), "accent": (230, 252, 255)},
    ],
    [
        {"name": "USA GT", "skin": "car", "col": (58, 132, 255), "accent": (255, 78, 92)},
        {"name": "JAPAN F1", "skin": "car", "col": (248, 250, 255), "accent": (235, 38, 62)},
    ],
    [
        {"name": "GOLD TURBO", "skin": "car", "col": (252, 198, 28), "accent": (255, 250, 215)},
        {"name": "VIPER PURPLE", "skin": "car", "col": (192, 78, 255), "accent": (56, 232, 196)},
    ],
    [
        {"name": "VIETNAM GT", "skin": "car", "col": (238, 42, 52), "accent": (255, 224, 38)},
        {"name": "BRAZIL F1", "skin": "car", "col": (36, 206, 102), "accent": (255, 218, 34)},
    ],
]


def pick_car_matchup(seed: int) -> list[dict[str, Any]]:
    return [dict(item) for item in CAR_MATCHUPS_2P[abs(seed) % len(CAR_MATCHUPS_2P)]]

FACTION_MATCHUPS_3P: list[list[dict[str, Any]]] = [
    [
        {"name": "BLAZE", "skin": "flame", "col": (255, 86, 68)},
        {"name": "VOLT", "skin": "star", "col": (250, 208, 32)},
        {"name": "FROST", "skin": "frost", "col": (34, 214, 255)},
    ],
    [
        {"name": "USA", "skin": "flag_usa", "col": (66, 145, 255)},
        {"name": "JAPAN", "skin": "flag_jpn", "col": (255, 78, 98)},
        {"name": "BRAZIL", "skin": "flag_bra", "col": (46, 214, 118)},
    ],
    [
        {"name": "CAT", "skin": "cat", "col": (255, 108, 168)},
        {"name": "DOG", "skin": "dog", "col": (250, 196, 48)},
        {"name": "FOX", "skin": "horns", "col": (255, 128, 42)},
    ],
]

SOLO_MASCOT_SKINS = ["cyber", "cat", "flame", "star", "frost"]


def pick_faction_matchup(seed: int, count: int = 2) -> list[dict[str, Any]]:
    pool = FACTION_MATCHUPS_3P if count >= 3 else FACTION_MATCHUPS_2P
    return [dict(item) for item in pool[abs(seed) % len(pool)]]


def pick_weapon_duel(seed: int) -> tuple[dict[str, Any], dict[str, Any]]:
    pairs = [
        (0, 1),  # BLADE vs HAMMER
        (0, 2),  # BLADE vs BUZZSAW
        (1, 3),  # HAMMER vs LANCE
        (2, 4),  # BUZZSAW vs AEGIS
        (0, 4),  # BLADE vs AEGIS
        (1, 2),  # HAMMER vs BUZZSAW
        (3, 4),  # LANCE vs AEGIS
        (0, 3),  # BLADE vs LANCE
    ]
    i, j = pairs[abs(seed) % len(pairs)]
    return dict(WEAPON_LOADOUTS[i]), dict(WEAPON_LOADOUTS[j])


# =============================================================================
# 2. CACHED FONT LOADER & ALPHA COMPOSITING HELPERS
# =============================================================================
@lru_cache(maxsize=24)
def _font_bold(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(find_font_path("Montserrat-ExtraBold.ttf")), size)
    except Exception:
        return ImageFont.load_default()


@lru_cache(maxsize=24)
def _font_reg(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(find_font_path("Montserrat-SemiBold.ttf")), size)
    except Exception:
        return ImageFont.load_default()


def _alpha_blit(canvas: np.ndarray, rgba: np.ndarray, x0: int, y0: int, opacity: float = 1.0) -> None:
    """Fast vectorized RGBA alpha-blend onto RGB canvas with bounds clipping."""
    if opacity <= 0.01:
        return
    h, w = rgba.shape[:2]
    ch, cw = canvas.shape[:2]
    sx1 = max(0, -x0)
    sy1 = max(0, -y0)
    dx1 = max(0, x0)
    dy1 = max(0, y0)
    dx2 = min(cw, x0 + w)
    dy2 = min(ch, y0 + h)
    if dx2 <= dx1 or dy2 <= dy1:
        return
    sub = rgba[sy1 : sy1 + (dy2 - dy1), sx1 : sx1 + (dx2 - dx1)]
    a = (sub[:, :, 3:4].astype(np.float32) / 255.0) * float(min(1.0, opacity))
    dst = canvas[dy1:dy2, dx1:dx2].astype(np.float32)
    src = sub[:, :, :3].astype(np.float32)
    canvas[dy1:dy2, dx1:dx2] = np.clip(src * a + dst * (1.0 - a), 0, 255).astype(np.uint8)


# =============================================================================
# 3. EXPRESSIVE CHARACTER ORB RENDERER (SKIN + SQUASH/STRETCH + REACTIVE FACE)
# =============================================================================
def _draw_flag_fill(canvas: np.ndarray, cx: int, cy: int, r: int, skin: str) -> bool:
    """Draws crisp geometric flag pattern clipped cleanly inside a circle."""
    if not skin.startswith("flag_"):
        return False
    d = r * 2 + 2
    patch = np.zeros((d, d, 3), dtype=np.uint8)
    mask = np.zeros((d, d), dtype=np.uint8)
    c = r + 1
    cv2.circle(mask, (c, c), r, 255, -1, cv2.LINE_AA)

    if skin == "flag_usa":
        stripe_h = max(3, d // 7)
        for i in range(8):
            col = (224, 42, 62) if i % 2 == 0 else (246, 248, 255)
            cv2.rectangle(patch, (0, i * stripe_h), (d, (i + 1) * stripe_h), col, -1)
        cv2.rectangle(patch, (0, 0), (int(d * 0.52), int(d * 0.52)), (28, 66, 178), -1)
        for sx in (0.18, 0.34):
            for sy in (0.20, 0.36):
                cv2.circle(patch, (int(d * sx), int(d * sy)), max(2, r // 11), (255, 255, 255), -1, cv2.LINE_AA)
    elif skin == "flag_jpn":
        patch[:, :] = (248, 249, 252)
        cv2.circle(patch, (c, c), max(5, int(r * 0.52)), (228, 32, 58), -1, cv2.LINE_AA)
    elif skin == "flag_bra":
        patch[:, :] = (26, 178, 86)
        pts = np.array([[c, int(c - r * 0.68)], [int(c + r * 0.78), c], [c, int(c + r * 0.68)], [int(c - r * 0.78), c]], dtype=np.int32)
        cv2.fillConvexPoly(patch, pts, (250, 214, 28), cv2.LINE_AA)
        cv2.circle(patch, (c, c), max(4, int(r * 0.36)), (26, 68, 178), -1, cv2.LINE_AA)
    elif skin == "flag_fra":
        t1, t2 = d // 3, (2 * d) // 3
        patch[:, :t1] = (32, 82, 212)
        patch[:, t1:t2] = (246, 248, 252)
        patch[:, t2:] = (232, 46, 62)
    elif skin == "flag_ger":
        t1, t2 = d // 3, (2 * d) // 3
        patch[:t1, :] = (28, 30, 38)
        patch[t1:t2, :] = (224, 38, 48)
        patch[t2:, :] = (252, 204, 24)
    elif skin == "flag_kor":
        patch[:, :] = (246, 248, 252)
        cv2.ellipse(patch, (c, c), (int(r * 0.48), int(r * 0.48)), 0, 180, 360, (226, 44, 62), -1, cv2.LINE_AA)
        cv2.ellipse(patch, (c, c), (int(r * 0.48), int(r * 0.48)), 0, 0, 180, (32, 84, 208), -1, cv2.LINE_AA)
    elif skin == "flag_vnm":
        patch[:, :] = (224, 34, 44)
        star_pts = []
        for k in range(10):
            ang = -math.pi * 0.5 + k * math.pi / 5.0
            rr = r * (0.56 if k % 2 == 0 else 0.23)
            star_pts.append([int(c + math.cos(ang) * rr), int(c + math.sin(ang) * rr)])
        cv2.fillPoly(patch, [np.array(star_pts, dtype=np.int32)], (255, 224, 38), cv2.LINE_AA)
    elif skin == "flag_uk":
        patch[:, :] = (24, 58, 168)
        cv2.line(patch, (0, 0), (d, d), (248, 249, 255), max(4, r // 4), cv2.LINE_AA)
        cv2.line(patch, (d, 0), (0, d), (248, 249, 255), max(4, r // 4), cv2.LINE_AA)
        cv2.line(patch, (c, 0), (c, d), (248, 249, 255), max(6, r // 3), cv2.LINE_AA)
        cv2.line(patch, (0, c), (d, c), (248, 249, 255), max(6, r // 3), cv2.LINE_AA)
        cv2.line(patch, (c, 0), (c, d), (228, 36, 54), max(3, r // 5), cv2.LINE_AA)
        cv2.line(patch, (0, c), (d, c), (228, 36, 54), max(3, r // 5), cv2.LINE_AA)
    elif skin == "flag_mex":
        t1, t2 = d // 3, (2 * d) // 3
        patch[:, :t1] = (18, 148, 74)
        patch[:, t1:t2] = (248, 249, 252)
        patch[:, t2:] = (222, 36, 48)
        cv2.circle(patch, (c, c), max(5, int(r * 0.25)), (158, 108, 52), -1, cv2.LINE_AA)
    elif skin == "flag_ita":
        t1, t2 = d // 3, (2 * d) // 3
        patch[:, :t1] = (22, 154, 74)
        patch[:, t1:t2] = (248, 249, 252)
        patch[:, t2:] = (226, 38, 52)
    elif skin == "flag_egy":
        t1, t2 = d // 3, (2 * d) // 3
        patch[:t1, :] = (220, 32, 42)
        patch[t1:t2, :] = (248, 249, 252)
        patch[t2:, :] = (24, 26, 34)
        cv2.circle(patch, (c, c), max(5, int(r * 0.22)), (222, 174, 38), -1, cv2.LINE_AA)
    elif skin == "flag_can":
        t1, t2 = d // 4, d - d // 4
        patch[:, :t1] = (226, 32, 46)
        patch[:, t1:t2] = (248, 249, 252)
        patch[:, t2:] = (226, 32, 46)
        mr = max(6, int(r * 0.42))
        pts = np.array([
            [c, c - mr], [c + mr // 3, c - mr // 3], [c + mr, c - mr // 4],
            [c + mr // 2, c + mr // 5], [c + int(mr * 0.7), c + int(mr * 0.65)],
            [c, c + mr // 2], [c - int(mr * 0.7), c + int(mr * 0.65)],
            [c - mr // 2, c + mr // 5], [c - mr, c - mr // 4], [c - mr // 3, c - mr // 3],
        ], dtype=np.int32)
        cv2.fillPoly(patch, [pts], (226, 32, 46), cv2.LINE_AA)
    else:
        return False

    x1, y1 = cx - c, cy - c
    ch, cw = canvas.shape[:2]
    sx1, sy1 = max(0, -x1), max(0, -y1)
    dx1, dy1 = max(0, x1), max(0, y1)
    dx2, dy2 = min(cw, x1 + d), min(ch, y1 + d)
    if dx2 > dx1 and dy2 > dy1:
        m_sub = mask[sy1 : sy1 + (dy2 - dy1), sx1 : sx1 + (dx2 - dx1)] > 120
        p_sub = patch[sy1 : sy1 + (dy2 - dy1), sx1 : sx1 + (dx2 - dx1)]
        roi = canvas[dy1:dy2, dx1:dx2]
        roi[m_sub] = p_sub[m_sub]
    return True


def draw_character_orb(
    canvas: np.ndarray,
    glow: np.ndarray | None,
    x: float,
    y: float,
    r: float,
    col: tuple[int, int, int],
    vx: float = 0.0,
    vy: float = 0.0,
    mood: str = "normal",
    skin: str = "cyber",
    squash: float = 0.0,
    crown: bool = False,
    sunglasses: bool = False,
    light_ui: bool = False,
    scale_glow: float = 0.25,
) -> None:
    """Draws an expressive 60fps cartoon-neon character orb with tracking eyes, squash/stretch & accessories."""
    xi, yi = int(round(x)), int(round(y))
    ri = max(12, int(round(r)))
    if xi < -ri * 2 or xi > W + ri * 2 or yi < -ri * 2 or yi > H + ri * 2:
        return

    # Optional neon bloom halo (skipped on bright Light Studio)
    if glow is not None and not light_ui:
        S = scale_glow
        gcol = (255, 65, 65) if mood == "rage" else col
        cv2.circle(glow, (int(xi * S), int(yi * S)), max(4, int((ri + 12) * S)), gcol, -1, cv2.LINE_AA)

    # Accessories behind sphere (ears / horns / flame hair!)
    if skin == "cat":
        ear_h = int(ri * 0.62)
        for sgn in (-1, 1):
            pts = np.array([
                [xi + sgn * int(ri * 0.78), yi - int(ri * 0.32)],
                [xi + sgn * int(ri * 0.92), yi - int(ri * 0.98) - ear_h // 5],
                [xi + sgn * int(ri * 0.22), yi - int(ri * 0.78)],
            ], dtype=np.int32)
            cv2.fillConvexPoly(canvas, pts, col, cv2.LINE_AA)
            cv2.polylines(canvas, [pts], True, (24, 30, 48) if light_ui else (245, 250, 255), 2, cv2.LINE_AA)
    elif skin == "dog":
        for sgn in (-1, 1):
            ear_col = tuple(max(20, int(c * 0.68)) for c in col)
            cv2.ellipse(
                canvas,
                (xi + sgn * int(ri * 0.95), yi + int(ri * 0.08)),
                (max(5, int(ri * 0.34)), max(8, int(ri * 0.62))),
                sgn * 18, 0, 360, ear_col, -1, cv2.LINE_AA,
            )
    elif skin == "horns":
        for sgn in (-1, 1):
            pts = np.array([
                [xi + sgn * int(ri * 0.62), yi - int(ri * 0.56)],
                [xi + sgn * int(ri * 0.98), yi - int(ri * 1.15)],
                [xi + sgn * int(ri * 0.28), yi - int(ri * 0.82)],
            ], dtype=np.int32)
            cv2.fillConvexPoly(canvas, pts, (255, 232, 120), cv2.LINE_AA)
    elif skin == "flame":
        pts = np.array([
            [xi - int(ri * 0.42), yi - int(ri * 0.72)],
            [xi - int(ri * 0.14), yi - int(ri * 1.28)],
            [xi + int(ri * 0.10), yi - int(ri * 0.95)],
            [xi + int(ri * 0.30), yi - int(ri * 1.24)],
            [xi + int(ri * 0.45), yi - int(ri * 0.72)],
        ], dtype=np.int32)
        cv2.fillPoly(canvas, [pts], (255, 214, 52), cv2.LINE_AA)

    # Elastic squash & stretch body axes!
    sq = max(0.0, min(0.32, float(squash)))
    rx = max(8, int(round(ri * (1.0 + sq))))
    ry = max(8, int(round(ri * (1.0 - sq * 0.72))))
    body_ang = math.degrees(math.atan2(vy, vx)) if math.hypot(vx, vy) > 40 else 0.0

    # Soft shadow on Light Studio
    if light_ui:
        cv2.ellipse(canvas, (xi + 5, yi + 8), (rx, ry), body_ang, 0, 360, (192, 198, 214), -1, cv2.LINE_AA)

    # Outer rim & main body fill
    is_flag = skin.startswith("flag_")
    if is_flag:
        cv2.circle(canvas, (xi, yi), ri + 3, (28, 34, 52) if light_ui else (245, 248, 255), -1, cv2.LINE_AA)
        _draw_flag_fill(canvas, xi, yi, ri, skin)
    else:
        rim_col = (255, 72, 72) if mood == "rage" else ((24, 30, 48) if light_ui else (240, 246, 255))
        cv2.ellipse(canvas, (xi, yi), (rx + 3, ry + 3), body_ang, 0, 360, rim_col, -1, cv2.LINE_AA)
        cv2.ellipse(canvas, (xi, yi), (rx, ry), body_ang, 0, 360, col, -1, cv2.LINE_AA)
        # Glossy specular crescent
        hi_col = tuple(min(255, int(c + 72)) for c in col)
        cv2.circle(canvas, (xi - int(ri * 0.30), yi - int(ri * 0.32)), max(3, int(ri * 0.24)), hi_col, -1, cv2.LINE_AA)

    # Eye look direction derived from velocity vector
    spd = math.hypot(vx, vy)
    lx = (vx / spd) * min(ri * 0.16, 5.0) if spd > 30 else 0.0
    ly = (vy / spd) * min(ri * 0.14, 4.0) if spd > 30 else 0.0
    ex_off = max(5, int(ri * 0.34))
    ey = yi - int(ri * 0.08) + int(ly * 0.45)
    er = max(4, int(ri * 0.25))

    if sunglasses:
        # Cool winner sunglasses!
        gw = max(6, int(ri * 0.38))
        gh = max(5, int(ri * 0.26))
        cv2.rectangle(canvas, (xi - ex_off - gw // 2, ey - gh // 2), (xi - ex_off + gw // 2 + 2, ey + gh // 2), (14, 18, 28), -1)
        cv2.rectangle(canvas, (xi + ex_off - gw // 2 - 2, ey - gh // 2), (xi + ex_off + gw // 2, ey + gh // 2), (14, 18, 28), -1)
        cv2.line(canvas, (xi - ex_off, ey - 2), (xi + ex_off, ey - 2), (245, 250, 255), 3, cv2.LINE_AA)
        # Diagonal white shine on shades
        cv2.line(canvas, (xi - ex_off - gw // 3, ey - gh // 3), (xi - ex_off, ey + gh // 4), (255, 255, 255), 2, cv2.LINE_AA)
        cv2.line(canvas, (xi + ex_off - gw // 3, ey - gh // 3), (xi + ex_off, ey + gh // 4), (255, 255, 255), 2, cv2.LINE_AA)
        # Big confident smile
        cv2.ellipse(canvas, (xi, yi + int(ri * 0.26)), (int(ri * 0.28), int(ri * 0.18)), 0, 10, 170, (20, 24, 34), 3, cv2.LINE_AA)
    elif mood == "hit":
        # Cartoon impact wince > <
        s = max(4, int(ri * 0.22))
        for sgn in (-1, 1):
            ex = xi + sgn * ex_off
            cv2.line(canvas, (ex - sgn * s, ey - s), (ex + sgn * (s // 2), ey), (18, 22, 34), 3, cv2.LINE_AA)
            cv2.line(canvas, (ex - sgn * s, ey + s), (ex + sgn * (s // 2), ey), (18, 22, 34), 3, cv2.LINE_AA)
        cv2.circle(canvas, (xi, yi + int(ri * 0.30)), max(3, int(ri * 0.14)), (18, 22, 34), -1, cv2.LINE_AA)
    else:
        # Expressive white eyes + tracking dark pupils!
        for sgn in (-1, 1):
            ex = xi + sgn * ex_off + int(lx * 0.35)
            cv2.circle(canvas, (ex, ey), er + 1, (18, 22, 34), -1, cv2.LINE_AA)
            cv2.circle(canvas, (ex, ey), er, (255, 255, 255), -1, cv2.LINE_AA)
            px = ex + int(lx * 0.72)
            py = ey + int(ly * 0.65)
            pr = max(2, int(er * 0.56))
            cv2.circle(canvas, (px, py), pr, (14, 18, 28), -1, cv2.LINE_AA)
            cv2.circle(canvas, (px - max(1, pr // 2), py - max(1, pr // 2)), max(1, pr // 3), (255, 255, 255), -1, cv2.LINE_AA)

        if mood == "rage":
            # Angry V-eyebrows + blue panic sweat drop!
            cv2.line(canvas, (xi - ex_off - er, ey - er - 4), (xi - 2, ey - er // 2 + 2), (18, 22, 34), 4, cv2.LINE_AA)
            cv2.line(canvas, (xi + ex_off + er, ey - er - 4), (xi + 2, ey - er // 2 + 2), (18, 22, 34), 4, cv2.LINE_AA)
            cv2.ellipse(canvas, (xi, yi + int(ri * 0.36)), (int(ri * 0.24), int(ri * 0.14)), 0, 200, 340, (18, 22, 34), 3, cv2.LINE_AA)
            # Sweat drop on temple
            cv2.circle(canvas, (xi + int(ri * 0.76), yi - int(ri * 0.32)), max(3, int(ri * 0.16)), (90, 215, 255), -1, cv2.LINE_AA)
        elif mood == "happy":
            cv2.ellipse(canvas, (xi, yi + int(ri * 0.24)), (int(ri * 0.30), int(ri * 0.22)), 0, 10, 170, (18, 22, 34), -1, cv2.LINE_AA)
        else:
            cv2.ellipse(canvas, (xi, yi + int(ri * 0.24)), (int(ri * 0.22), int(ri * 0.13)), 0, 15, 165, (18, 22, 34), 3, cv2.LINE_AA)

    # Golden Winner / Leader Crown floating above head!
    if crown:
        cw = int(ri * 0.72)
        ch_h = int(ri * 0.56)
        cy_b = yi - ri - 6
        pts_c = np.array([
            [xi - cw, cy_b],
            [xi - cw - 4, cy_b - ch_h],
            [xi - cw // 3, cy_b - ch_h // 2],
            [xi, cy_b - int(ch_h * 1.25)],
            [xi + cw // 3, cy_b - ch_h // 2],
            [xi + cw + 4, cy_b - ch_h],
            [xi + cw, cy_b],
        ], dtype=np.int32)
        cv2.fillPoly(canvas, [pts_c], (255, 212, 38), cv2.LINE_AA)
        cv2.polylines(canvas, [pts_c], True, (28, 22, 10) if light_ui else (255, 248, 200), 2, cv2.LINE_AA)


# =============================================================================
# 4. ROTATING VECTOR WEAPONS (FOR WEAPON BALL ARENA BATTLE)
# =============================================================================
def draw_weapon(
    canvas: np.ndarray,
    glow: np.ndarray,
    x: float,
    y: float,
    r: float,
    angle: float,
    weapon_type: str,
    col: tuple[int, int, int],
    flash: float = 0.0,
) -> tuple[float, float]:
    """Draws glowing vector weapon mounted on fighter (x, y) and returns weapon tip (tx, ty)."""
    S = 0.25
    ca, sa = math.cos(angle), math.sin(angle)
    px_n, py_n = -sa, ca
    dc = tuple(min(255, int(col[c] + (255 - col[c]) * flash * 0.7)) for c in range(3))

    if weapon_type == "blade":
        # Sleek neon katana / energy sword
        reach = r + 96.0
        base = (x + ca * (r + 4), y + sa * (r + 4))
        hilt = (x + ca * (r + 22), y + sa * (r + 22))
        tip = (x + ca * reach, y + sa * reach)
        # Crossguard
        g1 = (int(hilt[0] - px_n * 18), int(hilt[1] - py_n * 18))
        g2 = (int(hilt[0] + px_n * 18), int(hilt[1] + py_n * 18))
        p_b = (int(base[0]), int(base[1]))
        p_t = (int(tip[0]), int(tip[1]))
        cv2.line(glow, (int(p_b[0] * S), int(p_b[1] * S)), (int(p_t[0] * S), int(p_t[1] * S)), dc, 5, cv2.LINE_AA)
        # Tapered blade polygon
        pts = np.array([
            [hilt[0] - px_n * 8, hilt[1] - py_n * 8],
            [hilt[0] + px_n * 8, hilt[1] + py_n * 8],
            [tip[0], tip[1]],
        ], dtype=np.int32)
        cv2.fillConvexPoly(canvas, pts, dc, cv2.LINE_AA)
        cv2.line(canvas, (int(hilt[0]), int(hilt[1])), p_t, (250, 254, 255), 4, cv2.LINE_AA)
        cv2.line(canvas, p_b, (int(hilt[0]), int(hilt[1])), (200, 210, 230), 8, cv2.LINE_AA)
        cv2.line(canvas, g1, g2, (250, 224, 96), 7, cv2.LINE_AA)
        return tip

    if weapon_type == "hammer":
        # Heavy Thunder War-Hammer
        reach = r + 82.0
        base = (x + ca * (r + 4), y + sa * (r + 4))
        head_c = (x + ca * reach, y + sa * reach)
        cv2.line(canvas, (int(base[0]), int(base[1])), (int(head_c[0]), int(head_c[1])), (185, 198, 224), 10, cv2.LINE_AA)
        hw, hh = 34.0, 20.0
        pts = np.array([
            [head_c[0] - ca * hh - px_n * hw, head_c[1] - sa * hh - py_n * hw],
            [head_c[0] + ca * hh - px_n * hw, head_c[1] + sa * hh - py_n * hw],
            [head_c[0] + ca * hh + px_n * hw, head_c[1] + sa * hh + py_n * hw],
            [head_c[0] - ca * hh + px_n * hw, head_c[1] - sa * hh + py_n * hw],
        ], dtype=np.int32)
        cv2.circle(glow, (int(head_c[0] * S), int(head_c[1] * S)), max(5, int(36 * S)), dc, -1, cv2.LINE_AA)
        cv2.fillConvexPoly(canvas, pts, dc, cv2.LINE_AA)
        cv2.polylines(canvas, [pts], True, (255, 252, 230), 3, cv2.LINE_AA)
        return head_c

    if weapon_type == "saw":
        # Spinning 8-tooth buzzsaw blade mounted on arm
        reach = r + 68.0
        base = (x + ca * (r + 2), y + sa * (r + 2))
        sc = (x + ca * reach, y + sa * reach)
        cv2.line(canvas, (int(base[0]), int(base[1])), (int(sc[0]), int(sc[1])), (185, 195, 215), 9, cv2.LINE_AA)
        cv2.circle(glow, (int(sc[0] * S), int(sc[1] * S)), max(5, int(34 * S)), dc, -1, cv2.LINE_AA)
        teeth = []
        spin_t = angle * 3.5
        for k in range(16):
            ta = spin_t + k * (2 * math.pi / 16)
            rr = 31.0 if k % 2 == 0 else 19.0
            teeth.append([int(sc[0] + math.cos(ta) * rr), int(sc[1] + math.sin(ta) * rr)])
        cv2.fillPoly(canvas, [np.array(teeth, dtype=np.int32)], dc, cv2.LINE_AA)
        cv2.circle(canvas, (int(sc[0]), int(sc[1])), 10, (255, 252, 255), -1, cv2.LINE_AA)
        return sc

    if weapon_type == "spear":
        # Long Plasma Lance
        reach = r + 108.0
        base = (x + ca * (r + 4), y + sa * (r + 4))
        neck = (x + ca * (reach - 32.0), y + sa * (reach - 32.0))
        tip = (x + ca * reach, y + sa * reach)
        cv2.line(canvas, (int(base[0]), int(base[1])), (int(neck[0]), int(neck[1])), (195, 205, 232), 7, cv2.LINE_AA)
        pts = np.array([
            [neck[0], neck[1]],
            [neck[0] + ca * 10 - px_n * 15, neck[1] + sa * 10 - py_n * 15],
            [tip[0], tip[1]],
            [neck[0] + ca * 10 + px_n * 15, neck[1] + sa * 10 + py_n * 15],
        ], dtype=np.int32)
        cv2.line(glow, (int(neck[0] * S), int(neck[1] * S)), (int(tip[0] * S), int(tip[1] * S)), dc, 5, cv2.LINE_AA)
        cv2.fillConvexPoly(canvas, pts, dc, cv2.LINE_AA)
        cv2.polylines(canvas, [pts], True, (255, 255, 255), 2, cv2.LINE_AA)
        return tip

    # Default: "shield" (curved plasma energy buckler orbiting fighter)
    reach = r + 32.0
    deg = math.degrees(angle)
    cv2.ellipse(glow, (int(x * S), int(y * S)), (int(reach * S), int(reach * S)), 0, deg - 48, deg + 48, dc, 4, cv2.LINE_AA)
    cv2.ellipse(canvas, (int(x), int(y)), (int(reach), int(reach)), 0, deg - 48, deg + 48, dc, 14, cv2.LINE_AA)
    cv2.ellipse(canvas, (int(x), int(y)), (int(reach), int(reach)), 0, deg - 44, deg + 44, (245, 255, 250), 4, cv2.LINE_AA)
    return (x + ca * reach, y + sa * reach)


# =============================================================================
# 5. INTERACTIVE OPENING QUIZ POPUP ("DOUBLE TAP TO CHOOSE THE WINNER!")
# =============================================================================
@lru_cache(maxsize=64)
def _build_quiz_popup_card(
    header_text: str,
    cta_text: str,
    col_a: tuple[int, int, int],
    col_b: tuple[int, int, int],
    light_ui: bool,
) -> np.ndarray:
    """Renders crisp glassmorphic interactive Quiz Popup RGBA card (880x168)."""
    cw, ch = 880, 168
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Outer glow border + translucent glass card body
    bg_fill = (255, 255, 255, 232) if light_ui else (14, 18, 38, 224)
    border_c = (48, 62, 110, 220) if light_ui else (90, 210, 255, 230)
    d.rounded_rectangle([6, 6, cw - 6, ch - 6], radius=28, fill=bg_fill, outline=border_c, width=4)

    # Top matchup header row with colored faction badges
    f_top = _font_bold(30)
    tb = d.textbbox((0, 0), header_text, font=f_top)
    tw = tb[2] - tb[0]
    tx = (cw - tw) // 2
    ty = 20
    # Left & right colored indicator dots
    if col_a != (0, 0, 0):
        d.ellipse([tx - 34, ty + 6, tx - 12, ty + 28], fill=(*col_a, 255), outline=(255, 255, 255, 255), width=2)
    if col_b != (0, 0, 0):
        d.ellipse([tx + tw + 12, ty + 6, tx + tw + 34, ty + 28], fill=(*col_b, 255), outline=(255, 255, 255, 255), width=2)
    top_txt_col = (24, 30, 52, 255) if light_ui else (255, 228, 92, 255)
    d.text((tx, ty), header_text, font=f_top, fill=top_txt_col)

    # Bottom glowing Double-Tap Action Pill with crisp Heart Icon
    pill_l, pill_t, pill_r, pill_b = 42, 72, cw - 42, 140
    pill_fill = (232, 42, 92, 245) if light_ui else (238, 46, 98, 240)
    d.rounded_rectangle([pill_l, pill_t, pill_r, pill_b], radius=32, fill=pill_fill, outline=(255, 220, 230, 240), width=3)

    # Draw crisp vector heart icon on the left side of CTA text
    f_cta = _font_bold(31)
    cb = d.textbbox((0, 0), cta_text, font=f_cta)
    ctw = cb[2] - cb[0]
    total_w = ctw + 44
    start_x = (cw - total_w) // 2
    hx, hy = start_x + 16, (pill_t + pill_b) // 2
    # Vector heart
    d.ellipse([hx - 14, hy - 11, hx + 1, hy + 4], fill=(255, 255, 255, 255))
    d.ellipse([hx - 1, hy - 11, hx + 14, hy + 4], fill=(255, 255, 255, 255))
    d.polygon([(hx - 13, hy - 1), (hx + 13, hy - 1), (hx, hy + 14)], fill=(255, 255, 255, 255))

    d.text((start_x + 42, pill_t + 16), cta_text, font=f_cta, fill=(255, 255, 255, 255))
    return np.array(img)


def draw_quiz_popup(
    canvas: np.ndarray,
    t: float,
    quiz_cfg: dict[str, Any] | None,
    light_ui: bool = False,
) -> None:
    """Blits animated mid-video Quiz Popup ('DOUBLE TAP TO CHOOSE THE WINNER!') on long videos only."""
    if not quiz_cfg:
        return
    start_sec = float(quiz_cfg.get("start_sec", 0.0))
    dur_show = float(quiz_cfg.get("dur_sec", quiz_cfg.get("show_sec", 4.8)))
    lt = t - start_sec
    if lt < 0.0 or lt > dur_show:
        return

    # Smooth spring slide-in (0..0.28s) and crisp fade-out (last 0.35s)
    if lt < 0.28:
        p = lt / 0.28
        ease = 1.0 - (1.0 - p) ** 3
        slide_y = int((1.0 - ease) * 60)
        alpha = min(1.0, p * 1.35)
    elif lt > dur_show - 0.35:
        alpha = max(0.0, (dur_show - lt) / 0.35)
        slide_y = int((1.0 - alpha) * 28)
    else:
        slide_y = 0
        alpha = 1.0

    # Gentle double-tap pulse beat (2 taps per second!)
    pulse_y = int(round(math.sin(lt * 14.0) * 3.5))
    card = _build_quiz_popup_card(
        quiz_cfg.get("header", "WHO WINS THIS BATTLE?"),
        quiz_cfg.get("cta", "DOUBLE TAP TO CHOOSE THE WINNER!"),
        tuple(quiz_cfg.get("col_a", (34, 211, 238))),
        tuple(quiz_cfg.get("col_b", (255, 86, 118))),
        light_ui,
    )
    cw, ch = card.shape[1], card.shape[0]
    x0 = (W - cw) // 2
    y0 = int(quiz_cfg.get("y_pos", 1428)) + slide_y + pulse_y
    _alpha_blit(canvas, card, x0, y0, opacity=alpha)

    # Animated lock-in countdown bar along bottom of popup card
    rem_frac = max(0.0, 1.0 - lt / dur_show)
    bar_l = x0 + 52
    bar_r = x0 + cw - 52
    bar_y = y0 + ch - 18
    bw_now = int((bar_r - bar_l) * rem_frac)
    if bw_now > 4 and alpha > 0.25:
        cv2.line(canvas, (bar_l, bar_y), (bar_r, bar_y), (185, 195, 215) if light_ui else (42, 52, 84), 6, cv2.LINE_AA)
        cv2.line(canvas, (bar_l, bar_y), (bar_l + bw_now, bar_y), (255, 210, 48), 6, cv2.LINE_AA)

    # Animated pulsing double-tap ripple rings right over the heart icon!
    if alpha > 0.5:
        rip_phase = (lt * 2.4) % 1.0
        rip_r = int(16 + rip_phase * 26)
        rip_x = x0 + 112
        rip_y = y0 + 106
        rip_col = (255, 235, 240) if not light_ui else (255, 255, 255)
        if rip_phase < 0.75:
            cv2.circle(canvas, (rip_x, rip_y), rip_r, rip_col, 2, cv2.LINE_AA)


# =============================================================================
# 5B. TOP-DOWN MINI RACING CAR RENDERER (FOR WINDING TRACK RACE & PORTRAITS!)
# =============================================================================
def draw_mini_car(
    canvas: np.ndarray,
    glow: np.ndarray | None,
    x: float,
    y: float,
    angle: float,
    col: tuple[int, int, int],
    accent: tuple[int, int, int] = (255, 240, 180),
    scale: float = 1.0,
    nitro: bool = False,
    crown: bool = False,
    hyper: bool = False,
) -> None:
    """Renders a sleek glowing top-down F1/GT racing car facing `angle` (radians)."""
    S = 0.25
    ca, sa = math.cos(angle), math.sin(angle)
    nx, ny = -sa, ca  # right-hand lateral vector

    def _pt(fwd: float, lat: float) -> list[int]:
        return [int(round(x + (ca * fwd + nx * lat) * scale)), int(round(y + (sa * fwd + ny * lat) * scale))]

    if glow is not None:
        gcol = (255, 210, 42) if hyper else ((56, 224, 255) if nitro else col)
        grad = 48 if hyper else 34
        cv2.circle(glow, (int(x * S), int(y * S)), max(5, int(grad * scale * S)), gcol, -1, cv2.LINE_AA)

    # Nitro / Hyper-Afterburner twin jet flames behind rear wing!
    if nitro or hyper:
        f_len = -96.0 if hyper else -58.0
        f_in = -68.0 if hyper else -44.0
        f_w = 8.0 if hyper else 5.0
        out_c = (255, 196, 36) if hyper else (56, 226, 255)
        mid_c = (56, 232, 255) if hyper else (255, 250, 210)
        for lat_f in (-9.0, 9.0):
            pts_f = np.array([_pt(-26, lat_f - f_w), _pt(-26, lat_f + f_w), _pt(f_len, lat_f)], dtype=np.int32)
            cv2.fillConvexPoly(canvas, pts_f, out_c, cv2.LINE_AA)
            pts_in = np.array([_pt(-26, lat_f - f_w * 0.52), _pt(-26, lat_f + f_w * 0.52), _pt(f_in, lat_f)], dtype=np.int32)
            cv2.fillConvexPoly(canvas, pts_in, mid_c, cv2.LINE_AA)
            if hyper:
                pts_core = np.array([_pt(-26, lat_f - 2.4), _pt(-26, lat_f + 2.4), _pt(-48, lat_f)], dtype=np.int32)
                cv2.fillConvexPoly(canvas, pts_core, (255, 255, 245), cv2.LINE_AA)

    # 4 Black Rubber Racing Wheels
    for wf, wl in ((16, -18), (16, 18), (-16, -19), (-16, 19)):
        wpts = np.array([
            _pt(wf - 7, wl - 4), _pt(wf + 7, wl - 4),
            _pt(wf + 7, wl + 4), _pt(wf - 7, wl + 4),
        ], dtype=np.int32)
        cv2.fillConvexPoly(canvas, wpts, (18, 22, 32), cv2.LINE_AA)

    # Aerodynamic Chassis Body
    body = np.array([
        _pt(30, -9), _pt(34, 0), _pt(30, 9),
        _pt(10, 16), _pt(-24, 16), _pt(-28, 12),
        _pt(-28, -12), _pt(-24, -16), _pt(10, -16),
    ], dtype=np.int32)
    cv2.fillPoly(canvas, [body], col, cv2.LINE_AA)
    cv2.polylines(canvas, [body], True, (245, 250, 255), max(2, int(2.5 * scale)), cv2.LINE_AA)

    # Center Racing Stripe
    stripe = np.array([_pt(30, -3.5), _pt(30, 3.5), _pt(-25, 3.5), _pt(-25, -3.5)], dtype=np.int32)
    cv2.fillConvexPoly(canvas, stripe, accent, cv2.LINE_AA)

    # Glossy Dark Cockpit Windshield
    glass = np.array([_pt(13, -8), _pt(13, 8), _pt(-7, 10), _pt(-7, -10)], dtype=np.int32)
    cv2.fillConvexPoly(canvas, glass, (18, 28, 48), cv2.LINE_AA)
    cv2.line(canvas, tuple(_pt(10, -5)), tuple(_pt(10, 5)), (175, 232, 255), max(2, int(2 * scale)), cv2.LINE_AA)

    # Rear Spoiler Wing
    wing = np.array([_pt(-22, -19), _pt(-29, -19), _pt(-29, 19), _pt(-22, 19)], dtype=np.int32)
    cv2.fillConvexPoly(canvas, wing, accent, cv2.LINE_AA)
    cv2.polylines(canvas, [wing], True, (20, 24, 38), 2, cv2.LINE_AA)

    # Bright LED Headlights
    for lh in (-9, 9):
        hl = tuple(_pt(29, lh))
        cv2.circle(canvas, hl, max(2, int(3.5 * scale)), (255, 252, 220), -1, cv2.LINE_AA)

    if crown:
        xi, yi = int(round(x)), int(round(y - 34 * scale))
        pts_c = np.array([
            [xi - 14, yi], [xi - 16, yi - 12], [xi - 5, yi - 5],
            [xi, yi - 16], [xi + 5, yi - 5], [xi + 16, yi - 12], [xi + 14, yi],
        ], dtype=np.int32)
        cv2.fillPoly(canvas, [pts_c], (255, 214, 38), cv2.LINE_AA)


# =============================================================================
# 5C. CINEMA FREEZE-FRAME PORTRAIT QUIZ OVERLAY (PAUSES GAME 2.6s -> 3..2..1..GO!)
# =============================================================================
@lru_cache(maxsize=64)
def _build_freeze_card_base(
    top_badge: str,
    name_a: str,
    name_b: str,
    cta_text: str,
    col_a: tuple[int, int, int],
    col_b: tuple[int, int, int],
    has_two_sides: bool,
    light_ui: bool,
) -> np.ndarray:
    """Renders crisp glassmorphic Center-Stage Freeze-Frame Portrait Quiz Card (920x420)."""
    cw, ch = 920, 420
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    bg_fill = (255, 255, 255, 245) if light_ui else (12, 16, 36, 242)
    border_c = (38, 52, 98, 240) if light_ui else (92, 214, 255, 245)
    d.rounded_rectangle([8, 24, cw - 8, ch - 8], radius=34, fill=bg_fill, outline=border_c, width=5)

    # Top "GAME PAUSED" badge pill (auto-sized to text so it NEVER clips!)
    f_tag = _font_bold(24)
    tb = d.textbbox((0, 0), top_badge, font=f_tag)
    bp_w = max(500, min(cw - 72, (tb[2] - tb[0]) + 68))
    if (tb[2] - tb[0]) > bp_w - 36:
        f_tag = _font_bold(21)
        tb = d.textbbox((0, 0), top_badge, font=f_tag)
        bp_w = max(500, min(cw - 72, (tb[2] - tb[0]) + 56))
    bx1 = (cw - bp_w) // 2
    d.rounded_rectangle([bx1, 2, bx1 + bp_w, 48], radius=24, fill=(255, 208, 36, 255), outline=(255, 252, 225, 255), width=3)
    d.text(((cw - (tb[2] - tb[0])) // 2, 11), top_badge, font=f_tag, fill=(20, 16, 6, 255))

    txt_col = (20, 28, 48, 255) if light_ui else (246, 250, 255, 255)
    if has_two_sides:
        # Left & Right Portrait Medallion Rings + Bold Fighter/Country/Car Names!
        f_nm = _font_bold(34)
        for cx_p, nm, col_p in ((220, name_a, col_a), (cw - 220, name_b, col_b)):
            d.ellipse([cx_p - 76, 76, cx_p + 76, 228], fill=(24, 30, 56, 220), outline=(*col_p, 255), width=6)
            nb = d.textbbox((0, 0), nm, font=f_nm)
            if nb[2] - nb[0] > 280:
                f_nm2 = _font_bold(26)
                nb = d.textbbox((0, 0), nm, font=f_nm2)
                d.text((cx_p - (nb[2] - nb[0]) // 2, 242), nm, font=f_nm2, fill=txt_col)
            else:
                d.text((cx_p - (nb[2] - nb[0]) // 2, 240), nm, font=f_nm, fill=txt_col)
    else:
        # Solo Music Quiz Header inside Center Freeze Card!
        f_mid = _font_bold(42)
        mb = d.textbbox((0, 0), name_a, font=f_mid)
        if mb[2] - mb[0] > cw - 80:
            f_mid = _font_bold(34)
            mb = d.textbbox((0, 0), name_a, font=f_mid)
        d.text(((cw - (mb[2] - mb[0])) // 2, 92), name_a, font=f_mid, fill=txt_col)

    # Bottom Glowing Double-Tap Heart Pill
    pill_l, pill_t, pill_r, pill_b = 46, 306, cw - 46, 378
    d.rounded_rectangle([pill_l, pill_t, pill_r, pill_b], radius=34, fill=(238, 44, 96, 248), outline=(255, 224, 234, 245), width=3)
    f_cta = _font_bold(31)
    cb = d.textbbox((0, 0), cta_text, font=f_cta)
    if cb[2] - cb[0] > (pill_r - pill_l - 80):
        f_cta = _font_bold(26)
        cb = d.textbbox((0, 0), cta_text, font=f_cta)
    ctw = cb[2] - cb[0]
    total_w = ctw + 44
    start_x = (cw - total_w) // 2
    hx, hy = start_x + 16, (pill_t + pill_b) // 2
    d.ellipse([hx - 14, hy - 11, hx + 1, hy + 4], fill=(255, 255, 255, 255))
    d.ellipse([hx - 1, hy - 11, hx + 14, hy + 4], fill=(255, 255, 255, 255))
    d.polygon([(hx - 13, hy - 1), (hx + 13, hy - 1), (hx, hy + 14)], fill=(255, 255, 255, 255))
    d.text((start_x + 42, pill_t + 17), cta_text, font=f_cta, fill=(255, 255, 255, 255))
    return np.array(img)


def draw_freeze_quiz_overlay(
    canvas: np.ndarray,
    freeze_lt: float,
    freeze_dur: float,
    quiz_cfg: dict[str, Any],
    light_ui: bool = False,
) -> None:
    """Draws full Cinema Freeze-Frame Quiz Overlay while the game is PAUSED for 2.6s!
    Shows live vector portraits (Characters, Flags, or Mini Cars) + 3..2..1..GO! countdown + Double-Tap Pill!
    """
    if freeze_lt < 0.0 or freeze_lt > freeze_dur:
        return

    # 1. Soft cinematic dim over frozen gameplay frame so paused action stays visible behind the card!
    if light_ui:
        canvas[:] = np.clip(canvas.astype(np.float32) * 0.80 + 28.0, 0, 255).astype(np.uint8)
    else:
        canvas[:] = (canvas.astype(np.float32) * 0.52).astype(np.uint8)

    # Spring pop-in & crisp exit
    if freeze_lt < 0.22:
        p = freeze_lt / 0.22
        ease = 1.0 - (1.0 - p) ** 3
        slide_y = int((1.0 - ease) * 55)
        alpha = min(1.0, p * 1.4)
    elif freeze_lt > freeze_dur - 0.22:
        alpha = max(0.0, (freeze_dur - freeze_lt) / 0.22)
        slide_y = int((1.0 - alpha) * 28)
    else:
        slide_y = 0
        alpha = 1.0

    p_a = quiz_cfg.get("portrait_a")
    p_b = quiz_cfg.get("portrait_b")
    has_two = bool(p_a and p_b)
    top_badge = quiz_cfg.get("pause_badge", "PAUSED  •  CHOOSE YOUR WINNER!" if has_two else "PAUSED  •  MUSIC QUIZ!")
    name_a = p_a["name"] if has_two else quiz_cfg.get("header", "CAN YOU NAME THIS SONG?")
    name_b = p_b["name"] if has_two else ""
    col_a = tuple(p_a["col"]) if has_two else tuple(quiz_cfg.get("col_a", (34, 211, 238)))
    col_b = tuple(p_b["col"]) if has_two else tuple(quiz_cfg.get("col_b", (255, 86, 118)))
    cta_text = quiz_cfg.get("cta", "DOUBLE TAP TO CHOOSE THE WINNER!")

    card = _build_freeze_card_base(top_badge, name_a, name_b, cta_text, col_a, col_b, has_two, light_ui)
    cw, ch = card.shape[1], card.shape[0]
    x0 = (W - cw) // 2
    y0 = 735 + slide_y + int(round(math.sin(freeze_lt * 13.0) * 3.0))
    _alpha_blit(canvas, card, x0, y0, opacity=alpha)

    if alpha > 0.45:
        # 2. Draw REAL Character / Flag / Mini-Car Portraits live inside the two medallions!
        if has_two:
            for cx_off, p_spec, face_dir in ((220, p_a, 1.0), (cw - 220, p_b, -1.0)):
                px, py = float(x0 + cx_off), float(y0 + 152)
                sk = str(p_spec.get("skin", "cyber"))
                col_p = tuple(p_spec["col"])
                if sk == "car":
                    draw_mini_car(canvas, None, px, py, -math.pi * 0.5, col_p, tuple(p_spec.get("accent", (255, 240, 180))), scale=1.45, nitro=True)
                else:
                    draw_character_orb(canvas, None, px, py, 50.0, col_p, vx=face_dir * 200.0, vy=-40.0, mood="normal", skin=sk, light_ui=False)

        # 3. Giant Center Countdown Circle (3 -> 2 -> 1 -> GO!)
        rem = max(0.0, freeze_dur - freeze_lt)
        if freeze_lt >= freeze_dur - 0.35:
            cd_txt = "GO!"
            cd_col = (52, 235, 148)
        else:
            step = max(1, min(3, int(math.ceil((rem - 0.35) / max(0.1, (freeze_dur - 0.35) / 3.0)))))
            cd_txt = str(step)
            cd_col = (255, 214, 48) if step > 1 else (255, 86, 118)
        ccx = x0 + cw // 2
        ccy = y0 + (158 if has_two else 222)
        cv2.circle(canvas, (ccx, ccy), 54, (20, 26, 52), -1, cv2.LINE_AA)
        cv2.circle(canvas, (ccx, ccy), 54, cd_col, 5, cv2.LINE_AA)
        sc_t = 1.65 if cd_txt != "GO!" else 1.25
        (tw, th), _ = cv2.getTextSize(cd_txt, cv2.FONT_HERSHEY_DUPLEX, sc_t, 4)
        cv2.putText(canvas, cd_txt, (ccx - tw // 2, ccy + th // 2), cv2.FONT_HERSHEY_DUPLEX, sc_t, cd_col, 4, cv2.LINE_AA)

        # 4. Shrinking Gold Countdown Progress Bar + Double-Tap Ripple!
        rem_frac = max(0.0, 1.0 - freeze_lt / freeze_dur)
        bl_x, br_x, by_l = x0 + 56, x0 + cw - 56, y0 + ch - 22
        cv2.line(canvas, (bl_x, by_l), (br_x, by_l), (42, 52, 84), 8, cv2.LINE_AA)
        bw_n = int((br_x - bl_x) * rem_frac)
        if bw_n > 4:
            cv2.line(canvas, (bl_x, by_l), (bl_x + bw_n, by_l), (255, 214, 48), 8, cv2.LINE_AA)
        rip = (freeze_lt * 2.5) % 1.0
        if rip < 0.78:
            cv2.circle(canvas, (x0 + 128, y0 + 342), int(18 + rip * 28), (255, 238, 244), 3, cv2.LINE_AA)


# =============================================================================
# 6. END-OF-VIDEO WINNER CELEBRATION POPUP ("CONGRATS! [WINNER] WINS!")
# =============================================================================
@lru_cache(maxsize=64)
def _build_celebration_card(
    title_line: str,
    sub_line: str,
    badge_line: str,
    accent_col: tuple[int, int, int],
    light_ui: bool,
) -> np.ndarray:
    """Renders crisp glowing Winner Celebration RGBA card (900x236)."""
    cw, ch = 900, 236
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    bg_fill = (255, 255, 255, 244) if light_ui else (12, 16, 36, 238)
    d.rounded_rectangle([8, 24, cw - 8, ch - 8], radius=32, fill=bg_fill, outline=(255, 214, 48, 255), width=5)

    # Floating Golden Crown Trophy Pill at top center
    pill_w = 270
    px1 = (cw - pill_w) // 2
    d.rounded_rectangle([px1, 2, px1 + pill_w, 46], radius=22, fill=(255, 206, 32, 255), outline=(255, 252, 225, 255), width=3)
    f_tag = _font_bold(24)
    tag_s = "WINNER CELEBRATION"
    tb = d.textbbox((0, 0), tag_s, font=f_tag)
    d.text(((cw - (tb[2] - tb[0])) // 2, 10), tag_s, font=f_tag, fill=(24, 18, 6, 255))

    # Big glowing CONGRATS headline
    f_big = _font_bold(46)
    bb = d.textbbox((0, 0), title_line, font=f_big)
    if bb[2] - bb[0] > cw - 60:
        f_big = _font_bold(36)
        bb = d.textbbox((0, 0), title_line, font=f_big)
    tx = (cw - (bb[2] - bb[0])) // 2
    t_col = (210, 120, 0, 255) if light_ui else (255, 224, 64, 255)
    d.text((tx, 58), title_line, font=f_big, fill=t_col)

    # Personal congrats subline ("IF YOU CHOSE BLADE — YOU WIN!")
    f_sub = _font_bold(29)
    sb = d.textbbox((0, 0), sub_line, font=f_sub)
    if sb[2] - sb[0] > cw - 60:
        f_sub = _font_bold(24)
        sb = d.textbbox((0, 0), sub_line, font=f_sub)
    sx = (cw - (sb[2] - sb[0])) // 2
    sub_col = (24, 34, 62, 255) if light_ui else (242, 248, 255, 255)
    d.text((sx, 118), sub_line, font=f_sub, fill=sub_col)

    # Colored bottom callout strip
    d.rounded_rectangle([54, 164, cw - 54, 212], radius=22, fill=(*accent_col, 235))
    f_bdg = _font_bold(25)
    gb = d.textbbox((0, 0), badge_line, font=f_bdg)
    gx = (cw - (gb[2] - gb[0])) // 2
    # Auto dark or white text depending on accent brightness
    lum = 0.299 * accent_col[0] + 0.587 * accent_col[1] + 0.114 * accent_col[2]
    b_txt_col = (14, 18, 28, 255) if lum > 150 else (255, 255, 255, 255)
    d.text((gx, 174), badge_line, font=f_bdg, fill=b_txt_col)
    return np.array(img)


def draw_winner_celebration_popup(
    canvas: np.ndarray,
    t_since_done: float,
    cel_cfg: dict[str, Any] | None,
    light_ui: bool = False,
) -> None:
    """Animated spring pop-in Winner Celebration Banner at the finale!"""
    if not cel_cfg or t_since_done < 0.0:
        return
    p = min(1.0, t_since_done / 0.26)
    # Overshoot pop-in spring curve
    scale_y = 1.0 - math.exp(-p * 6.5) * math.cos(p * 9.0)
    slide_y = int((1.0 - scale_y) * 90)
    alpha = min(1.0, t_since_done / 0.14)

    card = _build_celebration_card(
        cel_cfg.get("title", "CONGRATS! YOU WIN!"),
        cel_cfg.get("sub", "IF YOU PICKED THE WINNER, CONGRATS!"),
        cel_cfg.get("badge", "COMMENT 'I WON' IF YOUR PICK WON!"),
        tuple(cel_cfg.get("accent", (34, 211, 238))),
        light_ui,
    )
    cw, ch = card.shape[1], card.shape[0]
    x0 = (W - cw) // 2
    y0 = int(cel_cfg.get("y_pos", 1365)) + slide_y
    _alpha_blit(canvas, card, x0, y0, opacity=alpha)


# =============================================================================
# 7. RPG DUAL HEALTH-BAR HUD (FOR WEAPON BALL ARENA BATTLE — UNIQUE LAYOUT!)
# =============================================================================
def draw_rpg_vs_hud(
    canvas: np.ndarray,
    f1: dict[str, Any],
    f2: dict[str, Any],
) -> None:
    """Draws sleek RPG fighting-game HP & DMG bars at y=355..425 so Weapon Battles look 100% distinct!"""
    y_bar = 376
    bar_h = 26
    bar_w = 378
    # Fighter 1 (Left side)
    x1_l, x1_r = 78, 78 + bar_w
    frac1 = max(0.0, min(1.0, f1["hp"] / max(1, f1["max_hp"])))
    cv2.rectangle(canvas, (x1_l, y_bar), (x1_r, y_bar + bar_h), (24, 28, 48), -1)
    fill1 = int(bar_w * frac1)
    if fill1 > 0:
        c1 = (255, 72, 72) if frac1 < 0.30 else f1["col"]
        cv2.rectangle(canvas, (x1_l, y_bar), (x1_l + fill1, y_bar + bar_h), c1, -1)
    cv2.rectangle(canvas, (x1_l, y_bar), (x1_r, y_bar + bar_h), (215, 228, 250), 2)

    # Fighter 2 (Right side, drains inward toward center!)
    x2_l, x2_r = W - 78 - bar_w, W - 78
    frac2 = max(0.0, min(1.0, f2["hp"] / max(1, f2["max_hp"])))
    cv2.rectangle(canvas, (x2_l, y_bar), (x2_r, y_bar + bar_h), (24, 28, 48), -1)
    fill2 = int(bar_w * frac2)
    if fill2 > 0:
        c2 = (255, 72, 72) if frac2 < 0.30 else f2["col"]
        cv2.rectangle(canvas, (x2_r - fill2, y_bar), (x2_r, y_bar + bar_h), c2, -1)
    cv2.rectangle(canvas, (x2_l, y_bar), (x2_r, y_bar + bar_h), (215, 228, 250), 2)

    # Center glowing VS emblem
    cv2.circle(canvas, (W // 2, y_bar + bar_h // 2), 26, (28, 34, 62), -1, cv2.LINE_AA)
    cv2.circle(canvas, (W // 2, y_bar + bar_h // 2), 26, (255, 214, 48), 3, cv2.LINE_AA)
    cv2.putText(canvas, "VS", (W // 2 - 19, y_bar + bar_h // 2 + 8), cv2.FONT_HERSHEY_DUPLEX, 0.78, (255, 232, 110), 2, cv2.LINE_AA)

    # Crisp fighter labels + live HP + DMG above/below bars
    lbl1 = f"{f1['name']}  {int(max(0, f1['hp']))} HP  (DMG {f1['dmg']})"
    lbl2 = f"(DMG {f2['dmg']})  {int(max(0, f2['hp']))} HP  {f2['name']}"
    cv2.putText(canvas, lbl1, (x1_l, y_bar - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (240, 246, 255), 2, cv2.LINE_AA)
    (tw2, _), _ = cv2.getTextSize(lbl2, cv2.FONT_HERSHEY_SIMPLEX, 0.68, 2)
    cv2.putText(canvas, lbl2, (x2_r - tw2, y_bar - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (240, 246, 255), 2, cv2.LINE_AA)
