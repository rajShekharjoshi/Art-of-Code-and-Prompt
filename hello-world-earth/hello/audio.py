"""The soundtrack, synthesised and timed to the film: a deep space pad, a rising shimmer as the wave of hellos
crosses the planet, soft glassy ticks as hellos land, a whoosh into the dive, a chime for each arc that
carries a hello between continents, a warm swell as the sun rises, then keyboard clicks for "Hello, World."
and a last soft chord."""
import numpy as np

from . import sfx as S
from .film import ARCS, DUR, T_ARCS, T_DIVE, T_END, T_SUN, T_WAVE

SR = S.SR
ROOT = 55.0 * 2 ** (3 / 12)            # C2


def pad(dur, freqs, rng, bright=0.3):
    t = S.tt(dur)
    s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.12, 0.0, 0.13):
            ph = rng.uniform(0, 6.28)
            s += np.sin(2 * np.pi * (f + det) * t + ph)
            s += np.sin(2 * np.pi * 2 * (f + det) * t + ph) * bright * 0.5
    s /= len(freqs) * 3
    lfo = 0.75 + 0.25 * np.sin(2 * np.pi * 0.11 * t)
    return S.low(s, 1800) * lfo


def chime(f, dur=3.0):
    t = S.tt(dur)
    parts = ((1.0, 1.0, 1.6), (2.76, 0.35, 0.8), (5.4, 0.15, 0.4), (2.0, 0.25, 1.1))
    s = sum(np.sin(2 * np.pi * f * k * t) * a * np.exp(-t / d) for k, a, d in parts)
    return s * np.minimum(1, t / 0.003) * 0.4


def tick(rng, f):
    t = S.tt(0.12)
    return np.sin(2 * np.pi * f * t) * np.exp(-t / 0.018) * 0.25


def click(rng):
    t = S.tt(0.05)
    n = S.band(rng.normal(0, 1, len(t)), 1500, 7000) * np.exp(-t / 0.006)
    return (n + np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.01) * 0.5) * 0.5


def swell(dur, rng):
    t = S.tt(dur)
    x = t / dur
    n = S.band(rng.normal(0, 1, len(t)), 300, 4000)
    return n * x ** 2 * np.exp(-((x - 0.85) / 0.25) ** 2) * 0.4


def score(path, film=None):
    rng = np.random.default_rng(11)
    m = S.Mix(DUR + 1.0)
    C = ROOT
    # pads: Cmaj9 spread -> Am9 for the dive -> Fmaj7#11 for the arcs -> C for the sunrise
    chords = [(0.0, T_DIVE[0], (C, C * 1.5, C * 2, C * 2.52, C * 3, C * 4.49)),
              (T_DIVE[0], T_ARCS[0], (C * 0.84, C * 1.26, C * 1.68, C * 2, C * 2.52, C * 3.78)),
              (T_ARCS[0], T_SUN[0] + 1, (C * 1.335, C * 2, C * 2.67, C * 3.37, C * 4, C * 5.66)),
              (T_SUN[0] + 1, DUR + 1, (C, C * 1.5, C * 2, C * 2.52, C * 3, C * 4))]
    for a, b, fr in chords:
        d = b - a + 2.0
        s = pad(d, fr, rng, bright=0.25 + 0.2 * (a > T_SUN[0]))
        s *= S.env(d, 1.6, 2.0)
        m.add(max(a - 1.0, 0), s, 0.55)
    # sub drone
    t = S.tt(DUR + 1)
    m.add(0, np.sin(2 * np.pi * C / 2 * t) * 0.35 * np.minimum(1, t / 2) * np.minimum(1, (DUR + 1 - t) / 2), 0.6)
    # opening: a breath of noise, the storm of words
    m.add(0.0, S.noise_bed(2.0, rng, 600, 6000) * S.env(2.0, 0.6, 1.2), 0.5)
    # the wave: a rising shimmer and thousands of tiny ticks as hellos land
    d = T_WAVE[1] - T_WAVE[0]
    tw = S.tt(d)
    f = 400 * 2 ** (tw / d * 1.5)
    sh = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.08 + S.band(rng.normal(0, 1, len(tw)), 3000, 9000) * 0.12
    sh *= np.sin(np.pi * tw / d) ** 0.7
    m.add(T_WAVE[0], sh, 0.6, pan=np.sin(2 * np.pi * tw / d * 0.5) * 0.6)
    scale = np.array([1, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2]) * C * 16
    for k in range(260):
        tk = T_WAVE[0] + rng.uniform(0, d)
        m.add(tk, tick(rng, rng.choice(scale) * rng.choice([1, 2])), rng.uniform(0.15, 0.4), pan=rng.uniform(-0.8, 0.8))
    m.add(T_WAVE[0], chime(C * 8, 4.0), 0.7)
    # dive
    m.add(T_DIVE[0] - 0.6, S.whoosh(2.2, rng), 0.8)
    m.add(T_DIVE[0] + 1.2, chime(C * 6, 4.0), 0.5, pan=-0.3)
    m.add(T_DIVE[1] - 1.3, S.whoosh(1.8, rng) * 0.6, 0.6)
    # arcs: one chime per hello carried across the planet, on the pentatonic scale
    penta = np.array([1, 9 / 8, 5 / 4, 3 / 2, 5 / 3]) * C * 8
    for i in range(len(ARCS)):
        t0 = T_ARCS[0] + 0.15 + i * 0.52
        m.add(t0, chime(penta[i % 5] * (1 if i < 5 else 2), 2.5), 0.45, pan=((i % 3) - 1) * 0.5)
        m.add(t0 + 1.7, chime(penta[(i + 2) % 5] * 2, 1.6), 0.25, pan=((i % 3) - 1) * -0.5)
    # sunrise
    m.add(T_SUN[0] + 0.5, swell(3.5, rng), 0.9)
    m.add(T_SUN[0] + 3.4, chime(C * 4, 6.0), 0.7)
    m.add(T_SUN[0] + 3.4, chime(C * 6, 6.0), 0.5)
    # typing "Hello, World."
    for k in range(len("Hello, World.")):
        m.add(T_END + 0.2 + k * 0.11 + rng.uniform(-0.01, 0.01), click(rng), 0.7, pan=rng.uniform(-0.2, 0.2))
    m.add(T_END + 1.9, chime(C * 8, 4.0), 0.6)
    m.add(T_END + 1.9, chime(C * 12, 4.0), 0.35)
    tr = m.master()
    tt_ = np.arange(len(tr)) / SR
    tr *= np.clip((DUR - tt_) / 0.8, 0, 1)[:, None]
    S.write(path, tr[: int(DUR * SR)])
