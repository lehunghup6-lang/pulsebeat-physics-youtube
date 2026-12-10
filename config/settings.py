"""Central configuration, 6-slot alternating 50s / 5s Global schedule, visual themes & playlists
for PulseBeat Physics (Global 60fps Musical Physics Shorts Channel).

Runs identically on Windows (local dev) and Ubuntu Linux (GitHub Actions).
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT_DIR / "config"
ENGINE_DIR = ROOT_DIR / "engine"
SCRIPTS_DIR = ROOT_DIR / "scripts"
STATE_DIR = ROOT_DIR / "state"
JOBS_DIR = ROOT_DIR / "jobs"
ASSETS_DIR = ROOT_DIR / "assets"
BRAND_DIR = ASSETS_DIR / "brand"
FONTS_DIR = ASSETS_DIR / "fonts"

for _d in (CONFIG_DIR, ENGINE_DIR, SCRIPTS_DIR, STATE_DIR, JOBS_DIR, ASSETS_DIR, BRAND_DIR, FONTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

REGISTRY_VIDEOS_JSON = STATE_DIR / "registry_videos.json"
PLAYLIST_CACHE_JSON = STATE_DIR / "playlist_cache.json"
GROWTH_INSIGHTS_JSON = STATE_DIR / "growth_insights.json"
CROSSPOST_LOG_JSON = STATE_DIR / "crosspost_log.json"
WARMUP_STATE_JSON = STATE_DIR / "warmup_state.json"
REPLIED_COMMENTS_JSON = STATE_DIR / "replied_comments.json"

# Channel Identity (Clean Global Brand Channel)
CHANNEL_NAME = os.environ.get("YT_CHANNEL_NAME", "PulseBeat Physics")
CHANNEL_HANDLE = os.environ.get("YT_CHANNEL_HANDLE", "@PulseBeatPhysics")
CHANNEL_ID = os.environ.get("YT_CHANNEL_ID", "UCZGLbsHNOb1oZgu5m3rxFjA")
YT_CATEGORY_ID = "24"  # Entertainment (highest global Shorts discovery for musical physics)
MADE_FOR_KIDS = False

# 22 Visual Physics Worlds -> Mapped cleanly to our 11 Pre-Cached YouTube Playlists (0 extra playlist quota!)
MODE_PLAYLISTS = {
    "winding_race": "Pinball & Plinko 1v1 Drop Races",
    "weapon_battle": "Weapon Ball Musical Battles",
    "fire_vs_water": "Weapon Ball Musical Battles",
    "split_100_vs_speed": "Weapon Ball Musical Battles",
    "red_vs_blue_territory": "Weapon Ball Musical Battles",
    "piano_survival": "Neon Color Ball Races",
    "glass_floors_drop": "Neon Pixel Brick Breaker Beats",
    "flag_sound_scanner": "Harmonic Pendulum Wave Melodies",
    "exponential_rays": "Sacred Laser Geometry Polygons",
    "side_stealer_morph": "Sacred Laser Geometry Polygons",
    "sierpinski_fractal": "Sacred Laser Geometry Polygons",
    "emotional_xylophone": "Glass Xylophone Marble Runs",
    "stickman_parkour": "Neon Stickman Parkour Beats",
    "shatter_rings": "Neon Ring Shatter Melodies",
    "plinko_race": "Pinball & Plinko 1v1 Drop Races",
    "marble_xylophone": "Glass Xylophone Marble Runs",
    "polygon_spiro": "Sacred Laser Geometry Polygons",
    "brick_breaker": "Neon Pixel Brick Breaker Beats",
    "pendulum_wave": "Harmonic Pendulum Wave Melodies",
    "growing_ball": "Growing Ball Physics Escalation",
    "color_race": "Neon Color Ball Races",
    "duplicating_balls": "Duplicating Ball Musical Chaos",
}

# v13.1 Full 6-Slot Pure-Shorts Rotation (3x 50s + 3x 6s strictly alternating; low-view geometric fillers stay retired!)
SLOT_ROTATION_POOLS = {
    1: ["winding_race", "weapon_battle", "split_100_vs_speed", "fire_vs_water", "piano_survival"],
    2: ["flag_sound_scanner", "side_stealer_morph", "plinko_race", "winding_race", "weapon_battle"],
    3: ["flag_sound_scanner", "emotional_xylophone", "side_stealer_morph", "glass_floors_drop"],
    4: ["red_vs_blue_territory", "fire_vs_water", "side_stealer_morph", "plinko_race", "winding_race"],
    5: ["weapon_battle", "winding_race", "flag_sound_scanner", "piano_survival", "split_100_vs_speed", "fire_vs_water"],
    6: ["flag_sound_scanner", "side_stealer_morph", "red_vs_blue_territory", "winding_race", "plinko_race"],
}

DURATION_TIERS = {
    "ultra_5s": {"min_sec": 5.2, "max_sec": 7.4, "target_sec": 6.2, "label": "5-Second Blitz"},
    "full_50s": {"min_sec": 42.0, "max_sec": 56.0, "target_sec": 48.0, "label": "Full 50s Escalation"},
}

# 6 Daily US Prime Time Slots — EVERY SINGLE SLOT IS A COMPLETELY DIFFERENT VISUAL WORLD!
# Quota on 1 Free GCP Project: 6 Shorts x (1,600 upload + 50 playlist) = 9,900 / 10,000 units/day!
DAILY_SLOTS_6 = [
    {
        "slot": 1,
        "time_utc": "13:00",
        "label_est": "08:00 AM EST / 05:00 AM PST",
        "label_vn": "20:00 GMT+7",
        "duration_tier": "full_50s",
        "mode": "weapon_battle",
        "audience_wave": "US East Morning Commute + UK/EU Afternoon",
    },
    {
        "slot": 2,
        "time_utc": "16:00",
        "label_est": "11:00 AM EST / 08:00 AM PST",
        "label_vn": "23:00 GMT+7",
        "duration_tier": "ultra_5s",
        "mode": "plinko_race",
        "audience_wave": "US West Morning + US East Pre-Lunch",
    },
    {
        "slot": 3,
        "time_utc": "18:30",
        "label_est": "01:30 PM EST / 10:30 AM PST",
        "label_vn": "01:30 GMT+7",
        "duration_tier": "full_50s",
        "mode": "flag_sound_scanner",
        "audience_wave": "US East Lunch Break + UK Prime Evening",
    },
    {
        "slot": 4,
        "time_utc": "21:00",
        "label_est": "04:00 PM EST / 01:00 PM PST",
        "label_vn": "04:00 GMT+7",
        "duration_tier": "ultra_5s",
        "mode": "red_vs_blue_territory",
        "audience_wave": "US East After-School + US West Lunch",
    },
    {
        "slot": 5,
        "time_utc": "00:00",
        "label_est": "07:00 PM EST / 04:00 PM PST",
        "label_vn": "07:00 GMT+7",
        "duration_tier": "full_50s",
        "mode": "winding_race",
        "audience_wave": "US East Prime Dinner + US West Commute",
    },
    {
        "slot": 6,
        "time_utc": "03:00",
        "label_est": "10:00 PM EST / 07:00 PM PST",
        "label_vn": "10:00 GMT+7",
        "duration_tier": "ultra_5s",
        "mode": "side_stealer_morph",
        "audience_wave": "US West Prime Evening + US East Bedtime Scroll",
    },
]

# Full 6-Shorts/day Production Ceiling (1 Free GCP Project: 6 x 1,650 = 9,900/10,000 API units/day)
# Paired with automatic 48h View-Health Safety Brake (auto steps down to brake4 [1,2,3,5] ONLY if 3 mature >24h vids stall <150 avg views!)
WARMUP_ACTIVE_SLOTS = {
    "warmup1": [1, 3],                 # 2 Shorts/day (both 50s)
    "warmup2": [1, 3, 5],              # 3 Shorts/day (all 50s)
    "brake4": [1, 2, 3, 5],            # 4 Shorts/day (Auto 48h Safety Brake: 3x 50s + 1x 6s, 6,600 units/day)
    "ramp5": [1, 2, 3, 4, 5],          # 5 Shorts/day (3x 50s + 2x 6s, 8,250 units/day)
    "full": [1, 2, 3, 4, 5, 6],        # FULL CEILING: 6 Shorts/day (3x 50s + 3x 6s alternating, 9,900/10,000 units/day!)
    "max6": [1, 2, 3, 4, 5, 6],        # Explicit 6/day alias
}

# 5 Distinct Multi-Color Neon Spectrum Themes (8 Vibrant Hues Each — Zero Monochrome!)
VISUAL_THEMES = {
    "cyber_rainbow": {
        "name": "Cyber Rainbow",
        "bg_in": (16, 20, 42),
        "bg_out": (4, 6, 13),
        "accent": (56, 189, 248),
        "palette": [
            (255, 77, 121),   # Hot Coral
            (255, 145, 56),   # Tangerine
            (250, 214, 38),   # Sun Gold
            (132, 238, 68),   # Acid Lime
            (32, 227, 165),   # Emerald Mint
            (34, 211, 245),   # Electric Cyan
            (99, 132, 255),   # Cobalt Blue
            (217, 70, 239),   # Neon Magenta
        ],
    },
    "solar_inferno": {
        "name": "Tropical Sunset",
        "bg_in": (32, 14, 26),
        "bg_out": (8, 4, 9),
        "accent": (251, 146, 60),
        "palette": [
            (253, 224, 52),   # Lemon Gold
            (255, 152, 42),   # Mango Orange
            (255, 72, 72),    # Scarlet Red
            (244, 63, 148),   # Berry Pink
            (192, 86, 252),   # Orchid Violet
            (66, 153, 255),   # Azure Sky
            (34, 218, 228),   # Tropical Cyan
            (74, 232, 132),   # Palm Green
        ],
    },
    "arctic_aurora": {
        "name": "Aurora Prism",
        "bg_in": (14, 24, 42),
        "bg_out": (4, 8, 15),
        "accent": (45, 212, 191),
        "palette": [
            (52, 235, 168),   # Aurora Mint
            (34, 211, 245),   # Glacier Cyan
            (72, 149, 255),   # Ice Sapphire
            (147, 94, 255),   # Cosmic Violet
            (236, 72, 196),   # Aurora Magenta
            (255, 102, 118),  # Sunset Coral
            (255, 184, 56),   # Solar Amber
            (182, 244, 66),   # Polar Lime
        ],
    },
    "synthwave_violet": {
        "name": "Arcade Neon",
        "bg_in": (28, 13, 44),
        "bg_out": (7, 4, 14),
        "accent": (232, 121, 249),
        "palette": [
            (255, 68, 164),   # Hot Pink
            (255, 122, 72),   # Sunset Coral
            (252, 211, 44),   # Arcade Yellow
            (92, 238, 108),   # Laser Green
            (38, 228, 232),   # Cyber Aqua
            (78, 132, 255),   # Electric Blue
            (168, 85, 247),   # Ultraviolet
            (238, 66, 245),   # Fuchsia
        ],
    },
    "midnight_gold": {
        "name": "Royal Jewels",
        "bg_in": (24, 18, 28),
        "bg_out": (6, 5, 10),
        "accent": (250, 204, 21),
        "palette": [
            (252, 211, 44),   # Crown Gold
            (255, 82, 104),   # Ruby Red
            (232, 72, 220),   # Amethyst Pink
            (138, 102, 255),  # Tanzanite
            (46, 178, 255),   # Sapphire Blue
            (34, 224, 196),   # Turquoise
            (96, 232, 102),   # Emerald
            (255, 148, 52),   # Topaz Orange
        ],
    },
}

COPPA_BANNED_TERMS = (
    "for kids", "nursery rhyme", "toddler", "preschool", "baby shark", "cocomelon", "cho bé",
)

# Strictly banned trademarked names (keep 100% pure Public Domain naming)
TRADEMARK_BANNED_TERMS = (
    "tetris", "money heist", "la casa de papel", "netflix", "disney", "nintendo", "mario",
)


def find_font_path(filename: str) -> Path:
    candidates = [
        FONTS_DIR / filename,
        Path(r"d:\AT\Youtube\stickmind-facts\assets\fonts") / filename,
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path(r"C:\Windows\Fonts\arialbd.ttf"),
    ]
    for p in candidates:
        if p.exists():
            return p
    return candidates[-1]
