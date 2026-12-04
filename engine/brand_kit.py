"""Generate YouTube Studio Brand Kit for PulseBeat Physics:
  - Avatar:    800x800 PNG (crisp even at 40x40 Shorts comment icon)
  - Banner:    2560x1440 PNG (all key text/logo centered inside exact 1546x423 Safe Area)
  - Watermark: 150x150 transparent PNG (clean subtle neon rings logo)
"""
from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from config.settings import BRAND_DIR, CHANNEL_NAME, VISUAL_THEMES, find_font_path


def _font(name: str, sz: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(find_font_path(name)), sz)


def _draw_neon_emblem(canvas: np.ndarray, glow: np.ndarray, cx: int, cy: int, max_r: int, palette: list) -> None:
    radii = [int(max_r * f) for f in (0.42, 0.62, 0.82, 1.0)]
    angles = [20, 145, 260, 35]
    for i, (r, a) in enumerate(zip(radii, angles)):
        col = palette[(i * 2) % len(palette)]
        s_a, e_a = a + 22, a + 360 - 22
        cv2.ellipse(glow, (cx, cy), (r, r), 0, s_a, e_a, col, max(8, max_r // 12), cv2.LINE_AA)
        cv2.ellipse(canvas, (cx, cy), (r, r), 0, s_a, e_a, col, max(5, max_r // 18), cv2.LINE_AA)
        cv2.ellipse(canvas, (cx, cy), (r, r), 0, s_a, e_a, (248, 252, 255), max(2, max_r // 55), cv2.LINE_AA)
    # Center bouncing orb + comet arc
    bx, by = cx + int(max_r * 0.14), cy - int(max_r * 0.10)
    br = max(8, int(max_r * 0.16))
    cv2.line(glow, (cx - int(max_r * 0.24), cy + int(max_r * 0.18)), (bx, by), palette[0], br, cv2.LINE_AA)
    cv2.circle(glow, (bx, by), br + 8, palette[3], -1, cv2.LINE_AA)
    cv2.circle(canvas, (bx, by), br, palette[3], -1, cv2.LINE_AA)
    cv2.circle(canvas, (bx, by), int(br * 0.72), (255, 255, 255), -1, cv2.LINE_AA)


def build_brand_kit() -> dict[str, Path]:
    palette = VISUAL_THEMES["cyber_rainbow"]["palette"]

    # 1. Avatar 800x800
    av_w, av_h = 800, 800
    yy, xx = np.mgrid[0:av_h, 0:av_w].astype(np.float32)
    d = np.clip(np.sqrt(((xx - 400) / 420) ** 2 + ((yy - 400) / 420) ** 2), 0, 1)
    av_bg = np.zeros((av_h, av_w, 3), dtype=np.uint8)
    for c in range(3):
        av_bg[:, :, c] = np.clip(22 * (1 - d) + 5 * d, 0, 255).astype(np.uint8)
    av_glow = np.zeros_like(av_bg)
    _draw_neon_emblem(av_bg, av_glow, 400, 400, 285, palette)
    b1 = cv2.GaussianBlur(av_glow, (0, 0), 14)
    b2 = cv2.GaussianBlur(av_glow, (0, 0), 34)
    av_out = np.clip(av_bg.astype(np.float32) + b1.astype(np.float32) * 0.95 + b2.astype(np.float32) * 0.6, 0, 255).astype(np.uint8)
    avatar_path = BRAND_DIR / "avatar_800x800.png"
    Image.fromarray(av_out).save(str(avatar_path), optimize=True)

    # 2. Banner 2560x1440 (Safe Area center 1546x423 -> X=[507..2053], Y=[508..931])
    bw, bh = 2560, 1440
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    d = np.clip(np.sqrt(((xx - bw / 2) / 1300) ** 2 + ((yy - bh / 2) / 760) ** 2), 0, 1)
    bn_bg = np.zeros((bh, bw, 3), dtype=np.uint8)
    for c, (ci, co) in enumerate([(18, 4), (24, 6), (48, 13)]):
        bn_bg[:, :, c] = np.clip(ci * (1 - d) + co * d, 0, 255).astype(np.uint8)
    for gy in range(60, bh, 80):
        for gx in range(60, bw, 80):
            cv2.circle(bn_bg, (gx, gy), 2, (36, 48, 76), -1)
    bn_glow = np.zeros_like(bn_bg)
    # Place emblem on left side of Safe Area (X=730, Y=720)
    _draw_neon_emblem(bn_bg, bn_glow, 735, 720, 148, palette)
    # Decorative EQ wave on bottom of safe area (X=935..1960, Y=855)
    for bi in range(44):
        frac = bi / 43.0
        amp = int(18 + 44 * abs(math.sin(frac * math.pi * 3.2)) * (0.4 + 0.6 * math.sin(frac * math.pi)))
        x1 = 935 + bi * 23
        col = palette[int(frac * (len(palette) - 1))]
        cv2.rectangle(bn_glow, (x1, 868 - amp), (x1 + 14, 868), col, -1)
        cv2.rectangle(bn_bg, (x1, 868 - amp), (x1 + 14, 868), col, -1)
    small = cv2.resize(bn_glow, (bw // 4, bh // 4), interpolation=cv2.INTER_AREA)
    bb1 = cv2.resize(cv2.GaussianBlur(small, (0, 0), 4), (bw, bh), interpolation=cv2.INTER_LINEAR)
    bb2 = cv2.resize(cv2.GaussianBlur(small, (0, 0), 10), (bw, bh), interpolation=cv2.INTER_LINEAR)
    bn_out = np.clip(bn_bg.astype(np.float32) + bb1.astype(np.float32) * 0.9 + bb2.astype(np.float32) * 0.55, 0, 255).astype(np.uint8)

    im_bn = Image.fromarray(bn_out)
    dr = ImageDraw.Draw(im_bn)
    dr.text((935, 585), CHANNEL_NAME.upper(), font=_font("BeVietnamPro-ExtraBold.ttf", 92), fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0))
    dr.text((938, 702), "60FPS MUSICAL PHYSICS  •  STEREO SIMULATIONS", font=_font("JetBrainsMono-Bold.ttf", 36), fill=(125, 211, 252))
    dr.text((938, 756), "NEW SATISFYING MELODIES EVERY DAY", font=_font("BeVietnamPro-Bold.ttf", 34), fill=(250, 204, 21))
    banner_path = BRAND_DIR / "banner_2560x1440.png"
    im_bn.save(str(banner_path), optimize=True)

    # 3. Transparent Watermark 150x150
    wm_s = 300
    wm_rgb = np.zeros((wm_s, wm_s, 3), dtype=np.uint8)
    wm_g = np.zeros_like(wm_rgb)
    _draw_neon_emblem(wm_rgb, wm_g, 150, 150, 122, palette)
    wb = cv2.GaussianBlur(wm_g, (0, 0), 8)
    wm_comp = np.clip(wm_rgb.astype(np.float32) + wb.astype(np.float32) * 0.9, 0, 255).astype(np.uint8)
    alpha = np.clip(np.max(wm_comp, axis=2).astype(np.float32) * 1.15, 0, 225).astype(np.uint8)
    wm_rgba = np.dstack([wm_comp, alpha])
    watermark_path = BRAND_DIR / "watermark_150x150.png"
    Image.fromarray(wm_rgba, mode="RGBA").resize((150, 150), Image.Resampling.LANCZOS).save(str(watermark_path), optimize=True)

    return {"avatar": avatar_path, "banner": banner_path, "watermark": watermark_path}


if __name__ == "__main__":
    res = build_brand_kit()
    for k, v in res.items():
        print(f"Brand asset [{k}]: {v}")
