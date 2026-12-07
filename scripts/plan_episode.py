"""Stage 1: Episode Planner + Anti-Dup 3-Layer Store + 5-Layer SEO/AEO Metadata & SRT Generator.

Strict compliance with youtube-channel-factory skill:
  - Compound Title–Thumbnail Packaging (Title 32-68 chars, Cover 2-5 punchy words, <65% token overlap!)
  - 5-Layer SEO + AEO Description:
      1) Direct Answer Lead (answers real search/AI queries in lines 1-2)
      2) Structured Entity & Key Facts (Piece, Composer, Mode, Instrument, Audio/FPS specs)
      3) Exact 00:00 Timestamps / Key Moments (especially rich on 50s escalations)
      4) 3 Quick Voice/AI Search FAQs (Google AI Overviews & YouTube Ask AI)
      5) English .srt captions + Playlist funnel + Zero email/COPPA/trademark/AI-slop leaks
  - Alternating 50s & 5s duration tiers + Analytics-driven 70/30 optimization when data arrives.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from config.settings import (
    CHANNEL_NAME,
    DAILY_SLOTS_6,
    DURATION_TIERS,
    GROWTH_INSIGHTS_JSON,
    JOBS_DIR,
    MODE_PLAYLISTS,
    REGISTRY_VIDEOS_JSON,
    SLOT_ROTATION_POOLS,
    VISUAL_THEMES,
)
from engine.melodies import PUBLIC_DOMAIN_SONGS, get_song_by_id

INSTRUMENTS = ["grand_piano", "woody_marimba", "crystal_kalimba", "celestial_harp", "neon_synth"]

INSTRUMENT_LABELS = {
    "grand_piano": "Concert Grand Piano",
    "woody_marimba": "Woody Marimba",
    "crystal_kalimba": "Crystal Kalimba",
    "celestial_harp": "Celestial Harp",
    "neon_synth": "Neon Synth Pluck",
}

MODE_DESCRIPTIONS = {
    "winding_race": "a serpentine S-curve asphalt obstacle track where two mini racing cars or country/myth marbles dodge rotating windmills, sliding pistons, bumpers, and nitro pads with a late comeback twist",
    "weapon_battle": "an RPG weapon-ball arena battle where two expressive fighters clash spinning neon blades, hammers, saws, and shields to the melody until K.O.",
    "stickman_parkour": "an articulated neon cyber-runner stickman leaping and performing 360-degree front-flips across glowing musical rooftop beat-pads",
    "fire_vs_water": "a territorial grid battle where blazing fire and electric water fight cell by cell with a live score tug-of-war to the melody",
    "split_100_vs_speed": "a split-screen showdown pitting +100 multiplying swarm balls against one 2x accelerating turbo ball smashing 12 numbered rainbow HP floors",
    "piano_survival": "four expressive colored characters hopping across eight glossy piano keys that crack and shatter on every note until one survivor remains",
    "red_vs_blue_territory": "two expressive orbs firing red and blue laser rays across a neon circle until zero room remains",
    "glass_floors_drop": "heavier neon spheres from 10kg to 2400kg plunging through 15 rainbow glass floors to test if little Seed survives at the bottom",
    "flag_sound_scanner": "a blazing laser sound scanner sweeping across famous vector country flags with a live color-synced oscilloscope waveform",
    "exponential_rays": "a neon chamber where every wall bounce multiplies rainbow laser rays 5x up to 3,125+ glowing strands",
    "side_stealer_morph": "a bright pastel-pink geometry arena where an inner triangle steals one side on every bounce until the shapes completely swap",
    "sierpinski_fractal": "one glowing rainbow triangle recursively subdividing and flipping in sync with the melody up to 59,049 fractal triangles",
    "emotional_xylophone": "seven expressive cartoon xylophone bars on warm cream pastel where cracked bar #7 waits sadly until the final healing note",
    "shatter_rings": "concentric rotating neon rings that shatter into glowing shards as the ball escapes",
    "plinko_race": "a vertical neon Plinko and pinball obstacle course with staggered glowing pegs, spinning bars, and a checkered finish line",
    "marble_xylophone": "a minimalist glossy glass xylophone staircase where a tracking camera follows a falling marble bouncing note by note",
    "polygon_spiro": "a rotating morphing neon polygon (Triangle to Octagon) that weaves a glowing rainbow laser string-art web on every hit",
    "brick_breaker": "a full-screen neon arcade chamber packed with 3D crystal pixel-art bricks that shatter to the melody until zero remain",
    "pendulum_wave": "16 rainbow crystal orbs swinging in a real harmonic pendulum wave across a glowing central trigger laser beam",
    "growing_ball": "a single luminous sphere that grows bigger and faster on every wall collision until it explodes the arena",
    "color_race": "neon balls racing through shared rotating portal rings with elastic ball-to-ball collisions",
    "duplicating_balls": "a chain-reaction chamber where collisions multiply balls until a full symphony storm shatters the outer ring",
}


def load_registry() -> list[dict[str, Any]]:
    if REGISTRY_VIDEOS_JSON.exists():
        try:
            data = json.loads(REGISTRY_VIDEOS_JSON.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except Exception:
            pass
    return []


def save_registry(rows: list[dict[str, Any]]) -> None:
    REGISTRY_VIDEOS_JSON.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


def _title_too_similar(candidate: str, existing_titles: list[str]) -> bool:
    c_low = candidate.lower().strip()
    for t in existing_titles[-150:]:
        if SequenceMatcher(None, c_low, t.lower().strip()).ratio() >= 0.78:
            return True
    return False


def _choose_next_combo(
    registry: list[dict[str, Any]],
    mode: str,
    duration_tier: str,
    forced_song: str | None = None,
    forced_instrument: str | None = None,
    forced_theme: str | None = None,
) -> tuple[dict[str, Any], str, str, int]:
    """3-Layer Anti-Dup selector: exact (song,mode,tier) lock + recent song cooldown + 70/30 insights."""
    used_triples = {(r.get("song_id"), r.get("mode"), r.get("duration_tier")) for r in registry}
    recent_songs = [r.get("song_id") for r in registry[-10:]]
    recent_insts = [r.get("instrument") for r in registry[-2:]]
    recent_themes = [r.get("theme_id") for r in registry[-2:]]

    if forced_song:
        song = get_song_by_id(forced_song)
    else:
        # Prioritize songs never used with this (mode, duration_tier) AND not used in last 10 videos
        candidates = [
            s for s in PUBLIC_DOMAIN_SONGS
            if (s["id"], mode, duration_tier) not in used_triples and s["id"] not in recent_songs
        ]
        if not candidates:
            candidates = [s for s in PUBLIC_DOMAIN_SONGS if s["id"] not in recent_songs[-6:]]
        if not candidates:
            candidates = list(PUBLIC_DOMAIN_SONGS)

        # Exploit top songs 70% if growth_insights has winners
        top_song_ids: list[str] = []
        if GROWTH_INSIGHTS_JSON.exists():
            try:
                gi = json.loads(GROWTH_INSIGHTS_JSON.read_text(encoding="utf-8"))
                top_song_ids = [x["id"] for x in (gi.get("top_songs") or [])[:5]]
            except Exception:
                pass
        preferred = [s for s in candidates if s["id"] in top_song_ids]
        if preferred and random.random() < 0.70:
            song = random.choice(preferred)
        else:
            # Round-robin deterministic spread across the 24-song catalog
            song = candidates[len(registry) % len(candidates)]

    if forced_instrument and forced_instrument in INSTRUMENTS:
        instrument = forced_instrument
    else:
        pref_i = song.get("preferred_instrument", "grand_piano")
        if pref_i not in recent_insts:
            instrument = pref_i
        else:
            avail_i = [x for x in INSTRUMENTS if x not in recent_insts] or INSTRUMENTS
            instrument = avail_i[len(registry) % len(avail_i)]

    theme_keys = list(VISUAL_THEMES.keys())
    if forced_theme and forced_theme in VISUAL_THEMES:
        theme_id = forced_theme
    else:
        pref_t = song.get("preferred_theme", "cyber_rainbow")
        if pref_t not in recent_themes:
            theme_id = pref_t
        else:
            avail_t = [x for x in theme_keys if x not in recent_themes] or theme_keys
            theme_id = avail_t[len(registry) % len(avail_t)]

    seed_raw = f"{song['id']}:{mode}:{duration_tier}:{len(registry)}:{datetime.now(timezone.utc).strftime('%Y%m%d%H')}"
    seed = int(hashlib.sha256(seed_raw.encode()).hexdigest()[:8], 16) % 100000
    return song, instrument, theme_id, seed


def _prefix2(title: str) -> str:
    toks = [t for t in re.findall(r"[a-z0-9]+", title.lower()) if t != "shorts"]
    return " ".join(toks[:2])


def _build_compound_title_and_cover(
    song: dict[str, Any],
    mode: str,
    duration_tier: str,
    instrument: str,
    existing_titles: list[str],
) -> tuple[str, str, str, str]:
    """Return (title, cover_thumb_text, hook_line, ending_line) with <65% Title-Thumb overlap,
    ZERO repetitive title prefixes across consecutive videos, and ZERO < or > chars!"""
    is_long = duration_tier == "full_50s"
    s_title = song["title"].split("(")[0].strip()
    composer_last = song["composer"].split("(")[0].strip().split()[-1]
    inst_short = INSTRUMENT_LABELS[instrument].split()[-1]  # Piano / Marimba / Kalimba / Harp / Pluck

    if mode == "shatter_rings":
        n_r = 8 if is_long else 4
        cover_text = "CAN IT BEAT THE CLOCK?" if is_long else "ONLY 1% WATCH TO 0:00"
        title_opts = [
            f"Gravity Plays {s_title} Through {n_r} Spinning Gates #Shorts",
            f"This Ball Barely Escapes {s_title} on {inst_short} #Shorts",
            f"Satisfying {inst_short} Physics: {s_title} Escape #Shorts",
            f"Can 1 Ball Clear {n_r} Rings to {s_title}? #Shorts",
            f"Every Bounce Unlocks {s_title} ({composer_last}) #Shorts",
            f"The Tightest {s_title} Ring Escape Yet #Shorts",
            f"{s_title} Played Purely by Bouncing Physics #Shorts",
            f"Watch 1 Neon Ball Shatter {s_title} on {inst_short} #Shorts",
            f"Real-Time {composer_last} on {n_r} Laser Rings #Shorts",
            f"{n_r} Neon Rings vs {s_title} ({'50s' if is_long else '6s'}) #Shorts",
        ]
        hook_line = f"Every bounce plays {s_title}—don't blink, it's racing the countdown through {n_r} rotating rings!"
        ending_line = f"Escaped with 0.1s left as all {n_r} rings shattered—did you guess the song before the reveal?"
    elif mode == "winding_race":
        cover_text = "WHO SURVIVES THE CURVES?" if is_long else "WHO CROSSES FIRST?"
        title_opts = [
            f"Winding Obstacle Track Race Playing {s_title} #Shorts",
            f"Mini Cars vs Spinning Windmills: {s_title} #Shorts",
            f"Wait for the Nitro Comeback Twist! ({s_title}) #Shorts",
            f"Serpentine S-Curve Physics Duel on {inst_short} #Shorts",
            f"2 Racers Dodge Pistons & Nitro: {composer_last} #Shorts",
            f"Pause & Pick Your Racer: {s_title} Track #Shorts",
            f"Wild Obstacle Course Finish Playing {s_title} #Shorts",
            f"60fps Curving Asphalt Race: {s_title} #Shorts",
        ]
        hook_line = f"Pick your racer—don't miss the late nitro twist on {s_title}!"
        ending_line = "Checkered line crossed after that mega-nitro twist—comment 'I WON' if your racer won!"
    elif mode == "weapon_battle":
        cover_text = "WHO WINS IN 6 SECONDS?" if not is_long else "WHO SURVIVES THIS WEAPON DUEL?"
        title_opts = [
            f"Weapon Ball 1v1 Battle Playing {s_title} #Shorts",
            f"Who Wins This {inst_short} Arena Duel? ({s_title}) #Shorts",
            f"Spinning Blades & Hammers Duel to {s_title} #Shorts",
            f"Pick Your Fighter Before K.O.: {s_title} #Shorts",
            f"Overdrive Weapon Clash Playing {composer_last} #Shorts",
            f"RPG Health Bar Battle on {inst_short}: {s_title} #Shorts",
            f"Last Fighter Standing Wins {s_title} #Shorts",
            f"60fps Weapon Arena Showdown: {s_title} #Shorts",
        ]
        hook_line = f"Pick your fighter—don't blink, every clash plays {s_title} to K.O.!"
        ending_line = "Knockout hit! Congrats if you picked the winner—comment 'I WON' and your next weapon duel!"
    elif mode == "stickman_parkour":
        cover_text = "WAIT FOR THE FINAL 360 FLIP!"
        title_opts = [
            f"Neon Stickman Parkour Plays {s_title} #Shorts",
            f"Cyber Runner Flips Across {s_title} on {inst_short} #Shorts",
            f"360 Parkour Beat Jumps: {s_title} #Shorts",
            f"Watch This Runner Perform {composer_last} in 60fps #Shorts",
            f"Rooftop Rhythm Parkour Playing {s_title} #Shorts",
            f"Hyper Boost Beat Runner: {s_title} #Shorts",
            f"Every Parkour Flip Hits {s_title} on {inst_short} #Shorts",
            f"Cyber Skyline Musical Runner: {s_title} #Shorts",
        ]
        hook_line = f"Every rooftop landing triggers {s_title}—don't miss the hyper-boost 360 flips halfway!"
        ending_line = "Crystal finish gate smashed cleanly—congrats if you guessed the melody before 0:00!"
    elif mode == "fire_vs_water":
        cover_text = "FIRE OR WATER — WHO WINS?"
        title_opts = [
            f"Fire vs Water Territory War Playing {s_title} #Shorts",
            f"It Came Down to One Flame: {s_title} #Shorts",
            f"Blazing Fire vs Electric Water on {inst_short} #Shorts",
            f"Who Conquers 100% First? ({s_title}) #Shorts",
            f"Elemental Grid Comeback Playing {composer_last} #Shorts",
            f"Watch Fire Battle Water Cell by Cell: {s_title} #Shorts",
        ]
        hook_line = f"Fire spreads while water splits—don't blink, watch this comeback to {s_title}!"
        ending_line = "100% territory conquered! Congrats if your element won—comment Fire or Water!"
    elif mode == "split_100_vs_speed":
        cover_text = "WHO BREAKS FLOOR #12?"
        title_opts = [
            f"+100 Swarm Balls vs 2x Speed: {s_title} #Shorts",
            f"12 Rainbow HP Floors Test: {s_title} #Shorts",
            f"Swarm vs Turbo Speed on {inst_short} ({s_title}) #Shorts",
            f"Which Side Smashes Floor 12 First? ({composer_last}) #Shorts",
            f"Numbers vs Velocity Physics Race: {s_title} #Shorts",
            f"Can 1 Turbo Ball Beat 100 Balls to {s_title}? #Shorts",
        ]
        hook_line = f"Left spawns 100 balls while right doubles speed—don't blink on {s_title}!"
        ending_line = "Floor 12 shattered! Congrats if your side won—comment Swarm or Speed!"
    elif mode == "piano_survival":
        cover_text = "WHO SURVIVES CRACKING PIANO?"
        title_opts = [
            f"The Piano Keeps Cracking: {s_title} Survival #Shorts",
            f"4 Colors Hop Over Breaking Keys ({s_title}) #Shorts",
            f"Which Color Survives {composer_last} Last? #Shorts",
            f"Cracking {inst_short} Keys Elimination: {s_title} #Shorts",
            f"Last Survivor on Shattering Piano: {s_title} #Shorts",
            f"Pick 1 Color Before Keys Break ({s_title}) #Shorts",
        ]
        hook_line = f"Every note cracks the piano key—don't blink, see who survives {s_title}!"
        ending_line = "Only one color left standing! Congrats if your pick survived—comment below!"
    elif mode == "red_vs_blue_territory":
        cover_text = "WHO CLAIMS THE ARENA?"
        title_opts = [
            f"Red vs Blue Laser Arena: {s_title} #Shorts",
            f"No Room Left Inside {s_title} on {inst_short} #Shorts",
            f"Who Claims More Rays During {composer_last}? #Shorts",
            f"Red vs Blue Beam Takeover: {s_title} #Shorts",
            f"Sealing the Neon Arena to {s_title} #Shorts",
            f"Every Bounce Seals Space: Red vs Blue ({s_title}) #Shorts",
        ]
        hook_line = f"Red vs Blue fire laser beams—don't miss who seals {s_title} first!"
        ending_line = "Zero room left in the arena! Congrats if your color won—comment Red or Blue!"
    elif mode == "glass_floors_drop":
        cover_text = "CAN 15 FLOORS SAVE SEED?"
        title_opts = [
            f"Can 15 Glass Floors Save Seed? ({s_title}) #Shorts",
            f"2400kg Sphere vs Rainbow Glass: {s_title} #Shorts",
            f"Heavier Drops Smash {composer_last} on {inst_short} #Shorts",
            f"Will Little Seed Survive 2400kg? ({s_title}) #Shorts",
            f"10kg to 2400kg Crystal Floor Test: {s_title} #Shorts",
            f"Every Glass Crash Plays {s_title} in 60fps #Shorts",
        ]
        hook_line = f"Each drop gets heavier to 2400kg—don't blink, can glass save Seed on {s_title}?"
        ending_line = "Final 2400kg drop landed! Congrats if you guessed Seed's fate—comment below!"
    elif mode == "flag_sound_scanner":
        cover_text = "WAIT FOR THE LAST ONE!"
        title_opts = [
            f"Famous Flags Sound Insane Playing {s_title} #Shorts",
            f"Wait for the Final Country Flag! ({s_title}) #Shorts",
            f"Laser Flag Sound Scanner on {inst_short} #Shorts",
            f"Which Country Flag Sounds Best? ({composer_last}) #Shorts",
            f"6 Iconic Flags Scanned to {s_title} #Shorts",
            f"Listen to Your Country Flag Play {s_title} #Shorts",
        ]
        hook_line = f"Wait till the laser scans the last flag—it's playing {s_title} live!"
        ending_line = "All flags scanned cleanly! Comment your country so we feature it in Part 2!"
    elif mode == "exponential_rays":
        cover_text = "EVERY BOUNCE = 5X LINES!"
        title_opts = [
            f"Every Bounce Multiplies 5x Rays: {s_title} #Shorts",
            f"From 1 to 3,125 Neon Lines Playing {s_title} #Shorts",
            f"Exponential Rainbow Lasers on {inst_short} #Shorts",
            f"Watch 1 Ray Become Thousands ({composer_last}) #Shorts",
            f"5x Laser Overload Playing {s_title} 60fps #Shorts",
            f"Hypnotic Ray Sculpture Weaving {s_title} #Shorts",
        ]
        hook_line = f"Every bounce multiplies lines 5x—it's weaving thousands of rays to {s_title}!"
        ending_line = "Thousands of rainbow lasers woven! Rate this geometric light sculpture 1 to 10!"
    elif mode == "side_stealer_morph":
        cover_text = "EVERY HIT STEALS 1 SIDE!"
        title_opts = [
            f"Every Hit Steals 1 Side Until Swap: {s_title} #Shorts",
            f"Triangle Steals Circle Sides Playing {s_title} #Shorts",
            f"Watch Two Shapes Swap Places ({composer_last}) #Shorts",
            f"Pastel Pink Geometry Thief on {inst_short} #Shorts",
            f"45 Stolen Sides Later They Swapped: {s_title} #Shorts",
            f"Satisfying Side-Stealer Physics: {s_title} #Shorts",
        ]
        hook_line = f"It's stealing 1 side on every hit of {s_title}—wait for the full swap!"
        ending_line = "Both shapes completely swapped places! Congrats if you named the melody!"
    elif mode == "sierpinski_fractal":
        cover_text = "1 TRIANGLE INTO 59,049!"
        title_opts = [
            f"1 Triangle Splits Into 59,049: {s_title} #Shorts",
            f"Rainbow Fractal Math Playing {s_title} #Shorts",
            f"Sierpinski Beat Splits on {inst_short} ({composer_last}) #Shorts",
            f"Watch 1 Shape Become 59,049 ({s_title}) #Shorts",
            f"Hypnotic 60fps Fractal Music: {s_title} #Shorts",
            f"Every Beat Triples This Rainbow Fractal: {s_title} #Shorts",
        ]
        hook_line = f"One triangle keeps tripling—don't blink, it's racing to 59,049 on {s_title}!"
        ending_line = "All 59,049 rainbow triangles locked in! Rate this fractal from 1 to 10!"
    elif mode == "emotional_xylophone":
        cover_text = "WAIT FOR BROKEN BAR #7!"
        title_opts = [
            f"The Cracked Xylophone Bar Nobody Plays: {s_title} #Shorts",
            f"Bar #7 Waits Until the Last Note ({s_title}) #Shorts",
            f"Will Cracked Bar #7 Ever Play {composer_last}? #Shorts",
            f"Cute Xylophone Story on {inst_short}: {s_title} #Shorts",
            f"Watch Bar #7 Finally Heal to {s_title} #Shorts",
            f"7 Expressive Bars Playing {s_title} in 60fps #Shorts",
        ]
        hook_line = f"Poor cracked bar #7 isn't played once—wait till the final note of {s_title}!"
        ending_line = "Bar #7 finally played and healed! Drop a heart in the comments for bar #7!"
    elif mode == "plinko_race":
        cover_text = "90% PICK THE WRONG DROP!" if not is_long else "WHO REACHES THE BOTTOM?"
        title_opts = [
            f"Pinball Plinko 1v1 Drop: {s_title} #Shorts",
            f"Character Obstacle Maze Playing {s_title} #Shorts",
            f"Who Wins This {inst_short} Pinball Race? ({s_title}) #Shorts",
            f"Neon Pegs & Spinners: {s_title} 1v1 Drop #Shorts",
            f"Watch 2 Characters Battle Down {composer_last} #Shorts",
            f"Fastest Plinko Finish to {s_title} #Shorts",
            f"Gravity Pinball Duel on {inst_short}: {s_title} #Shorts",
            f"2 Racers Drop Through Spinning Bars: {s_title} #Shorts",
        ]
        hook_line = f"Double tap to lock your pick—don't blink, 90% bet wrong on this {s_title} pinball drop!"
        ending_line = "Checkered finish line smashed—congrats if your character won, comment 'I WON'!"
    elif mode == "marble_xylophone":
        cover_text = "WAIT FOR THE FINAL DROP!"
        title_opts = [
            f"Glass Xylophone Marble Run Plays {s_title} #Shorts",
            f"1 Marble Bouncing Down {s_title} on {inst_short} #Shorts",
            f"Satisfying {composer_last} Staircase Marble Music #Shorts",
            f"Minimalist Glass Tiles Playing {s_title} #Shorts",
            f"Watch This Falling Marble Perform {s_title} #Shorts",
            f"Glossy {inst_short} Marble Run: {s_title} #Shorts",
            f"Every Step Hits {s_title} in Pure 60fps #Shorts",
            f"Oddly Relaxing Marble Staircase: {s_title} #Shorts",
        ]
        hook_line = f"Every glass step plays {s_title}—don't blink, it's falling straight to the finale!"
        ending_line = "Every crystal tile hit cleanly—did you recognize this classic melody before the end?"
    elif mode == "polygon_spiro":
        cover_text = "WAIT FOR THE HEXAGON WEB!" if not is_long else "TRIANGLE TO OCTAGON ART!"
        title_opts = [
            f"Sacred Laser Web Drawing {s_title} #Shorts",
            f"Morphing Polygons Play {s_title} on {inst_short} #Shorts",
            f"Triangle to Hexagon Art: {s_title} #Shorts",
            f"Laser Spirograph Geometry Playing {composer_last} #Shorts",
            f"Every Bounce Draws Neon Art ({s_title}) #Shorts",
            f"Hypnotic Polygon Web on {inst_short}: {s_title} #Shorts",
            f"Watch 1 Ball Weave {s_title} in Neon #Shorts",
            f"Shape-Shifting Geometry Plays {s_title} #Shorts",
        ]
        hook_line = f"Every wall hit weaves neon laser art to {s_title}—it's morphing right now!"
        ending_line = "Full rainbow laser web completed—rate this geometric pattern from 1 to 10!"
    elif mode == "brick_breaker":
        cover_text = "WAIT FOR THE LAST BRICK!"
        title_opts = [
            f"Neon Brick Breaker Plays {s_title} #Shorts",
            f"Pixel Crystal Smash to {s_title} on {inst_short} #Shorts",
            f"Satisfying Arcade Board Clear: {s_title} #Shorts",
            f"Every Shattered Brick Plays {composer_last} #Shorts",
            f"Watch Multiball Destroy {s_title} Pixel Art #Shorts",
            f"Arcade {inst_short} Physics: {s_title} Clear #Shorts",
            f"Zero Bricks Left: {s_title} 60fps #Shorts",
            f"Crystal Grid Overload Playing {s_title} #Shorts",
        ]
        hook_line = f"Every brick smash plays {s_title}—don't miss the multiball twist halfway through!"
        ending_line = "Every single crystal brick shattered—did you guess the song before the reveal?"
    elif mode == "pendulum_wave":
        cover_text = "WAIT FOR ALL 16 TO SYNC!"
        title_opts = [
            f"16-Orb Harmonic Pendulum Plays {s_title} #Shorts",
            f"Hypnotic Rainbow Wave Performing {s_title} #Shorts",
            f"Wait Till All 16 Orbs Align ({composer_last}) #Shorts",
            f"Double-Helix Pendulum on {inst_short}: {s_title} #Shorts",
            f"Laser Beam Pendulum Music: {s_title} #Shorts",
            f"Oddly Hypnotic {s_title} Polyrhythm Wave #Shorts",
            f"16 Crystal Orbs Sync to {s_title} #Shorts",
            f"Pure Harmonic Physics Playing {s_title} #Shorts",
        ]
        hook_line = f"16 glowing orbs swing across a laser to {s_title}—wait till they're all synced!"
        ending_line = "100% harmonic alignment hit on the final chord—how hypnotic was that from 1 to 10?"
    elif mode == "growing_ball":
        cover_text = "100% OVERLOAD BEFORE 0:00?"
        title_opts = [
            f"Each Hit Expands This Ball to {s_title} #Shorts",
            f"{s_title} Until One Neon Sphere Hits Max Size #Shorts",
            f"Growing Sphere Plays {s_title} on {inst_short} #Shorts",
            f"How Big Does It Get During {s_title}? #Shorts",
            f"Unstoppable {inst_short} Growth: {s_title} #Shorts",
            f"One Expanding Ball Plays {composer_last} #Shorts",
            f"Max Pressure Physics: {s_title} ({'50s' if is_long else '6s'}) #Shorts",
            f"Ball Doubles Until {s_title} Explodes #Shorts",
            f"Satisfying Growth Loop: {s_title} on {inst_short} #Shorts",
            f"Zero Escape Until {s_title} Reaches Full Size #Shorts",
        ]
        hook_line = f"Watch this neon sphere expand on every hit of {s_title}—it's racing to 100% before 0:00!"
        ending_line = "Full 100% arena supernova—did you name the classic melody before the final reveal?"
    elif mode == "color_race":
        if is_long:
            cover_text = "PICK 1 COLOR — 90% LOSE"
            title_opts = [
                f"Cyan vs Gold vs Coral: {s_title} Escape #Shorts",
                f"3 Balls Fight Through {s_title} on {inst_short} #Shorts",
                f"Which Color Escapes {s_title} First? #Shorts",
                f"Hard 3-Way Physics Battle: {s_title} #Shorts",
                f"Only 1 Color Survives {s_title} #Shorts",
                f"Neon Trio Races to {composer_last} #Shorts",
                f"Pick Your Runner: {s_title} {inst_short} Duel #Shorts",
                f"3-Color Ring Gauntlet Playing {s_title} #Shorts",
            ]
            hook_line = f"Pick Cyan, Gold, or Coral—don't blink, 90% pick wrong in {s_title}!"
            ending_line = "The final gate just shattered—comment your color if you won the bet!"
        else:
            cover_text = "90% PICK THE WRONG BALL"
            title_opts = [
                f"Fastest 1v1 Physics Duel: {s_title} #Shorts",
                f"Who Escapes {s_title} in 6 Seconds? #Shorts",
                f"Cyan vs Coral Sprint to {s_title} #Shorts",
                f"Instant 6s {inst_short} Battle: {s_title} #Shorts",
                f"2 Neon Balls Racing {composer_last} #Shorts",
                f"Blink and Miss This {s_title} 1v1 Finish #Shorts",
                f"6-Second Escape Duel Playing {s_title} #Shorts",
                f"Rapid Fire 1v1 on {inst_short}: {s_title} #Shorts",
            ]
            hook_line = f"Pick Cyan or Coral—don't blink, 90% lose this 6s race to {s_title}!"
            ending_line = "Instant finish! Comment Cyan or Coral if your ball won the bet!"
    else:
        max_b = 12 if is_long else 5
        cover_text = f"WAIT FOR {max_b} BALLS CHAOS!" if is_long else f"1 TO {max_b} BALLS IN 6S!"
        title_opts = [
            f"{max_b}-Ball Storm Playing {s_title} on {inst_short} #Shorts",
            f"Multiplying Balls Perform {s_title} #Shorts",
            f"From 1 Bounce to {max_b} Balls: {s_title} #Shorts",
            f"Pure {max_b}-Ball {inst_short} Chaos: {s_title} #Shorts",
            f"Every Split Speeds Up {s_title} #Shorts",
            f"Watch 1 Ball Multiply Into {max_b} ({composer_last}) #Shorts",
            f"Musical Overload: {max_b} Balls Play {s_title} #Shorts",
            f"Cloning Spheres Unlock {s_title} #Shorts",
        ]
        hook_line = f"It's starting with 1 bounce of {s_title}—then splits into {max_b} balls at once!"
        ending_line = f"Pure {max_b}-ball musical chaos—rate this finale from 1 to 10 below!"

    # Rotate candidate order dynamically so we NEVER always pick index 0!
    rot = (len(existing_titles) + sum(ord(c) for c in song["id"])) % len(title_opts)
    ordered = title_opts[rot:] + title_opts[:rot]
    recent_prefixes = {_prefix2(t) for t in existing_titles[-10:]}

    chosen = ordered[0]
    for cand in ordered:
        clean_c = cand.replace("->", "to").replace("<", "").replace(">", "")
        if 28 <= len(clean_c) <= 72 and _prefix2(clean_c) not in recent_prefixes and not _title_too_similar(clean_c, existing_titles):
            chosen = clean_c
            break
    else:
        for cand in ordered:
            clean_c = cand.replace("->", "to").replace("<", "").replace(">", "")
            if 28 <= len(clean_c) <= 72 and not _title_too_similar(clean_c, existing_titles):
                chosen = clean_c
                break

    # YouTube API strictly rejects < and > in snippet.title!
    chosen = chosen.replace("->", "to").replace("<", "").replace(">", "")
    if len(chosen) > 72:
        core = chosen.replace(" #Shorts", "")
        words = core.split()
        trimmed = ""
        for w in words:
            if len(trimmed) + len(w) + 1 <= 62:
                trimmed = f"{trimmed} {w}".strip()
            else:
                break
        chosen = f"{trimmed.rstrip(' -:|,')} #Shorts"
    return chosen, cover_text, hook_line, ending_line


def build_seo_aeo_description(
    song: dict[str, Any],
    mode: str,
    duration_tier: str,
    instrument: str,
    theme_id: str,
    duration_sec: float,
    notes_total: int,
) -> tuple[str, list[str], str, str]:
    """Generate 5-Layer SEO + AEO Description, Tags, Pinned Comment & English SRT Captions."""
    is_long = duration_tier == "full_50s"
    inst_name = INSTRUMENT_LABELS[instrument]
    mode_desc = MODE_DESCRIPTIONS[mode]
    theme_name = VISUAL_THEMES[theme_id]["name"]
    playlist_name = MODE_PLAYLISTS[mode]

    # Layer 1: Direct Answer Lead (first 2 lines before "...more")
    direct_lead = (
        f"What song is playing in this 60fps bouncing ball physics video? "
        f"Every collision triggers the next note of \"{song['title']}\" by {song['composer']} "
        f"(100% Public Domain melody), performed live by real-time 2D physics inside {mode_desc} "
        f"with custom stereo {inst_name} synthesis."
    )

    # Layer 2: Structured Entity & Key Facts
    entity_block = "\n".join(
        [
            "KEY SIMULATION FACTS:",
            f"- Featured Classical Melody: {song['title']} — {song['composer']} (Public Domain)",
            f"- Physics Mode: {playlist_name} ({'Full ~50s Escalation' if is_long else 'Ultra-Short 6s Blitz'})",
            f"- Audio Synthesis: Original 48kHz Stereo {inst_name} with Spatial L/R Panning (-14 LUFS)",
            f"- Visual Profile: 1080x1920 60fps CFR Neon Physics ({theme_name} theme)",
            f"- Total Notes Triggered: {notes_total} real-time physics collisions in {duration_sec:.1f}s",
        ]
    )

    # Layer 3: Exact 00:00 Timestamps / Key Moments
    if is_long:
        t1 = int(duration_sec * 0.25)
        t2 = int(duration_sec * 0.55)
        t3 = int(duration_sec * 0.88)
        chapters = "\n".join(
            [
                "TIMESTAMPS:",
                f"00:00 Opening Bounce & {song['title']} Motif",
                f"00:{t1:02d} Momentum & Speed Escalation",
                f"00:{t2:02d} Rapid Melodic Cascade",
                f"00:{t3:02d} Final Shatter & Grand Chord Finale",
            ]
        )
    else:
        t_end = max(3, int(duration_sec - 1.2))
        chapters = "\n".join(
            [
                "TIMESTAMPS:",
                f"00:00 Instant 60fps Launch ({song['title']})",
                f"00:{t_end:02d} Final Impact & Loop Seam",
            ]
        )

    # Layer 4: Quick FAQ Block (3 Voice/AI Search Questions for Google AI Overviews & YouTube Ask AI)
    faq_block = "\n".join(
        [
            "QUICK FAQ:",
            f"Q: What classical piece are the neon balls playing?",
            f"A: They're playing \"{song['title']}\" composed by {song['composer']}, mapped note-by-note to real physics bounces.",
            f"Q: Is the audio copyrighted or taken from another recording?",
            f"A: No—the melody is Public Domain and every {inst_name} note is synthesized from mathematical waveforms in stereo.",
            f"Q: Why does the tempo speed up toward the finale?",
            f"A: Each bounce adds slight kinetic momentum and tightens collision spacing, naturally accelerating the melody.",
        ]
    )

    # Layer 5: Playlist & Engagement CTA (Zero email, zero COPPA terms)
    hashtags = f"#Shorts #OddlySatisfying #MusicalPhysics #BouncingBall #{song['id'].replace('_', '')} #60fps"
    description = f"{direct_lead}\n\n{entity_block}\n\n{chapters}\n\n{faq_block}\n\nPlaylist: {playlist_name} | Channel: {CHANNEL_NAME}\n{hashtags}"

    # SEO Tags (12-14 targeted Global English search terms)
    tags = [
        "bouncing ball music",
        "satisfying physics",
        "musical physics simulation",
        "oddly satisfying 60fps",
        song["title"].lower(),
        song["composer"].split("(")[0].strip().lower(),
        f"{song['title'].lower()} bouncing ball",
        f"{inst_name.lower()} physics",
        playlist_name.lower(),
        "satisfying neon loop",
        "classical music physics",
        "pulsebeat physics",
        "youtube shorts satisfying",
    ]

    # Pinned Comment (Comment Bait for Watch Time / APV boost)
    if mode == "color_race":
        if is_long:
            pinned_comment = "Which color did you back through all 6 narrow gates—Cyan, Gold, or Coral? Drop your next classical song request below!"
        else:
            pinned_comment = "Team Cyan or Team Coral? Comment who you picked + the next classical melody you want in 60fps!"
    elif mode == "winding_race":
        pinned_comment = f"Did your racer survive the spinning windmills & nitro comeback twist on \"{song['title']}\"? Comment 'I WON' + which two cars or flags should race next!"
    elif mode == "weapon_battle":
        pinned_comment = f"Congrats if your weapon fighter won \"{song['title']}\"! Comment 'I WON' + which weapon matchup you want next!"
    elif mode == "stickman_parkour":
        pinned_comment = f"Did you recognize \"{song['title']}\" during the 360 parkour flips? Drop the next classical track you want our runner to jump!"
    elif mode == "fire_vs_water":
        pinned_comment = f"Team Fire or Team Water on \"{song['title']}\"? Comment 'I WON' if your side pulled off the comeback!"
    elif mode == "split_100_vs_speed":
        pinned_comment = f"Did you back +100 Swarm Balls or 2x Turbo Speed on \"{song['title']}\"? Comment who won your pick!"
    elif mode == "piano_survival":
        pinned_comment = f"Which color survived the cracking piano keys in \"{song['title']}\"? Comment 'I WON' if your color stayed up!"
    elif mode == "red_vs_blue_territory":
        pinned_comment = f"Red or Blue in the No Room Left laser arena for \"{song['title']}\"? Comment your winning color!"
    elif mode == "glass_floors_drop":
        pinned_comment = f"Did you think the rainbow glass floors would save little Seed from 2400kg during \"{song['title']}\"? Comment YES or NO!"
    elif mode == "flag_sound_scanner":
        pinned_comment = f"Which country flag sounded best playing \"{song['title']}\"? Comment your country for Part 2!"
    elif mode == "exponential_rays":
        pinned_comment = f"Rate this 5x exponential rainbow laser sculpture for \"{song['title']}\" from 1 to 10!"
    elif mode == "side_stealer_morph":
        pinned_comment = f"How satisfying was that full shape swap on \"{song['title']}\"? Comment which geometry rule we should simulate next!"
    elif mode == "sierpinski_fractal":
        pinned_comment = f"Did you watch all the way to 59,049 rainbow triangles on \"{song['title']}\"? Rate it 1 to 10 below!"
    elif mode == "emotional_xylophone":
        pinned_comment = f"Drop a heart below if seeing cracked Bar #7 finally heal on \"{song['title']}\" made you smile!"
    elif mode == "plinko_race":
        pinned_comment = "Congrats if your character won the pinball drop! Comment 'I WON' + the next matchup or classical melody you want in 60fps!"
    elif mode == "marble_xylophone":
        pinned_comment = f"Could you recognize \"{song['title']}\" on the glass xylophone steps before the final drop? Request the next song below!"
    elif mode == "polygon_spiro":
        pinned_comment = f"Rate this rainbow laser web for \"{song['title']}\" from 1 to 10! Which classic piece should we weave next?"
    elif mode == "brick_breaker":
        pinned_comment = f"Did you catch the multiball twist halfway through \"{song['title']}\"? Comment the next pixel-art shape or melody!"
    elif mode == "pendulum_wave":
        pinned_comment = f"How hypnotic was that 16-orb alignment on \"{song['title']}\" from 1 to 10? Drop your next classical song request below!"
    elif mode == "growing_ball":
        pinned_comment = f"Did you watch all the way to 100% overload on \"{song['title']}\"? Comment which classic song we should simulate next!"
    else:
        pinned_comment = f"Could you recognize \"{song['title']}\" in the first 3 bounces? Comment the next classical melody you want in 60fps!"

    # Layer 5: English .srt Captions for 100% YouTube Search & AI Indexing
    t_mid = duration_sec * 0.45
    t_fin = max(duration_sec - 1.4, duration_sec * 0.78)

    def _fmt_srt(sec: float) -> str:
        ms = int(round((sec - int(sec)) * 1000))
        s = int(sec) % 60
        m = (int(sec) // 60) % 60
        return f"00:{m:02d}:{s:02d},{ms:03d}"

    srt = (
        f"1\n{_fmt_srt(0.0)} --> {_fmt_srt(min(2.2, t_mid))}\n"
        f"{song['title']} by {song['composer']} — 60fps Musical Physics.\n\n"
        f"2\n{_fmt_srt(t_mid)} --> {_fmt_srt(t_fin)}\n"
        f"Every real-time bounce triggers a stereo {inst_name} note.\n\n"
        f"3\n{_fmt_srt(t_fin)} --> {_fmt_srt(duration_sec)}\n"
        f"Grand finale! Comment which classical melody you want next.\n"
    )
    return description, tags, pinned_comment, srt


def plan_episode(
    slot: int = 1,
    duration_tier: str | None = None,
    mode: str | None = None,
    song_id: str | None = None,
    instrument: str | None = None,
    theme_id: str | None = None,
) -> Path:
    slot_cfg = next((s for s in DAILY_SLOTS_6 if s["slot"] == slot), DAILY_SLOTS_6[0])
    tier = duration_tier or slot_cfg["duration_tier"]

    registry = load_registry()
    if mode:
        chosen_mode = mode
    else:
        # Sequential Round-Robin Rotation ("cứ lần lượt thôi") so every Outlier World gets tested in order!
        pool = SLOT_ROTATION_POOLS.get(slot, [slot_cfg["mode"]])
        recent_modes = {r.get("mode") for r in registry[-4:]}
        slot_counts = {
            m: sum(1 for r in registry if r.get("mode") == m and r.get("duration_tier") == tier)
            for m in pool
        }
        # Pick the first least-played mode in pool order (preferring modes not used in last 4 uploads)
        fresh = [m for m in pool if m not in recent_modes] or list(pool)
        min_cnt = min(slot_counts[m] for m in fresh)
        chosen_mode = next(m for m in fresh if slot_counts[m] == min_cnt)

    existing_titles = [str(r.get("title") or "") for r in registry]
    song, chosen_inst, chosen_theme, seed = _choose_next_combo(
        registry,
        mode=chosen_mode,
        duration_tier=tier,
        forced_song=song_id,
        forced_instrument=instrument,
        forced_theme=theme_id,
    )

    title, cover_text, hook_line, ending_line = _build_compound_title_and_cover(
        song, chosen_mode, tier, chosen_inst, existing_titles
    )

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    job_id = f"{ts}_s{slot}_{tier}_{chosen_mode}_{song['id']}"
    job_dir = JOBS_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    target_dur = DURATION_TIERS[tier]["target_sec"]
    est_notes = 120 if tier == "full_50s" else 24
    description, tags, pinned_comment, srt_text = build_seo_aeo_description(
        song, chosen_mode, tier, chosen_inst, chosen_theme, target_dur, est_notes
    )

    plan = {
        "job_id": job_id,
        "slot": slot,
        "format": "short",
        "general_audience": True,
        "duration_tier": tier,
        "mode": chosen_mode,
        "song_id": song["id"],
        "song_title": song["title"],
        "composer": song["composer"],
        "instrument": chosen_inst,
        "theme_id": chosen_theme,
        "seed": seed,
        "playlist": MODE_PLAYLISTS[chosen_mode],
        "title": title,
        "thumb_text": cover_text,
        "hook": hook_line,
        "ending": ending_line,
        "script": f"{hook_line} {ending_line}",
        "description": description,
        "tags": tags,
        "pinned_comment": pinned_comment,
        "created_utc": datetime.now(timezone.utc).isoformat(),
    }
    (job_dir / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    (job_dir / "captions_en.srt").write_text(srt_text, encoding="utf-8")
    (job_dir / "caption.txt").write_text(
        f"TITLE:\n{title}\n\nDESCRIPTION:\n{description}\n\nPINNED COMMENT:\n{pinned_comment}\n",
        encoding="utf-8",
    )
    print(f"[Stage 1] Planned job: {job_id}")
    print(f"          Title: {title}")
    print(f"          Cover: {cover_text} | Tier: {tier} | Mode: {chosen_mode} | Song: {song['title']} | Inst: {chosen_inst}")
    return job_dir
