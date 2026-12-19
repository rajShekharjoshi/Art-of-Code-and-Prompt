"""Vectorised 3D value noise and fBm (numpy), for planet surfaces."""
import numpy as np


def _hash(ix, iy, iz):
    n = ix * 127.1 + iy * 311.7 + iz * 74.7
    return np.modf(np.sin(n) * 43758.5453)[0] % 1.0


def vnoise(p):
    """p: (N, 3) -> (N,) in [0, 1]."""
    i = np.floor(p)
    f = p - i
    u = f * f * (3 - 2 * f)
    ix, iy, iz = i[:, 0], i[:, 1], i[:, 2]
    c = lambda dx, dy, dz: _hash(ix + dx, iy + dy, iz + dz)
    x00 = c(0, 0, 0) * (1 - u[:, 0]) + c(1, 0, 0) * u[:, 0]
    x10 = c(0, 1, 0) * (1 - u[:, 0]) + c(1, 1, 0) * u[:, 0]
    x01 = c(0, 0, 1) * (1 - u[:, 0]) + c(1, 0, 1) * u[:, 0]
    x11 = c(0, 1, 1) * (1 - u[:, 0]) + c(1, 1, 1) * u[:, 0]
    y0 = x00 * (1 - u[:, 1]) + x10 * u[:, 1]
    y1 = x01 * (1 - u[:, 1]) + x11 * u[:, 1]
    return y0 * (1 - u[:, 2]) + y1 * u[:, 2]


def fbm(p, octaves=4):
    s, a, tot = 0.0, 0.5, 0.0
    for _ in range(octaves):
        s = s + a * vnoise(p)
        tot += a
        p = p * 2.03 + 17.1
        a *= 0.5
    return s / tot
