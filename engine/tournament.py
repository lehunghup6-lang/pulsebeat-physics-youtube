"""v13 Persistent World Cup Tournament Bracket Engine (`state/tournament_state.json`).

Turns standalone races & weapon battles into a genuine multi-episode knockout series:
  - Season 1 -> Quarterfinals (4 matches) -> Semifinals (2 matches) -> Grand Final -> Season 2!
  - Real physics winner from each published episode advances automatically into the next round.
  - Renders a sleek 2.1-second 60fps Animated Bracket Intro showing all 8 teams, past winners,
    and today's pulsing matchup before diving straight into the race/duel!
  - Strongest possible anti-repetitious / original-editorial signal for YouTube YPP.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from config.settings import STATE_DIR, find_font_path
from engine.characters import draw_character_orb, draw_mini_car
from engine.physics_modes import H, W

TOURNAMENT_STATE_JSON = STATE_DIR / "tournament_state.json"

# 8-team World Grand Prix Roster (Cars on odd seasons, Country Flag Marbles on even seasons!)
GRAND_PRIX_CARS: list[dict[str, Any]] = [
    {"name": "VIETNAM GT", "skin": "car", "col": (238, 42, 52), "accent": (255, 224, 38)},
    {"name": "BRAZIL F1", "skin": "car", "col": (36, 206, 102), "accent": (255, 218, 34)},
    {"name": "USA GT", "skin": "car", "col": (58, 132, 255), "accent": (255, 78, 92)},
    {"name": "JAPAN F1", "skin": "car", "col": (246, 248, 255), "accent": (235, 38, 62)},
    {"name": "KOREA GT", "skin": "car", "col": (255, 92, 138), "accent": (72, 184, 255)},
    {"name": "GERMANY F1", "skin": "car", "col": (252, 198, 28), "accent": (228, 42, 54)},
    {"name": "FRANCE GT", "skin": "car", "col": (72, 118, 255), "accent": (245, 248, 255)},
    {"name": "UK F1", "skin": "car", "col": (196, 78, 255), "accent": (255, 86, 112)},
]

GRAND_PRIX_FLAGS: list[dict[str, Any]] = [
    {"name": "VIETNAM", "skin": "flag_vnm", "col": (245, 58, 62), "accent": (255, 224, 38)},
    {"name": "BRAZIL", "skin": "flag_bra", "col": (46, 214, 118), "accent": (255, 218, 34)},
    {"name": "USA", "skin": "flag_usa", "col": (66, 145, 255), "accent": (255, 78, 92)},
    {"name": "JAPAN", "skin": "flag_jpn", "col": (255, 78, 98), "accent": (246, 248, 255)},
    {"name": "KOREA", "skin": "flag_kor", "col": (255, 96, 128), "accent": (72, 184, 255)},
    {"name": "GERMANY", "skin": "flag_ger", "col": (250, 204, 28), "accent": (228, 42, 54)},
    {"name": "FRANCE", "skin": "flag_fra", "col": (82, 138, 255), "accent": (245, 248, 255)},
    {"name": "UK", "skin": "flag_uk", "col": (255, 78, 108), "accent": (72, 132, 255)},
]

# 8-fighter Weapon Arena Cup Roster
WEAPON_CUP_ROSTER: list[dict[str, Any]] = [
    {"id": "blade", "name": "BLADE", "weapon": "blade", "skin": "cyber", "col": (34, 211, 238), "accent": (180, 248, 255)},
    {"id": "hammer", "name": "HAMMER", "weapon": "hammer", "skin": "flame", "col": (250, 195, 28), "accent": (255, 240, 165)},
    {"id": "saw", "name": "BUZZSAW", "weapon": "saw", "skin": "horns", "col": (255, 76, 118), "accent": (255, 195, 210)},
    {"id": "spear", "name": "LANCE", "weapon": "spear", "skin": "star", "col": (178, 102, 255), "accent": (235, 205, 255)},
    {"id": "shield", "name": "AEGIS", "weapon": "shield", "skin": "frost", "col": (52, 224, 148), "accent": (195, 255, 228)},
    {"id": "katana", "name": "KATANA", "weapon": "blade", "skin": "cat", "col": (255, 112, 178), "accent": (255, 220, 240)},
    {"id": "titan", "name": "TITAN", "weapon": "hammer", "skin": "star", "col": (255, 136, 46), "accent": (255, 230, 165)},
    {"id": "viper", "name": "VIPER", "weapon": "spear", "skin": "horns", "col": (132, 238, 68), "accent": (220, 255, 185)},
]

MODE_TO_CUP = {
    "winding_race": "world_grand_prix",
    "weapon_battle": "weapon_arena_cup",
}


def _new_season_cup(cup_id: str, season: int) -> dict[str, Any]:
    if cup_id == "world_grand_prix":
        use_cars = (season % 2 == 1)
        roster = list(GRAND_PRIX_CARS if use_cars else GRAND_PRIX_FLAGS)
        # Rotate seed pairs per season so Season 2 has fresh QF matchups!
        shift = (season - 1) % len(roster)
        roster = roster[shift:] + roster[:shift]
        title = "WORLD CAR GRAND PRIX" if use_cars else "WORLD FLAG GRAND PRIX"
    else:
        roster = list(WEAPON_CUP_ROSTER)
        shift = (season - 1) % len(roster)
        roster = roster[shift:] + roster[:shift]
        title = "WEAPON ARENA CUP"

    return {
        "cup_id": cup_id,
        "cup_title": title,
        "season": season,
        "use_cars": (cup_id == "world_grand_prix" and season % 2 == 1),
        "teams": roster,
        "qf": [
            {"code": "QF1", "a": roster[0]["name"], "b": roster[1]["name"], "winner": None},
            {"code": "QF2", "a": roster[2]["name"], "b": roster[3]["name"], "winner": None},
            {"code": "QF3", "a": roster[4]["name"], "b": roster[5]["name"], "winner": None},
            {"code": "QF4", "a": roster[6]["name"], "b": roster[7]["name"], "winner": None},
        ],
        "sf": [
            {"code": "SF1", "a": None, "b": None, "winner": None},
            {"code": "SF2", "a": None, "b": None, "winner": None},
        ],
        "final": {"code": "FINAL", "a": None, "b": None, "winner": None},
        "champions_history": [],
    }


def load_tournament_state() -> dict[str, Any]:
    if TOURNAMENT_STATE_JSON.exists():
        try:
            data = json.loads(TOURNAMENT_STATE_JSON.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "world_grand_prix" in data and "weapon_arena_cup" in data:
                return data
        except Exception:
            pass
    return {
        "world_grand_prix": _new_season_cup("world_grand_prix", 1),
        "weapon_arena_cup": _new_season_cup("weapon_arena_cup", 1),
    }


def save_tournament_state(state: dict[str, Any]) -> None:
    TOURNAMENT_STATE_JSON.parent.mkdir(parents=True, exist_ok=True)
    TOURNAMENT_STATE_JSON.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _find_team_spec(cup: dict[str, Any], name: str) -> dict[str, Any]:
    for t in cup["teams"]:
        if t["name"] == name:
            return dict(t)
    return dict(cup["teams"][0])


def peek_next_match(mode: str, duration_tier: str) -> dict[str, Any] | None:
    """Returns active tournament match context for long 50s tournament modes WITHOUT mutating disk state."""
    if duration_tier != "full_50s" or mode not in MODE_TO_CUP:
        return None
    cup_id = MODE_TO_CUP[mode]
    state = load_tournament_state()
    cup = state[cup_id]

    # Pick the next unplayed match in knockout order: QF1..QF4 -> SF1..SF2 -> FINAL
    active = None
    round_label = ""
    for m in cup["qf"]:
        if not m["winner"]:
            active = m
            round_label = f"QUARTERFINAL {m['code'][-1]}"
            break
    if active is None:
        for m in cup["sf"]:
            if not m["winner"] and m["a"] and m["b"]:
                active = m
                round_label = f"SEMIFINAL {m['code'][-1]}"
                break
    if active is None:
        fm = cup["final"]
        if not fm["winner"] and fm["a"] and fm["b"]:
            active = fm
            round_label = "GRAND FINAL"
    if active is None:
        # Previous season ended -> start next season preview cleanly
        nxt = _new_season_cup(cup_id, int(cup.get("season", 1)) + 1)
        nxt["champions_history"] = list(cup.get("champions_history", []))
        cup = nxt
        active = cup["qf"][0]
        round_label = "QUARTERFINAL 1"

    team_a = _find_team_spec(cup, active["a"])
    team_b = _find_team_spec(cup, active["b"])
    return {
        "cup_id": cup_id,
        "cup_title": cup["cup_title"],
        "season": cup["season"],
        "use_cars": bool(cup.get("use_cars", False)),
        "match_code": active["code"],
        "round_label": round_label,
        "badge_short": f"S{cup['season']} • {round_label}",
        "team_a": team_a,
        "team_b": team_b,
        "bracket": {
            "qf": [dict(x) for x in cup["qf"]],
            "sf": [dict(x) for x in cup["sf"]],
            "final": dict(cup["final"]),
            "teams": {t["name"]: tuple(t["col"]) for t in cup["teams"]},
        },
    }


def record_match_winner(cup_id: str, match_code: str, winner_name: str) -> dict[str, Any]:
    """Persists real physics winner into state/tournament_state.json and advances bracket!"""
    state = load_tournament_state()
    cup = state[cup_id]
    wn = winner_name.upper().strip()

    # Check if cup was already complete and needs new season init
    if cup["final"].get("winner"):
        hist = list(cup.get("champions_history", []))
        cup = _new_season_cup(cup_id, int(cup.get("season", 1)) + 1)
        cup["champions_history"] = hist
        state[cup_id] = cup

    if match_code.startswith("QF"):
        idx = int(match_code[-1]) - 1
        cup["qf"][idx]["winner"] = wn
        # Feed into SF1 (QF1+QF2) or SF2 (QF3+QF4)
        sf_i = idx // 2
        if idx % 2 == 0:
            cup["sf"][sf_i]["a"] = wn
        else:
            cup["sf"][sf_i]["b"] = wn
    elif match_code.startswith("SF"):
        idx = int(match_code[-1]) - 1
        cup["sf"][idx]["winner"] = wn
        if idx == 0:
            cup["final"]["a"] = wn
        else:
            cup["final"]["b"] = wn
    elif match_code == "FINAL":
        cup["final"]["winner"] = wn
        hist = list(cup.get("champions_history", []))
        hist.append({"season": cup["season"], "champion": wn})
        # Auto-seed next season right away so next episode starts Season N+1 cleanly!
        nxt = _new_season_cup(cup_id, int(cup.get("season", 1)) + 1)
        nxt["champions_history"] = hist
        state[cup_id] = nxt

    save_tournament_state(state)
    print(f"[Tournament] Recorded {cup_id} {match_code} WINNER={wn} -> saved {TOURNAMENT_STATE_JSON}")
    return state[cup_id]


def _pil_font(name: str, sz: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(find_font_path(name)), sz)
    except Exception:
        return ImageFont.load_default()


def build_tournament_bracket_card(ctx: dict[str, Any]) -> np.ndarray:
    """Pre-renders crisp 1080x1920 broadcast Tournament Bracket base frame once (fast 60fps intro!)."""
    img = Image.new("RGB", (W, H), (8, 12, 26))
    d = ImageDraw.Draw(img)

    # Subtle radial spotlight gradient
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist = np.clip(np.sqrt(((xx - W * 0.5) / (W * 0.72)) ** 2 + ((yy - H * 0.45) / (H * 0.48)) ** 2), 0.0, 1.0)
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    for c in range(3):
        ci = (26, 32, 64)[c]
        co = (7, 10, 20)[c]
        arr[:, :, c] = np.clip(ci * (1.0 - dist) + co * dist, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)

    # Top Cup Season Pill + Giant Title
    f_pill = _pil_font("JetBrainsMono-Bold.ttf", 28)
    pill_s = f"SEASON {ctx['season']}  •  KNOCKOUT TOURNAMENT"
    pb = d.textbbox((0, 0), pill_s, font=f_pill)
    pw = (pb[2] - pb[0]) + 64
    px1 = (W - pw) // 2
    d.rounded_rectangle([px1, 138, px1 + pw, 192], radius=26, fill=(255, 208, 36), outline=(255, 252, 225), width=3)
    d.text(((W - (pb[2] - pb[0])) // 2, 148), pill_s, font=f_pill, fill=(18, 16, 8))

    f_title = _pil_font("BeVietnamPro-ExtraBold.ttf", 58)
    ct = ctx["cup_title"]
    tb = d.textbbox((0, 0), ct, font=f_title)
    if tb[2] - tb[0] > 960:
        f_title = _pil_font("BeVietnamPro-ExtraBold.ttf", 46)
        tb = d.textbbox((0, 0), ct, font=f_title)
    d.text(((W - (tb[2] - tb[0])) // 2, 214), ct, font=f_title, fill=(248, 250, 255))

    f_sub = _pil_font("BeVietnamPro-ExtraBold.ttf", 40)
    rs = f"UP NEXT:  {ctx['round_label']}"
    rb = d.textbbox((0, 0), rs, font=f_sub)
    d.text(((W - (rb[2] - rb[0])) // 2, 292), rs, font=f_sub, fill=(56, 224, 255))

    # Draw Clean 3-Stage Knockout Bracket Tree (Left=QF1..4 -> Mid=SF1..2 -> Right=FINAL!)
    br = ctx["bracket"]
    t_cols = br["teams"]
    active_code = ctx["match_code"]
    f_box = _pil_font("JetBrainsMono-Bold.ttf", 21)
    f_tag = _pil_font("JetBrainsMono-Bold.ttf", 18)

    def _draw_match_box(x1: int, y1: int, x2: int, y2: int, code: str, a: str | None, b: str | None, win: str | None) -> tuple[int, int]:
        is_act = (code == active_code)
        fill_c = (32, 42, 78) if is_act else (18, 24, 46)
        out_c = (255, 214, 42) if is_act else ((52, 224, 148) if win else (72, 92, 138))
        d.rounded_rectangle([x1, y1, x2, y2], radius=14, fill=fill_c, outline=out_c, width=4 if is_act else 2)
        d.line([(x1 + 8, (y1 + y2) // 2), (x2 - 8, (y1 + y2) // 2)], fill=(54, 68, 108), width=2)
        # Tiny match label above box
        d.text((x1 + 6, y1 - 24), code, font=f_tag, fill=(255, 224, 72) if is_act else (142, 162, 202))
        for idx_r, nm in enumerate((a, b)):
            ry = y1 + 12 + idx_r * ((y2 - y1) // 2)
            label = nm if nm else "TBD"
            if nm and nm in t_cols:
                tc = tuple(t_cols[nm])
                d.ellipse([x1 + 12, ry + 4, x1 + 28, ry + 20], fill=tc, outline=(255, 255, 255), width=1)
            is_w = bool(win and nm == win)
            txt_col = (52, 238, 152) if is_w else ((255, 255, 255) if nm else (112, 128, 162))
            short_n = label[:11]
            d.text((x1 + 36, ry + 2), short_n, font=f_box, fill=txt_col)
        return x2, (y1 + y2) // 2

    qf_centers = []
    for i, m in enumerate(br["qf"]):
        y_top = 415 + i * 168
        qf_centers.append(_draw_match_box(54, y_top, 344, y_top + 104, m["code"], m["a"], m["b"], m["winner"]))

    sf_centers = []
    for i, m in enumerate(br["sf"]):
        y_mid = (qf_centers[i * 2][1] + qf_centers[i * 2 + 1][1]) // 2
        y_top = y_mid - 52
        # Connecting bracket arms QF -> SF
        for k_q in (i * 2, i * 2 + 1):
            qx, qy = qf_centers[k_q]
            d.line([(qx, qy), (376, qy), (376, y_mid), (402, y_mid)], fill=(96, 128, 188), width=3)
        sf_centers.append(_draw_match_box(402, y_top, 692, y_top + 104, m["code"], m["a"], m["b"], m["winner"]))

    # Connecting bracket arms SF -> FINAL
    fm = br["final"]
    fy_mid = (sf_centers[0][1] + sf_centers[1][1]) // 2
    for sx, sy in sf_centers:
        d.line([(sx, sy), (722, sy), (722, fy_mid), (746, fy_mid)], fill=(255, 214, 48), width=3)
    _draw_match_box(746, fy_mid - 56, 1028, fy_mid + 56, "FINAL", fm["a"], fm["b"], fm["winner"])

    # Bottom Spotlight Versus Card showing TODAY'S 2 CONTENDERS!
    d.rounded_rectangle([72, 1138, W - 72, 1525], radius=34, fill=(14, 20, 44), outline=(92, 214, 255), width=4)
    f_vs_h = _pil_font("BeVietnamPro-ExtraBold.ttf", 34)
    ta_n, tb_n = ctx["team_a"]["name"], ctx["team_b"]["name"]
    vs_hdr = f"{ta_n}   VS   {tb_n}"
    vb = d.textbbox((0, 0), vs_hdr, font=f_vs_h)
    if vb[2] - vb[0] > 860:
        f_vs_h = _pil_font("BeVietnamPro-ExtraBold.ttf", 28)
        vb = d.textbbox((0, 0), vs_hdr, font=f_vs_h)
    d.text(((W - (vb[2] - vb[0])) // 2, 1168), vs_hdr, font=f_vs_h, fill=(255, 228, 86))

    # Portrait Medallion circles
    col_a = tuple(ctx["team_a"]["col"])
    col_b = tuple(ctx["team_b"]["col"])
    d.ellipse([212, 1244, 388, 1420], fill=(22, 30, 58), outline=col_a, width=6)
    d.ellipse([W - 388, 1244, W - 212, 1420], fill=(22, 30, 58), outline=col_b, width=6)
    f_vs = _pil_font("BeVietnamPro-ExtraBold.ttf", 56)
    vsb = d.textbbox((0, 0), "VS", font=f_vs)
    d.text(((W - (vsb[2] - vsb[0])) // 2, 1296), "VS", font=f_vs, fill=(255, 214, 48))

    out = np.array(img)
    # Render live vector Car / Flag / Fighter portraits inside the two bottom medallions!
    for cx_p, spec, fdir in ((300.0, ctx["team_a"], 1.0), (float(W - 300), ctx["team_b"], -1.0)):
        sk = str(spec.get("skin", "cyber"))
        cp = tuple(spec["col"])
        if sk == "car":
            draw_mini_car(out, None, cx_p, 1332.0, -math.pi * 0.5, cp, tuple(spec.get("accent", (255, 240, 180))), scale=1.55, nitro=True)
        else:
            draw_character_orb(out, None, cx_p, 1332.0, 58.0, cp, vx=fdir * 200.0, vy=-30.0, mood="normal", skin=sk, light_ui=False)
    return out


def render_tournament_intro_frame(base_card: np.ndarray, t_local: float, intro_dur: float) -> np.ndarray:
    """Fast per-frame animated overlay on the pre-rendered Tournament Bracket card (glow pulse + launch bar!)."""
    frame = base_card.copy()
    p = max(0.0, min(1.0, t_local / max(0.01, intro_dur)))
    # Pulsing golden progress bar at bottom of Spotlight Card ("STARTING MATCH...")
    bl, br, by = 136, W - 136, 1478
    cv2.line(frame, (bl, by), (br, by), (38, 52, 88), 10, cv2.LINE_AA)
    bw = int((br - bl) * p)
    if bw > 4:
        cv2.line(frame, (bl, by), (bl + bw, by), (255, 214, 48), 10, cv2.LINE_AA)
    # Crisp fade-out transition in last 0.20s into live race!
    if t_local > intro_dur - 0.20:
        fade = max(0.0, (intro_dur - t_local) / 0.20)
        frame[:] = (frame.astype(np.float32) * (0.25 + 0.75 * fade)).astype(np.uint8)
    return frame
