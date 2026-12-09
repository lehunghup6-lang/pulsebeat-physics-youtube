"""Ultra-Fast 60fps OpenCV + NumPy Cinema Neon Bloom Renderer + 3x3 Preview Sheet.

Performance design (makes 50s @ 60fps = 3,000 frames render in ~45-75s on 2-core GitHub Actions!):
  - ZERO per-frame PIL full-canvas conversions!
  - Top & Bottom typography bands are pre-rendered ONCE as compact RGBA numpy overlays and alpha-blended
    only over their exact vertical ROI rows.
  - Dynamic HUD counter strip is cached by (hud_text, progress_num) so PIL renders ~50 tiny strips
    instead of 3,000 full 1080x1920 frames!
  - Fast 1/4-res dual-pass neon bloom + 36-bar real-time FFT spectrum EQ + 48kHz Stereo AAC (-14 LUFS).
"""
from __future__ import annotations

import math
import subprocess
import wave
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from config.settings import VISUAL_THEMES, find_font_path
from engine.audio_synth import SR, synthesize_track_and_eq
from engine.physics_modes import CX, CY, FPS, H, W


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    p = find_font_path(name)
    try:
        return ImageFont.truetype(str(p), size)
    except Exception:
        return ImageFont.load_default()


def _fit_font(draw: ImageDraw.ImageDraw, text: str, font_name: str, max_w: int, max_sz: int, min_sz: int = 24, sw: int = 0) -> ImageFont.FreeTypeFont:
    for sz in range(max_sz, min_sz - 1, -2):
        f = _font(font_name, sz)
        bb = draw.textbbox((0, 0), text, font=f, stroke_width=sw)
        if (bb[2] - bb[0]) <= max_w:
            return f
    return _font(font_name, min_sz)


def _draw_centered(draw: ImageDraw.ImageDraw, text: str, cx: int, cy: int, font: ImageFont.FreeTypeFont, fill: tuple, sw: int = 0, sf: tuple = (0, 0, 0)) -> None:
    bb = draw.textbbox((0, 0), text, font=font, stroke_width=sw)
    x = int(cx - (bb[2] - bb[0]) / 2 - bb[0])
    y = int(cy - (bb[3] - bb[1]) / 2 - bb[1])
    draw.text((x, y), text, font=font, fill=fill, stroke_width=sw, stroke_fill=sf)


def _blend_rgba_strip(canvas: np.ndarray, overlay_rgb: np.ndarray, alpha_u8: np.ndarray, y0: int) -> None:
    """Blazing-fast integer ROI alpha composite (no float32 full-frame allocs)."""
    oh = overlay_rgb.shape[0]
    roi = canvas[y0 : y0 + oh]
    a = alpha_u8.astype(np.uint16)
    blended = (roi.astype(np.uint16) * (255 - a) + overlay_rgb.astype(np.uint16) * a) // 255
    canvas[y0 : y0 + oh] = blended.astype(np.uint8)


