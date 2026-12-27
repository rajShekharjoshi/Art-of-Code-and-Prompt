"""The score, timed to the formation: drone and dust shimmer, sparkle grains as particles land,
a heartbeat that quickens, then boom + conch + serpent hiss when the hoods flare, a temple pad,
bells on the light sweeps and soft hisses on the tongue flicks."""
import numpy as np

from . import sfx as S
from .scene import Timeline as T

SA = 69.3          # C#2: the drone's Sa


def hiss(dur, rng, lo=2200, hi=9500):
    t = S.tt(dur)
    n = S.band(rng.normal(0, 1, len(t)), lo, hi, 3)
    e = np.minimum(1, t / 0.06) * np.exp(-np.maximum(t - 0.15, 0) / (dur * 0.45))
    return n * e * 0.6


def boom(rng):
    dur = 4.0
    t = S.tt(dur)
    f = 38 + 60 * np.exp(-t / 0.12)
    s = np.sin(2 * np.pi * np.cumsum(f) / S.SR) * np.exp(-t / 1.1)
    s += S.low(rng.normal(0, 1, len(t)), 180) * np.exp(-t / 0.18) * 0.8
    return s * 0.9


def pad(dur, freqs, rng):
    t = S.tt(dur)
    s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.6, 0.0, 0.7):
            vib = 1 + 0.003 * np.sin(2 * np.pi * (4.8 + rng.uniform(-0.4, 0.4)) * t + rng.uniform(0, 6))
            ph = 2 * np.pi * (f + det) * np.cumsum(vib) / S.SR
            s += (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)) / len(freqs)
    return S.low(s, 2400) * 0.22


def score(path, t0=0.0, t1=None, flicks=None):
    t1 = T.DUR if t1 is None else t1
    rng = np.random.default_rng(31)
    m = S.Mix(T.DUR + 1.0)
    # --- drone: tanpura cycle Pa Sa Sa Sa + sub
    t = 0.3
    while t < T.DUR - 1:
        for k, f in enumerate((SA * 1.5, SA * 2, SA * 2, SA)):
            m.add(t + k * 0.62, S.pluck(f, 4.0, rng), 0.55, pan=(-0.3, 0.2, 0.3, -0.1)[k])
        t += 2.6
    tt = S.tt(T.DUR + 1)
    sub = np.sin(2 * np.pi * SA / 2 * tt) * 0.10 * np.clip(tt / 3, 0, 1) * np.clip((T.DUR - tt) / 2, 0, 1)
    m.add(0, sub, 1.0)
    # --- dust shimmer bed, swelling with the formation
    shim = S.noise_bed(T.DUR, rng, 5000, 12000, 0.5)
    shape = np.interp(S.tt(T.DUR), [0, 1.5, 6, 13.5, 14.3, 16, T.DUR], [0, 0.35, 0.6, 1.0, 0.2, 0.08, 0.05])
    m.add(0, shim * shape * 0.08, 1.0)
    # --- sparkle grains: tiny bells as particles land
    scale = [SA * 8 * 2 ** (n / 12) for n in (0, 3, 5, 7, 10, 12, 15, 17, 19)]
    for _ in range(260):
        tg = rng.uniform(2.0, T.FORM_END)
        f = scale[rng.integers(0, len(scale))]
        m.add(tg, S.bell(f, 0.9), rng.uniform(0.05, 0.13), pan=rng.uniform(-0.8, 0.8))
    # --- rising whoosh into the wake
    w = S.whoosh(3.5, rng)
    w = S.band(w, 300, 6000) * np.linspace(0.2, 1.4, len(w))
    m.add(T.WAKE - 3.4, w, 0.5)
    # --- heartbeat that quickens
    beats = [6.2, 7.6, 8.8, 9.9, 10.8, 11.6, 12.3, 12.9, 13.4, 13.8, 14.1]
    for b in beats:
        m.add(b, S.drum(rng), 0.55)
    # eyes open
    m.add(T.FORM_END, S.bell(SA * 16, 3.0), 0.35)
    # --- the awakening
    m.add(T.WAKE, boom(rng), 1.0)
    m.add(T.WAKE + 0.05, S.conch(SA * 3.37, 3.2), 0.85, pan=-0.15)
    m.add(T.WAKE + 0.15, S.conch(SA * 2.52, 3.0), 0.55, pan=0.2)
    m.add(T.WAKE + 0.02, hiss(2.2, rng), 0.55, pan=0.1)
    cym = S.band(rng.normal(0, 1, int(3.5 * S.SR)), 4000, 14000) * np.exp(-S.tt(3.5) / 1.1)
    m.add(T.WAKE, cym, 0.18)
    # --- temple pad after the wake
    chord = (SA * 2, SA * 3, SA * 4, SA * 2 * 2 ** (3 / 12) * 2, SA * 6)
    pd = pad(T.DUR - T.WAKE, chord, rng)
    pd *= np.clip(S.tt(len(pd) / S.SR) / 2.5, 0, 1) * np.clip((T.DUR - T.WAKE - S.tt(len(pd) / S.SR)) / 2.5, 0, 1)
    m.add(T.WAKE + 0.3, pd, 0.9)
    # bells on the light sweeps and the title
    for a, b in T.SWEEPS:
        m.add(a + 0.4, S.bell(SA * 12, 3.5), 0.28, pan=-0.4)
        m.add(a + 1.5, S.bell(SA * 18, 3.0), 0.18, pan=0.4)
    m.add(T.TITLE, S.bell(SA * 8, 4.5), 0.45)
    m.add(T.TITLE + 0.05, S.bell(SA * 12, 4.0), 0.25)
    # soft hisses on tongue flicks
    for gid, ts in (flicks or {}).items():
        for tf in ts:
            m.add(tf, hiss(0.55, rng, 3000, 9000), 0.10, pan=(gid - 4) / 4)
    out = m.master()
    i0, i1 = int(t0 * S.SR), int(t1 * S.SR)
    S.write(path, out[i0:i1])
    return out
