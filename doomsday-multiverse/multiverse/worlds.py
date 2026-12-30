"""Scene 2: two Earths from neighbouring realities collide.

Technique: per-pixel ray tracing in C (planets.c) for the planets, atmospheres and sky; in Python, an
ejecta particle system (debris sheet, glowing rock, shockwave ring) splatted with a depth test against the
ray-traced planets, lightning arcs between the atmospheres, lens flare, bloom and camera shake.
"""
import ctypes as C

import cv2
import numpy as np

from .common import FPS, H, W, bloom_lin, chroma, farr, grain, lib, look_at, seg, to8, unit, vignette

F = C.c_float


class PP(C.Structure):
    _fields_ = [("W", C.c_int), ("H", C.c_int), ("cam", F * 12), ("f", F), ("t", F), ("sun", F * 3),
                ("pc", F * 6), ("pr", F * 2), ("rot", F * 18), ("cdir", F * 6), ("cang", F * 2),
                ("cglow", F * 2), ("heat", F * 2), ("cloud_t", F)]


def rot_y(a, tilt=0.4):
    ca, sa = np.cos(a), np.sin(a)
    Ry = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
    ct, st = np.cos(tilt), np.sin(tilt)
    Rz = np.array([[ct, -st, 0], [st, ct, 0], [0, 0, 1]])
    return Ry @ Rz           # world->local is the transpose of local->world; we pass rows of this


