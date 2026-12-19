"""Small geometry helpers: easing, Catmull-Rom curves with arc-length sampling, rotation, projection."""
import numpy as np

TAU = 2.0 * np.pi
CAM = 5.0                      # camera distance for the gentle perspective


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ease_io(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x < 0.5, 4 * x ** 3, 1 - (-2 * x + 2) ** 3 / 2)


def wrap(a):
    return (a + np.pi) % TAU - np.pi


class Curve:
    """A 2D Catmull-Rom curve through control points, sampled by arc length u in [0, 1]."""

    def __init__(self, ctrl, dense=2400):
        P = np.asarray(ctrl, float)
        P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
        segs = len(P) - 3
        s = np.linspace(0, segs, dense, endpoint=False)
        s = np.append(s, segs - 1e-9)
        i = np.floor(s).astype(int)
        t = (s - i)[:, None]
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        pts = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2
                     + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
        seg = np.hypot(*np.diff(pts, axis=0).T)
        L = np.concatenate([[0], np.cumsum(seg)])
        self.length = L[-1]
        self._u = L / L[-1]
        self._p = pts

    def at(self, u):
        u = np.asarray(u, float)
        x = np.interp(u, self._u, self._p[:, 0])
        y = np.interp(u, self._u, self._p[:, 1])
        e = 1e-3
        dx = np.interp(np.clip(u + e, 0, 1), self._u, self._p[:, 0]) - np.interp(np.clip(u - e, 0, 1), self._u, self._p[:, 0])
        dy = np.interp(np.clip(u + e, 0, 1), self._u, self._p[:, 1]) - np.interp(np.clip(u - e, 0, 1), self._u, self._p[:, 1])
        n = np.hypot(dx, dy) + 1e-12
        return np.stack([x, y], 1), np.stack([dx / n, dy / n], 1)


def leaf(s, peak=0.36, sharp=0.9):
    """0 at both ends, 1 at `peak`: the outline of a spear blade."""
    s = np.clip(s, 0, 1)
    a = peak / (1 - peak) * sharp
    f = s ** a * (1 - s) ** sharp
    m = peak ** a * (1 - peak) ** sharp
    return f / m


def rot_y(x, y, z, a):
    c, s = np.cos(a), np.sin(a)
    return x * c + z * s, y, -x * s + z * c


def rot_x(x, y, z, a):
    c, s = np.cos(a), np.sin(a)
    return x, y * c - z * s, y * s + z * c


class View:
    """Model -> world transform for one frame: yaw (turn), tilt, zoom, offset, perspective."""

    def __init__(self, yaw=0.0, tilt=0.0, zoom=1.0, off=(0.0, 0.0)):
        self.yaw, self.tilt, self.zoom, self.off = yaw, tilt, zoom, off

    def rotate(self, x, y, z):
        x, y, z = rot_y(x, y, z, self.yaw)
        return rot_x(x, y, z, self.tilt)

    def project(self, x, y, z):
        """Model coordinates -> 2D world (N, 2) and view-space z."""
        x, y, z = self.rotate(x, y, z)
        f = CAM / (CAM - z) * self.zoom
        return np.stack([x * f + self.off[0], y * f + self.off[1]], 1), z
