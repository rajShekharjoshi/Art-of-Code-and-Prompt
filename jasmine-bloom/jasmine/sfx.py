"""Synthesised instruments (tanpura pluck, conch, bells, drum, noise). Everything is generated from maths,
so the soundtrack is original and free to use."""
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100


class Mix:
    def __init__(self, duration, seed=7):
        self.n = int(duration * SR)
        self.L = np.zeros(self.n, np.float32)
        self.R = np.zeros(self.n, np.float32)
        self.rng = np.random.default_rng(seed)

    def add(self, t0, sig, gain=1.0, pan=0.0):
        i = int(t0 * SR)
        if i >= self.n or i + len(sig) <= 0:
            return
        j0 = max(0, -i)
        sig = sig[j0:]
        i = max(i, 0)
        m = min(len(sig), self.n - i)
        pan = np.asarray(pan, np.float32)
        if pan.ndim:
            pan = pan[j0:j0 + m]
        self.L[i:i + m] += sig[:m] * gain * np.sqrt(0.5 * (1 - pan))
        self.R[i:i + m] += sig[:m] * gain * np.sqrt(0.5 * (1 + pan))

    def duck(self, t0, t1, t2, t3, floor=0.0):
        """Volume envelope: full until t0, down to floor by t1, back up from t2 to t3."""
        t = np.arange(self.n) / SR
        g = np.ones(self.n, np.float32)
        g = np.where(t > t0, np.interp(t, [t0, t1, t2, t3], [1, floor, floor, 1]), g)
        self.L *= g; self.R *= g

    def master(self):
        st = np.stack([self.L, self.R], 1)
        st = np.tanh(st * 1.3) / 1.3
        peak = np.abs(st).max() + 1e-9
        return st / peak * 0.89


def tt(dur):
    return np.arange(int(dur * SR)) / SR


def band(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def low(x, hi, order=2):
    return sosfilt(butter(order, hi, "lowpass", fs=SR, output="sos"), x)


def env(dur, a=0.01, r=0.3):
    t = tt(dur)
    e = np.minimum(1, t / max(a, 1e-4)) * np.minimum(1, (dur - t) / max(r, 1e-4))
    return np.clip(e, 0, 1)


# ---------------------------------------------------------------- instruments
def pluck(f, dur=4.6, rng=None):
    t = tt(dur)
    s = np.zeros_like(t)
    for n in range(1, 17):
        decay = np.exp(-t / (2.6 / (1 + 0.07 * n)))
        jawari = 1 + (0.7 * np.sin(2 * np.pi * 0.45 * t + n) if n >= 4 else 0)
        det = (rng.uniform(-0.25, 0.25) if rng is not None else 0)
        s += np.sin(2 * np.pi * (f * n + det) * t) * decay * jawari / n ** 0.85
    return s * np.minimum(1, t / 0.008) * 0.12


def conch(f0, dur, distort=False):
    t = tt(dur)
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t)
    s = sum(np.sin(2 * np.pi * f0 * n * vib * t) * a for n, a in ((1, 1), (2, 0.55), (3, 0.35), (4, 0.18), (5, 0.12), (6, 0.06)))
    e = np.minimum(1, t / 0.35) * np.minimum(1, (dur - t) / 0.7)
    s = s * np.clip(e, 0, 1)
    if distort:
        s = np.tanh(s * 3.0) * 0.6
    return s * 0.3


def buzz(dur, rng, f=205):
    t = tt(dur)
    fm = f + 9 * np.sin(2 * np.pi * 6.5 * t) + 5 * np.sin(2 * np.pi * 1.3 * t)
    ph = 2 * np.pi * np.cumsum(fm) / SR
    s = ((ph / (2 * np.pi)) % 1.0) * 2 - 1
    s = band(s, 250, 2600)
    return s * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * t)) * env(dur, 0.15, 0.3)


def leaves(rng):
    dur = 0.12
    n = rng.normal(0, 1, int(dur * SR))
    crack = (rng.random(len(n)) < 0.004) * rng.normal(0, 4, len(n))
    s = band(n * np.exp(-tt(dur) / 0.03) + crack * np.exp(-tt(dur) / 0.06), 700, 6000)
    return s * 0.5


def bell(f, dur=2.2):
    t = tt(dur)
    return sum(np.sin(2 * np.pi * f * k * t) * a * np.exp(-t / (d)) for k, a, d in ((1, 1, 1.4), (2.76, 0.45, 0.6), (5.4, 0.25, 0.3))) * 0.25


def drum(rng):
    dur = 0.9
    t = tt(dur)
    f = 48 + 50 * np.exp(-t / 0.08)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.32)
    s += low(rng.normal(0, 1, len(t)), 220) * np.exp(-t / 0.05) * 0.6
    return s


def trumpet(rng, dur=1.5):
    t = tt(dur)
    f = np.interp(t, [0, 0.25, 0.7, 1.5], [320, 560, 520, 420]) * (1 + 0.012 * np.sin(2 * np.pi * 7 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = sum(np.sin(ph * n) / n for n in range(1, 9))
    s = s + rng.normal(0, 0.35, len(t))
    s = band(s, 280, 3200)
    return s * env(dur, 0.08, 0.35) * 0.5


def noise_bed(dur, rng, lo, hi, mod=0.3):
    t = tt(dur)
    s = band(rng.normal(0, 1, len(t)), lo, hi)
    return s * (1 - mod + mod * np.sin(2 * np.pi * 0.35 * t) ** 2)


def fire(dur, rng):
    t = tt(dur)
    roar = low(np.cumsum(rng.normal(0, 1, len(t))) * 0.02, 420)
    roar = roar - low(roar, 40)
    roar /= np.abs(roar).max() + 1e-9
    crack = (rng.random(len(t)) < 30 / SR) * rng.uniform(0.3, 1, len(t))
    crack = band(np.convolve(crack, np.exp(-tt(0.02) / 0.004), "same") + 0 * t, 1800, 9000) * 6
    return roar * 0.8 + crack * 0.35


def whoosh(dur, rng):
    t = tt(dur)
    s = rng.normal(0, 1, len(t))
    s = band(s, 400, 3500) * np.sin(np.pi * t / dur) ** 2
    return s * 0.5


def write(path, track):
    pcm = (np.clip(track, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
