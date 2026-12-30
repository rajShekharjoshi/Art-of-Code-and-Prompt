"""The soundtrack, synthesised and timed to the film: soft rain at the window under a warm pad, ticks as the
words settle, a porcelain clink as the cup meets the saucer, the pour (a gurgle that rises in pitch as the
cup fills), a soft hiss of steam, two chimes for 'cha' and 'te', and a closing chord."""
import numpy as np

from . import sfx as S
from .film import DUR, T_DIVE, T_QUOTE, T_SPLIT
from .model import T_CUP, T_POUR

SR = S.SR
ROOT = 110.0 * 2 ** (3 / 12)            # C3


def pad(dur, freqs, rng):
    t = S.tt(dur)
    s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.15, 0.0, 0.16):
            ph = rng.uniform(0, 6.28)
            s += np.sin(2 * np.pi * (f + det) * t + ph) + 0.2 * np.sin(2 * np.pi * 2 * (f + det) * t + ph)
    s /= len(freqs) * 3
    return S.low(s, 1400) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.08 * t))


def chime(f, dur=3.0):
    t = S.tt(dur)
    s = sum(np.sin(2 * np.pi * f * k * t) * a * np.exp(-t / d) for k, a, d in ((1, 1, 1.4), (2.76, 0.3, 0.6), (2, 0.25, 0.9)))
    return s * np.minimum(1, t / 0.003) * 0.35


def clink(rng):
    t = S.tt(1.2)
    s = sum(np.sin(2 * np.pi * f * t) * a * np.exp(-t / d) for f, a, d in ((2350, 1, 0.25), (3720, 0.6, 0.15), (5410, 0.4, 0.08), (1180, 0.3, 0.3)))
    return s * np.minimum(1, t / 0.001) * 0.3


def rain(dur, rng):
    t = S.tt(dur)
    n = S.band(rng.normal(0, 1, len(t)), 800, 7000) * 0.05
    drops = np.zeros(len(t))
    idx = rng.integers(0, len(t), int(dur * 40))
    drops[idx] = rng.uniform(0.2, 1, len(idx))
    drops = S.band(drops, 2000, 9000) * 0.4
    return n + drops


def pour(dur, rng):
    t = S.tt(dur)
    x = t / dur
    n = rng.normal(0, 1, len(t))
    s = np.zeros(len(t))
    # a gurgle: a resonant band whose centre rises as the cup fills
    for lo in (300, 500, 800):
        s += S.band(n, lo * (1 + 1.3 * x[len(t) // 2]), lo * 2.2 * (1 + 1.3 * x[len(t) // 2]))
    bub = 0.6 + 0.4 * np.sin(2 * np.pi * (18 + 10 * x) * t) ** 2
    env = np.minimum(1, t / 0.15) * np.minimum(1, (dur - t) / 0.4)
    return s * bub * env * 0.25


def score(path, film=None):
    rng = np.random.default_rng(4)
    m = S.Mix(DUR + 1.0)
    C = ROOT
    m.add(0, rain(DUR + 1, rng) * S.env(DUR + 1, 2.0, 2.0), 0.7)
    chords = [(0.0, T_POUR[0], (C / 2, C, C * 1.26, C * 1.5, C * 1.89)),
              (T_POUR[0], T_DIVE[1], (C * 0.89 / 2, C * 0.89, C * 1.12, C * 1.33, C * 1.68)),
              (T_DIVE[1], T_QUOTE, (C * 0.75 / 2, C * 0.75, C, C * 1.26, C * 1.5)),
              (T_QUOTE, DUR + 1, (C / 2, C, C * 1.26, C * 1.5, C * 2))]
    for a, b, fr in chords:
        d = b - a + 2.0
        m.add(max(a - 1.0, 0), pad(d, fr, rng) * S.env(d, 1.5, 2.0), 0.4)
    # a slow plucked melody, like someone playing in the next room
    scale = np.array([1, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2, 9 / 4, 5 / 2])
    melody = [0, 2, 4, 3, 2, 4, 5, 4, 2, 1, 2, 0, 3, 4, 5, 7, 5, 4, 2, 3, 2, 0]
    for i, k in enumerate(melody):
        m.add(1.0 + i * 1.4, S.pluck(C * 2 * scale[k], 3.0, rng), 0.45, pan=rng.uniform(-0.3, 0.3))
    m.add(0.2, S.whoosh(1.8, rng), 0.4)
    for k in range(110):
        tt = S.tt(0.08)
        m.add(rng.uniform(1.0, 7.0), np.sin(2 * np.pi * rng.choice([C * 16, C * 20, C * 24]) * tt) * np.exp(-tt / 0.015) * 0.15,
              rng.uniform(0.15, 0.3), pan=rng.uniform(-0.8, 0.8))
    m.add(T_CUP + 0.2, clink(rng), 0.6)
    m.add(T_CUP + 3.6, clink(rng), 0.35)
    m.add(T_POUR[0], pour(T_POUR[1] - T_POUR[0], rng), 1.0)
    # steam hiss
    d = DUR - T_POUR[1]
    m.add(T_POUR[1] - 0.5, S.band(rng.normal(0, 1, int(d * SR)), 4000, 10000) * 0.02 * S.env(d, 2.0, 1.0), 0.6)
    m.add(T_DIVE[0] - 0.4, S.whoosh(2.4, rng), 0.5)
    m.add(T_DIVE[1] - 1.8, S.whoosh(1.8, rng) * 0.7, 0.4)
    # cha and te
    m.add(T_SPLIT[0] + 0.4, chime(C * 4, 3.0), 0.6, pan=-0.4)
    m.add(T_SPLIT[0] + 1.2, chime(C * 6, 3.0), 0.6, pan=0.4)
    for k, f in enumerate((C * 2, C * 2.52, C * 3, C * 4)):
        m.add(T_QUOTE + 0.2 + k * 0.12, chime(f, 5.0), 0.4)
    tr = m.master()
    t = np.arange(len(tr)) / SR
    tr *= np.clip((DUR - t) / 0.8, 0, 1)[:, None]
    S.write(path, tr[: int(DUR * SR)])
