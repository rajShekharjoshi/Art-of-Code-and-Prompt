"""The soundtrack, synthesised and timed to the film: CRT hum, typing and alarms; a space drone, lightning
and the planetary impact; clock ticks, midnight bells and the iris grinding open; the roar of the portal;
glass cracking across the sky, falling shards, the power dying, distant sirens and the title hit.
Every sound is generated from maths, so the score is original and free to use."""
import numpy as np

from . import sfx as S
from .city import City
from .clock import Clock
from .film import START, TOTAL
from .worlds import Worlds

SR = S.SR


def saw(f, dur):
    t = S.tt(dur)
    ph = np.cumsum(np.broadcast_to(f, t.shape)) / SR
    return (ph % 1.0) * 2 - 1


def braam(dur, rng, f=41.2):
    """A cinematic low brass hit: detuned saws through a closing low-pass, with sub."""
    t = S.tt(dur)
    s = np.zeros_like(t)
    for det in (-0.35, 0, 0.4, 12.02, 12.4):
        ff = f * 2 ** (det / 12) if det > 1 else f + det
        s += saw(ff, dur)
    s = S.low(s, 900, 2) * 0.35 + S.low(s, 200, 2) * 0.6
    s += np.sin(2 * np.pi * f / 2 * t) * 0.7
    e = np.minimum(1, t / 0.04) * np.exp(-t / (dur * 0.45))
    return np.tanh(s * e * 1.6) * 0.8


def impact(rng, dur=5.0, f0=55):
    t = S.tt(dur)
    f = 28 + f0 * np.exp(-t / 0.15)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 1.6)
    s += S.low(rng.normal(0, 1, len(t)), 300) * np.exp(-t / 0.25) * 1.2
    s += S.band(rng.normal(0, 1, len(t)), 800, 7000) * np.exp(-t / 0.08) * 0.8
    rumble = S.low(rng.normal(0, 1, len(t)), 90) * np.exp(-t / 2.2) * 2.0
    return np.tanh((s + rumble) * 1.2) * 0.9


def tick(rng, heavy=False):
    dur = 0.35
    t = S.tt(dur)
    click = S.band(rng.normal(0, 1, len(t)), 1800, 9000) * np.exp(-t / 0.006)
    body = np.sin(2 * np.pi * (1100 if not heavy else 700) * t) * np.exp(-t / 0.03) * 0.4
    thump = np.sin(2 * np.pi * (90 if heavy else 140) * t) * np.exp(-t / 0.07) * (1.0 if heavy else 0.4)
    return click * 0.9 + body + thump


def church_bell(f=98.0, dur=6.0):
    t = S.tt(dur)
    parts = ((0.5, 0.8, 4.0), (1.0, 1.0, 3.0), (1.19, 0.5, 2.2), (1.5, 0.35, 1.8), (2.0, 0.4, 1.5),
             (2.52, 0.25, 1.0), (3.0, 0.15, 0.8), (4.07, 0.1, 0.5))
    s = sum(np.sin(2 * np.pi * f * k * t + k) * a * np.exp(-t / d) for k, a, d in parts)
    strike = np.exp(-t / 0.01) * np.sin(2 * np.pi * f * 7.1 * t) * 0.5
    return (s + strike) * np.minimum(1, t / 0.003) * 0.35


def glass_crack(rng, dur=2.5):
    t = S.tt(dur)
    n = len(t)
    pops = (rng.random(n) < np.interp(t, [0, 0.3, dur], [800, 200, 5]) / SR) * rng.uniform(0.3, 1, n)
    k = np.exp(-S.tt(0.012) / 0.002)
    s = np.convolve(pops, k, "same")
    s = S.band(s * 3 + rng.normal(0, 1, n) * np.exp(-t / 0.15) * 0.3, 1500, 14000)
    groan = np.sin(2 * np.pi * np.cumsum(220 - 120 * t / dur) / SR) * np.exp(-t / 0.8) * 0.15
    return s + groan


def tinkle(rng, dur=1.2):
    t = S.tt(dur)
    s = np.zeros_like(t)
    for _ in range(rng.integers(4, 9)):
        t0 = rng.uniform(0, dur * 0.6)
        f = rng.uniform(2500, 7000)
        m = t > t0
        tt = t[m] - t0
        s[m] += np.sin(2 * np.pi * f * tt) * np.exp(-tt / rng.uniform(0.05, 0.25)) * rng.uniform(0.2, 0.6)
    return s


