"""A cup of tea built from the word for tea in 92 languages.

Words drift through a warm dark room and settle into a saucer, then a porcelain cup with a gilded rim and
a handle. Tea pours in from above as a falling column of words, the level rises and swirls, and steam
curls up. The camera dips to the surface of the tea, then the words split into the two great families,
'cha' and 'te', before everything warms back to a single cup."""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator

from .atlas import FONTS, Atlas
from .model import (FOOT, HANDLE, INNER, LIQUID, OUTER, RIM, SAUCER, STEAM, STREAM, T_POUR, build, level,
                    smooth, steam, stream, tea_surface, unit)
from .words import WORDS

W0, H0, FPS = 1080, 1920, 30
DUR = 32.0
T_DIVE = (15.4, 20.4)
T_SPLIT = (20.9, 26.4)
T_QUOTE = 26.8
UP = np.array([0.0, 1.0, 0.0])

PORCELAIN = np.array([0.98, 0.94, 0.88])
GOLD = np.array([1.0, 0.72, 0.28])
TEA = np.array([1.0, 0.50, 0.16])
STEAM_C = np.array([0.86, 0.88, 0.95])
FAM = {"cha": np.array([1.0, 0.46, 0.10]), "te": np.array([0.30, 0.74, 1.0]), "other": np.array([0.85, 0.45, 1.0])}


def seg(t, a, b):
    return float(smooth((t - a) / max(b - a, 1e-6)))


