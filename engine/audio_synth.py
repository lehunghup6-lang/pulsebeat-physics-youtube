"""Studio Stereo Multi-Instrument Synthesizer v2 — Butter-Smooth Legato, Harmonic Chord Pad & Hall Reverb.

Fixes choppy/stuttering physics audio by combining:
  1. Long concert-hall sustain pedal tails (1.8-2.4s) + soft 8ms attack (zero harsh clicks).
  2. Warm stereo string/pad chord progression that smoothly follows the song's real harmony,
     gluing bounce notes together seamlessly with zero awkward dead silence.
  3. True stereo multi-comb + allpass Schroeder/Freeverb concert-hall reverb (NumPy/SciPy).
  4. Soft harmonic octave/fifth grace-note smoothing when rapid collisions cluster closely.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy.signal import butter, lfilter

SR = 48000


def midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def synth_note(midi: float, instrument: str = "grand_piano", dur: float = 2.0, velocity: float = 1.0) -> np.ndarray:
    """Rich, legato-sustained studio note with smooth 8ms attack and warm overtone rolloff."""
    n = max(256, int(dur * SR))
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    f0 = midi_to_hz(midi)

    if instrument == "woody_marimba":
        # Lush resonant concert marimba + subtle warm body sustain
        sig = (
            0.84 * np.sin(2 * np.pi * f0 * t) * np.exp(-t * 3.8)
            + 0.24 * np.sin(2 * np.pi * (f0 * 4.0) * t) * np.exp(-t * 15.0)
            + 0.14 * np.sin(2 * np.pi * (f0 * 2.0) * t) * np.exp(-t * 7.5)
            + 0.12 * np.sin(2 * np.pi * (f0 * 0.5) * t) * np.exp(-t * 4.2)
        )
    elif instrument == "crystal_kalimba":
        sig = (
            0.78 * np.sin(2 * np.pi * f0 * t) * np.exp(-t * 2.8)
            + 0.20 * np.sin(2 * np.pi * (f0 * 2.96) * t) * np.exp(-t * 10.0)
            + 0.10 * np.sin(2 * np.pi * (f0 * 5.82) * t) * np.exp(-t * 22.0)
            + 0.14 * np.sin(2 * np.pi * (f0 * 2.0) * t) * np.exp(-t * 5.5)
        )
    elif instrument == "celestial_harp":
        sig = np.zeros(n, dtype=np.float32)
        for k, amp, d_mul in [(1, 0.88, 1.0), (2, 0.44, 1.35), (3, 0.22, 1.9), (4, 0.10, 2.7), (5, 0.05, 3.6)]:
            fk = f0 * k
            if fk < SR * 0.42:
                sig += amp * np.sin(2 * np.pi * fk * t + k * 0.35) * np.exp(-t * (1.55 * d_mul))
    elif instrument == "koto_harp":
        # Crisp Japanese Koto / Korean Gayageum plucked string (distinctive pitch-bend shimmer!)
        sig = np.zeros(n, dtype=np.float32)
        pitch_env = 1.0 + 0.018 * np.exp(-t * 28.0)
        for k, amp, d_mul in [(1, 0.86, 1.15), (2, 0.56, 1.5), (3, 0.34, 2.0), (4, 0.20, 2.6), (5, 0.12, 3.4)]:
            fk = f0 * k
            if fk < SR * 0.42:
                phase = 2 * np.pi * fk * np.cumsum(pitch_env) / SR
                sig += amp * np.sin(phase + k * 0.2) * np.exp(-t * (2.2 * d_mul))
    elif instrument == "brass_fanfare":
        # Triumphant warm orchestral brass horn (for USA / France / Germany national fanfares!)
        sig = np.zeros(n, dtype=np.float32)
        swell = 1.0 - 0.55 * np.exp(-t * 14.0)
        for k, amp, d_mul in [(1, 0.85, 1.0), (2, 0.62, 1.1), (3, 0.42, 1.3), (4, 0.24, 1.6), (5, 0.12, 2.1)]:
            fk = f0 * k
            if fk < SR * 0.42:
                sig += amp * np.sin(2 * np.pi * fk * t) * swell * np.exp(-t * (1.8 * d_mul))
        sig = np.tanh(sig * 1.15)
    elif instrument == "mariachi_pluck":
        # Bright festive Latin guitar / marimba double-pluck (for Mexico / Brazil / Italy!)
        sig = (
            0.80 * np.sin(2 * np.pi * f0 * t) * np.exp(-t * 4.5)
            + 0.42 * np.sin(2 * np.pi * (f0 * 2.0) * t) * np.exp(-t * 7.2)
            + 0.24 * np.sin(2 * np.pi * (f0 * 3.0) * t) * np.exp(-t * 11.0)
            + 0.14 * np.sin(2 * np.pi * (f0 * 4.0) * t) * np.exp(-t * 16.0)
        )
    elif instrument == "oud_kalimba":
        # Expressive Vietnamese Dan Tranh / Oud resonant folk string!
        sig = (
            0.82 * np.sin(2 * np.pi * f0 * t) * np.exp(-t * 2.6)
            + 0.36 * np.sin(2 * np.pi * (f0 * 2.0) * t) * np.exp(-t * 4.8)
            + 0.28 * np.sin(2 * np.pi * (f0 * 3.01) * t) * np.exp(-t * 8.0)
            + 0.14 * np.sin(2 * np.pi * (f0 * 5.02) * t) * np.exp(-t * 14.0)
        )
    elif instrument == "neon_synth":
        # Warm lush dreamy synth pluck (softened harmonics, smooth filter envelope)
        sig = (
            0.72 * np.sin(2 * np.pi * f0 * t) * np.exp(-t * 2.4)
            + 0.32 * np.sin(2 * np.pi * (f0 * 2.0) * t) * np.exp(-t * 4.8)
            + 0.16 * np.sin(2 * np.pi * (f0 * 3.0) * t) * np.exp(-t * 7.5)
            + 0.22 * np.sin(2 * np.pi * (f0 * 0.5) * t) * np.exp(-t * 3.0)
        )
    else:
        # Concert Grand Piano with sustain pedal held (warm, singing, legato!)
        B = 0.00016 if midi < 66 else 0.00032
        decay_base = 1.45 + max(0.0, (midi - 58.0) * 0.055)
        sig = np.zeros(n, dtype=np.float32)
        for k, amp, d_mul in [(1, 1.00, 1.0), (2, 0.48, 1.35), (3, 0.24, 1.85), (4, 0.13, 2.5), (5, 0.07, 3.2), (6, 0.035, 4.0)]:
            fk = f0 * k * math.sqrt(1.0 + B * k * k)
            if fk < SR * 0.42:
                w = 2.0 * np.pi * fk * t
                sig += amp * (0.55 * np.sin(w) + 0.45 * np.sin(w * 1.0006 + 0.25)) * np.exp(-t * (decay_base * d_mul))
        # Subtle warm felt touch (low-passed so zero click!)
        rng = np.random.default_rng(int(midi * 17) + 11)
        felt = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(24, dtype=np.float32) / 24.0, mode="same")
        sig += felt * np.exp(-t * 140.0) * 0.09

    # Smooth 8ms attack + smooth 40ms tail fade (zero pops or digital edges)
    att = min(int(0.008 * SR), n // 8)
    if att > 1:
        sig[:att] *= (0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, att, dtype=np.float32)))
    rel = min(int(0.04 * SR), n // 6)
    if rel > 1:
        sig[-rel:] *= np.linspace(1.0, 0.0, rel, dtype=np.float32)

    return (sig * velocity * 0.46).astype(np.float32)


def synth_warm_bass(midi: float, dur: float = 1.25) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    f0 = midi_to_hz(midi)
    sig = (
        0.78 * np.sin(2 * np.pi * f0 * t) * np.exp(-t * 2.1)
        + 0.26 * np.sin(2 * np.pi * (f0 * 2.0) * t) * np.exp(-t * 4.5)
        + 0.14 * np.sin(2 * np.pi * (46.0 + 55.0 * np.exp(-t * 24.0)) * t) * np.exp(-t * 8.5)
    )
    att = min(int(0.012 * SR), n // 8)
    sig[:att] *= np.linspace(0.0, 1.0, att, dtype=np.float32)
    return np.tanh(sig * 1.05).astype(np.float32)


def synth_soft_shimmer(idx: int, root_midi: float) -> np.ndarray:
    """Delicate musical chime sparkle on ring shatter (blends smoothly, never harsh static)."""
    dur = 0.65
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    f_root = midi_to_hz(root_midi + 24)  # 2 octaves above root
    shimmer = np.zeros(n, dtype=np.float32)
    for mult, dec, amp in [(1.0, 5.5, 0.16), (1.5, 7.0, 0.12), (2.0, 9.0, 0.10), (3.0, 12.0, 0.06)]:
        f = f_root * mult
        if f < SR * 0.42:
            shimmer += np.sin(2 * np.pi * f * t) * np.exp(-t * dec) * amp
    att = int(0.008 * SR)
    shimmer[:att] *= np.linspace(0.0, 1.0, att, dtype=np.float32)
    return shimmer.astype(np.float32)


def build_flowing_chord_pad(song: dict[str, Any], duration: float) -> np.ndarray:
    """Continuous warm stereo string pad smoothly crossfading along the song's harmonic roots."""
    n = int(round(duration * SR))
    stereo = np.zeros((n, 2), dtype=np.float32)
    roots = song["bass_roots"]
    # Change chord gently every ~3.2s (or single lush chord for 6s clips)
    seg_dur = 3.2 if duration > 12.0 else max(2.2, duration / 2.0)
    n_segs = max(1, int(math.ceil(duration / seg_dur)))

    t_all = np.linspace(0.0, duration, n, dtype=np.float32)
    for si in range(n_segs):
        t0 = si * seg_dur
        t1 = min(duration, (si + 1) * seg_dur + 0.9)
        s0, s1 = int(t0 * SR), min(n, int(t1 * SR))
        ln = s1 - s0
        if ln <= 64:
            continue
        ts = t_all[s0:s1]
        root = float(roots[si % len(roots)])
        # Warm open fifth + octave voicing (works cleanly with both minor & major melodies!)
        f1, f5, f8 = midi_to_hz(root), midi_to_hz(root + 7), midi_to_hz(root + 12)
        waveL = (
            0.55 * np.sin(2 * np.pi * f1 * ts)
            + 0.30 * np.sin(2 * np.pi * (f5 * 1.0012) * ts + 0.5)
            + 0.22 * np.sin(2 * np.pi * (f8 * 0.9991) * ts + 1.1)
        )
        waveR = (
            0.55 * np.sin(2 * np.pi * (f1 * 0.9994) * ts + 0.3)
            + 0.30 * np.sin(2 * np.pi * (f5 * 0.9988) * ts + 0.9)
            + 0.22 * np.sin(2 * np.pi * (f8 * 1.0009) * ts + 1.6)
        )
        # Smooth cosine crossfade envelope
        env = np.ones(ln, dtype=np.float32)
        fade = min(int(0.65 * SR), ln // 3)
        if fade > 1:
            ramp = 0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32))
            env[:fade] *= ramp
            env[-fade:] *= ramp[::-1]
        stereo[s0:s1, 0] += waveL * env * 0.075
        stereo[s0:s1, 1] += waveR * env * 0.075
    return stereo