def siren(dur, f0=620, f1=1080, rate=0.22):
    t = S.tt(dur)
    f = f0 + (f1 - f0) * (0.5 - 0.5 * np.cos(2 * np.pi * rate * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) + 0.3 * np.sin(2 * ph)
    return S.band(s, 500, 2500) * S.env(dur, 1.5, 1.5) * 0.25


def score(path, t0=0.0, t1=None):
    t1 = TOTAL if t1 is None else t1
    rng = np.random.default_rng(13)
    m = S.Mix(TOTAL + 1.0)
    # ---------------- terminal
    T0 = START["terminal"]
    m.add(T0, impact(rng, 0.8, 120) * 0.4, 0.5)                          # power-on thunk
    tt = S.tt(8.4)
    hum = (np.sin(2 * np.pi * 50 * tt) * 0.5 + np.sin(2 * np.pi * 100 * tt) * 0.3 + np.sin(2 * np.pi * 7800 * tt) * 0.02)
    m.add(T0, hum * S.env(8.4, 0.3, 0.6) * 0.10, 1.0)
    for a, b, rate in ((0.35, 0.9, 26), (1.05, 2.3, 24), (6.4, 7.2, 20)):
        n = int((b - a) * rate)
        for k in range(n):
            m.add(T0 + a + k / rate + rng.uniform(0, 0.01), tick(rng) * 0.25, 0.35, pan=rng.uniform(-0.3, 0.3))
    for tb in (1.5, 1.9, 2.6, 2.8, 3.0, 3.25):
        m.add(T0 + tb, np.sin(2 * np.pi * 1320 * S.tt(0.08)) * S.env(0.08, 0.002, 0.03) * 0.3, 0.5)
    for k in range(9):                                                   # alarm: two-tone
        f = 880 if k % 2 == 0 else 660
        m.add(T0 + 4.4 + k * 0.33, saw(f, 0.3) * S.env(0.3, 0.01, 0.05) * 0.12, 0.6)
    for k in range(10):
        m.add(T0 + 6.6 + k * 0.1, S.band(rng.normal(0, 1, int(0.08 * SR)), 300, 6000) * 0.4, 0.5, pan=rng.uniform(-0.8, 0.8))
    zap = np.sin(2 * np.pi * np.cumsum(np.linspace(4000, 60, int(0.5 * SR))) / SR) * np.exp(-S.tt(0.5) / 0.2)
    m.add(T0 + 7.55, zap * 0.35, 0.8)
    # ---------------- worlds
    W0 = START["worlds"]
    drone = S.low(saw(36.7, Worlds.DUR) + saw(36.9, Worlds.DUR) + saw(55.0, Worlds.DUR) * 0.6, 260)
    drone *= np.interp(S.tt(Worlds.DUR), [0, 1.5, Worlds.T_IMP, Worlds.T_IMP + 0.1, Worlds.DUR], [0, 0.6, 1.0, 0.3, 0.4])
    m.add(W0, drone * 0.22, 1.0)
    riser = S.band(rng.normal(0, 1, int(Worlds.T_IMP * SR)), 200, 4000) * np.linspace(0, 1, int(Worlds.T_IMP * SR)) ** 3
    m.add(W0, riser * 0.25, 1.0)
    for k in range(14):                                                  # lightning crackles
        tl = W0 + Worlds.T_IMP - 1.3 + rng.uniform(0, 1.5)
        m.add(tl, glass_crack(rng, 0.4) * 0.5, 0.5, pan=rng.uniform(-0.5, 0.5))
    m.add(W0 + Worlds.T_IMP, impact(rng, 6.0, 70), 1.0)
    m.add(W0 + Worlds.T_IMP, braam(4.0, rng, 36.7), 0.8)
    m.add(W0 + Worlds.T_IMP + 0.2, S.fire(3.5, rng) * 0.5, 0.4)
    wr = S.band(rng.normal(0, 1, int(1.2 * SR)), 1000, 9000) * np.linspace(0, 1, int(1.2 * SR)) ** 2
    m.add(W0 + Worlds.DUR - 1.2, wr * 0.35, 1.0)
    # ---------------- clock
    C0 = START["clock"]
    for k in range(5):
        m.add(C0 + k + 0.02, tick(rng, heavy=True), 0.9)
    for b in Clock.BELLS:
        m.add(C0 + b, church_bell(73.4, 6.0), 1.0)
        m.add(C0 + b, glass_crack(rng, 1.5) * 0.6, 0.5)
        m.add(C0 + b, impact(rng, 2.5, 40) * 0.5, 0.5)
    i0, i1 = Clock.IRIS
    grind = S.band(rng.normal(0, 1, int((i1 - i0 + 0.5) * SR)), 120, 1500) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * S.tt(i1 - i0 + 0.5)))
    m.add(C0 + i0, grind * S.env(i1 - i0 + 0.5, 0.3, 0.5) * 0.35, 0.8)
    m.add(C0 + i0 + 0.5, S.whoosh(3.0, rng) * 1.2, 0.8)
    # ---------------- portal
    P0 = START["portal"]
    dur = 6.6
    roar = S.band(rng.normal(0, 1, int(dur * SR)), 80, 2500)
    roar *= np.interp(S.tt(dur), [0, 0.5, dur - 1.0, dur], [0.4, 0.8, 1.0, 1.4])
    m.add(P0 - 0.5, roar * 0.30, 1.0)
    for k in range(9):
        m.add(P0 + 0.3 + k * 0.62, S.whoosh(0.7, rng) * 1.1, 0.6, pan=(-0.7 if k % 2 else 0.7))
    pulse = np.sin(2 * np.pi * 45 * S.tt(dur)) * (0.5 + 0.5 * np.sin(2 * np.pi * 2.0 * S.tt(dur))) * 0.3
    m.add(P0, pulse, 1.0)
    # ---------------- city
    Y0 = START["city"]
    city_bed = S.low(rng.normal(0, 1, int(City.DUR * SR)), 400) * 0.5 + S.band(rng.normal(0, 1, int(City.DUR * SR)), 300, 1200) * 0.1
    city_bed *= np.interp(S.tt(City.DUR), [0, 1, 6, 8.5, City.DUR], [0.3, 0.6, 0.6, 0.2, 0.1])
    m.add(Y0, city_bed * 0.4, 1.0)
    m.add(Y0, impact(rng, 4.0, 50) * 0.6, 0.6)                          # arrival
    m.add(Y0 + City.T_CRACK, glass_crack(rng, 3.0) * 1.2, 1.0)
    m.add(Y0 + City.T_CRACK, impact(rng, 5.0, 45), 0.9)
    for k in range(24):
        m.add(Y0 + City.T_FALL + rng.uniform(0, 3.5), tinkle(rng) * 0.6, 0.5, pan=rng.uniform(-0.9, 0.9))
    for k in range(6):
        m.add(Y0 + City.T_FALL + 1.0 + rng.uniform(0, 3.0), impact(rng, 2.0, 30) * 0.25, 0.4, pan=rng.uniform(-0.6, 0.6))
    pd = np.sin(2 * np.pi * np.cumsum(np.linspace(120, 25, int(2.5 * SR))) / SR) * np.exp(-S.tt(2.5) / 1.2)
    m.add(Y0 + 6.0, pd * 0.35, 0.8)                                      # the power dies
    m.add(Y0 + 6.8, siren(5.0), 0.6, pan=-0.6)
    m.add(Y0 + 7.4, siren(4.4, 560, 980, 0.18), 0.4, pan=0.7)
    for lt in (6.6, 7.4, 9.3, 10.6):
        m.add(Y0 + lt, impact(rng, 2.5, 35) * 0.35, 0.5)
    m.add(Y0 + City.T_TITLE, braam(4.5, rng, 41.2), 1.0)
    m.add(Y0 + City.T_TITLE, impact(rng, 4.0, 60) * 0.7, 0.8)
    m.add(Y0 + City.T_TITLE + 0.02, church_bell(55.0, 5.0) * 0.8, 0.6)
    out = m.master()
    i0, i1 = int(t0 * SR), int(t1 * SR)
    S.write(path, out[i0:i1])
    return out
