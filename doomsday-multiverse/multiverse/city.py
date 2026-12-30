"""Scene 5: the sky over a city cracks like glass and falls, showing the burning sky of the other reality.

Techniques: DDA voxel ray casting in C (city.c) for the city, wet street reflections and both skies;
image-space light sprites (street lamps, traffic with reflections, aircraft-warning lights) depth-tested
against the ray-cast depth; a screen-space glass fracture of the sky: Voronoi shards seeded densely around
the impact, cracks that race outward glowing hot, shards that break free and tumble down behind the
skyline under gravity with foreshortening and edge glints; then the city blacks out and the title lands.
"""
import ctypes as C

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree

from .common import FONTS, H, W, bloom_lin, chroma, grain, lib, look_at, seg, smooth, to8, unit, vignette

F = C.c_float


class CTP(C.Structure):
    _fields_ = [("W", C.c_int), ("H", C.c_int), ("cam", F * 12), ("f", F), ("t", F), ("alien", F),
                ("blackout_r", F), ("flicker", F), ("lightning", F), ("planet", F * 4)]


# --- the same hash as noise.h, so Python knows where the C buildings are
def _hu(x):
    x = np.asarray(x, np.uint64) & 0xFFFFFFFF
    x ^= x >> 16
    x = (x * 0x7FEB352D) & 0xFFFFFFFF
    x ^= x >> 15
    x = (x * 0x846CA68B) & 0xFFFFFFFF
    x ^= x >> 16
    return x


def _h3i(x, y, z):
    u = lambda v: np.asarray(v, np.int64).astype(np.uint64) & 0xFFFFFFFF
    a = _hu((u(z) * 83492791) & 0xFFFFFFFF)
    b = _hu(((u(y) * 19349663) & 0xFFFFFFFF) ^ a)
    return _hu(((u(x) * 73856093) & 0xFFFFFFFF) ^ b)


def _hf(h):
    return (np.asarray(h, np.uint64) & 0xFFFFFF).astype(np.float64) / 16777216.0


def cell_height(i, j):
    cx = i + 0.5
    if abs(cx) < 1.7 or j % 6 == 0 or abs(cx) > 26:
        return 0.0
    h = _h3i(i, j, 11)
    r = float(_hf(h))
    far = float(smooth((j - -6.0) / (-40.0 - -6.0)))
    near = abs(cx) < 4
    base = 1.6 + 6.0 * r * r if near else 2.5 + 10 * r ** 1.4
    base += far * 7 * float(_hf(_hu(int(h) + 9)))
    if float(_hf(_hu(int(h) + 5))) < 0.08 and not near:
        return 0.0
    return base


