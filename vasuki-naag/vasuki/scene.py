"""The reel: timeline, camera, lights, temple background, floor reflection, glow and title."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.interpolate import PchipInterpolator

from . import kernel as K
from .bake import bake
from .geometry import build

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def seg(t, a, b):
    return smooth((t - a) / max(b - a, 1e-6))


L1 = unit([-0.55, 0.78, 0.62])          # warm key: lamps up front-left
L2 = unit([0.72, 0.32, -0.78])          # cool rim from behind-right


class Timeline:
    DUR = 32.0
    FORM_END = 13.9      # eyes open
    WAKE = 14.3          # hoods flare, sparks
    SWEEPS = ((16.6, 19.4), (22.8, 25.6))
    TITLE = 26.6


class Reel:
    def __init__(self, W=1080, H=1920, spacing=1.5, fps=30, seed=11, verbose=True):
        self.W, self.Hpx, self.fps = W, H, fps
        self.s = W / 1080.0
        self.model, d = build(H=spacing, seed=seed)
        bake(d, L1)
        d = self._cull(d)
        self.d = d
        self.n = len(d["P1"])
        if verbose:
            print(f"particles: {self.n:,}")
        self.lib = K.lib()
        self.rng = np.random.default_rng(seed)
        self._buffers()
        self._camera_path()
        self._tongue_schedule()
        self._floor_setup()
        self._title = self._make_title()
        self._motes = self._make_motes()
        self._sparks = self._make_sparks()

    # ---------------------------------------------------------------- setup
    def _cull(self, d):
        """Drop particles no camera position of the reel can ever see (back of coils etc.)."""
        P, N = d["P1"], d["N"]
        keep = np.zeros(len(P), bool)
        for yaw in (-18, -6, 6, 16):
            a = np.radians(yaw)
            cam = np.array([3000 * np.sin(a), 1150, 3000 * np.cos(a)])
            v = cam - P
            v /= np.linalg.norm(v, axis=1, keepdims=True)
            keep |= np.sum(N * v, 1) > -0.25
        mirror = np.sum(N * np.array([0, -1.0, 0]), 1) > 0.3     # undersides show in the floor reflection
        keep |= mirror & (P[:, 1] < 260)
        keep |= d["tt"] >= 0
        return {k: np.ascontiguousarray(v[keep]) for k, v in d.items()}

    def _buffers(self):
        W, H = self.W, self.Hpx
        self.pt = np.zeros((self.n, 8), np.float32)
        self.z = np.zeros(W * H, np.float32)
        self.acc = np.zeros(W * H * 4, np.float32)
        self.E = np.zeros((H, W, 3), np.float32)
        self.cov = np.zeros((H, W), np.float32)
        self.out = np.zeros((H, W, 3), np.uint8)
        w2, h2 = W // 2, H // 2
        self.rz = np.zeros(w2 * h2, np.float32)
        self.racc = np.zeros(w2 * h2 * 4, np.float32)
        self.rE = np.zeros((h2, w2, 3), np.float32)
        self.rcov = np.zeros((h2, w2), np.float32)
        self.rout = np.zeros((h2, w2, 3), np.uint8)

    def _camera_path(self):
        # t, yaw (deg), distance, camera height, look-at height
        k = np.array([
            (0.0, -17, 3420, 1150, 760),
            (5.0, -10, 3250, 1080, 750),
            (10.0, -2, 3080, 1020, 745),
            (14.3, 2, 2980, 990, 740),
            (18.0, 0, 2880, 1000, 760),
            (22.0, -5, 2560, 1060, 860),
            (26.0, 3, 2480, 1080, 890),
            (29.0, 1, 3150, 1000, 640),
            (32.0, 0, 3250, 990, 620),
        ])
        self._cam = [PchipInterpolator(k[:, 0], k[:, j]) for j in range(1, 5)]

    def camera(self, t):
        yaw, dist, ch, ty = (float(c(t)) for c in self._cam)
        a = np.radians(yaw)
        tgt = np.array([0.0, ty, 0.0])
        pos = np.array([dist * np.sin(a), ch, dist * np.cos(a)])
        # a small shake when the hoods flare open
        w = Timeline.WAKE
        if w < t < w + 1.4:
            e = np.exp(-(t - w) * 3.2) * (t - w) / 0.08 if t - w < 0.08 else np.exp(-(t - w) * 3.2)
            pos = pos + np.array([np.sin(t * 61) * 9, np.sin(t * 47 + 1) * 7, 0]) * e
        fwd = unit(tgt - pos)
        right = unit(np.cross(fwd, [0, 1, 0]))
        up = np.cross(right, fwd)
        f = 2580.0 * self.s
        return pos, right, up, fwd, f

    def _tongue_schedule(self):
        rng = np.random.default_rng(5)
        self.flicks = {}
        for gid in range(1, 8):
            ts = []
            t = Timeline.WAKE + 0.9 + rng.uniform(0, 2.2)
            while t < Timeline.DUR - 1.5:
                ts.append(t)
                t += rng.uniform(3.0, 5.5)
            self.flicks[gid] = ts

    def tongue(self, gid, t):
        e = 0.0
        for t0 in self.flicks[gid]:
            u = t - t0
            if 0 <= u < 0.75:
                out = smooth(u / 0.12) * (1 - smooth((u - 0.52) / 0.2))
                e = max(e, out * (0.88 + 0.12 * np.sin(u * 60)))
        return e

    # ---------------------------------------------------------------- per-frame state
    def groups(self, t):
        G = np.zeros((8, 16), np.float32)
        G[0, 6] = 1.0
        wake = Timeline.WAKE
        flare = 0.5 + 0.5 * seg(t, wake - 0.05, wake + 0.35) + 0.06 * np.exp(-((t - wake - 0.45) / 0.18) ** 2)
        live = seg(t, wake - 0.5, wake + 2.0)
        eye = 0.0
        if t > Timeline.FORM_END - 0.1:
            eye = 0.35 * seg(t, Timeline.FORM_END - 0.1, Timeline.FORM_END + 0.3) + 1.4 * np.exp(-((t - wake - 0.2) / 0.45) ** 2)
            eye += 0.55 * seg(t, wake, wake + 1.2) * (1 + 0.15 * np.sin(t * 2.1))
        for gid, g in self.model.cloud.groups.items():
            ph = gid * 1.37
            sway = (0.020 * np.sin(t * 0.9 + ph) + 0.008 * np.sin(t * 2.3 + ph * 2)) * live
            nod = (0.016 * np.sin(t * 0.7 + ph * 1.7)) * live
            rear = -0.07 * np.exp(-((t - wake - 0.25) / 0.35) ** 2)      # heads lift as they wake
            rv = np.array([0, 0, 1.0]) * sway + g["lat"] * (nod + rear)
            G[gid, 0:3] = g["pivot"]
            G[gid, 3:6] = rv
            G[gid, 6] = flare
            ext = self.tongue(gid, t)
            G[gid, 7] = ext if ext > 0.02 else -1.0
            G[gid, 8:11] = g["fwd"]
            G[gid, 11:14] = g["up"]
            G[gid, 14] = eye
            G[gid, 15] = 120.0 * g["sc"]
        return G

    def params(self, t, cam, W, H, mirror=0, stride=1, rad_scale=1.0):
        pos, right, up, fwd, f = cam
        p = K.Params()
        p.W, p.H, p.n, p.ng, p.stride, p.mirror = W, H, self.n, 8, stride, mirror
        p.cam = K.vec(list(right) + list(up) + list(fwd) + list(pos))
        sc = W / self.W
        p.f, p.cx, p.cy, p.t = f * sc, W / 2, H / 2, t
        p.L1, p.L2 = K.vec(L1), K.vec(L2)
        key = 2.45 * (0.75 + 0.25 * seg(t, 1, Timeline.FORM_END))
        p.C1 = K.vec(np.array([1.0, 0.86, 0.68]) * key)
        p.C2 = K.vec(np.array([0.55, 0.66, 1.0]) * 1.45)
        p.A_top = K.vec([0.15, 0.145, 0.15])
        p.A_bot = K.vec([0.10, 0.065, 0.04])
        amp, sx = 0.0, 0.0
        for a, b in Timeline.SWEEPS:
            if a <= t <= b:
                u = (t - a) / (b - a)
                sx = -1500 + 3000 * u
                amp = 0.9 * np.sin(np.pi * u)
        p.sweep_x, p.sweep_w, p.sweep_amp = sx, 230.0, amp
        p.hot_tau = 0.30
        p.dust_frac = 0.010
        p.dust_swirl = t * 0.22
        p.dust_gain = 0.55 * seg(t, 0.0, 1.4)
        p.fly_gain = 0.10
        p.rad_scale = rad_scale
        p.exposure = 0.50
        p.depth_eps = 0.0045
        p.gather = 0.80
        return p

    # ---------------------------------------------------------------- floor & background
    def _floor_setup(self):
        self.fcell = 8.0
        self.fx0, self.fz0 = -1800.0, -1800.0
        self.fshape = (int(3600 / 8), int(3200 / 8))
        P = self.d["P1"]
        self._fsub = np.arange(0, self.n, 5)
        full = self._floor_maps(np.ones(len(self._fsub), bool))
        self._fnorm = (max(full[0].max(), 1e-6), max(full[1].max(), 1e-6))

    def _floor_maps(self, m):
        P = self.d["P1"][self._fsub][m]
        sx = P[:, 0] - L1[0] / L1[1] * P[:, 1]
        sz = P[:, 2] - L1[2] / L1[1] * P[:, 1]
        nx, nz = self.fshape
        ix = np.clip(((sx - self.fx0) / self.fcell).astype(int), 0, nx - 1)
        iz = np.clip(((sz - self.fz0) / self.fcell).astype(int), 0, nz - 1)
        sh = np.bincount(ix * nz + iz, minlength=nx * nz).reshape(nx, nz).astype(np.float32)
        low = np.exp(-np.maximum(P[:, 1], 0) / 45.0)
        jx = np.clip(((P[:, 0] - self.fx0) / self.fcell).astype(int), 0, nx - 1)
        jz = np.clip(((P[:, 2] - self.fz0) / self.fcell).astype(int), 0, nz - 1)
        ct = np.bincount(jx * nz + jz, weights=low, minlength=nx * nz).reshape(nx, nz).astype(np.float32)
        sh = cv2.GaussianBlur(sh, (0, 0), 3.0)
        ct = cv2.GaussianBlur(ct, (0, 0), 5.0)
        return sh, ct

    def floor_light(self, t):
        m = self.d["tb"][self._fsub] <= t
        sh, ct = self._floor_maps(m)
        shade = (1 - 0.78 * np.clip(sh / self._fnorm[0] * 3.0, 0, 1)) * (1 - 0.85 * np.clip(ct / self._fnorm[1] * 2.2, 0, 1))
        return shade

    def background(self, t, cam):
        pos, right, up, fwd, f = cam
        W, H = self.W // 2, self.Hpx // 2
        f2 = f / 2
        ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
        dx = (xs - W / 2) / f2
        dy = -(ys - H / 2) / f2
        D = fwd[None, None] + dx[..., None] * right[None, None] + dy[..., None] * up[None, None]
        D /= np.linalg.norm(D, axis=2, keepdims=True)
        WALLZ = -1550.0
        with np.errstate(divide="ignore", invalid="ignore"):
            tf = np.where(D[..., 1] < -1e-4, -pos[1] / D[..., 1], np.inf)
            tw = np.where(D[..., 2] < -1e-4, (WALLZ - pos[2]) / D[..., 2], np.inf)
        floor = tf < tw
        tt = np.minimum(tf, tw)
        X = pos[0] + D[..., 0] * tt
        Y = pos[1] + D[..., 1] * tt
        Z = pos[2] + D[..., 2] * tt
        img = np.zeros((H, W, 3), np.float32)
        flick = 1 + 0.06 * np.sin(t * 13.0) + 0.04 * np.sin(t * 7.3 + 1)
        lamps = ((-880.0, 640.0), (880.0, 640.0))
        # ---------------- floor: polished dark stone slabs
        gx, gz = X / 300.0, Z / 300.0
        fx, fz = gx - np.floor(gx), gz - np.floor(gz)
        grout = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fz, 1 - fz)) < 0.010
        hsh = np.sin(np.floor(gx) * 12.9898 + np.floor(gz) * 78.233) * 43758.5453
        tone = 0.80 + 0.30 * (hsh - np.floor(hsh))
        vein = 0.5 + 0.5 * np.sin(gx * 9.0 + 3.0 * np.sin(gz * 4.0 + gx * 1.7))
        base = np.array([0.085, 0.064, 0.050]) * (tone * (0.92 + 0.10 * vein ** 8))[..., None]
        pool = 0.75 * np.exp(-((X + 120) ** 2 + (Z - 250) ** 2) / (950.0 ** 2)) + 0.10
        for lx, ly in lamps:
            pool = pool + 0.55 * flick * np.exp(-((X - lx) ** 2 + (Z - WALLZ) ** 2) / (700.0 ** 2))
        # shadow & contact darkness from the serpent
        shade = self.floor_light(t)
        nx, nz = self.fshape
        ix = np.clip((X - self.fx0) / self.fcell, 0, nx - 1.001).astype(np.float32)
        iz = np.clip((Z - self.fz0) / self.fcell, 0, nz - 1.001).astype(np.float32)
        sv = cv2.remap(shade, iz, ix, cv2.INTER_LINEAR)
        fl = base * (pool * sv)[..., None] * 2.2
        fl = np.where(grout[..., None], fl * 0.35, fl)
        dist = np.sqrt((X - pos[0]) ** 2 + (Z - pos[2]) ** 2)
        fl *= np.exp(-np.maximum(dist - 2600, 0) / 2500)[..., None]
        img = np.where(floor[..., None], fl, img)
        # ---------------- wall: stone blocks, pillars, a niche, two lamps
        row = np.floor(Y / 150.0)
        bx = (X / 280.0 + 0.5 * (row % 2))
        mort = (np.abs(Y / 150.0 - np.round(Y / 150.0)) < 0.025) | (np.abs(bx - np.round(bx)) < 0.012)
        hb = np.sin(np.floor(bx) * 41.3 + row * 17.1) * 9631.7
        btone = 0.80 + 0.35 * (hb - np.floor(hb))
        wall = np.array([0.045, 0.035, 0.028]) * btone[..., None]
        wall = np.where(mort[..., None], wall * 0.45, wall)
        lightw = 0.10 + 0.0 * X
        for lx, ly in lamps:
            r2 = (X - lx) ** 2 + (Y - ly) ** 2
            lightw = lightw + 1.5 * flick * np.exp(-r2 / (480.0 ** 2)) + 0.30 * np.exp(-r2 / (1300.0 ** 2))
        # niche behind the serpent
        niche = (np.abs(X) < 560) & ((Y < 1450) | ((X ** 2 + (Y - 1450) ** 2) < 560 ** 2))
        rimd = np.abs(np.sqrt(X ** 2 + np.maximum(Y - 1450, 0) ** 2) - 560)
        rim = np.where(Y > 1450, rimd, np.abs(np.abs(X) - 560)) < 22
        wall = np.where(niche[..., None], wall * 0.55, wall)
        # pillars
        for px in (-1240, -760, 760, 1240):
            pil = np.abs(X - px) < 95
            flute = 0.82 + 0.18 * np.cos((X - px) / 95 * np.pi * 3.5) ** 2
            side = 0.7 + 0.5 * np.clip((X - px) / 95 * np.sign(-px), -1, 1)
            pc = np.array([0.062, 0.050, 0.040]) * (flute * side)[..., None]
            cap = (np.abs(Y - 1760) < 60) | (np.abs(Y - 80) < 80)
            pc = np.where(cap[..., None] & (np.abs(X - px) < 125)[..., None], pc * 1.35, pc)
            wall = np.where((pil | (cap & (np.abs(X - px) < 125)))[..., None], pc, wall)
        wall = wall * lightw[..., None]
        wall = np.where(rim[..., None], wall * 1.8 + 0.01, wall)
        # aureole: a faint wheel of light on the wall behind the heads, brightening as he wakes
        aura = 0.15 + 0.85 * seg(t, Timeline.WAKE - 0.2, Timeline.WAKE + 1.5)
        rr = np.sqrt(X ** 2 + (Y - 1180) ** 2)
        ang = np.arctan2(Y - 1180, X)
        ring = np.exp(-((rr - 760) / 18) ** 2) + 0.6 * np.exp(-((rr - 700) / 8) ** 2) + 0.35 * np.exp(-((rr - 820) / 10) ** 2)
        spokes = (0.5 + 0.5 * np.cos(ang * 32 + t * 0.15)) ** 6 * np.clip((rr - 380) / 300, 0, 1) * np.clip((760 - rr) / 120, 0, 1)
        halo = np.exp(-(rr / 700) ** 2) * 0.55
        glow = (ring * 0.9 + spokes * 0.45 + halo) * aura
        wall = wall + glow[..., None] * np.array([0.36, 0.23, 0.08])
        # lamp flames
        for lx, ly in lamps:
            fx_ = (X - lx) / 18.0
            fy_ = (Y - ly - 40) / 46.0
            fl_ = np.clip(1 - (fx_ ** 2 / np.clip(1 - fy_, 0.05, 2) + fy_ ** 2), 0, 1) * (fy_ > -1) * flick
            wall = wall + fl_[..., None] * np.array([3.0, 1.9, 0.6])
            bowl = (np.abs(X - lx) < 55) & (Y > ly - 30) & (Y < ly + 2) & (((X - lx) / 55) ** 2 + ((Y - ly + 2) / 32) ** 2 < 1)
            wall = np.where(bowl[..., None], np.array([0.30, 0.19, 0.08]) * 1.2, wall)
        img = np.where(~floor[..., None], wall, img)
        # haze
        haze = 1 - np.exp(-tt / 5200.0)
        img = img + haze[..., None] * np.array([0.030, 0.023, 0.018])
        img = 1 - np.exp(-img * 0.9)
        img = np.clip(img, 0, 1) ** (1 / 2.2)
        bg = (img * 255).astype(np.uint8)
        bg = cv2.resize(bg, (self.W, self.Hpx), interpolation=cv2.INTER_LINEAR)
        floor_mask = cv2.resize(floor.astype(np.uint8) * 255, (self.W, self.Hpx), interpolation=cv2.INTER_LINEAR)
        return bg, floor_mask

    # ---------------------------------------------------------------- effects
    def _make_motes(self):
        rng = np.random.default_rng(9)
        n = 500
        return dict(p=np.c_[rng.uniform(-1500, 1500, n), rng.uniform(0, 2100, n), rng.uniform(-1400, 1100, n)],
                    v=rng.normal(0, 1, (n, 3)) * [6, 4, 6], ph=rng.uniform(0, 6.28, n), b=rng.uniform(0.2, 1, n))

    def _make_sparks(self):
        rng = np.random.default_rng(13)
        heads = [g["head"] for g in self.model.cloud.groups.values()]
        n = 2600
        src = np.array(heads)[rng.integers(0, len(heads), n)] + rng.normal(0, 40, (n, 3))
        dirn = rng.normal(0, 1, (n, 3))
        dirn /= np.linalg.norm(dirn, axis=1, keepdims=True)
        speed = rng.uniform(250, 1100, n)
        return dict(p=src, v=dirn * speed[:, None] + [0, 220, 120], life=rng.uniform(0.6, 1.8, n), b=rng.uniform(0.5, 1.4, n))

    def _project(self, P, cam):
        pos, right, up, fwd, f = cam
        q = P - pos
        z = q @ fwd
        ok = z > 50
        x = self.W / 2 + f * (q @ right) / np.where(ok, z, 1)
        y = self.Hpx / 2 - f * (q @ up) / np.where(ok, z, 1)
        return x, y, z, ok

    def _dots(self, layer, x, y, col, size):
        """Additive soft dots (numpy): used for motes and sparks."""
        H, W = layer.shape[:2]
        acc = np.zeros((3, H * W), np.float64)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                w = np.exp(-(dx * dx + dy * dy) / (2 * size ** 2))
                xi = np.round(x + dx).astype(int)
                yi = np.round(y + dy).astype(int)
                m = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
                idx = yi[m] * W + xi[m]
                for k in range(3):
                    acc[k] += np.bincount(idx, weights=col[m, k] * w, minlength=W * H)
        layer += acc.reshape(3, H, W).transpose(1, 2, 0).astype(np.float32)

    def effects(self, t, cam):
        layer = np.zeros((self.Hpx, self.W, 3), np.float32)
        m = self._motes
        P = m["p"] + m["v"] * t + np.c_[np.sin(t * 0.4 + m["ph"]) * 30, np.zeros(len(m["p"])), np.cos(t * 0.3 + m["ph"]) * 30]
        x, y, z, ok = self._project(P, cam)
        tw = (0.5 + 0.5 * np.sin(t * 2.0 + m["ph"] * 3)) * m["b"] * 0.10
        col = np.c_[tw, tw * 0.72, tw * 0.38]
        self._dots(layer, x[ok], y[ok], col[ok], 0.9)
        u = t - Timeline.WAKE
        s = self._sparks
        if 0 <= u < 2.6:
            age = u / s["life"]
            alive = age < 1
            P = s["p"] + s["v"] * u + np.array([0, -380.0, 0]) * u * u
            x, y, z, ok = self._project(P, cam)
            heat = np.clip(1 - age, 0, 1) ** 1.5 * s["b"] * 1.6
            col = np.c_[heat, heat * (0.55 + 0.4 * (1 - age)), heat * 0.25 * (1 - age)]
            m2 = ok & alive
            self._dots(layer, x[m2], y[m2], col[m2], 1.0)
        return layer

    def _make_title(self):
        W, H = self.W, self.Hpx
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        s = self.s
        try:
            big = ImageFont.truetype(str(FONTS / "Poppins-Bold.ttf"), int(118 * s), layout_engine=ImageFont.Layout.RAQM)
        except Exception:
            big = ImageFont.truetype(str(FONTS / "Poppins-Bold.ttf"), int(118 * s))
        small = ImageFont.truetype(str(FONTS / "DejaVuSerif-Bold.ttf"), int(34 * s))
        t1 = "वासुकि"
        t2 = "V A S U K I   ·   K I N G   O F   T H E   N A G A S"
        y1 = int(1640 * s)
        bb = d.textbbox((0, 0), t1, font=big)
        d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y1 - bb[1]), t1, font=big, fill=(255, 214, 140, 255))
        bb2 = d.textbbox((0, 0), t2, font=small)
        y2 = y1 + (bb[3] - bb[1]) + int(34 * s)
        d.text(((W - (bb2[2] - bb2[0])) / 2 - bb2[0], y2), t2, font=small, fill=(236, 222, 196, 255))
        glow = img.filter(ImageFilter.GaussianBlur(14 * s))
        a = np.asarray(img).astype(np.float32) / 255
        g = np.asarray(glow).astype(np.float32) / 255
        # a dark band under the title so it reads over the floor
        band = np.zeros((H, W), np.float32)
        yy = np.arange(H)[:, None]
        band[:] = np.clip(1 - np.abs(yy - (y1 + 70 * s)) / (190 * s), 0, 1) ** 1.5 * 0.55
        return dict(a=a, g=g, band=band)

    # ---------------------------------------------------------------- frame
    def frame(self, t):
        d = self.d
        cam = self.camera(t)
        G = self.groups(t)
        L = self.lib
        args = [K.ptr(d[k]) for k in ("P1", "P0", "N", "alb", "mat", "rad", "tb", "fl", "grp", "w", "tt", "ao", "sh")]
        # ---- reflection in the polished floor (half resolution, every third particle)
        w2, h2 = self.W // 2, self.Hpx // 2
        pr = self.params(t, cam, w2, h2, mirror=1, stride=3, rad_scale=1.9)
        L.animate(pr, *args, K.ptr(G), K.ptr(self.pt))
        L.splat(pr, K.ptr(self.pt), K.ptr(self.rz), K.ptr(self.racc), K.ptr(self.rE), None, K.ptr(self.rout), K.ptr(self.rcov))
        bg, floor_mask = self.background(t, cam)
        refl = cv2.resize(self.rout, (self.W, self.Hpx), interpolation=cv2.INTER_LINEAR)
        refl = cv2.GaussianBlur(refl, (0, 0), 2.2 * self.s)
        rE = cv2.resize(self.rE, (self.W, self.Hpx), interpolation=cv2.INTER_LINEAR)
        k = (floor_mask.astype(np.float32) / 255 * 0.16)[..., None]
        bgf = bg.astype(np.float32) + refl.astype(np.float32) * k + (1 - np.exp(-rE * 0.6)) * 255 * k
        bg = np.clip(bgf, 0, 255).astype(np.uint8)
        # ---- the serpent
        p = self.params(t, cam, self.W, self.Hpx)
        L.animate(p, *args, K.ptr(G), K.ptr(self.pt))
        L.splat(p, K.ptr(self.pt), K.ptr(self.z), K.ptr(self.acc), K.ptr(self.E), K.ptr(bg), K.ptr(self.out), K.ptr(self.cov))
        img = self.out.astype(np.float32)
        # ---- light: flying dust, motes, sparks, bloom
        E = self.E + self.effects(t, cam)
        e8 = (1 - np.exp(-E * 0.9)) * 255
        small = cv2.resize(E, (self.W // 4, self.Hpx // 4), interpolation=cv2.INTER_AREA)
        halo = cv2.GaussianBlur(small, (0, 0), 3.0) * 0.9 + cv2.GaussianBlur(small, (0, 0), 10.0) * 1.2
        halo = cv2.resize(halo, (self.W, self.Hpx), interpolation=cv2.INTER_LINEAR)
        img = img + e8 + (1 - np.exp(-halo * 0.9)) * 120
        lum = img.max(axis=2)
        bright = np.clip((lum - 232) / 23, 0, 1)[..., None] * img
        bs = cv2.resize(bright, (self.W // 4, self.Hpx // 4), interpolation=cv2.INTER_AREA)
        bloom = cv2.GaussianBlur(bs, (0, 0), 2.5) * 0.35 + cv2.GaussianBlur(bs, (0, 0), 9.0) * 0.30
        img = img + cv2.resize(bloom, (self.W, self.Hpx), interpolation=cv2.INTER_LINEAR)
        # ---- title
        if t > Timeline.TITLE:
            a = seg(t, Timeline.TITLE, Timeline.TITLE + 1.4)
            T = self._title
            img = img * (1 - T["band"][..., None] * a)
            img = img + T["g"][..., :3] * T["g"][..., 3:4] * 255 * 0.9 * a
            al = T["a"][..., 3:4] * a
            img = img * (1 - al) + T["a"][..., :3] * 255 * al
        # vignette and fade in/out
        if not hasattr(self, "_vig"):
            yy, xx = np.mgrid[0:self.Hpx, 0:self.W].astype(np.float32)
            r = np.sqrt(((xx - self.W / 2) / (self.W * 0.75)) ** 2 + ((yy - self.Hpx * 0.48) / (self.Hpx * 0.62)) ** 2)
            self._vig = (1 - 0.45 * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None]
        img = img * self._vig
        fade = seg(t, 0.0, 0.8) * (1 - seg(t, Timeline.DUR - 0.6, Timeline.DUR))
        img = img * fade
        return np.clip(img, 0, 255).astype(np.uint8)