class Film:
    def __init__(self, scale=1.0, seed=11, n_words=18000):
        s = self.s = scale
        self.W, self.H = int(round(W0 * s / 2) * 2), int(round(H0 * s / 2) * 2)
        self.f = 2350.0 * s
        rng = np.random.default_rng(seed + 1)
        w, fill = build(n_words, int(100000 * max(scale, 0.5)), seed)
        self.w, self.fillp = w, fill
        self.n = len(w["P"])
        self.part = w["part"]
        self.atlas = Atlas()
        self.n_lang = len(WORDS)
        self.fam = np.array([x[3] for x in WORDS])
        self.n_cha = int((self.fam == "cha").sum())
        self.n_te = int((self.fam == "te").sum())
        self.tb = w["tb"]
        rank = np.empty(self.n)
        rank[np.argsort(self.tb)] = np.arange(self.n) / self.n
        lim = np.clip(4 + rank * self.n_lang * 1.7, 4, self.n_lang).astype(int)
        self.word = (rng.random(self.n) * lim).astype(np.int32)
        self.lang_t = np.array([self.tb[self.word == i].min() for i in range(self.n_lang)])
        self.famcol = np.array([FAM[self.fam[i]] for i in self.word])
        base = np.tile(PORCELAIN, (self.n, 1))
        base[self.part == INNER] = PORCELAIN * np.array([1.0, 0.96, 0.9])
        base[self.part == RIM] = GOLD * 1.3
        base[(self.part == SAUCER) & (w["r"] > 0.575)] = GOLD * 1.2
        base[np.isin(self.part, (LIQUID, STREAM))] = TEA * 1.2
        base[self.part == STEAM] = STEAM_C
        self.col0 = base
        sz = np.full(self.n, 0.0072)
        sz[self.part == SAUCER] = 0.0080
        sz[self.part == RIM] = 0.0040
        sz[self.part == HANDLE] = 0.0052
        sz[self.part == FOOT] = 0.0050
        sz[self.part == LIQUID] = 0.0070
        sz[self.part == STREAM] = 0.0060
        sz[self.part == STEAM] = 0.0060
        self.size = sz * rng.uniform(0.82, 1.18, self.n)
        fc = np.tile(PORCELAIN * 0.5, (len(fill["P"]), 1))
        fc[fill["part"] == RIM] = GOLD * 0.7
        fc[(fill["part"] == SAUCER) & (fill["r"] > 0.575)] = GOLD * 0.65
        fc[fill["part"] == LIQUID] = TEA * 0.75
        self.fcol = fc
        self.fl = rng.uniform(0.9, 1.6, self.n)
        self.S0 = np.stack([rng.uniform(-1.0, 1.0, self.n), rng.uniform(-0.3, 1.5, self.n), rng.uniform(-0.7, 1.0, self.n)], 1)
        self.Sv = rng.normal(0, 0.02, (self.n, 3))
        self.flies = ~np.isin(self.part, (STREAM, STEAM))
        self.storm = (rng.random(self.n) < 0.10) & self.flies
        self.keep = rng.random(self.n)
        self.ph = rng.uniform(0, 6.28, self.n)
        self.rot = rng.normal(0, 0.25, self.n)
        self._cam_path()
        self._room(rng)
        self._fonts()

    # ------------------------------------------------------------- camera
    def _yaw(self, t):
        return -0.55 + 0.025 * t + 0.06 * np.sin(t * 0.25)

    def _cam_path(self):
        K = np.array([(0.0, 2.75, 0.40, 0.30), (3.0, 2.50, 0.32, 0.36), (8.0, 2.55, 0.48, 0.40),
                      (T_DIVE[0], 2.55, 0.52, 0.40), (T_DIVE[1], 2.60, 0.52, 0.38), (DUR, 2.75, 0.50, 0.34)])
        self._c = [PchipInterpolator(K[:, 0], K[:, j]) for j in range(1, 4)]

    def camera(self, t):
        D, ty, el = (float(c(t)) for c in self._c)
        yaw = self._yaw(t)
        tgt = np.array([0.0, ty, 0.0])
        pos = tgt + D * np.array([np.sin(yaw) * np.cos(el), np.sin(el), np.cos(yaw) * np.cos(el)])
        k = seg(t, T_DIVE[0], T_DIVE[0] + 2.2) * (1 - seg(t, T_DIVE[1] - 2.0, T_DIVE[1]))
        if k > 0:
            h = level(t)
            ctgt = np.array([-0.02, h + 0.05, 0.03])
            dirn = unit(np.array([np.sin(yaw) * 0.55, 0.85, np.cos(yaw) * 0.55]))
            close = ctgt + dirn * (0.62 - 0.08 * seg(t, T_DIVE[0] + 2.2, T_DIVE[1] - 2.0))
            pos = pos * (1 - k) + close * k
            tgt = tgt * (1 - k) + ctgt * k
        fwd = unit(tgt - pos)
        right = unit(np.cross(fwd, UP))
        up = np.cross(right, fwd)
        return pos, right, up, fwd, k

    def project(self, P, cam):
        pos, right, up, fwd, _ = cam
        d = P - pos
        xc, yc, z = d @ right, d @ up, d @ fwd
        z = np.maximum(z, 1e-3)
        return self.W / 2 + self.f * xc / z, self.H * 0.52 - self.f * yc / z, z, xc, yc

    def jac(self, T, cam, xc, yc, z):
        pos, right, up, fwd, _ = cam
        tr, tu, tf = T @ right, T @ up, T @ fwd
        return self.f * (tr * z - xc * tf) / (z * z), -self.f * (tu * z - yc * tf) / (z * z)

    # ------------------------------------------------------------- room
    def _room(self, rng):
        W, H = self.W, self.H
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        room = np.zeros((H, W, 3), np.float32) + np.array([0.010, 0.006, 0.004])
        # a soft warm window light, upper left
        r = np.hypot(xx - W * 0.1, yy - H * 0.12) / self.s
        room += (np.exp(-r / 600) * 0.05)[..., None] * np.array([1.0, 0.78, 0.55])
        # dust motes in the light
        n = int(700 * self.s * self.s) + 150
        x, y = rng.uniform(0, W, n), rng.uniform(0, H, n)
        st = np.zeros((H, W), np.float32)
        np.add.at(st, (y.astype(int), x.astype(int)), rng.pareto(2.8, n) * 0.06 * np.exp(-np.hypot(x - W * 0.15, y - H * 0.2) / (700 * self.s)))
        room += cv2.GaussianBlur(st, (0, 0), 0.8 * self.s + 0.3)[..., None] * 3 * np.array([1.0, 0.85, 0.6])
        self.room = room

    def table_glow(self, cam, buf, t):
        x, y, z, _, _ = self.project(np.array([[0, 0.0, 0]]), cam)
        yy, xx = np.ogrid[0:self.H, 0:self.W]
        sx = 0.95 * self.f / z[0]
        sy = sx * 0.33
        g = np.exp(-(((xx - x[0]) / sx) ** 2 + ((yy - y[0]) / sy) ** 2))
        buf += (g * 0.05 * seg(t, 0.8, 2.5) * (1 - cam[4]))[..., None] * np.array([1.0, 0.62, 0.30])

    # ------------------------------------------------------------- anchors at time t
    def anchors(self, t):
        w = self.w
        P, A, N = w["P"].copy(), w["A"].copy(), w["N"].copy()
        vis = np.ones(self.n)
        grow = np.ones(self.n)
        m = self.part == LIQUID
        P[m], A[m] = tea_surface(w["r"][m], w["th"][m], t)
        m = self.part == STREAM
        P[m], A[m], vis[m] = stream(w["ph"][m], w["th"][m], w["r"][m], t)
        m = self.part == STEAM
        P[m], A[m], vis[m], grow[m] = steam(w["ph"][m], w["th"][m], w["r"][m], t, wind=0.08 * np.sin(t * 0.4))
        # tea words below the rising level are not there yet
        return P, A, N, vis, grow

    # ------------------------------------------------------------- words
    def words(self, t, cam, buf):
        P, A, N, vis, grow = self.anchors(t)
        u = (t - (self.tb - self.fl)) / self.fl
        uu = np.clip(u, 0, 1)
        e = uu * uu * uu * (uu * (uu * 6 - 15) + 10)
        e = np.where(self.flies, e, 1.0)
        landed = u >= 1
        flying = (u > 0) & ~landed & self.flies
        S = self.S0 + self.Sv * t
        Pw = S + (P - S) * e[:, None]
        x, y, z, xc, yc = self.project(Pw, cam)
        D = unit(np.cross(A, N))
        ux, uy = self.jac(A, cam, xc, yc, z)
        vx, vy = self.jac(D, cam, xc, yc, z)
        sc = self.f / z
        size = self.size * grow * (1 + 1.5 * (1 - e))
        UX = (ux * e + sc * (1 - e)) * size
        UY = uy * e * size
        VX = vx * e * size
        VY = (vy * e + sc * (1 - e)) * size
        # steam and the pour are seen face-on: steam drifts at a slight angle, the pour reads downward
        bb = np.isin(self.part, (STEAM, STREAM))
        ang = np.where(self.part == STREAM, np.pi / 2, self.rot + 0.3 * np.sin(t * 0.8 + self.ph))
        UX = np.where(bb, sc * size * np.cos(ang), UX)
        UY = np.where(bb, sc * size * np.sin(ang), UY)
        VX = np.where(bb, -sc * size * np.sin(ang), VX)
        VY = np.where(bb, sc * size * np.cos(ang), VY)
        flip = (UX < 0) & ~bb
        UX, UY, VX, VY = np.where(flip, -UX, UX), np.where(flip, -UY, UY), np.where(flip, -VX, VX), np.where(flip, -VY, VY)
        mir = UX * VY - UY * VX < 0
        VX, VY = np.where(mir, -VX, VX), np.where(mir, -VY, VY)
        text_px = np.sqrt(VX * VX + VY * VY)
        view = unit(cam[0] - P)
        facing = np.sum(N * view, 1)
        shade = np.where(bb, 1.0, np.where(facing > 0, 0.45 + 0.65 * facing, 0.12 + 0.08 * (1 + facing)))
        hot = np.exp(-np.maximum(t - self.tb, 0) / 0.45) * landed * self.flies
        b = np.where(landed, shade * (0.92 + 0.08 * np.sin(t * 1.7 + self.ph)),
                     np.where(flying, 0.6 + 0.9 * np.sin(np.pi * uu), np.where(self.storm & (t < 6), 0.5, 0.0)))
        b = b * vis * np.where(self.part == STEAM, 0.75, 1.0)
        # the split into 'cha' and 'te'
        k = seg(t, T_SPLIT[0], T_SPLIT[0] + 1.0) * (1 - seg(t, T_SPLIT[1], T_SPLIT[1] + 1.2))
        col = self.col0 * (1 - k) + self.famcol * 1.25 * k
        c = col * b[:, None] + hot[:, None] * np.array([1.0, 0.92, 0.8]) * 1.3
        near = cam[4]
        if near > 0.01:
            dfoc = np.linalg.norm(cam[0] - np.array([-0.02, level(t), 0.03]))
            foc = np.exp(-((z - dfoc) / 0.12) ** 2)
            thin = (self.keep < 1 - 0.55 * near) | (foc > 0.5) & (self.keep < 1 - 0.25 * near)
            c = c * ((1 - near) + near * (0.15 + 0.85 * foc) * thin)[:, None]
        c = c * 0.30
        m = (c.max(1) > 1e-4) & (x > -400) & (x < self.W + 400) & (y > -400) & (y < self.H + 400) & (text_px > 0.35) & (z > 0.05)
        self.atlas.draw(buf, x[m].astype(np.float32), y[m].astype(np.float32), UX[m].astype(np.float32), UY[m].astype(np.float32),
                        VX[m].astype(np.float32), VY[m].astype(np.float32), np.minimum(text_px[m], 400).astype(np.float32),
                        c[m].astype(np.float32), self.word[m])
        # steam haze
        ms = (self.part == STEAM) & (vis > 0.01)
        if ms.any():
            h2 = np.zeros((self.H // 4, self.W // 4), np.float32)
            xs, ys = x[ms] / 4, y[ms] / 4
            ok = (xs >= 0) & (xs < self.W // 4) & (ys >= 0) & (ys < self.H // 4)
            np.add.at(h2, (ys[ok].astype(int), xs[ok].astype(int)), (vis[ms] * grow[ms])[ok])
            h2 = cv2.GaussianBlur(h2, (0, 0), 4 * self.s + 1)
            buf += cv2.resize(h2, (self.W, self.H))[..., None] * STEAM_C * 0.05 * (1 - 0.5 * near)
        return int(landed.sum())

    # ------------------------------------------------------------- the soft body under the words
    def fill(self, t, cam, buf):
        f = self.fillp
        P = f["P"].copy()
        m = f["part"] == LIQUID
        P[m], _ = tea_surface(f["r"][m], f["th"][m], t)
        x, y, z, _, _ = self.project(P, cam)
        vis = smooth((t - f["tb"] - 0.3) / 0.5)
        facing = np.sum(f["N"] * unit(cam[0] - P), 1)
        shade = np.where(facing > 0, 0.35 + 0.75 * facing, 0.05)
        rim = (1 - np.abs(facing)) ** 3 * 0.9
        k = seg(t, T_SPLIT[0], T_SPLIT[0] + 1.0) * (1 - seg(t, T_SPLIT[1], T_SPLIT[1] + 1.2))
        c = self.fcol * ((shade + rim) * (1 - 0.6 * k))[:, None]
        r = 0.006 * self.f / z / 2
        wgt = vis * np.clip(r / 1.5, 0.3, 40) ** 2
        near = cam[4]
        ok = (x >= 0) & (x < self.W) & (y >= 0) & (y < self.H) & (z > 0.05) & (wgt > 1e-4)
        if not ok.any():
            return
        layer = np.zeros((self.H // 2, self.W // 2, 3), np.float32)
        xi, yi = (x[ok] / 2).astype(int), (y[ok] / 2).astype(int)
        for ch in range(3):
            np.add.at(layer[..., ch], (yi, xi), (c[ok, ch] * wgt[ok]).astype(np.float32))
        sig = float(np.clip(np.median(r[ok]) * 0.7, 0.8, 8))
        layer = cv2.GaussianBlur(layer, (0, 0), sig)
        buf += cv2.resize(layer, (self.W, self.H), interpolation=cv2.INTER_LINEAR) * 0.07 * (1 - 0.5 * near)

    # ------------------------------------------------------------- overlay
    def _fonts(self):
        P = lambda v: int(round(v * self.s))
        self.Pz = P
        RQ = ImageFont.Layout.RAQM
        self.f_cap = ImageFont.truetype(str(FONTS / "NotoSerif-Italic.ttf"), P(50), layout_engine=RQ)
        self.f_lab = ImageFont.truetype(str(FONTS / "Poppins-Regular.ttf"), P(24), layout_engine=RQ)
        self.f_num = ImageFont.truetype(str(FONTS / "Poppins-Bold.ttf"), P(50), layout_engine=RQ)
        self.f_fam = ImageFont.truetype(str(FONTS / "Poppins-Bold.ttf"), P(40), layout_engine=RQ)
        self.f_fs = ImageFont.truetype(str(FONTS / "Poppins-Regular.ttf"), P(28), layout_engine=RQ)
        self.f_q = ImageFont.truetype(str(FONTS / "NotoSerif-Italic.ttf"), P(44), layout_engine=RQ)

    def centre(self, d, y, text, font, fill):
        bb = d.textbbox((0, 0), text, font=font)
        d.text((self.W / 2 - (bb[2] - bb[0]) / 2 - bb[0], y), text, font=font, fill=fill)

    def overlay(self, t, img, landed):
        P = self.Pz
        im = Image.fromarray(img)
        d = ImageDraw.Draw(im)
        for i, line in enumerate(("A cup of tea built with", f"{self.n:,} words in {self.n_lang} languages")):
            y = P(100) + i * P(64)
            bb = d.textbbox((0, 0), line, font=self.f_cap)
            x = self.W / 2 - (bb[2] - bb[0]) / 2 - bb[0]
            d.text((x + P(2), y + P(3)), line, font=self.f_cap, fill=(0, 0, 0))
            d.text((x, y), line, font=self.f_cap, fill=(252, 244, 232))
        nl = int((self.lang_t <= t).sum())
        x0, y0 = P(54), P(280)
        for j, (lab, val, tot) in enumerate((("words", f"{min(landed, self.n):,}", f"/ {self.n:,}"), ("languages", f"{nl}", f"/ {self.n_lang}"))):
            yy = y0 + j * P(110)
            d.text((x0, yy), lab, font=self.f_lab, fill=(150, 140, 130))
            d.text((x0 - P(2), yy + P(24)), val, font=self.f_num, fill=(245, 240, 232))
            bb = d.textbbox((0, 0), val, font=self.f_num)
            d.text((x0 + P(8) + bb[2], yy + P(48)), tot, font=self.f_lab, fill=(150, 140, 130))
        k = seg(t, T_SPLIT[0] + 0.3, T_SPLIT[0] + 1.1) * (1 - seg(t, T_SPLIT[1], T_SPLIT[1] + 0.8))
        if k > 0:
            ytop = self.H - P(430)
            self.centre(d, ytop, "Almost every language says it one of two ways:", self.f_fs, tuple(int(220 * k) for _ in range(3)))
            for i, (fam, name, how, n) in enumerate((("cha", "cha · chai · çay · chá", "came mostly over land", self.n_cha),
                                                     ("te", "tea · thé · té · Tee", "came mostly by sea", self.n_te))):
                y = ytop + P(62) + i * P(110)
                cc = tuple(int(255 * min(1, v) * k) for v in FAM[fam])
                line = f"{name}"
                bb = d.textbbox((0, 0), line, font=self.f_fam)
                wl = bb[2] - bb[0]
                x = self.W / 2 - wl / 2 + P(16)
                d.ellipse([x - P(40), y + P(14), x - P(16), y + P(38)], fill=cc)
                d.text((x - bb[0], y), line, font=self.f_fam, fill=cc)
                self.centre(d, y + P(54), f"{n} languages  ·  {how}", self.f_fs, tuple(int(200 * k) for _ in range(3)))
        qa = seg(t, T_QUOTE, T_QUOTE + 1.2)
        if qa > 0:
            for i, line in enumerate(("Two words for it.", "One cup for everyone.")):
                c = int(240 * qa)
                self.centre(d, self.H - P(330) + i * P(62), line, self.f_q, (c, int(c * 0.96), int(c * 0.9)))
        return np.asarray(im)

    # ------------------------------------------------------------- frame
    def frame(self, t):
        cam = self.camera(t)
        img = (self.room * (1 - 0.5 * cam[4])).astype(np.float32)
        self.table_glow(cam, img, t)
        self.fill(t, cam, img)
        landed = self.words(t, cam, img)
        small = cv2.resize(img, (self.W // 4, self.H // 4), interpolation=cv2.INTER_AREA)
        b = np.maximum(small - 0.35, 0)
        glow = cv2.GaussianBlur(b, (0, 0), 2.0 * self.s + 0.5) * 0.5 + cv2.GaussianBlur(b, (0, 0), 8 * self.s + 0.5) * 0.45
        img = img + cv2.resize(glow, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        out = 1 - np.exp(-img * 1.5)
        out = (np.power(np.clip(out, 0, 1), 1 / 1.25) * 255).astype(np.uint8)
        out = self.overlay(t, out, landed)
        fade = seg(t, 0, 0.4) * (1 - seg(t, DUR - 0.6, DUR))
        if fade < 1:
            out = (out.astype(np.float32) * fade).astype(np.uint8)
        return out