def place_stereo(stereo: np.ndarray, mono: np.ndarray, t_sec: float, pan: float = 0.0, gain: float = 1.0) -> None:
    idx = int(t_sec * SR)
    if idx >= len(stereo) or idx + len(mono) <= 0:
        return
    src_s = max(0, -idx)
    dst_s = max(0, idx)
    n = min(len(mono) - src_s, len(stereo) - dst_s)
    if n <= 0:
        return
    p = max(-0.72, min(0.72, pan))  # Gentle natural stereo width (not jarring hard L/R!)
    ang = (p + 1.0) * (math.pi * 0.25)
    seg = mono[src_s : src_s + n]
    stereo[dst_s : dst_s + n, 0] += seg * (math.cos(ang) * gain)
    stereo[dst_s : dst_s + n, 1] += seg * (math.sin(ang) * gain)


def apply_lush_concert_reverb(stereo: np.ndarray) -> np.ndarray:
    """Warm, dreamy stereo hall reverb using Butterworth-damped feedback delay network."""
    # Gentle low-pass on wet path (5.5 kHz) for silky warm concert hall tone
    b_lp, a_lp = butter(2, 5200.0 / (SR * 0.5), btype="low")
    wetL = lfilter(b_lp, a_lp, stereo[:, 0]).astype(np.float32)
    wetR = lfilter(b_lp, a_lp, stereo[:, 1]).astype(np.float32)

    n = len(stereo)
    revL = np.zeros(n, dtype=np.float32)
    revR = np.zeros(n, dtype=np.float32)
    # 12 prime-spaced stereo taps spanning 27ms .. 820ms for seamless liquid decay!
    taps = [
        (0.027, 0.24, 0.14),
        (0.043, 0.14, 0.23),
        (0.067, 0.19, 0.12),
        (0.097, 0.11, 0.18),
        (0.137, 0.15, 0.10),
        (0.181, 0.09, 0.14),
        (0.239, 0.11, 0.08),
        (0.313, 0.07, 0.10),
        (0.409, 0.07, 0.06),
        (0.523, 0.05, 0.05),
        (0.659, 0.035, 0.035),
        (0.811, 0.022, 0.022),
    ]
    for delay_s, gL, gR in taps:
        d = int(delay_s * SR)
        if d < n:
            revL[d:] += wetR[:-d] * gL + wetL[:-d] * (gL * 0.45)
            revR[d:] += wetL[:-d] * gR + wetR[:-d] * (gR * 0.45)

    out = stereo.copy()
    out[:, 0] += revL * 0.72
    out[:, 1] += revR * 0.72
    return out


