#!/usr/bin/env python3
"""Procedural sound designer for the GUNS add-on.

Every sound in packs/GUNS_RP/sounds/guns/ is synthesised from scratch by this
script (no third-party recordings), so the add-on is free of licensing issues
and fully reproducible. The models are physically inspired:

* gunshots   = firing-pin click + supersonic crack (N-wave) + muzzle blast
               (shaped noise) + low-frequency pressure thump + mechanical
               action + frame ring + outdoor echoes + convolution reverb
* mechanics  = modal synthesis (sums of damped, inharmonic sinusoids) for
               metal clicks/clanks + band-passed friction noise for slides
* brass      = high, long-ringing inharmonic partials with bounces

Requirements: numpy and an ffmpeg build with libvorbis.
Usage: python3 tools/generate_sounds.py
"""
import os
import subprocess
import tempfile
import wave

import numpy as np

SR = 44100
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "packs", "GUNS_RP", "sounds", "guns")


# --------------------------------------------------------------------------
# DSP building blocks
# --------------------------------------------------------------------------

def secs(n):
    return np.arange(n) / SR


def biquad(x, b0, b1, b2, a1, a2):
    xs = x.tolist()
    out = [0.0] * len(xs)
    x1 = x2 = y1 = y2 = 0.0
    for i, xi in enumerate(xs):
        yi = b0 * xi + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, xi, y1, yi
        out[i] = yi
    return np.array(out)


def _rbj(kind, f0, q=0.707, gain_db=0.0):
    f0 = min(f0, SR * 0.45)
    w0 = 2 * np.pi * f0 / SR
    c, s = np.cos(w0), np.sin(w0)
    alpha = s / (2 * q)
    if kind == "lp":
        b = [(1 - c) / 2, 1 - c, (1 - c) / 2]
        a = [1 + alpha, -2 * c, 1 - alpha]
    elif kind == "hp":
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
        a = [1 + alpha, -2 * c, 1 - alpha]
    elif kind == "bp":
        b = [alpha, 0.0, -alpha]
        a = [1 + alpha, -2 * c, 1 - alpha]
    elif kind == "peak":
        A = 10 ** (gain_db / 40)
        b = [1 + alpha * A, -2 * c, 1 - alpha * A]
        a = [1 + alpha / A, -2 * c, 1 - alpha / A]
    else:
        raise ValueError(kind)
    return [v / a[0] for v in b] + [a[1] / a[0], a[2] / a[0]]


def lp(x, f, q=0.707):
    return biquad(x, *_rbj("lp", f, q))


def hp(x, f, q=0.707):
    return biquad(x, *_rbj("hp", f, q))


def bp(x, f, q=1.0):
    return biquad(x, *_rbj("bp", f, q))


def peak(x, f, q, gain_db):
    return biquad(x, *_rbj("peak", f, q, gain_db))


def sweep_lp(x, f_start, f_end, tau):
    """One-pole low-pass whose cutoff glides from f_start to f_end
    (high frequencies of a real report die out faster than lows)."""
    n = len(x)
    t = secs(n)
    f = f_end + (f_start - f_end) * np.exp(-t / tau)
    g = (1 - np.exp(-2 * np.pi * f / SR)).tolist()
    xs = x.tolist()
    out = [0.0] * n
    y = 0.0
    for i in range(n):
        y += g[i] * (xs[i] - y)
        out[i] = y
    return np.array(out)


def place(dst, src, at):
    i = int(at * SR)
    if i >= len(dst):
        return dst
    m = min(len(src), len(dst) - i)
    dst[i:i + m] += src[:m]
    return dst


def fade(x, fin=0.0, fout=0.03):
    n = len(x)
    if fin > 0:
        k = min(n, int(fin * SR))
        x[:k] *= np.linspace(0, 1, k)
    k = min(n, int(fout * SR))
    if k > 0:
        x[-k:] *= np.linspace(1, 0, k) ** 2
    return x


def normalize(x, peak_db=-1.0):
    p = np.max(np.abs(x))
    if p == 0:
        return x
    return x * (10 ** (peak_db / 20) / p)


def soft_clip(x, drive):
    return np.tanh(x * drive) / np.tanh(drive)