def _split_overlay(rgba: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return np.ascontiguousarray(rgba[:, :, :3]), np.ascontiguousarray(rgba[:, :, 3:4])


def _prerender_header(
    song_label: str,
    headline: str,
    headline_col: tuple[int, int, int],
    accent: tuple[int, int, int],
    light_ui: bool = False,
    ui_skin: str = "clean_minimal",
) -> np.ndarray:
    """Pre-render distinct non-template top typography band per UI skin (Y = 115..305 -> 190px tall)."""
    bh = 190
    im = Image.new("RGBA", (W, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if light_ui:
        tag_c = (48, 62, 92, 255)
        bar_c = (232, 72, 118, 240)
        hdr_c = (18, 24, 42, 255) if headline_col == (255, 255, 255) else (214, 92, 18, 255)
        sf_c = (255, 255, 255, 245)
        sh_c = (185, 192, 208, 170)
    else:
        tag_c = accent + (255,)
        bar_c = accent + (240,)
        hdr_c = headline_col + (255,)
        sf_c = (0, 0, 0, 255)
        sh_c = (0, 0, 0, 220)

    if ui_skin == "clean_minimal":
        # Ultra-clean organic viral Shorts aesthetic (no subtitle bar, bold punchy headline centered!)
        f_hdr = _fit_font(d, headline, "Montserrat-ExtraBold.ttf", 940, 76, 42, sw=6 if light_ui else 8)
        _draw_centered(d, headline, W // 2 + 3, 108, f_hdr, sh_c, sw=6 if light_ui else 8, sf=sh_c)
        _draw_centered(d, headline, W // 2, 102, f_hdr, hdr_c, sw=6 if light_ui else 8, sf=sf_c)
        return np.array(im)

    if ui_skin == "broadcast_sport":
        # F1 / Tournament Sports Broadcast Pill + crisp bold matchup headline
        f_pill = _fit_font(d, song_label, "JetBrainsMono-Bold.ttf", 760, 28, 18, sw=0)
        pb = d.textbbox((0, 0), song_label, font=f_pill)
        pw = min(900, (pb[2] - pb[0]) + 56)
        px1 = (W - pw) // 2
        d.rounded_rectangle([px1, 14, px1 + pw, 58], radius=22, fill=(22, 30, 56, 235), outline=accent + (245,), width=3)
        _draw_centered(d, song_label, W // 2, 36, f_pill, (255, 228, 92, 255))
        f_hdr = _fit_font(d, headline, "BeVietnamPro-ExtraBold.ttf", 920, 68, 38, sw=8)
        _draw_centered(d, headline, W // 2 + 3, 128, f_hdr, sh_c, sw=8, sf=sh_c)
        _draw_centered(d, headline, W // 2, 122, f_hdr, hdr_c, sw=8, sf=sf_c)
        return np.array(im)

    if ui_skin == "arcade_hud":
        # Fighting / Arcade Arena tag + sharp condensed headline
        f_tag = _fit_font(d, song_label, "Montserrat-SemiBold.ttf", 800, 30, 18, sw=2)
        _draw_centered(d, song_label, W // 2, 36, f_tag, tag_c, sw=2, sf=sf_c)
        f_hdr = _fit_font(d, headline, "Montserrat-ExtraBold.ttf", 930, 72, 40, sw=8)
        _draw_centered(d, headline, W // 2 + 4, 124, f_hdr, sh_c, sw=8, sf=sh_c)
        _draw_centered(d, headline, W // 2, 118, f_hdr, hdr_c, sw=8, sf=sf_c)
        return np.array(im)

    # "versus_clean": sleek minimalist tag + bold headline (no repetitive accent bar)
    f_tag = _fit_font(d, song_label, "JetBrainsMono-Bold.ttf", 780, 28, 18, sw=2)
    _draw_centered(d, song_label, W // 2, 38, f_tag, tag_c, sw=2, sf=sf_c)
    f_hdr = _fit_font(d, headline, "BeVietnamPro-ExtraBold.ttf", 920, 72, 40, sw=7 if light_ui else 8)
    _draw_centered(d, headline, W // 2 + 3, 128, f_hdr, sh_c, sw=7 if light_ui else 8, sf=sh_c)
    _draw_centered(d, headline, W // 2, 122, f_hdr, hdr_c, sw=7 if light_ui else 8, sf=sf_c)
    return np.array(im)


def _prerender_footer(text: str, color: tuple[int, int, int], bold_cta: bool = False, light_ui: bool = False) -> np.ndarray:
    """Pre-render bottom band (Y = 1638..1738 -> 100px tall) once as RGBA."""
    bh = 100
    im = Image.new("RGBA", (W, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fname = "BeVietnamPro-ExtraBold.ttf" if bold_cta else "JetBrainsMono-Bold.ttf"
    f_use = _fit_font(d, text, fname, 900, 44 if bold_cta else 32, 22, sw=5 if bold_cta else 0)
    fill_c = ((214, 92, 18, 255) if bold_cta else (86, 98, 124, 255)) if light_ui else (color + (255,))
    sf_c = (255, 255, 255, 245) if light_ui else (0, 0, 0, 255)
    _draw_centered(d, text, W // 2, 48, f_use, fill_c, sw=5 if bold_cta else 0, sf=sf_c)
    return np.array(im)


def _render_hud_strip(
    hud_text: str,
    prog_num: int,
    prog_den: int,
    palette: list[tuple[int, int, int]],
    urgency: str = "normal",
    light_ui: bool = False,
    ui_skin: str = "clean_minimal",
) -> np.ndarray:
    """Render skin-matched minimalist scoreboard/status strip (NO repetitive 7-dot template across all videos!)."""
    bh = 96
    im = Image.new("RGBA", (W, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if light_ui:
        hud_col = (218, 42, 78, 255) if urgency == "red" else ((202, 114, 14, 255) if urgency == "gold" else (46, 58, 86, 255))
        sf_c = (255, 255, 255, 240)
    else:
        hud_col = (255, 86, 108, 255) if urgency == "red" else ((250, 214, 38, 255) if urgency == "gold" else (218, 232, 252, 255))
        sf_c = (0, 0, 0, 240)

    if ui_skin == "broadcast_sport":
        # Sleek horizontal F1-style progress rail + crisp sports telemetry text
        frac = max(0.0, min(1.0, prog_num / max(1, prog_den)))
        bl, br = 220, W - 220
        d.rounded_rectangle([bl, 14, br, 24], radius=5, fill=(28, 36, 62, 210))
        bw = int((br - bl) * frac)
        if bw > 8:
            d.rounded_rectangle([bl, 14, bl + bw, 24], radius=5, fill=(palette[0] if urgency != "red" else (255, 86, 108)) + (255,))
        f_hud = _fit_font(d, hud_text, "JetBrainsMono-Bold.ttf", 900, 34, 22, sw=3)
        _draw_centered(d, hud_text, W // 2, 62, f_hud, hud_col, sw=3, sf=sf_c)
        return np.array(im)

    if ui_skin in ("clean_minimal", "arcade_hud", "versus_clean"):
        # Clean frameless status text ONLY (zero repetitive 7-dot chrome!)
        if hud_text.strip():
            f_hud = _fit_font(d, hud_text, "Montserrat-ExtraBold.ttf" if ui_skin == "clean_minimal" else "JetBrainsMono-Bold.ttf", 900, 38 if ui_skin == "clean_minimal" else 34, 22, sw=3)
            _draw_centered(d, hud_text, W // 2, 48, f_hud, hud_col, sw=3, sf=sf_c)
        return np.array(im)

    f_hud = _fit_font(d, hud_text, "JetBrainsMono-Bold.ttf", 900, 36, 22, sw=3)
    _draw_centered(d, hud_text, W // 2, 54, f_hud, hud_col, sw=3, sf=sf_c)
    return np.array(im)


def render_episode_video(
    sim: dict[str, Any],
    song: dict[str, Any],
    instrument: str,
    theme_id: str,
    out_mp4: Path,
    preview_png: Path,
) -> dict[str, Any]:
    theme = VISUAL_THEMES.get(theme_id, VISUAL_THEMES["cyber_rainbow"])
    palette = theme["palette"]
    duration = float(sim["duration"])
    frames_data = sim["frames"]
    total_frames = len(frames_data)

    # 1. Pre-check World Config + Mid-Video 2.6s FREEZE-FRAME Portrait Quiz (ONLY on long videos >= 20s!)
    from engine.characters import (
        SOLO_MASCOT_SKINS,
        draw_character_orb,
        draw_freeze_quiz_overlay,
        draw_winner_celebration_popup,
    )
    from engine.visual_worlds import WORLD_RENDERERS, build_world_background

    world_key = sim.get("world_renderer")
    world_fn = WORLD_RENDERERS.get(world_key) if world_key else None
    bg_style = sim.get("bg_style")
    hud_style = sim.get("hud_style", "default")
    light_ui = bool(sim.get("light_ui", False))
    show_eq = bool(sim.get("show_eq", True))

    # v13 Anti-Template UI Skin Assignment (4 completely distinct visual chrome styles — ZERO uniform template!)
    mode_name = str(sim.get("mode") or "")
    ui_skin = sim.get("ui_skin")
    if not ui_skin:
        if mode_name in ("flag_sound_scanner", "side_stealer_morph", "emotional_xylophone", "marble_xylophone", "exponential_rays", "sierpinski_fractal", "polygon_spiro"):
            ui_skin = "clean_minimal"
        elif mode_name in ("winding_race", "plinko_race"):
            ui_skin = "broadcast_sport"
        elif mode_name in ("weapon_battle", "split_100_vs_speed", "glass_floors_drop", "brick_breaker", "stickman_parkour"):
            ui_skin = "arcade_hud"
        else:
            ui_skin = "versus_clean"

    is_long_ep = duration >= 20.0
    is_versus_mode = mode_name in (
        "weapon_battle", "plinko_race", "color_race", "winding_race",
        "fire_vs_water", "split_100_vs_speed", "piano_survival",
        "red_vs_blue_territory", "glass_floors_drop",
    )

    # Optional 2.1s Animated World Cup Tournament Bracket Intro (only on 50s Tournament matches!)
    tournament_ctx = sim.get("tournament_ctx") if is_long_ep else None
    intro_dur = 2.1 if tournament_ctx else 0.0
    intro_n = int(round(intro_dur * FPS)) if tournament_ctx else 0

    if not is_long_ep:
        quiz_popup = None
        freeze_idx = -1
        freeze_n = 0
        freeze_dur = 0.0
    else:
        raw_q = sim.get("quiz_popup")
        if raw_q is None:
            if is_versus_mode:
                raw_q = {
                    "header": "PICK YOUR WINNER:  CYAN  VS  CORAL",
                    "cta": "DOUBLE TAP TO CHOOSE THE WINNER!",
                    "col_a": (34, 211, 238),
                    "col_b": (255, 86, 118),
                    "portrait_a": {"name": "CYAN", "skin": "frost", "col": (34, 211, 238)},
                    "portrait_b": {"name": "CORAL", "skin": "flame", "col": (255, 86, 118)},
                }
            else:
                raw_q = {
                    "header": "CAN YOU NAME THIS SONG?",
                    "cta": "DOUBLE TAP IF YOU KNOW THIS SONG!",
                    "col_a": palette[0],
                    "col_b": palette[min(3, len(palette) - 1)],
                }
        quiz_popup = dict(raw_q)
        freeze_idx = max(1, min(total_frames - 30, int(round(total_frames * 0.365))))
        freeze_dur = 2.6
        freeze_n = int(round(freeze_dur * FPS))

    freeze_t0_sim = (freeze_idx / FPS) if freeze_n > 0 else -1.0
    freeze_t0 = (intro_dur + freeze_t0_sim) if freeze_n > 0 else -1.0
    duration_render = intro_dur + duration + freeze_dur
    total_out_frames = intro_n + total_frames + freeze_n

    # Shift audio seamlessly by +intro_dur and post-freeze by +freeze_dur + inject Bracket Intro & 3..2..1..GO! cues!
    audio_events: list[dict[str, Any]] = []
    if intro_n > 0:
        audio_events.extend([
            {"t": 0.04, "kind": "shatter", "ring": 0, "x": float(CX), "y": float(CY), "note": song["notes"][0], "beat_accent": True, "finale": False},
            {"t": 0.55, "kind": "freeze_tick", "step": 2, "x": float(CX), "note": 62},
            {"t": 1.15, "kind": "freeze_tick", "step": 1, "x": float(CX), "note": 64},
            {"t": intro_dur - 0.16, "kind": "freeze_go", "step": 0, "x": float(CX), "note": 67},
        ])
    for ev in sim["events"]:
        ev_c = dict(ev)
        t_ev = float(ev_c["t"])
        if freeze_n > 0 and t_ev >= freeze_t0_sim:
            t_ev += freeze_dur
        ev_c["t"] = intro_dur + t_ev
        audio_events.append(ev_c)
    if freeze_n > 0:
        audio_events.extend([
            {"t": freeze_t0 + 0.06, "kind": "freeze_tick", "step": 3, "x": float(CX), "note": 60},
            {"t": freeze_t0 + 0.82, "kind": "freeze_tick", "step": 2, "x": float(CX), "note": 62},
            {"t": freeze_t0 + 1.58, "kind": "freeze_tick", "step": 1, "x": float(CX), "note": 64},
            {"t": freeze_t0 + 2.26, "kind": "freeze_go", "step": 0, "x": float(CX), "note": 67},
        ])
    audio_events.sort(key=lambda e: float(e["t"]))

    # 2. Synthesize 48kHz Stereo Audio + 36-band FFT EQ (100% locked to Freeze-Frame timeline!)
    stereo, eq_frames = synthesize_track_and_eq(
        audio_events,
        song=song,
        instrument=instrument,
        duration=duration_render,
        fps=FPS,
        cx=CX,
        width=W,
        eq_bars=36,
        skip_chord_pad=bool(sim.get("skip_chord_pad", False)),
        freeze_window=(freeze_t0, freeze_t0 + freeze_dur) if freeze_n > 0 else None,
    )
    wav_path = out_mp4.with_suffix(".wav")
    pcm = (stereo * 32767.0).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    celebration_popup = sim.get("celebration_popup")
    if not is_long_ep and not is_versus_mode:
        celebration_popup = None
    elif celebration_popup is None:
        if is_versus_mode and sim.get("winner_name"):
            wn = str(sim["winner_name"]).upper()
            celebration_popup = {
                "title": f"CONGRATS! {wn} WINS!",
                "sub": f"IF YOU CHOSE {wn} — YOU WIN!",
                "badge": f"COMMENT 'I WON' IF YOU PICKED {wn}!",
                "accent": (34, 211, 238) if "CYAN" in wn else ((250, 204, 21) if "GOLD" in wn else (255, 86, 118)),
                "y_pos": 1245,
            }
        elif is_long_ep:
            celebration_popup = {
                "title": f"CONGRATS! {song['short_label']}",
                "sub": "IF YOU GUESSED IT BEFORE 0:00 — YOU WIN!",
                "badge": "COMMENT YOUR GUESS SCORE (1-10)!",
                "accent": theme["accent"],
                "y_pos": 1245,
            }

    classic_skin = SOLO_MASCOT_SKINS[len(song["id"]) % len(SOLO_MASCOT_SKINS)]
    first_done_t: float | None = None

    if bg_style:
        base_bg = build_world_background(bg_style, theme)
    else:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dist = np.clip(np.sqrt(((xx - CX) / (W * 0.72)) ** 2 + ((yy - CY) / (H * 0.50)) ** 2), 0.0, 1.0)
        base_bg = np.zeros((H, W, 3), dtype=np.uint8)
        for c in range(3):
            base_bg[:, :, c] = np.clip(theme["bg_in"][c] * (1.0 - dist) + theme["bg_out"][c] * dist, 0, 255).astype(np.uint8)
        for gy in range(80, H, 96):
            for gx in range(54, W, 96):
                cv2.circle(base_bg, (gx, gy), 1, (40, 50, 78), -1)

    # 3. Pre-render Skin-Matched Header / Footer Overlays (NO uniform 'SOUND ON • 60FPS' bot footer!)
    sub_active = sim.get("subtitle_active", song["short_label"])
    sub_done = sim.get("subtitle_done", song["short_label"])
    hdr_active = _split_overlay(_prerender_header(sub_active, sim["headline"], (255, 255, 255), theme["accent"], light_ui=light_ui, ui_skin=ui_skin))
    hdr_done = _split_overlay(_prerender_header(sub_done, sim["headline_done"], (250, 214, 38), (250, 214, 38), light_ui=light_ui, ui_skin=ui_skin))
    # Active footer stays 100% CLEAN (transparent) across all v13 skins so videos NEVER look templated!
    ftr_active = None
    ftr_done = _split_overlay(_prerender_footer(sim["cta_done"], (250, 214, 38), bold_cta=True, light_ui=light_ui))
    hud_cache: dict[tuple[str, int, str], tuple[np.ndarray, np.ndarray]] = {}

    # Precompute 36 EQ bar colors
    eq_bars = 36
    eq_w_total = 860
    bar_step = eq_w_total / eq_bars
    bar_w = int(bar_step * 0.62)
    eq_x0 = (W - eq_w_total) // 2
    eq_base_y = 1612
    eq_colors = []
    for bi in range(eq_bars):
        f_c = (bi / (eq_bars - 1)) * (len(palette) - 1)
        i0 = int(f_c)
        i1 = min(len(palette) - 1, i0 + 1)
        u = f_c - i0
        eq_colors.append(tuple(int(palette[i0][k] * (1 - u) + palette[i1][k] * u) for k in range(3)))

    # 4. Stream RGB24 Frames to FFmpeg (Broadcast 60fps H.264 + 48kHz -14 LUFS Stereo AAC)
    sample_indices = set(np.linspace(0, total_out_frames - 1, 9, dtype=int).tolist())
    sampled: list[tuple[float, np.ndarray]] = []
    out_fi = 0
    log_path = out_mp4.with_suffix(".ffmpeg.log")

    cmd = [
        "ffmpeg",
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}",
        "-r", str(FPS),
        "-i", "-",
        "-i", str(wav_path),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-af", "loudnorm=I=-14.5:TP=-1.5:LRA=11",
        "-ar", "48000",
        "-ac", "2",
        "-c:a", "aac",
        "-b:a", "256k",
        "-shortest",
        "-movflags", "+faststart",
        "-map_metadata", "-1",
        str(out_mp4),
    ]

    # Preallocate reusable buffers (zero per-frame 6MB allocations!)
    canvas = np.empty((H, W, 3), dtype=np.uint8)
    glow = np.empty((H // 4, W // 4, 3), dtype=np.uint8)
    S_INV = 0.25

    with open(log_path, "wb") as lf:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=lf)
        assert proc.stdin is not None

        # Optional 2.1s Animated World Cup Tournament Bracket Intro (50s Tournament matches!)
        if intro_n > 0 and tournament_ctx:
            from engine.tournament import build_tournament_bracket_card, render_tournament_intro_frame

            intro_base = build_tournament_bracket_card(tournament_ctx)
            for ik in range(intro_n):
                f_in = render_tournament_intro_frame(intro_base, ik / FPS, intro_dur)
                proc.stdin.write(f_in.tobytes())
                if out_fi in sample_indices:
                    sampled.append((out_fi / FPS, f_in.copy()))
                out_fi += 1

        for fi in range(total_frames):
            t = fi / FPS
            st = frames_data[fi]
            sh = st["shake"]
            ox = int(math.sin(t * 145.0) * 10.0 * sh)
            oy = int(math.cos(t * 118.0) * 10.0 * sh)
            cx_f, cy_f = CX + ox, CY + oy
            cx_g, cy_g = int(cx_f * S_INV), int(cy_f * S_INV)

            np.copyto(canvas, base_bg)
            glow.fill(0)

            if world_fn is not None:
                world_fn(canvas, glow, st, ox, oy)
            else:
                # Subtle chromatic ambient pulse on ring shatter (tactile, zero glare!)
                bg_life, bg_col = st.get("bg_pulse", (0.0, (0, 0, 0)))
                if bg_life > 0.02:
                    pc = (int(bg_col[0] * bg_life * 0.22), int(bg_col[1] * bg_life * 0.22), int(bg_col[2] * bg_life * 0.22))
                    cv2.circle(glow, (cx_g, cy_g), int(125 * (1.3 - bg_life * 0.3)), pc, -1, cv2.LINE_AA)

                # Twin Expanding Shockwave Ripples + Localized Portal Burst Rings!
                for rp in st["ripples"]:
                    rr, life, cr, cg, cb = rp[0], rp[1], rp[2], rp[3], rp[4]
                    if len(rp) >= 8:
                        rcx, rcy = int(rp[6] + ox), int(rp[7] + oy)
                        rcx_g, rcy_g = int(rcx * S_INV), int(rcy * S_INV)
                    else:
                        rcx, rcy = cx_f, cy_f
                        rcx_g, rcy_g = cx_g, cy_g
                    col_r = (int(cr * life * 0.78), int(cg * life * 0.78), int(cb * life * 0.78))
                    cv2.circle(glow, (rcx_g, rcy_g), max(1, int(rr * S_INV)), col_r, max(1, int(3 * life)), cv2.LINE_AA)
                    cv2.circle(canvas, (rcx, rcy), max(1, int(rr)), (int(cr * life * 0.62), int(cg * life * 0.62), int(cb * life * 0.62)), max(1, int(4 * life)), cv2.LINE_AA)

                # Rings: Vivid multi-color OLED rings (NEVER blinding!), outer rings rich 78%, active ring crisp 100%!
                for R, angle, gap_deg, col, fl, is_active in st["rings"]:
                    dim_f = 1.0 if is_active else 0.78
                    r_c = int(col[0] * dim_f)
                    g_c = int(col[1] * dim_f)
                    b_c = int(col[2] * dim_f)
                    dc = (
                        min(255, int(r_c + (255 - r_c) * fl * 0.48)),
                        min(255, int(g_c + (255 - g_c) * fl * 0.48)),
                        min(255, int(b_c + (255 - b_c) * fl * 0.48)),
                    )
                    gc = (int(dc[0] * (0.72 if is_active else 0.42)), int(dc[1] * (0.72 if is_active else 0.42)), int(dc[2] * (0.72 if is_active else 0.42)))
                    ring_thick = 9 if is_active else 6
                    glow_thick = 3 if is_active else 2
                    Rg = max(1, int(R * S_INV))

                    if gap_deg <= 0.5:
                        cv2.circle(glow, (cx_g, cy_g), Rg, gc, glow_thick, cv2.LINE_AA)
                        cv2.circle(canvas, (cx_f, cy_f), int(R), dc, ring_thick, cv2.LINE_AA)
                    else:
                        a_deg = math.degrees(angle)
                        s_deg = a_deg + gap_deg * 0.5
                        e_deg = a_deg + 360.0 - gap_deg * 0.5
                        cv2.ellipse(glow, (cx_g, cy_g), (Rg, Rg), 0, s_deg, e_deg, gc, glow_thick, cv2.LINE_AA)
                        cv2.ellipse(canvas, (cx_f, cy_f), (int(R), int(R)), 0, s_deg, e_deg, dc, ring_thick, cv2.LINE_AA)
                        for cap_deg in (s_deg, e_deg):
                            rc = math.radians(cap_deg)
                            ex, ey = int(cx_f + math.cos(rc) * R), int(cy_f + math.sin(rc) * R)
                            if is_active:
                                cv2.circle(canvas, (ex, ey), 5, (240, 248, 255), -1, cv2.LINE_AA)
                            else:
                                cv2.circle(canvas, (ex, ey), 3, dc, -1, cv2.LINE_AA)

                # Shattered Arc Shards
                for sx, sy, _vx, _vy, ang, _va, arc_l, r_rad, life, cr, cg, cb in st["shards"]:
                    cs = (int(cr * life * 0.92), int(cg * life * 0.92), int(cb * life * 0.92))
                    cs_hi = (min(255, int(cr * life + 70 * life)), min(255, int(cg * life + 70 * life)), min(255, int(cb * life + 70 * life)))
                    hl = r_rad * arc_l * 0.48
                    tx, ty = -math.sin(ang) * hl, math.cos(ang) * hl
                    p1, p2 = (int(sx - tx + ox), int(sy - ty + oy)), (int(sx + tx + ox), int(sy + ty + oy))
                    cv2.line(glow, (int(p1[0] * S_INV), int(p1[1] * S_INV)), (int(p2[0] * S_INV), int(p2[1] * S_INV)), cs, 2, cv2.LINE_AA)
                    cv2.line(canvas, p1, p2, cs, 6, cv2.LINE_AA)
                    cv2.line(canvas, p1, p2, cs_hi, 2, cv2.LINE_AA)

                # Expressive Character Orbs & Silky Comet Ribbon Trails
                for idx_b, (bx, by, br, bcol, tr) in enumerate(st["balls"]):
                    n_tr = len(tr)
                    for i in range(1, n_tr):
                        alpha = (i / n_tr) ** 1.65
                        x1, y1, _ = tr[i - 1]
                        x2, y2, tc = tr[i]
                        ct = (int(tc[0] * alpha * 0.85), int(tc[1] * alpha * 0.85), int(tc[2] * alpha * 0.85))
                        th = max(2, int(min(br, 24.0) * 1.25 * alpha))
                        cv2.line(glow, (int((x1 + ox) * S_INV), int((y1 + oy) * S_INV)), (int((x2 + ox) * S_INV), int((y2 + oy) * S_INV)), ct, max(1, th // 4), cv2.LINE_AA)
                        cv2.line(canvas, (int(x1 + ox), int(y1 + oy)), (int(x2 + ox), int(y2 + oy)), ct, max(1, int(th * 0.55)), cv2.LINE_AA)
                    bxi, byi = int(bx + ox), int(by + oy)
                    est_vx = (tr[-1][0] - tr[-2][0]) * FPS if n_tr >= 2 else 180.0
                    est_vy = (tr[-1][1] - tr[-2][1]) * FPS if n_tr >= 2 else 180.0
                    draw_character_orb(
                        canvas, glow, float(bxi), float(byi), float(max(br, 24.0)), bcol,
                        vx=est_vx, vy=est_vy,
                        mood="happy" if st["done"] else ("rage" if st.get("hud_urgency") == "red" else "normal"),
                        skin=classic_skin if sim.get("mode") != "color_race" else ("flame" if idx_b == 0 else ("frost" if idx_b == 1 else "star")),
                        crown=(st["done"] and idx_b == 0), sunglasses=st["done"],
                    )

                # Portal Burst Laser Rays
                for rx, ry, rvx, rvy, rlen, rlife, cr, cg, cb in st.get("rays", []):
                    spd_r = math.hypot(rvx, rvy)
                    if spd_r > 1e-3:
                        ux, uy = rvx / spd_r, rvy / spd_r
                        p1 = (int(rx + ox), int(ry + oy))
                        p2 = (int(rx - ux * rlen * rlife + ox), int(ry - uy * rlen * rlife + oy))
                        rc = (int(cr * rlife), int(cg * rlife), int(cb * rlife))
                        cv2.line(glow, (int(p1[0] * S_INV), int(p1[1] * S_INV)), (int(p2[0] * S_INV), int(p2[1] * S_INV)), rc, 2, cv2.LINE_AA)
                        cv2.line(canvas, p1, p2, (min(255, int(cr * rlife + 90 * rlife)), min(255, int(cg * rlife + 90 * rlife)), min(255, int(cb * rlife + 90 * rlife))), max(2, int(4 * rlife)), cv2.LINE_AA)

                # Dust Sparks & Rotating Diamond Confetti
                for p in st["particles"]:
                    px, py, life, psz, cr, cg, cb = p[0], p[1], p[4], p[5], p[6], p[7], p[8]
                    shape = p[9] if len(p) > 9 else 0.0
                    pxi, pyi = int(px + ox), int(py + oy)
                    if 0 <= pxi < W and 0 <= pyi < H:
                        cp = (int(cr * life * 0.95), int(cg * life * 0.95), int(cb * life * 0.95))
                        cv2.circle(glow, (int(pxi * S_INV), int(pyi * S_INV)), max(1, int((psz * life) * S_INV)), cp, -1)
                        rad_p = max(2, int(psz * life * 0.78))
                        if shape > 0.5:
                            pts = np.array([[pxi, pyi - rad_p], [pxi + rad_p, pyi], [pxi, pyi + rad_p], [pxi - rad_p, pyi]], dtype=np.int32)
                            cv2.fillConvexPoly(canvas, pts, cp, cv2.LINE_AA)
                        else:
                            cv2.circle(canvas, (pxi, pyi), rad_p, cp, -1, cv2.LINE_AA)

            # Reactive 36-Bar EQ Spectrum (ONLY on selected worlds so channel thumbnails look 100% diverse!)
            if show_eq:
                eq_v = eq_frames[min(out_fi, len(eq_frames) - 1)]
                for bi in range(eq_bars):
                    bc = eq_colors[bi]
                    bh = max(8, int(eq_v[bi] * 140))
                    x1 = int(eq_x0 + bi * bar_step)
                    y1 = eq_base_y - bh
                    gc_eq = (int(bc[0] * 0.55), int(bc[1] * 0.55), int(bc[2] * 0.55))
                    cv2.rectangle(glow, (int(x1 * S_INV), int(y1 * S_INV)), (int((x1 + bar_w) * S_INV), int(eq_base_y * S_INV)), gc_eq, -1)
                    cv2.rectangle(canvas, (x1, y1), (x1 + bar_w, eq_base_y), bc, -1)
                    cv2.rectangle(canvas, (x1, y1), (x1 + bar_w, min(eq_base_y, y1 + 4)), (240, 248, 255), -1)

            # Light Studio skips additive bloom for razor-sharp glossy Apple aesthetic; dark worlds use velvety OLED bloom!
            if light_ui:
                out = canvas.copy()
            else:
                b1 = cv2.GaussianBlur(glow, (0, 0), 2.8)
                b2 = cv2.GaussianBlur(glow, (0, 0), 7.5)
                bloom_s = cv2.addWeighted(b1, 0.52, b2, 0.28, 0)
                bloom_full = cv2.resize(bloom_s, (W, H), interpolation=cv2.INTER_LINEAR)
                out = cv2.add(canvas, bloom_full)

            # Blit Cached Skin-Matched Header, HUD & Finale-Only Footer Strips!
            h_rgb, h_a = hdr_done if st["done"] else hdr_active
            _blend_rgba_strip(out, h_rgb, h_a, 115)
            if hud_style != "rpg_vs":
                urg = st.get("hud_urgency", "normal")
                hkey = (st["hud_text"], st["progress_num"], urg)
                if hkey not in hud_cache:
                    hud_cache[hkey] = _split_overlay(_render_hud_strip(st["hud_text"], st["progress_num"], st["progress_den"], palette, urgency=urg, light_ui=light_ui, ui_skin=ui_skin))
                _blend_rgba_strip(out, hud_cache[hkey][0], hud_cache[hkey][1], 308)
            if st["done"]:
                _blend_rgba_strip(out, ftr_done[0], ftr_done[1], 1638)
            elif ftr_active is not None:
                _blend_rgba_strip(out, ftr_active[0], ftr_active[1], 1638)

            # End-of-Video Winner Celebration Popup ("CONGRATS! [WINNER] WINS!")
            if st["done"]:
                if first_done_t is None:
                    first_done_t = t
                t_sd = float(st.get("t_since_done", -1.0))
                if t_sd < 0.0:
                    t_sd = max(0.0, t - first_done_t)
                draw_winner_celebration_popup(out, t_sd, celebration_popup, light_ui=light_ui)

            # Mid-Video 2.6s TRUE GAME-PAUSE FREEZE-FRAME PORTRAIT QUIZ (long videos only!)
            if freeze_n > 0 and fi == freeze_idx and quiz_popup is not None:
                frozen_frame = out.copy()
                for fk in range(freeze_n):
                    f_out = frozen_frame.copy()
                    draw_freeze_quiz_overlay(f_out, fk / FPS, freeze_dur, quiz_popup, light_ui=light_ui)
                    proc.stdin.write(f_out.tobytes())
                    if out_fi in sample_indices:
                        sampled.append((out_fi / FPS, f_out.copy()))
                    out_fi += 1

            proc.stdin.write(out.tobytes())
            if out_fi in sample_indices:
                sampled.append((out_fi / FPS, out.copy()))
            out_fi += 1

        proc.stdin.close()
        rc = proc.wait()

    wav_path.unlink(missing_ok=True)
    if rc != 0:
        raise RuntimeError(f"FFmpeg encode failed (rc={rc}), inspect {log_path}")
    log_path.unlink(missing_ok=True)

    # 5. Export Cover Preview (Frame 0) + crisp 3x3 Contact Sheet
    cover_png = out_mp4.parent / "cover_preview.png"
    if sampled:
        Image.fromarray(sampled[0][1]).save(str(cover_png), optimize=True)

    tw, th, pad, hdr_h = 360, 640, 16, 74
    sheet = Image.new("RGB", (tw * 3 + pad * 4, th * 3 + pad * 4 + hdr_h), (10, 13, 20))
    sd = ImageDraw.Draw(sheet)
    title_str = f"{sim['mode'].upper()}  •  {song['title']}  |  {duration_render:.1f}s @ {FPS}fps"
    f_sh = _fit_font(sd, title_str, "BeVietnamPro-ExtraBold.ttf", sheet.width - pad * 2, 26, 16)
    sd.text((pad, 24), title_str, font=f_sh, fill=(248, 250, 252))
    f_ts = _font("JetBrainsMono-Bold.ttf", 22)
    for idx, (ts, arr) in enumerate(sampled[:9]):
        r, c = divmod(idx, 3)
        x = pad + c * (tw + pad)
        y = hdr_h + pad + r * (th + pad)
        sheet.paste(Image.fromarray(arr).resize((tw, th), Image.Resampling.LANCZOS), (x, y))
        sd.rectangle([x, y, x + tw - 1, y + th - 1], outline=(55, 68, 92), width=2)
        sd.rounded_rectangle([x + 10, y + 10, x + 124, y + 44], radius=8, fill=(0, 0, 0))
        sd.text((x + 18, y + 14), f"{ts:05.2f}s", font=f_ts, fill=(250, 204, 21))
    sheet.save(str(preview_png), optimize=True)

    return {
        "mp4_path": str(out_mp4),
        "preview_png": str(preview_png),
        "cover_png": str(cover_png),
        "duration_sec": duration_render,
        "fps": FPS,
        "notes_total": sim["notes_total"],
        "hud_cache_entries": len(hud_cache),
    }