class City:
    DUR = 11.8
    T_CRACK = 2.6
    T_FALL = 4.3
    T_TITLE = 8.3

    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.s = w / 1080
        self.lib = lib("city")
        self.lib.render.argtypes = [C.POINTER(CTP)] + [C.c_void_p] * 5
        self.geo = np.zeros((h, w, 3), np.float32)
        self.mask = np.zeros((h, w), np.float32)
        self.depth = np.zeros((h, w), np.float32)
        self.skyn = np.zeros((h, w, 3), np.float32)
        self.skya = np.zeros((h, w, 3), np.float32)
        self.cam = self.camera()
        self._render(0.0, 0, 0, 0, 0)
        self.sky_mask = (self.mask < 0.5)
        self._fracture()
        self._lights()
        self._title = self._make_title()

    def camera(self):
        pos, r, u, f = look_at([0.22, 0.085, 3.2], [-0.05, 6.4, -14.0], roll=0.0)
        return pos, r, u, f, 820.0 * self.s

    def _render(self, t, alien, blackout, flicker, lightning):
        pos, r, u, f, fl = self.cam
        p = CTP()
        p.W, p.H = self.w, self.h
        p.cam = (F * 12)(*np.r_[r, u, f, pos].astype(float))
        p.f, p.t = fl, t
        p.alien, p.blackout_r, p.flicker, p.lightning = alien, blackout, flicker, lightning
        p.planet = (F * 4)(*np.r_[unit([0.42, 0.95, -1.0]), 0.36])
        self.lib.render(C.byref(p), self.geo.ctypes.data, self.mask.ctypes.data, self.depth.ctypes.data,
                        self.skyn.ctypes.data, self.skya.ctypes.data)

    def _project(self, P):
        pos, r, u, f, fl = self.cam
        q = P - pos
        z = q @ f
        ok = z > 0.02
        zz = np.where(ok, z, 1)
        x = self.w / 2 + fl * (q @ r) / zz
        y = self.h / 2 - fl * (q @ u) / zz
        return x, y, np.linalg.norm(q, axis=1), ok

    # ------------------------------------------------------------ fracture
    def _fracture(self):
        rng = np.random.default_rng(21)
        w, h, s = self.w, self.h, self.s
        ys, xs = np.nonzero(self.sky_mask)
        top = ys.min() if len(ys) else 0
        self.I = np.array([w * 0.50, h * 0.20])
        seeds = [self.I + rng.normal(0, 4 * s, 2)]
        r = 42 * s
        k = 0
        while r < 2400 * s:
            n = 7 + 3 * k
            a0 = rng.uniform(0, 2 * np.pi)
            for i in range(n):
                a = a0 + 2 * np.pi * i / n + rng.normal(0, 0.12)
                rr = r * rng.uniform(0.85, 1.15)
                seeds.append(self.I + rr * np.array([np.cos(a), np.sin(a)]))
            r *= 1.50
            k += 1
        seeds = np.array(seeds)
        seeds = seeds[(seeds[:, 0] > -200 * s) & (seeds[:, 0] < w + 200 * s) & (seeds[:, 1] > -400 * s) & (seeds[:, 1] < h)]
        self.seeds = seeds
        # label map at half size
        h2, w2 = h // 2, w // 2
        yy, xx = np.mgrid[0:h2, 0:w2]
        tree = cKDTree(seeds / 2)
        _, lab = tree.query(np.c_[xx.ravel(), yy.ravel()])
        lab = lab.reshape(h2, w2).astype(np.int32)
        edge = np.zeros_like(lab, bool)
        edge[:, 1:] |= lab[:, 1:] != lab[:, :-1]
        edge[1:, :] |= lab[1:, :] != lab[:-1, :]
        self.label = cv2.resize(lab, (w, h), interpolation=cv2.INTER_NEAREST)
        dist = cv2.distanceTransform((~edge).astype(np.uint8), cv2.DIST_L2, 3) * 2
        dist = cv2.resize(dist, (w, h), interpolation=cv2.INTER_LINEAR)
        jag = cv2.resize(rng.normal(0, 1, (h // 8, w // 8)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
        self.crack_dist = np.maximum(dist + jag * 0.8 * s, 0)
        dI = np.sqrt((np.arange(w)[None, :] - self.I[0]) ** 2 + (np.arange(h)[:, None] - self.I[1]) ** 2) / s
        self.crack_time = (self.T_CRACK + (dI / 900.0) ** 0.75 * 1.4 + jag * 0.03).astype(np.float32)
        # shards: one per cell that lies in the sky
        self.shards = []
        for idx in range(len(seeds)):
            m = self.label == idx
            if not m.any():
                continue
            skyfrac = (m & self.sky_mask).sum() / m.sum()
            if skyfrac < 0.05:
                continue
            yy_, xx_ = np.nonzero(m)
            y0, y1, x0, x1 = yy_.min(), yy_.max() + 1, xx_.min(), xx_.max() + 1
            c = np.array([xx_.mean(), yy_.mean()])
            d = np.linalg.norm(c - self.I) / s
            rel = self.T_FALL + (d / 900) ** 0.9 * 2.2 + rng.uniform(0, 0.35)
            if c[1] > h * 0.62:
                continue
            self.shards.append(dict(i=idx, box=(y0, y1, x0, x1), c=c, rel=rel,
                                    mask=m[y0:y1, x0:x1].astype(np.float32),
                                    vx=rng.normal(0, 60) * s + (c[0] - self.I[0]) * 0.15, v0=rng.uniform(-60, 40) * s,
                                    w=rng.normal(0, 1.2), tilt=rng.uniform(1.5, 4.0), ph=rng.uniform(0, 6.28)))
        self.fallen = np.zeros(len(seeds), bool)

    def alien_open(self, t):
        if not self.shards:
            return 0.0
        tot = sum(sh["mask"].sum() for sh in self.shards)
        op = sum(sh["mask"].sum() * smooth((t - sh["rel"]) / 0.6) for sh in self.shards)
        return float(op / tot)

    def _sky(self, t):
        """Intact sky, fresh cracks, holes onto the crimson sky, falling shards."""
        w, h, s = self.w, self.h, self.s
        open_lab = np.zeros(len(self.seeds), np.float32)
        for sh in self.shards:
            open_lab[sh["i"]] = 1.0 if t > sh["rel"] else 0.0
        holes = open_lab[self.label]
        sky = self.skyn * (1 - holes[..., None]) + self.skya * holes[..., None]
        # cracks: hot when new, then a red seam; light leaks through them
        if t > self.T_CRACK:
            age = t - self.crack_time
            on = (age > 0).astype(np.float32)
            line = np.exp(-(self.crack_dist / (0.9 * s)) ** 2) * on * (1 - holes)
            heat = np.exp(-np.maximum(age, 0) / 0.5)
            col = np.stack([0.9 + 1.4 * heat, 0.20 + 1.1 * heat, 0.06 + 0.9 * heat], -1)
            glow = cv2.GaussianBlur(line, (0, 0), 5 * s) * 0.7
            sky = sky + (line * 1.5)[..., None] * col + glow[..., None] * np.array([1.0, 0.25, 0.06])
            # the impact flash
            u = t - self.T_CRACK
            yy = (np.arange(h)[:, None] - self.I[1]) / s
            xx = (np.arange(w)[None, :] - self.I[0]) / s
            rr = np.sqrt(xx * xx + yy * yy)
            sky = sky + ((np.exp(-rr / 25) * 8 + np.exp(-rr / 160) * 1.2) * np.exp(-u / 0.35))[..., None] * np.array([1.0, 0.9, 0.8])
        # falling shards
        for sh in self.shards:
            tau = t - sh["rel"]
            if tau <= 0 or tau > 3.0:
                continue
            y0, y1, x0, x1 = sh["box"]
            crop = self.skyn[y0:y1, x0:x1] * 1.0
            m = sh["mask"]
            # glass edge glint
            er = cv2.erode(m, np.ones((3, 3), np.uint8))
            rim = (m - er)
            ph = sh["ph"] + tau * sh["tilt"]
            spec = max(0.0, np.cos(ph)) ** 8 * 3.0
            crop = crop * (0.7 + 0.3 * abs(np.cos(ph))) + rim[..., None] * (1.2 + spec) * np.array([1.0, 0.7, 0.5])
            cx, cy = sh["c"][0] - x0, sh["c"][1] - y0
            ang = sh["w"] * tau
            fy = max(0.15, abs(np.cos(ph)))
            g = 1500 * s
            tx = sh["c"][0] + sh["vx"] * tau
            ty = sh["c"][1] + sh["v0"] * tau + 0.5 * g * tau * tau
            ca, sa = np.cos(ang), np.sin(ang)
            A = np.array([[ca, -sa * fy], [sa, ca * fy]]) * (1 - 0.12 * tau)
            M = np.c_[A, np.array([tx, ty]) - A @ np.array([cx, cy])].astype(np.float32)
            # destination box
            corners = np.array([[0, 0], [x1 - x0, 0], [0, y1 - y0], [x1 - x0, y1 - y0]], float)
            dst = corners @ M[:, :2].T + M[:, 2]
            bx0, by0 = np.floor(dst.min(0)).astype(int)
            bx1, by1 = np.ceil(dst.max(0)).astype(int)
            bx0, by0 = max(bx0, 0), max(by0, 0)
            bx1, by1 = min(bx1, w), min(by1, h)
            if bx1 <= bx0 or by1 <= by0:
                continue
            M2 = M.copy()
            M2[:, 2] -= [bx0, by0]
            size = (bx1 - bx0, by1 - by0)
            img = cv2.warpAffine(crop, M2, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            al = cv2.warpAffine(m, M2, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)[..., None]
            al *= (1 - seg(tau, 1.8, 3.0))
            sky[by0:by1, bx0:bx1] = sky[by0:by1, bx0:bx1] * (1 - al) + img * al
        return sky

    # ------------------------------------------------------------ light sprites
    def _lights(self):
        pts, cols, kinds = [], [], []
        for k in range(-2, 60):
            z = 3.2 - (k + 0.5) * 0.8
            for sx in (-1.42, 1.42):
                pts.append([sx, 0.42, z]); cols.append([1.0, 0.72, 0.42]); kinds.append(0)
        # aircraft-warning lights on tall roofs
        for i in range(-26, 26):
            for j in range(-60, 3):
                hgt = cell_height(i, j)
                if hgt > 6.5:
                    pts.append([i + 0.5, hgt + 0.02, j + 0.5]); cols.append([1.0, 0.06, 0.03]); kinds.append(1)
        self.lp = np.array(pts, float)
        self.lc = np.array(cols, float)
        self.lk = np.array(kinds)
        self.blink_ph = np.random.default_rng(3).uniform(0, 1, len(pts))

    def _glow_points(self, layer, x, y, col, size):
        h, w = self.h, self.w
        acc = np.zeros((h, w, 3), np.float32)
        xi, yi = np.round(x).astype(int), np.round(y).astype(int)
        m = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
        np.add.at(acc, (yi[m], xi[m]), col[m])
        layer += cv2.GaussianBlur(acc, (0, 0), size) * (size * size * 6.0) + cv2.GaussianBlur(acc, (0, 0), size * 6) * (size * size * 20.0)

    def sprites(self, t, flicker, blackout):
        layer = np.zeros((self.h, self.w, 3), np.float32)
        s = self.s
        # lamps & roof lights
        x, y, dist, ok = self._project(self.lp)
        xi, yi = np.clip(x.astype(int), 0, self.w - 1), np.clip(y.astype(int), 0, self.h - 1)
        vis = ok & (dist < self.depth[yi, xi] + 0.05) & (x >= 0) & (x < self.w) & (y >= 0) & (y < self.h)
        b = np.ones(len(x))
        lamp = self.lk == 0
        b[lamp] = (1 - flicker * 0.9) * (1 - seg(blackout, 0, 30) * 0.95) / np.maximum(dist[lamp], 0.3) * 0.6
        roof = self.lk == 1
        b[roof] = ((t + self.blink_ph[roof]) % 1.4 < 0.5) * 2.5 / np.maximum(dist[roof] * 0.15, 1)
        self._glow_points(layer, x[vis], y[vis], self.lc[vis] * b[vis, None], 1.6 * s)
        # traffic: headlights coming, tail lights going, both reflected in the wet road
        rng = np.random.default_rng(1)
        cars = []
        for k in range(18):
            lane = rng.choice([-0.85, -0.38, 0.38, 0.85])
            toward = lane < 0
            sp = rng.uniform(0.9, 1.4) * (1 - 0.9 * seg(t, 6.5, 8.5))
            z0 = rng.uniform(-60, 3)
            z = (z0 + (t * sp if toward else -t * sp))
            if z > 3.0 or z < -70:
                continue
            col = [1.0, 0.95, 0.85] if toward else [1.0, 0.05, 0.02]
            for dx in (-0.045, 0.045):
                cars.append(([lane + dx, 0.035, z], col, toward))
        if cars:
            P = np.array([c[0] for c in cars])
            Cc = np.array([c[1] for c in cars]) * np.array([[3.0 if c[2] else 1.6] for c in cars])
            x, y, dist, ok = self._project(P)
            xi, yi = np.clip(x.astype(int), 0, self.w - 1), np.clip(y.astype(int), 0, self.h - 1)
            vis = ok & (dist < self.depth[yi, xi] + 0.05) & (x >= 0) & (x < self.w) & (y >= 0) & (y < self.h)
            self._glow_points(layer, x[vis], y[vis], Cc[vis] / np.maximum(dist[vis, None], 0.4) * 0.5, 1.3 * s)
            # reflections: stretched streaks below each light
            Pm = P * np.array([1, -1, 1])
            x2, y2, dist2, ok2 = self._project(Pm)
            refl = np.zeros_like(layer)
            m2 = ok2 & (x2 >= 0) & (x2 < self.w) & (y2 >= 0) & (y2 < self.h)
            self._glow_points(refl, x2[m2], y2[m2], Cc[m2] / np.maximum(dist2[m2, None], 0.4) * 0.25, 1.3 * s)
            refl = cv2.GaussianBlur(refl, (0, 0), sigmaX=1.0 * s, sigmaY=9 * s)
            layer += refl * self.mask[..., None]
        return layer

    # ------------------------------------------------------------ title
    def _make_title(self):
        w, h, s = self.w, self.h, self.s
        font = ImageFont.truetype(str(FONTS / "DejaVuSerif-Bold.ttf"), int(122 * s))
        word = "DOOMSDAY"
        spacing = int(10 * s)
        widths = [font.getbbox(c)[2] - font.getbbox(c)[0] for c in word]
        total = sum(widths) + spacing * (len(word) - 1)
        mask = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(mask)
        x = (w - total) / 2
        y = int(h * 0.30)
        for c, cw in zip(word, widths):
            bb = font.getbbox(c)
            d.text((x - bb[0], y), c, font=font, fill=255)
            x += cw + spacing
        m = np.asarray(mask, np.float32) / 255
        # bevelled metal: height from the distance to the letter edge, lit from above-left
        inside = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        hgt = np.clip(inside / (7 * s), 0, 1) ** 0.6
        gy, gx = np.gradient(cv2.GaussianBlur(hgt, (0, 0), 1.0))
        n = np.dstack([-gx * 6, -gy * 6, np.ones_like(gx)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        L = unit([-0.5, -0.6, 0.6])
        lam = np.clip(n @ L, 0, 1)
        spec = np.clip(n @ unit(L + [0, 0, 1]), 0, 1) ** 40
        yy = (np.arange(h)[:, None] - y) / (150 * s)
        steel = np.dstack([0.55 + 0.25 * (1 - yy), 0.52 + 0.2 * (1 - yy), 0.50 + 0.15 * (1 - yy)])
        col = steel * (0.25 + 0.9 * lam)[..., None] + spec[..., None] * 2.5
        rim = np.clip(1 - inside / (2.5 * s), 0, 1) * (m > 0.5)
        col += rim[..., None] * np.array([1.6, 0.25, 0.05])
        sub = Image.new("L", (w, h), 0)
        f2 = ImageFont.truetype(str(FONTS / "DejaVuSans-Bold.ttf"), int(26 * s))
        txt = "T H E   M U L T I V E R S E   I S   B R E A K I N G"
        bb = f2.getbbox(txt)
        ImageDraw.Draw(sub).text(((w - (bb[2] - bb[0])) / 2 - bb[0], y + int(160 * s)), txt, font=f2, fill=255)
        sm = np.asarray(sub, np.float32) / 255
        return dict(m=m, col=col.astype(np.float32), sub=sm, y=y)

    # ------------------------------------------------------------ frame
    def frame(self, t):
        alien = self.alien_open(t)
        flicker = 0.0
        if 3.0 < t < 7.6:
            rng = np.random.default_rng(int(t * 12))
            flicker = float(rng.random() < 0.18 * seg(t, 3.0, 5.0)) * 0.9
        blackout = 140 * seg(t, 5.8, 8.6) ** 1.5
        lightning = 0.0
        for lt in (6.6, 7.4, 9.3, 10.6):
            if lt < t < lt + 0.25:
                lightning = max(lightning, float(np.exp(-(t - lt) / 0.06)) * 1.5)
        self._render(t, alien, blackout, flicker, lightning)
        sky = self._sky(t)
        m = self.mask[..., None]
        img = self.geo * m + sky * (1 - m)
        img += self.sprites(t, flicker, blackout)
        # the title
        if t > self.T_TITLE:
            T = self._title
            a = seg(t, self.T_TITLE, self.T_TITLE + 0.6)
            punch = 1 + 0.25 * np.exp(-(t - self.T_TITLE) / 0.15)
            glow = cv2.GaussianBlur(T["m"], (0, 0), 18 * self.s)[..., None] * np.array([1.2, 0.18, 0.04]) * 1.6
            img = img * (1 - 0.6 * (cv2.GaussianBlur(T["m"], (0, 0), 30 * self.s) * a)[..., None])
            img = img * (1 - T["m"][..., None] * a) + T["col"] * T["m"][..., None] * a * punch + glow * a
            sa = seg(t, self.T_TITLE + 0.8, self.T_TITLE + 1.6)
            img = img + T["sub"][..., None] * np.array([0.95, 0.9, 0.85]) * sa * 1.2
        img = bloom_lin(img, thresh=0.9, strength=0.55)
        out = to8(img, 1.05)
        # handheld drift and the shake when the sky breaks
        sh = 0.0
        if t > self.T_CRACK:
            sh = np.exp(-(t - self.T_CRACK) * 2.5) * 10 * self.s
        dx = np.sin(t * 0.8) * 3 * self.s + np.sin(t * 37) * sh
        dy = np.sin(t * 0.6 + 1) * 3 * self.s + np.sin(t * 29 + 2) * sh
        M = np.array([[1.01, 0, -self.w * 0.005 + dx], [0, 1.01, -self.h * 0.005 + dy]], np.float32)
        out = cv2.warpAffine(out, M, (self.w, self.h), borderMode=cv2.BORDER_REFLECT)
        out = chroma(out, 1.2)
        out = vignette(out, 0.45)
        # from the portal's white light into the street; fade out at the very end
        wf = 1 - seg(t, 0.0, 0.9)
        if wf > 0:
            out = (out.astype(np.float32) * (1 - wf) + 255 * wf).astype(np.uint8)
        bf = seg(t, self.DUR - 0.7, self.DUR)
        if bf > 0:
            out = (out.astype(np.float32) * (1 - bf)).astype(np.uint8)
        return grain(out, t, 4.5)
