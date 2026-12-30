"""The soundtrack, synthesised and timed to the film: a warm night pad with soft crickets, a rising pluck
arpeggio while the stems grow, small glassy chimes as each flower opens, a whoosh into the flower,
a breeze when the bush sways, a shimmer for the fragrance, and a closing chord under the quote."""
import numpy as np

from . import sfx as S
from .film import DUR, T_BLOOM, T_DIVE, T_QUOTE

SR = S.SR
ROOT = 110.0 * 2 ** (5 / 12)           # D3


def pad(dur, freqs, rng):
    t = S.tt(dur)
    s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.15, 0.0, 0.17):
            ph = rng.uniform(0, 6.28)
            s += np.sin(2 * np.pi * (f + det) * t + ph) + 0.25 * np.sin(2 * np.pi * 2 * (f + det) * t + ph)
    s /= len(freqs) * 3
    return S.low(s, 1600) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.09 * t))


def chime(f, dur=2.5):
    t = S.tt(dur)
    s = sum(np.sin(2 * np.pi * f * k * t) * a * np.exp(-t / d) for k, a, d in ((1, 1, 1.4), (2.76, 0.3, 0.6), (5.4, 0.12, 0.3), (2, 0.25, 0.9)))
    return s * np.minimum(1, t / 0.003) * 0.35


def cricket(rng):
    t = S.tt(0.35)
    f = rng.uniform(4200, 4800)
    pulses = (np.sin(2 * np.pi * 28 * t) > 0.2).astype(float) * np.exp(-t / 0.25)
    return np.sin(2 * np.pi * f * t) * pulses * 0.05


def score(path, film=None):
    rng = np.random.default_rng(9)
    m = S.Mix(DUR + 1.0)
    C = ROOT
    scale = np.array([1, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2, 9 / 4, 5 / 2, 3, 10 / 3])
    chords = [(0.0, 8.0, (C / 2, C * 0.75, C, C * 1.25, C * 1.5)),
              (8.0, T_DIVE[0], (C * 0.84 / 2, C * 0.84, C * 1.26, C * 1.5, C * 1.68)),
              (T_DIVE[0], T_DIVE[1], (C * 0.667, C, C * 1.33, C * 1.67, C * 2)),
              (T_DIVE[1], T_QUOTE, (C / 2, C * 0.75, C, C * 1.25, C * 1.5, C * 1.875)),
              (T_QUOTE, DUR + 1, (C / 2, C * 0.75, C, C * 1.25, C * 1.5, C * 2))]
    for a, b, fr in chords:
        d = b - a + 2.0
        m.add(max(a - 1.0, 0), pad(d, fr, rng) * S.env(d, 1.5, 2.0), 0.6)
    # night: crickets throughout, soft
    for k in range(90):
        m.add(rng.uniform(0, DUR - 0.5), cricket(rng), rng.uniform(0.3, 0.8), pan=rng.uniform(-0.9, 0.9))
    m.add(0, S.noise_bed(DUR + 1, rng, 200, 1500, 0.4) * 0.12, 0.6)
    # words falling into place
    m.add(0.2, S.whoosh(1.6, rng), 0.5)
    # growth: plucks climbing the scale
    for i, tk in enumerate(np.linspace(1.4, 8.6, 26)):
        f = C * 2 * scale[min(int(i / 26 * len(scale)) + rng.integers(0, 2), len(scale) - 1)]
        m.add(tk, S.pluck(f, 3.0, rng), 0.55, pan=rng.uniform(-0.5, 0.5))
    # blooms: one chime per opening flower
    p = film.plant if film is not None else None
    tbs = np.sort(p.ftb[p.fbloom]) if p is not None else np.linspace(*T_BLOOM, 40)
    for i, tb in enumerate(tbs):
        m.add(tb + 1.0, chime(C * 4 * scale[i % len(scale)] / 2, 2.2), 0.22, pan=rng.uniform(-0.7, 0.7))
    # dive into the flower and out again
    m.add(T_DIVE[0] - 0.4, S.whoosh(2.4, rng), 0.7)
    m.add(T_DIVE[0] + 2.0, chime(C * 4, 4.0), 0.6)
    m.add(T_DIVE[0] + 2.0, chime(C * 6, 4.0), 0.35)
    m.add(T_DIVE[1] - 1.8, S.whoosh(1.8, rng) * 0.7, 0.6)
    # breeze
    m.add(19.0, S.noise_bed(9.0, rng, 300, 2500, 0.8) * S.env(9.0, 2.0, 3.0) * 0.5, 0.8, pan=0.3)
    # fragrance shimmer
    t = S.tt(8.0)
    sh = S.band(rng.normal(0, 1, len(t)), 5000, 11000) * np.sin(np.pi * t / 8.0) ** 2 * 0.06
    m.add(20.0, sh, 0.7, pan=np.sin(2 * np.pi * t / 8.0) * 0.6)
    # quote: a gentle final chord
    for k, f in enumerate((C * 2, C * 2.5, C * 3, C * 4)):
        m.add(T_QUOTE + 0.2 + k * 0.12, chime(f, 5.0), 0.4)
    tr = m.master()
    tt = np.arange(len(tr)) / SR
    tr *= np.clip((DUR - tt) / 0.8, 0, 1)[:, None]
    S.write(path, tr[: int(DUR * SR)])