def fft_convolve(x, h):
    n = len(x) + len(h) - 1
    size = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(h, size), size)
    return y[:len(x)]


def modal(rng, freqs, taus, amps, dur, detune=0.02):
    """Sum of exponentially damped sinusoids (struck metal)."""
    n = int(dur * SR)
    t = secs(n)
    y = np.zeros(n)
    for f, tau, a in zip(freqs, taus, amps):
        f = f * (1 + rng.uniform(-detune, detune))
        y += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / tau)
    # 0.3 ms attack so partials do not click digitally
    k = int(0.0003 * SR)
    y[:k] *= np.linspace(0, 1, k)
    return y


def noise_burst(rng, dur, tau, lo=None, hi=None, attack=0.0002):
    n = int(dur * SR)
    t = secs(n)
    y = rng.standard_normal(n) * np.exp(-t / tau) * (1 - np.exp(-t / max(attack, 1e-5)))
    if hi:
        y = lp(y, hi)
    if lo:
        y = hp(y, lo)
    return y


def click(rng, freqs=(2600, 4100, 6300, 8200), tau=0.004, dur=0.05, noise=0.6, amp=1.0, bright=1.0):
    taus = [tau * (1.2 - 0.15 * i) for i in range(len(freqs))]
    amps = [1.0 / (1 + i * 0.6) for i in range(len(freqs))]
    y = modal(rng, [f * bright for f in freqs], taus, amps, dur)
    y += noise * noise_burst(rng, dur, tau * 0.35, lo=1500)
    return amp * y / (np.max(np.abs(y)) + 1e-9)