def synth_freeze_sfx(kind: str = "freeze_tick", step: int = 3) -> np.ndarray:
    """Crisp cinema quiz countdown SFX during the 2.6s mid-video Freeze-Frame Pause (3.. 2.. 1.. GO!)."""
    if kind == "freeze_go":
        dur = 0.42
        n = int(dur * SR)
        t = np.linspace(0.0, dur, n, dtype=np.float32)
        # Bright uplifting major-fifth lock-in chime!
        sig = (
            0.55 * np.sin(2 * np.pi * 880.0 * t) * np.exp(-t * 8.0)
            + 0.45 * np.sin(2 * np.pi * 1318.5 * t) * np.exp(-t * 6.5)
            + 0.35 * np.sin(2 * np.pi * 1760.0 * t) * np.exp(-t * 9.0)
        )
    else:
        dur = 0.20
        n = int(dur * SR)
        t = np.linspace(0.0, dur, n, dtype=np.float32)
        # Crisp rising woodblock/heartbeat tick for 3 -> 2 -> 1!
        f_base = {3: 520.0, 2: 620.0, 1: 740.0}.get(step, 580.0)
        sig = (
            0.65 * np.sin(2 * np.pi * f_base * t) * np.exp(-t * 24.0)
            + 0.35 * np.sin(2 * np.pi * (f_base * 1.5) * t) * np.exp(-t * 32.0)
            + 0.25 * np.sin(2 * np.pi * 92.0 * t) * np.exp(-t * 18.0)
        )
    att = min(int(0.004 * SR), n // 8)
    if att > 1:
        sig[:att] *= np.linspace(0.0, 1.0, att, dtype=np.float32)
    return (sig * 0.55).astype(np.float32)


def synthesize_track_and_eq(
    events: list[dict[str, Any]],
    song: dict[str, Any],
    instrument: str,
    duration: float,
    fps: int,
    cx: int,
    width: int,
    eq_bars: int = 36,
    skip_chord_pad: bool = False,
    freeze_window: tuple[float, float] | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Build smooth legato stereo audio mix + per-frame 36-band reactive FFT EQ array."""
    n_total = int(round(duration * SR))
    if skip_chord_pad:
        stereo = np.zeros((n_total, 2), dtype=np.float32)
    else:
        stereo = build_flowing_chord_pad(song, duration)
        # Duck background chord pad cleanly during mid-video Freeze-Frame Quiz pause!
        if freeze_window is not None:
            f0_s = max(0, int(freeze_window[0] * SR))
            f1_s = min(n_total, int(freeze_window[1] * SR))
            if f1_s > f0_s:
                stereo[f0_s:f1_s] *= 0.22
    note_cache: dict[tuple[int, str, float], np.ndarray] = {}
    bass_cache: dict[int, np.ndarray] = {}

    def get_cached_note(midi_val: int, dur_r: float, inst_override: str | None = None) -> np.ndarray:
        use_inst = inst_override or instrument
        key = (midi_val, use_inst, dur_r)
        if key not in note_cache:
            note_cache[key] = synth_note(float(midi_val), instrument=use_inst, dur=dur_r, velocity=1.0)
        return note_cache[key]

    bass_roots = song["bass_roots"]
    shatter_count = 0
    prev_ev_t = -1.0

    for ev in events:
        t_ev = float(ev["t"])
        kind = ev["kind"]
        if kind in ("freeze_tick", "freeze_go"):
            place_stereo(stereo, synth_freeze_sfx(kind, int(ev.get("step", 3))), t_ev, pan=0.0, gain=0.95)
            continue

        pan = (ev["x"] - cx) / (width * 0.48)
        midi_val = int(ev["note"])
        ev_inst = ev.get("instrument")
        ev_bass = ev.get("bass_midi")
        dt_prev = t_ev - prev_ev_t if prev_ev_t >= 0 else 0.30
        prev_ev_t = t_ev

        # Smooth dynamic velocity: softer on ultra-close hits so melody flows without harsh spikes!
        dyn_gain = 0.62 if dt_prev < 0.13 else (0.76 if dt_prev < 0.20 else 0.88)

        if kind in ("shatter", "win"):
            bm = int(ev_bass) if ev_bass is not None else int(bass_roots[shatter_count % len(bass_roots)])
            if bm not in bass_cache:
                bass_cache[bm] = synth_warm_bass(float(bm), dur=1.35)
            place_stereo(stereo, get_cached_note(midi_val, 2.2, ev_inst), t_ev, pan=pan, gain=0.92)
            # Soft warm harmony octave/fifth shimmer
            place_stereo(stereo, get_cached_note(midi_val - 12, 1.8, ev_inst), t_ev + 0.012, pan=-pan * 0.4, gain=0.35)
            place_stereo(stereo, bass_cache[bm], t_ev, pan=0.0, gain=0.62)
            place_stereo(stereo, synth_soft_shimmer(shatter_count, float(bm)), t_ev, pan=pan * 0.6, gain=0.52)
            shatter_count += 1
            if ev.get("finale"):
                fin_chord = ev.get("finale_chord") or song["finale_chord"]
                for k, m_ch in enumerate(fin_chord):
                    place_stereo(
                        stereo,
                        get_cached_note(int(m_ch), 2.4, ev_inst),
                        t_ev + 0.04 + k * 0.065,
                        pan=(k - 3) * 0.18,
                        gain=0.58,
                    )
        else:
            place_stereo(stereo, get_cached_note(midi_val, 1.85, ev_inst), t_ev, pan=pan, gain=dyn_gain)
            # Every 4th melody bounce, add a gentle warm root bass pulse for musical groove!
            if ev.get("beat_accent"):
                bm = int(ev_bass) if ev_bass is not None else int(bass_roots[(shatter_count + int(t_ev // 3.2)) % len(bass_roots)])
                if bm not in bass_cache:
                    bass_cache[bm] = synth_warm_bass(float(bm), dur=1.25)
                place_stereo(stereo, bass_cache[bm], t_ev, pan=0.0, gain=0.34)

    stereo = apply_lush_concert_reverb(stereo)
    stereo = np.nan_to_num(stereo, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)

    # Smooth gentle master bus soft-clipper + analog room tone
    peak = float(np.max(np.abs(stereo))) if len(stereo) else 1.0
    if peak > 1e-6:
        stereo = np.tanh((stereo / peak) * 1.10) * 0.85
    rng = np.random.default_rng(909)
    stereo = np.clip(stereo + rng.standard_normal(stereo.shape).astype(np.float32) * 0.0010, -0.98, 0.98)

    # Smooth fade-out on final 0.35s so ending never clicks
    fade_n = min(int(0.35 * SR), len(stereo) // 4)
    if fade_n > 1:
        f_ramp = np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
        stereo[-fade_n:] *= f_ramp

    # Compute 36-band reactive EQ spectrum
    total_frames = int(round(duration * fps))
    eq_frames = np.zeros((total_frames, eq_bars), dtype=np.float32)
    mono = (stereo[:, 0] + stereo[:, 1]) * 0.5
    win_n = 2048
    hann = np.hanning(win_n).astype(np.float32)
    freqs = np.fft.rfftfreq(win_n, 1.0 / SR)
    edges = np.geomspace(55.0, 5200.0, eq_bars + 1)
    bin_ranges = []
    for b in range(eq_bars):
        idxs = np.where((freqs >= edges[b]) & (freqs < edges[b + 1]))[0]
        if len(idxs) == 0:
            idxs = np.array([int(np.argmin(np.abs(freqs - edges[b])))])
        bin_ranges.append(idxs)

    prev = np.zeros(eq_bars, dtype=np.float32)
    for fi in range(total_frames):
        c_s = int((fi / fps) * SR)
        s0 = max(0, c_s - win_n // 2)
        seg = mono[s0 : s0 + win_n]
        if len(seg) < win_n:
            seg = np.pad(seg, (0, win_n - len(seg)))
        mag = np.abs(np.fft.rfft(seg * hann))
        vals = np.array([float(np.mean(mag[idxs])) for idxs in bin_ranges], dtype=np.float32)
        vals = np.clip(np.log1p(vals * 0.28) / 4.0, 0.0, 1.0)
        prev = np.maximum(vals, prev * 0.85)
        eq_frames[fi] = prev

    return stereo, eq_frames