class Worlds:
    DUR = 10.4
    T_IMP = 6.5

    def __init__(self, w=W, h=H, seed=2):
        self.w, self.h = w, h
        self.s = w / 1080
        self.lib = lib("planets")
        self.lib.render.argtypes = [C.POINTER(PP), C.c_void_p, C.c_void_p]
        self.out = np.zeros((h, w, 3), np.float32)
        self.depth = np.zeros((h, w), np.float32)
        self.R0, self.R1 = 1.0, 0.92
        self.c0 = np.array([0.0, -1.02, 0.0])
        self.c1_end = self._contact_pos()
        self.c1_start = np.array([1.55, 3.4, -2.6])
        self._debris(seed)

    def _contact_pos(self):
        axis = unit([0.42, 1.0, -0.28])
        return self.c0 + axis * (self.R0 + self.R1 - 0.03)

    def c1(self, t):
        u = np.clip(t / self.T_IMP, 0, 1)
        e = u ** 2.4
        p = self.c1_start + (self.c1_end - self.c1_start) * e
        if t > self.T_IMP:
            k = 1 - np.exp(-(t - self.T_IMP) * 1.6)
            p = self.c1_end + unit(self.c0 - self.c1_end) * 0.07 * k
        return p

    def camera(self, t):
        push = seg(t, 0, self.DUR)
        pos = np.array([0.25 - 0.35 * push, 0.35 + 0.1 * push, 5.6 - 0.9 * push])
        tgt = np.array([0.1, 0.05 + 0.05 * push, 0.0])
        if t > self.T_IMP:
            e = np.exp(-(t - self.T_IMP) * 2.2) * 0.05 + 0.006
            pos = pos + np.array([np.sin(t * 57) * e, np.sin(t * 43 + 1) * e, 0])
        pos, r, u, f = look_at(pos, tgt, roll=-0.05 + 0.04 * push)
        return pos, r, u, f, 2350.0 * self.s

    def contact(self, t):
        c1 = self.c1(t)
        a = unit(c1 - self.c0)
        return self.c0 + a * self.R0, a

    # ------------------------------------------------------------ debris
    def _debris(self, seed):
        rng = np.random.default_rng(seed)
        n = 220000
        cp, a = self.contact(self.T_IMP)
        # a sheet of ejecta squeezed out sideways from the contact plane
        b1 = unit(np.cross(a, [0, 0, 1]))
        b2 = np.cross(a, b1)
        ang = rng.uniform(0, 2 * np.pi, n)
        radial = np.cos(ang)[:, None] * b1 + np.sin(ang)[:, None] * b2
        up = rng.normal(0, 0.22, n)[:, None] * a
        sp = rng.gamma(2.0, 0.28, n) * (0.6 + 0.4 * rng.random(n))
        self.dv = (radial + up) * sp[:, None]
        self.dp = cp + rng.normal(0, 0.03, (n, 3))
        self.dt0 = self.T_IMP + rng.exponential(0.6, n)
        self.dheat = rng.uniform(0.6, 1.6, n)
        self.dsize = rng.choice([0.7, 1.0, 1.4, 2.0], n, p=[0.45, 0.3, 0.17, 0.08])
        self.rock = rng.random(n) < 0.25
        # the shockwave ring
        m = 50000
        ang = rng.uniform(0, 2 * np.pi, m)
        self.ring_dir = np.cos(ang)[:, None] * b1 + np.sin(ang)[:, None] * b2
        self.ring_j = rng.normal(0, 0.006, (m, 3))
        self.ring_c, self.ring_a = cp, a
        self.ring_b = rng.uniform(0.4, 1.0, m)

    def _project(self, P, cam):
        pos, r, u, f, fl = cam
        q = P - pos
        z = q @ f
        ok = z > 0.05
        zz = np.where(ok, z, 1)
        x = self.w / 2 + fl * (q @ r) / zz
        y = self.h / 2 - fl * (q @ u) / zz
        dist = np.linalg.norm(q, axis=1)
        return x, y, dist, ok

    def _splat(self, layer, x, y, dist, col, ok):
        h, w = self.h, self.w
        xi = np.floor(x).astype(np.int64)
        yi = np.floor(y).astype(np.int64)
        m = ok & (xi >= 0) & (xi < w - 1) & (yi >= 0) & (yi < h - 1)
        xi, yi, col, dist, fx, fy = xi[m], yi[m], col[m], dist[m], (x - np.floor(x))[m], (y - np.floor(y))[m]
        vis = dist < self.depth[yi, xi] + 0.02
        xi, yi, col, fx, fy = xi[vis], yi[vis], col[vis], fx[vis], fy[vis]
        acc = np.zeros((3, h * w), np.float64)
        for dx, dy, wt in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            idx = (yi + dy) * w + xi + dx
            for k in range(3):
                acc[k] += np.bincount(idx, weights=col[:, k] * wt, minlength=h * w)
        layer += acc.reshape(3, h, w).transpose(1, 2, 0).astype(np.float32)

    def particles(self, t, cam):
        layer = np.zeros((self.h, self.w, 3), np.float32)
        if t < self.T_IMP:
            return layer
        age = t - self.dt0
        live = age > 0
        a = np.maximum(age, 0)[:, None]
        drag = (1 - np.exp(-a * 0.9)) / 0.9
        P = self.dp + self.dv * drag
        x, y, dist, ok = self._project(P, cam)
        temp = np.exp(-np.maximum(age, 0) / (1.2 * self.dheat))
        hot = np.stack([1.0 + 0 * temp, 0.25 + 0.75 * temp ** 1.5, 0.05 + 0.6 * temp ** 3], 1)
        b = (0.15 + 2.2 * temp) * self.dsize * live
        b = np.where(self.rock, b * 0.25, b)
        col = hot * b[:, None] * (self.w / 1080) ** 0
        self._splat(layer, x, y, dist, col, ok & live)
        layer = cv2.GaussianBlur(layer, (0, 0), 0.6 * self.s)
        # shockwave ring
        u = t - self.T_IMP
        if u < 3.2:
            r = 0.05 + u * 1.25
            P = self.ring_c + self.ring_dir * r + self.ring_j * (1 + u * 3)
            x, y, dist, ok = self._project(P, cam)
            br = np.exp(-u / 0.7) * 0.9 * self.ring_b
            col = np.stack([br, br * 0.75, br * 0.55], 1)
            ring = np.zeros_like(layer)
            self._splat(ring, x, y, dist, col, ok)
            layer += cv2.GaussianBlur(ring, (0, 0), 1.2 * self.s)
        return layer

    def lightning(self, t, cam):
        """Arcs jump between the two atmospheres as they touch."""
        a0, a1 = self.T_IMP - 1.3, self.T_IMP + 0.3
        if not (a0 < t < a1):
            return None
        layer = np.zeros((self.h, self.w), np.float32)
        rng = np.random.default_rng(int(t * 14))
        c1 = self.c1(t)
        ax = unit(c1 - self.c0)
        b1 = unit(np.cross(ax, [0, 0, 1]))
        b2 = np.cross(ax, b1)
        for _ in range(rng.integers(2, 5)):
            off = (rng.normal(0, 0.18) * b1 + rng.normal(0, 0.18) * b2)
            p0 = self.c0 + unit(ax + off) * self.R0 * 1.01
            p1 = c1 - unit(ax - off) * self.R1 * 1.01
            pts = [p0]
            nseg = 22
            for k in range(1, nseg):
                q = p0 + (p1 - p0) * k / nseg + rng.normal(0, 0.022, 3)
                pts.append(q)
            pts.append(p1)
            P = np.array(pts)
            x, y, _, ok = self._project(P, cam)
            poly = np.stack([x, y], 1).astype(np.int32)
            cv2.polylines(layer, [poly], False, float(rng.uniform(0.5, 1.0)), max(1, int(1.5 * self.s)), cv2.LINE_AA)
        glow = cv2.GaussianBlur(layer, (0, 0), 9 * self.s) * 1.6 + layer * 1.4
        k = seg(t, a0, a0 + 0.4) * (1 - seg(t, a1 - 0.25, a1))
        return glow[..., None] * np.array([0.75, 0.82, 1.0]) * 3.0 * k

    # ------------------------------------------------------------ frame
    def frame(self, t):
        cam = self.camera(t)
        pos, r, u, f, fl = cam
        p = PP()
        p.W, p.H = self.w, self.h
        p.cam = (F * 12)(*np.r_[r, u, f, pos].astype(float))
        p.f, p.t = fl, t
        p.sun = (F * 3)(*unit([-1.0, 0.42, 0.05]))
        c1 = self.c1(t)
        p.pc = (F * 6)(*np.r_[self.c0, c1])
        p.pr = (F * 2)(self.R0, self.R1)
        R0 = rot_y(0.6 + t * 0.045, 0.35)
        R1 = rot_y(2.1 - t * 0.06, -0.3)
        p.rot = (F * 18)(*np.r_[R0.T.ravel(), R1.T.ravel()])
        cp, ax = self.contact(self.T_IMP)
        d0 = R0.T @ ax
        d1 = R1.T @ (-ax)
        p.cdir = (F * 6)(*np.r_[unit(d0), unit(d1)])
        u_ = max(0.0, t - self.T_IMP)
        grow = (1 - np.exp(-u_ * 0.55)) * 1.25
        p.cang = (F * 2)(grow, grow * 1.1)
        glow = (1 - np.exp(-u_ * 5)) * (1.0 + 0.3 * np.sin(t * 9)) if u_ > 0 else 0
        p.cglow = (F * 2)(glow, glow)
        heat = min(1.0, u_ * 1.4) * 0.9
        p.heat = (F * 2)(heat, heat)
        p.cloud_t = t * 0.02
        self.lib.render(C.byref(p), self.out.ctypes.data, self.depth.ctypes.data)
        img = self.out.copy()
        img += self.particles(t, cam)
        lt = self.lightning(t, cam)
        if lt is not None:
            img += lt
        # impact flash and the arrival flare (the terminal's dying dot becomes a star)
        if t < 1.0:
            yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
            rr = np.sqrt((xx - self.w / 2) ** 2 + (yy - self.h / 2) ** 2) / self.s
            k = (1 - seg(t, 0.0, 1.0))
            flare = (np.exp(-rr / 9) * 6 + np.exp(-rr / 70) * 0.8) * k
            streak = np.exp(-np.abs(yy - self.h / 2) / (2 * self.s)) * np.exp(-np.abs(xx - self.w / 2) / (420 * self.s)) * 1.5 * k
            img += (flare + streak)[..., None] * np.array([0.85, 0.95, 1.0])
            img *= 0.25 + 0.75 * seg(t, 0.0, 0.7)
        if t > self.T_IMP:
            u_ = t - self.T_IMP
            fl_ = np.exp(-u_ / 0.10) * 1.6 + np.exp(-u_ / 0.6) * 0.03
            img += fl_ * np.array([1.0, 0.85, 0.7])
        img = bloom_lin(img, thresh=0.9, strength=0.55)
        out = to8(img, exposure=1.0)
        out = chroma(out, 1.6)
        out = vignette(out, 0.35)
        # white-out into the next scene
        wo = seg(t, self.DUR - 1.0, self.DUR)
        if wo > 0:
            out = (out.astype(np.float32) * (1 - wo) + 255 * wo).astype(np.uint8)
        return grain(out, t, 4.0)