def slide(rng, dur, lo, hi, amp=1.0, grain=0.35, shape=1.5):
    """Metal-on-metal friction: band-passed noise with a hump envelope and
    random micro-amplitude jitter."""
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    env = np.sin(np.pi * t) ** shape
    jitter = np.repeat(rng.uniform(1 - grain, 1 + grain, n // 80 + 1), 80)[:n]
    y = rng.standard_normal(n) * env * jitter
    y = hp(lp(y, hi), lo)
    y = hp(lp(y, hi), lo)
    return amp * y / (np.max(np.abs(y)) + 1e-9)


def thunk(rng, f=160, tau=0.03, dur=0.15, amp=1.0, noise=0.5):
    n = int(dur * SR)
    t = secs(n)
    fsw = f * (1 + 0.6 * np.exp(-t / 0.006))
    y = np.sin(2 * np.pi * np.cumsum(fsw) / SR) * np.exp(-t / tau)
    y += noise * noise_burst(rng, dur, tau * 0.4, hi=2500, lo=80)
    return amp * y / (np.max(np.abs(y)) + 1e-9)


def tink(rng, base=4200, dur=0.35, amp=1.0, tau=0.07):
    """A single brass casing impact (short cylinder: inharmonic partials)."""
    ratios = [1.0, 1.58, 2.27, 2.94, 3.71]
    freqs = [base * r for r in ratios]
    taus = [tau, tau * 0.8, tau * 0.55, tau * 0.4, tau * 0.3]
    amps = [1.0, 0.7, 0.45, 0.3, 0.2]
    y = modal(rng, freqs, taus, amps, dur, detune=0.03)
    y += 0.4 * noise_burst(rng, dur, 0.0015, lo=3000)
    return amp * y / (np.max(np.abs(y)) + 1e-9)


def casing_drop(rng, dur=0.7, amp=1.0, base=None):
    """A casing hitting the ground and bouncing two or three times."""
    y = np.zeros(int(dur * SR))
    base = base or rng.uniform(3600, 5200)
    t, a, gap = 0.0, 1.0, rng.uniform(0.09, 0.14)
    for _ in range(rng.integers(3, 5)):
        place(y, tink(rng, base * rng.uniform(0.97, 1.03), 0.3, a, tau=rng.uniform(0.04, 0.08)), t)
        t += gap
        gap *= rng.uniform(0.55, 0.7)
        a *= rng.uniform(0.35, 0.55)
    return amp * fade(y)


def make_ir(rng, dur, bands, predelay=0.012, density_ramp=0.03):
    """Synthetic reverb impulse response: decaying noise per frequency band."""
    n = int(dur * SR)
    t = secs(n)
    ir = np.zeros(n)
    for lo, hi, tau, gain in bands:
        z = rng.standard_normal(n)
        if hi:
            z = lp(z, hi)
        if lo:
            z = hp(z, lo)
        ir += gain * z * np.exp(-t / tau)
    pd = int(predelay * SR)
    ir[:pd] = 0
    ramp = int(density_ramp * SR)
    ir[pd:pd + ramp] *= np.linspace(0, 1, ramp) ** 2
    return ir / np.sqrt(np.sum(ir ** 2))


def echoes(rng, x, taps):
    """Discrete outdoor reflections (tree lines, hills, buildings)."""
    y = np.zeros_like(x)
    for delay, gain, cutoff in taps:
        e = lp(lp(x, cutoff), cutoff * 1.2) * gain
        place(y, e, delay)
    return y


# --------------------------------------------------------------------------
# Gunshot model
# --------------------------------------------------------------------------

def gunshot(seed, p):
    rng = np.random.default_rng(seed)
    n = int(p["dur"] * SR)
    t = secs(n)
    t0 = p.get("t0", 0.006)  # firing pin falls a few ms before the report
    dry = np.zeros(n)

    # 1) firing pin / hammer click (very quiet, adds realism up close)
    place(dry, click(rng, tau=0.003, dur=0.03, amp=p.get("pin", 0.05)), 0.0)

    # 2) supersonic crack: an N-wave, very short and very bright
    if p.get("crack", 0) > 0:
        L = max(4, int(p["crack_len"] * SR))
        nwave = np.concatenate([[0.0], np.linspace(1, -1, L), [0.0]])
        nwave = hp(np.concatenate([nwave, np.zeros(400)]), 700)
        place(dry, nwave * p["crack"], t0)

    # 3) muzzle blast: noise with a two-stage envelope
    tb = np.clip(t - t0, 0, None)
    on = (t >= t0).astype(float)
    env = on * (1 - np.exp(-tb / p.get("attack", 0.00025)))
    env *= p["fast_amp"] * np.exp(-tb / p["fast_tau"]) + p["slow_amp"] * np.exp(-tb / p["slow_tau"])
    blast = rng.standard_normal(n) * env
    blast = sweep_lp(blast, p["lp_start"], p["lp_end"], p["lp_tau"])
    blast = lp(blast, p["lp_start"] * 1.4)
    blast = hp(blast, p.get("hp", 45))
    for f, q, g in p.get("eq", []):
        blast = peak(blast, f, q, g)
    dry += blast

    # 4) pressure thump: a falling sine burst (the chest punch)
    f = p["thump_f1"] + (p["thump_f0"] - p["thump_f1"]) * np.exp(-tb / p["thump_sweep"])
    phase = 2 * np.pi * np.cumsum(f * on) / SR
    thump = np.sin(phase) * on * np.exp(-tb / p["thump_tau"]) * (1 - np.exp(-tb / 0.0015))
    dry += p["thump"] * thump

    # 5) mechanical action (bolt carrier / cylinder gap / brake)
    if p.get("action", 0) > 0:
        a = click(rng, freqs=p.get("action_freqs", (1700, 2900, 4300, 6100)),
                  tau=p.get("action_tau", 0.012), dur=0.12, noise=0.8, amp=p["action"])
        place(dry, a, t0 + p.get("action_delay", 0.03))

    # 6) frame / barrel ring
    if p.get("ring", 0) > 0:
        r = modal(rng, p["ring_freqs"], [p["ring_tau"]] * len(p["ring_freqs"]),
                  [1.0 / (1 + i) for i in range(len(p["ring_freqs"]))], p["dur"])
        place(dry, r * p["ring"], t0)

    # gentle saturation of the close-up report gives the "punch" without
    # squashing the natural decay
    dry = soft_clip(normalize(dry, 0.0), p.get("drive", 1.6))
    dry = normalize(dry, 0.0)

    # 7) environment: discrete echoes + diffuse reverb tail. Levels are set
    # relative to the report's peak so the shot always dominates.
    taps = []
    d = p.get("echo_start", 0.12)
    g = 1.0
    cut = p.get("echo_lp", 2500)
    for _ in range(p.get("echo_count", 0)):
        taps.append((d * rng.uniform(0.9, 1.1), g * rng.uniform(0.8, 1.1), cut))
        d += p.get("echo_spacing", 0.15) * rng.uniform(0.7, 1.4)
        g *= p.get("echo_decay", 0.7)
        cut *= 0.85
    ech = echoes(rng, dry, taps)
    if taps:
        ech *= 10 ** (p.get("echo_db", -14) / 20) / (np.max(np.abs(ech)) + 1e-9)
    ir = make_ir(rng, p["rev_dur"], p["rev_bands"], predelay=p.get("rev_predelay", 0.015))
    wet = fft_convolve(dry + ech, ir)
    wet *= 10 ** (p.get("wet_db", -16) / 20) / (np.max(np.abs(wet)) + 1e-9)
    out = dry + ech + wet
    out = fade(out, fout=min(0.25, p["dur"] * 0.2))
    return normalize(out, p.get("peak_db", -0.8))


RIFLE = dict(
    dur=0.85, pin=0.03, crack=0.9, crack_len=0.00035,
    fast_amp=1.0, fast_tau=0.006, slow_amp=0.22, slow_tau=0.04,
    lp_start=9000, lp_end=1800, lp_tau=0.03, hp=60,
    eq=[(2400, 1.0, 4.0), (180, 0.8, 3.0)],
    thump=0.55, thump_f0=150, thump_f1=62, thump_sweep=0.012, thump_tau=0.03,
    action=0.10, action_delay=0.028, action_tau=0.010,
    drive=1.8,
    echo_count=3, echo_start=0.09, echo_spacing=0.12, echo_db=-18, echo_decay=0.6, echo_lp=2600,
    rev_dur=0.75, wet_db=-17,
    rev_bands=[(60, 500, 0.16, 1.0), (500, 2500, 0.11, 0.6), (2500, 9000, 0.05, 0.3)],
)

REVOLVER = dict(
    dur=1.4, pin=0.09, crack=0.35, crack_len=0.0003,
    fast_amp=1.0, fast_tau=0.010, slow_amp=0.30, slow_tau=0.07,
    lp_start=6500, lp_end=900, lp_tau=0.05, hp=40,
    eq=[(1500, 0.9, 4.5), (110, 0.8, 4.0), (5200, 1.5, -3.0)],
    thump=0.85, thump_f0=140, thump_f1=48, thump_sweep=0.02, thump_tau=0.06,
    action=0.06, action_delay=0.002, action_freqs=(2100, 3500, 5600), action_tau=0.006,
    ring=0.035, ring_freqs=(2280, 3150, 4720), ring_tau=0.09,
    drive=2.0,
    echo_count=4, echo_start=0.14, echo_spacing=0.19, echo_db=-16, echo_decay=0.62, echo_lp=2000,
    rev_dur=1.3, wet_db=-16,
    rev_bands=[(45, 400, 0.35, 1.0), (400, 2000, 0.22, 0.6), (2000, 8000, 0.09, 0.25)],
)

SNIPER = dict(
    dur=2.8, pin=0.04, crack=1.0, crack_len=0.0007,
    fast_amp=1.0, fast_tau=0.016, slow_amp=0.40, slow_tau=0.12,
    lp_start=7000, lp_end=600, lp_tau=0.09, hp=30,
    eq=[(800, 0.8, 5.0), (70, 0.7, 5.0), (3000, 1.0, 2.0)],
    thump=1.0, thump_f0=110, thump_f1=34, thump_sweep=0.035, thump_tau=0.11,
    action=0.05, action_delay=0.004, action_freqs=(900, 1600, 2700), action_tau=0.02,
    drive=2.2,
    echo_count=8, echo_start=0.2, echo_spacing=0.24, echo_db=-12, echo_decay=0.74, echo_lp=1600,
    rev_dur=2.6, wet_db=-13, rev_predelay=0.03,
    rev_bands=[(30, 300, 0.75, 1.0), (300, 1500, 0.45, 0.55), (1500, 6000, 0.16, 0.2)],
)


# --------------------------------------------------------------------------
# Mechanical / foley sounds
# --------------------------------------------------------------------------

def assemble(dur, parts, peak_db=-3.0):
    y = np.zeros(int(dur * SR))
    for at, sig in parts:
        place(y, sig, at)
    return normalize(fade(y, fout=0.02), peak_db)


def dry_fire(seed):
    rng = np.random.default_rng(seed)
    return assemble(0.25, [
        (0.0, click(rng, tau=0.006, dur=0.08, amp=0.8)),
        (0.018, click(rng, freqs=(1900, 3300, 5200), tau=0.009, dur=0.1, amp=1.0)),
    ], -4)


def ar_mag_out(seed):
    rng = np.random.default_rng(seed)
    return assemble(0.55, [
        (0.0, click(rng, freqs=(2300, 3700, 5900), tau=0.006, amp=0.9)),
        (0.03, slide(rng, 0.18, 900, 4200, amp=0.45)),
        (0.2, thunk(rng, 210, 0.025, amp=0.5)),
        (0.21, click(rng, freqs=(1500, 2600, 4100), tau=0.01, amp=0.35)),
    ])


def ar_mag_in(seed):
    rng = np.random.default_rng(seed)
    return assemble(0.5, [
        (0.0, slide(rng, 0.12, 800, 3800, amp=0.4)),
        (0.11, thunk(rng, 180, 0.035, amp=1.0, noise=0.7)),
        (0.115, click(rng, freqs=(2000, 3400, 5200, 7600), tau=0.012, amp=0.9)),
        (0.16, click(rng, freqs=(2500, 4000, 6100), tau=0.005, amp=0.35)),
    ])


def ar_charge(seed, short=False):
    rng = np.random.default_rng(seed)
    parts = [
        (0.0, click(rng, freqs=(2100, 3500, 5400), tau=0.006, amp=0.6)),
        (0.01, slide(rng, 0.11, 1200, 5200, amp=0.5)),
        (0.12, click(rng, freqs=(1800, 3000, 4700, 6900), tau=0.012, amp=0.7)),
    ]
    rel = 0.2 if not short else 0.15
    parts += [
        (rel, slide(rng, 0.05, 1500, 6000, amp=0.4)),
        (rel + 0.045, click(rng, freqs=(1400, 2600, 3900, 6100), tau=0.02, amp=1.0, noise=0.9)),
        (rel + 0.05, thunk(rng, 240, 0.02, amp=0.5)),
    ]
    return assemble(0.5 if not short else 0.4, parts)


def rev_open(seed):
    rng = np.random.default_rng(seed)
    parts = [(0.0, click(rng, freqs=(2600, 4300, 6500), tau=0.005, amp=0.7))]
    t = 0.05
    for i in range(4):
        parts.append((t, click(rng, freqs=(3200, 5100, 7400), tau=0.003, dur=0.03, amp=0.35 - i * 0.05)))
        t += 0.035
    parts.append((0.08, slide(rng, 0.14, 700, 3000, amp=0.3)))
    parts.append((0.22, click(rng, freqs=(1700, 2800, 4400, 6300), tau=0.012, amp=0.9)))
    return assemble(0.4, parts)


def rev_eject(seed):
    rng = np.random.default_rng(seed)
    y = np.zeros(int(1.3 * SR))
    place(y, slide(rng, 0.08, 600, 2400, amp=0.4), 0.0)
    place(y, thunk(rng, 300, 0.012, amp=0.35), 0.06)
    for i in range(6):
        place(y, casing_drop(rng, 0.7, amp=rng.uniform(0.5, 0.9)), 0.12 + rng.uniform(0, 0.25) + i * 0.02)
    return normalize(fade(y), -3)


def rev_insert(seed):
    rng = np.random.default_rng(seed)
    parts = [(0.0, slide(rng, 0.1, 900, 3500, amp=0.35))]
    for i in range(6):
        parts.append((0.08 + i * 0.012, click(rng, freqs=(2900, 4600, 6800), tau=0.004, dur=0.04, amp=0.4)))
    parts.append((0.17, thunk(rng, 260, 0.02, amp=0.5)))
    parts.append((0.3, click(rng, freqs=(2400, 3900, 6000), tau=0.006, amp=0.6)))
    parts.append((0.31, slide(rng, 0.06, 1200, 4000, amp=0.25)))
    return assemble(0.5, parts)


def rev_close(seed):
    rng = np.random.default_rng(seed)
    parts = [
        (0.0, slide(rng, 0.06, 700, 3000, amp=0.3)),
        (0.05, click(rng, freqs=(1500, 2700, 4200, 6400), tau=0.018, amp=1.0, noise=0.9)),
        (0.05, thunk(rng, 220, 0.03, amp=0.6)),
    ]
    t, gap = 0.1, 0.03
    for i in range(7):  # cylinder spin ratchet slowing down
        parts.append((t, click(rng, freqs=(3600, 5600, 8100), tau=0.0025, dur=0.025, amp=0.3 * (1 - i * 0.1))))
        t += gap
        gap *= 1.18
    return assemble(0.7, parts)


def rev_cock(seed):
    rng = np.random.default_rng(seed)
    return assemble(0.3, [
        (0.0, click(rng, freqs=(2200, 3600, 5700), tau=0.005, amp=0.6)),
        (0.03, slide(rng, 0.05, 1500, 5000, amp=0.2)),
        (0.075, click(rng, freqs=(1900, 3300, 5100, 7400), tau=0.009, amp=1.0)),
    ])


def sniper_bolt_open(seed):
    rng = np.random.default_rng(seed)
    return assemble(0.45, [
        (0.0, click(rng, freqs=(1300, 2300, 3700), tau=0.012, amp=0.9)),   # handle lift
        (0.04, slide(rng, 0.07, 500, 2200, amp=0.35, shape=1.0)),
        (0.13, slide(rng, 0.17, 700, 3800, amp=0.6)),                        # pull back
        (0.3, click(rng, freqs=(1100, 2000, 3300, 5100), tau=0.02, amp=1.0, noise=0.8)),
    ])


def sniper_bolt_close(seed):
    rng = np.random.default_rng(seed)
    return assemble(0.45, [
        (0.0, slide(rng, 0.15, 700, 3600, amp=0.6)),                         # push forward
        (0.14, thunk(rng, 170, 0.03, amp=0.7)),
        (0.15, click(rng, freqs=(1200, 2100, 3500, 5300), tau=0.016, amp=0.9)),
        (0.26, click(rng, freqs=(1400, 2500, 4000), tau=0.012, amp=1.0, noise=0.9)),  # handle down
    ])


def sniper_bolt_cycle(seed):
    rng = np.random.default_rng(seed)
    y = np.zeros(int(1.4 * SR))
    place(y, sniper_bolt_open(seed + 1) * 0.9, 0.0)
    place(y, casing_drop(np.random.default_rng(seed + 5), 0.8, amp=0.45, base=3300), 0.34)
    place(y, sniper_bolt_close(seed + 2) * 0.9, 0.42)
    return normalize(fade(y), -3)


def sniper_mag_out(seed):
    rng = np.random.default_rng(seed)
    return assemble(0.5, [
        (0.0, click(rng, freqs=(1600, 2700, 4300), tau=0.01, amp=0.9)),
        (0.03, slide(rng, 0.2, 500, 3000, amp=0.5)),
        (0.24, thunk(rng, 150, 0.035, amp=0.6)),
    ])


def sniper_mag_in(seed):
    rng = np.random.default_rng(seed)
    return assemble(0.5, [
        (0.0, slide(rng, 0.14, 500, 3000, amp=0.45)),
        (0.13, thunk(rng, 140, 0.045, amp=1.0, noise=0.8)),
        (0.135, click(rng, freqs=(1400, 2400, 3900, 6000), tau=0.016, amp=0.9)),
    ])


def sniper_equip(seed):
    rng = np.random.default_rng(seed)
    return assemble(0.4, [
        (0.0, click(rng, freqs=(1300, 2300, 3700), tau=0.012, amp=0.8)),
        (0.05, slide(rng, 0.07, 500, 2500, amp=0.3)),
        (0.16, click(rng, freqs=(1400, 2500, 4000), tau=0.012, amp=1.0, noise=0.9)),
    ])


def casing(seed):
    rng = np.random.default_rng(seed)
    return normalize(casing_drop(rng, 0.7), -4)


def impact(seed):
    rng = np.random.default_rng(seed)
    y = np.zeros(int(0.5 * SR))
    place(y, noise_burst(rng, 0.2, 0.012, lo=500, hi=6000), 0.0)
    place(y, thunk(rng, rng.uniform(110, 170), 0.025, amp=0.8, noise=0.9), 0.0)
    t = 0.01
    for _ in range(rng.integers(6, 12)):  # debris crackle
        place(y, click(rng, freqs=(rng.uniform(1500, 3500), rng.uniform(3600, 6000)),
                       tau=0.002, dur=0.02, amp=rng.uniform(0.05, 0.2)), t)
        t += rng.uniform(0.005, 0.03)
    return normalize(fade(y), -3)


def ricochet(seed):
    rng = np.random.default_rng(seed)
    n = int(0.6 * SR)
    t = secs(n)
    f0, f1 = rng.uniform(3000, 3800), rng.uniform(900, 1300)
    f = f1 + (f0 - f1) * np.exp(-t / rng.uniform(0.12, 0.2))
    f *= 1 + 0.015 * np.sin(2 * np.pi * rng.uniform(25, 40) * t)  # tumbling wobble
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
    env = (1 - np.exp(-t / 0.01)) * np.exp(-t / 0.16)
    whine = tone * env + 0.25 * bp(rng.standard_normal(n), 2500, 2.0) * env
    y = np.zeros(n)
    place(y, impact(seed + 9) * 0.6, 0.0)
    place(y, whine * 0.8, 0.008)
    return normalize(fade(y), -3)


def hit_marker(seed):
    rng = np.random.default_rng(seed)
    return assemble(0.12, [(0.0, click(rng, freqs=(4200, 6100, 8800), tau=0.004, dur=0.06, amp=1.0, noise=0.3))], -6)


def headshot(seed):
    rng = np.random.default_rng(seed)
    bell = modal(rng, [2100, 5300, 8100], [0.18, 0.09, 0.05], [1.0, 0.5, 0.25], 0.5, detune=0.0)
    return assemble(0.5, [
        (0.0, click(rng, freqs=(4200, 6100, 8800), tau=0.004, dur=0.06, amp=0.7, noise=0.3)),
        (0.0, bell * 0.8),
    ], -5)


def scope(seed, zoom_in=True):
    rng = np.random.default_rng(seed)
    n = int(0.3 * SR)
    t = np.linspace(0, 1, n)
    whoosh = bp(rng.standard_normal(n), 1200 if zoom_in else 900, 0.8) * np.sin(np.pi * t) ** 2
    parts = [(0.0, whoosh * 0.25)]
    parts.append((0.0 if zoom_in else 0.12, click(rng, freqs=(2600, 4200), tau=0.004, dur=0.04, amp=0.6, noise=0.2)))
    return assemble(0.3, parts, -9)


def workbench(seed):
    rng = np.random.default_rng(seed)
    parts = []
    t = 0.0
    for i in range(6):  # ratchet wrench
        parts.append((t, click(rng, freqs=(2800, 4500, 6900), tau=0.003, dur=0.03, amp=0.45)))
        t += 0.045
    for k, at in enumerate((0.38, 0.62)):  # hammer on an anvil-like plate
        ring = modal(rng, [880, 2210, 3530, 5190], [0.35, 0.2, 0.12, 0.08], [1.0, 0.6, 0.4, 0.25], 0.9)
        parts.append((at, ring * (1.0 if k else 0.8)))
        parts.append((at, noise_burst(rng, 0.05, 0.004, lo=800, hi=8000) * 0.8))
    parts.append((0.95, slide(rng, 0.35, 2500, 9000, amp=0.3, grain=0.6)))  # file scrape
    return assemble(1.4, parts, -3)


def craft_gun(seed):
    """Gun assembled: parts slide together, latch, charging handle snaps."""
    rng = np.random.default_rng(seed)
    return assemble(0.7, [
        (0.0, slide(rng, 0.12, 900, 4000, amp=0.4)),
        (0.12, click(rng, freqs=(1800, 3000, 4700, 6900), tau=0.012, amp=0.8)),
        (0.25, slide(rng, 0.08, 1500, 6000, amp=0.4)),
        (0.33, click(rng, freqs=(1400, 2600, 3900, 6100), tau=0.02, amp=1.0, noise=0.9)),
        (0.34, thunk(rng, 240, 0.02, amp=0.5)),
    ])


def craft_ammo(seed):
    """A handful of fresh cartridges jingling together."""
    rng = np.random.default_rng(seed)
    y = np.zeros(int(0.7 * SR))
    for _ in range(8):
        place(y, tink(rng, rng.uniform(3600, 5600), 0.3, rng.uniform(0.3, 0.9), tau=0.04), rng.uniform(0, 0.28))
    return normalize(fade(y), -5)


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------

def write_ogg(path, y):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pcm = (np.clip(y, -1, 1) * 32767).astype(np.int16)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        wav_path = tmp.name
    try:
        with wave.open(wav_path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path, "-c:a", "libvorbis",
             "-q:a", "6", "-ac", "1", "-ar", str(SR), path],
            check=True,
        )
    finally:
        os.remove(wav_path)


def jitter(params, rng, keys, amount=0.08):
    p = dict(params)
    for k in keys:
        p[k] = p[k] * rng.uniform(1 - amount, 1 + amount)
    return p


SOUNDS = {}


def add(path, fn):
    SOUNDS[path] = fn


VARY = ["fast_tau", "slow_tau", "lp_start", "thump_f0", "thump_f1", "thump_tau", "echo_start", "echo_spacing"]
for i in range(3):
    add(f"assault_rifle/fire_{i + 1}", lambda i=i: gunshot(100 + i, jitter(RIFLE, np.random.default_rng(10 + i), VARY)))
for i in range(2):
    add(f"revolver/fire_{i + 1}", lambda i=i: gunshot(200 + i, jitter(REVOLVER, np.random.default_rng(20 + i), VARY)))
    add(f"sniper/fire_{i + 1}", lambda i=i: gunshot(300 + i, jitter(SNIPER, np.random.default_rng(30 + i), VARY)))

add("assault_rifle/mag_out", lambda: ar_mag_out(401))
add("assault_rifle/mag_in", lambda: ar_mag_in(402))
add("assault_rifle/charge", lambda: ar_charge(403))
add("assault_rifle/equip", lambda: ar_charge(404, short=True))
add("revolver/open", lambda: rev_open(501))
add("revolver/eject", lambda: rev_eject(502))
add("revolver/insert", lambda: rev_insert(503))
add("revolver/close", lambda: rev_close(504))
add("revolver/cock", lambda: rev_cock(505))
add("sniper/bolt", lambda: sniper_bolt_cycle(601))
add("sniper/bolt_open", lambda: sniper_bolt_open(602))
add("sniper/bolt_close", lambda: sniper_bolt_close(603))
add("sniper/mag_out", lambda: sniper_mag_out(604))
add("sniper/mag_in", lambda: sniper_mag_in(605))
add("sniper/equip", lambda: sniper_equip(606))
add("common/dry_fire", lambda: dry_fire(701))
for i in range(3):
    add(f"common/casing_{i + 1}", lambda i=i: casing(710 + i))
    add(f"common/impact_{i + 1}", lambda i=i: impact(720 + i))
for i in range(2):
    add(f"common/ricochet_{i + 1}", lambda i=i: ricochet(730 + i))
add("common/hit", lambda: hit_marker(740))
add("common/headshot", lambda: headshot(741))
add("common/scope_in", lambda: scope(750, True))
add("common/scope_out", lambda: scope(751, False))
add("workbench/use", lambda: workbench(801))
add("common/craft_gun", lambda: craft_gun(802))
add("common/craft_ammo", lambda: craft_ammo(803))


def main():
    for path, fn in SOUNDS.items():
        y = fn()
        write_ogg(os.path.join(OUT, path + ".ogg"), y)
        print(f"{path:28s} {len(y) / SR:5.2f}s")


if __name__ == "__main__":
    main()
