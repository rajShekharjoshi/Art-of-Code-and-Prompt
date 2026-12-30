"""The soundtrack, synthesised and timed to the film: a soft pad while the words gather, rising shimmer
as the chambers build, a sweep as the coronary arteries trace in gold, the monitor's flat tone, then the
first heartbeat. From there a real lub-dub on every beat with a soft monitor blip on each R wave, a whoosh
into the heart and out, and a warm closing chord under the quote."""
import numpy as np

from . import sfx as S
from .film import DUR, T_BEAT, T_DIVE, T_FLAT, T_QUOTE
from .model import PERIOD

SR = S.SR
ROOT = 110.0 * 2 ** (-2 / 12)          # G2


def pad(dur, freqs, rng):
    t = S.tt(dur)
    s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.15, 0.0, 0.16):
            ph = rng.uniform(0, 6.28)
            s += np.sin(2 * np.pi * (f + det) * t + ph) + 0.25 * np.sin(2 * np.pi * 2 * (f + det) * t + ph)
    s /= len(freqs) * 3
    return S.low(s, 1500) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.1 * t))


def thump(f0, dur, rng, click=0.3):
    t = S.tt(dur)
    f = f0 * (1 + 0.8 * np.exp(-t / 0.02))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (dur * 0.35))
    n = S.low(rng.normal(0, 1, len(t)), 400) * np.exp(-t / 0.015) * click
    return (s + n) * np.minimum(1, t / 0.004)


def blip(f=1000, dur=0.12):
    t = S.tt(dur)
    return np.sin(2 * np.pi * f * t) * np.minimum(1, t / 0.005) * np.minimum(1, (dur - t) / 0.02) * 0.10


def chime(f, dur=3.0):
    t = S.tt(dur)
    s = sum(np.sin(2 * np.pi * f * k * t) * a * np.exp(-t / d) for k, a, d in ((1, 1, 1.4), (2.76, 0.3, 0.6), (2, 0.25, 0.9)))
    return s * np.minimum(1, t / 0.003) * 0.35


def score(path, film=None):
    rng = np.random.default_rng(3)
    m = S.Mix(DUR + 1.0)
    C = ROOT
    chords = [(0.0, T_BEAT, (C / 2, C, C * 1.19, C * 1.5, C * 1.78)),
              (T_BEAT, T_DIVE[1], (C / 2, C * 0.75, C, C * 1.26, C * 1.5)),
              (T_DIVE[1], T_QUOTE, (C * 0.84 / 2, C * 0.84, C * 1.26, C * 1.5, C * 1.68)),
              (T_QUOTE, DUR + 1, (C / 2, C, C * 1.26, C * 1.5, C * 2))]
    for a, b, fr in chords:
        d = b - a + 2.0
        g = 0.45 if a < T_BEAT else 0.35
        m.add(max(a - 1.0, 0), pad(d, fr, rng) * S.env(d, 1.5, 2.0), g)
    m.add(0.2, S.whoosh(1.8, rng), 0.5)
    # building: shimmer that rises with the chambers
    t = S.tt(6.5)
    f = 300 * 2 ** (t / 6.5 * 1.6)
    sh = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.05 + S.band(rng.normal(0, 1, len(t)), 3000, 9000) * 0.06
    m.add(1.0, sh * np.sin(np.pi * t / 6.5) ** 0.7, 0.6)
    for k in range(120):
        tk = rng.uniform(1.0, 8.6)
        tt = S.tt(0.1)
        m.add(tk, np.sin(2 * np.pi * rng.choice([C * 16, C * 20, C * 24, C * 32]) * tt) * np.exp(-tt / 0.02) * 0.2,
              rng.uniform(0.15, 0.35), pan=rng.uniform(-0.8, 0.8))
    # coronaries tracing in gold
    m.add(7.4, chime(C * 8, 3.0), 0.5)
    m.add(7.9, chime(C * 10, 3.0), 0.35)
    # the monitor: flat tone until the first beat
    t = S.tt(T_BEAT - T_FLAT)
    m.add(T_FLAT, np.sin(2 * np.pi * 1000 * t) * 0.045 * np.minimum(1, t / 0.3), 0.6)
    # heartbeats
    tb = T_BEAT
    first = True
    while tb < DUR - 0.2:
        g = 1.4 if first else 1.0
        m.add(tb + 0.14 * PERIOD, thump(48, 0.32, rng), 0.95 * g)            # lub
        m.add(tb + 0.42 * PERIOD, thump(62, 0.22, rng, 0.45), 0.65 * g)     # dub
        m.add(tb + 0.155 * PERIOD, blip(), 0.8)
        first = False
        tb += PERIOD
    m.add(T_BEAT + 0.1, chime(C * 4, 5.0), 0.6)
    # dive
    m.add(T_DIVE[0] - 0.4, S.whoosh(2.4, rng), 0.6)
    m.add(T_DIVE[1] - 1.8, S.whoosh(1.8, rng) * 0.7, 0.5)
    # quote
    for k, f in enumerate((C * 2, C * 2.52, C * 3, C * 4)):
        m.add(T_QUOTE + 0.2 + k * 0.12, chime(f, 5.0), 0.4)
    tr = m.master()
    tt = np.arange(len(tr)) / SR
    tr *= np.clip((DUR - tt) / 0.8, 0, 1)[:, None]
    S.write(path, tr[: int(DUR * SR)])
