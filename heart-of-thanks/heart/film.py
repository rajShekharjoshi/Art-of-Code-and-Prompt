"""A heart built from 'thank you' in 111 languages.

Words fall out of the dark and build an anatomical heart from the apex up: ventricles, atria, the aortic
arch, pulmonary arteries and veins, then the coronary arteries trace themselves in gold. The monitor shows a
flat line, then the first beat. An electrical wave runs over the surface with every beat, the camera dives
close enough to read the muscle, and the heart keeps beating under a closing line."""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator

from .atlas import FONTS, Atlas
from .model import (AORTA, AUR, CAVA, CORON, LA, LV, PERIOD, PULM, PVEIN, RA, RV, activation, beat_curves,
                    build, deform, phase, smooth, unit)
from .words import WORDS

W0, H0, FPS = 1080, 1920, 30
DUR = 32.0
T_FLAT = 7.6
T_BEAT = 9.3
T_DIVE = (14.6, 19.8)
T_QUOTE = 25.6
UP = np.array([0.0, 1.0, 0.0])

COL = {LV: (1.0, 0.10, 0.16), RV: (1.0, 0.13, 0.19), RA: (1.0, 0.22, 0.34), LA: (1.0, 0.20, 0.32),
       AUR: (1.0, 0.26, 0.38), AORTA: (1.0, 0.30, 0.20), PULM: (0.38, 0.50, 1.0), CAVA: (0.34, 0.44, 1.0),
       PVEIN: (0.80, 0.34, 0.62), CORON: (1.0, 0.74, 0.30)}
SIZE = {LV: 0.0068, RV: 0.0068, RA: 0.0060, LA: 0.0060, AUR: 0.0048, AORTA: 0.0060, PULM: 0.0058,
        CAVA: 0.0058, PVEIN: 0.0042, CORON: 0.0046}


def seg(t, a, b):
    return float(smooth((t - a) / max(b - a, 1e-6)))


def ecg(ph):
    """A clean PQRST trace for a cycle phase."""
    g = lambda c, w, a: a * np.exp(-((ph - c) / w) ** 2)
    return (g(0.06, 0.025, 0.12) + g(0.135, 0.008, -0.10) + g(0.155, 0.009, 1.0) + g(0.175, 0.010, -0.25)
            + g(0.40, 0.045, 0.28))


class Film:
    def __init__(self, scale=1.0, seed=7, n_words=20000):
        s = self.s = scale
        self.W, self.H = int(round(W0 * s / 2) * 2), int(round(H0 * s / 2) * 2)
        self.f = 2350.0 * s
        rng = np.random.default_rng(seed + 1)
        w, fill = build(n_words, int(110000 * max(scale, 0.5)), seed)
        self.w, self.fillp = w, fill
        self.n = len(w["P"])
        self.part = w["part"]
        self.col0 = np.array([COL[p] for p in self.part])
        self.size = np.array([SIZE[p] for p in self.part]) * rng.uniform(0.82, 1.18, self.n)
        self.fcol = np.array([COL[p] for p in fill["part"]]) * 0.55
        self.act = activation(w["P"], self.part)
        self.fact = activation(fill["P"], fill["part"])
        self.atlas = Atlas()
        self.n_lang = len(WORDS)
        self.tb = w["tb"]
        rank = np.empty(self.n)
        rank[np.argsort(self.tb)] = np.arange(self.n) / self.n
        lim = np.clip(4 + rank * self.n_lang * 1.7, 4, self.n_lang).astype(int)
        self.word = (rng.random(self.n) * lim).astype(np.int32)
        self.lang_t = np.array([self.tb[self.word == i].min() for i in range(self.n_lang)])
        self.fl = rng.uniform(0.9, 1.6, self.n)
        self.S0 = np.stack([rng.uniform(-0.9, 0.9, self.n), rng.uniform(-0.7, 1.1, self.n), rng.uniform(-0.6, 1.0, self.n)], 1)
        self.Sv = rng.normal(0, 0.02, (self.n, 3))
        self.storm = rng.random(self.n) < 0.10
        self.keep = rng.random(self.n)
        self.ph = rng.uniform(0, 6.28, self.n)
        # the point on the left anterior descending artery the camera dives to
        c = np.where(self.part == CORON)[0]
        k = c[np.argmin(np.linalg.norm(w["P"][c] - np.array([0.10, -0.10, 0.28]), axis=1))]
        self.hero = int(k)
        self._cam_path()
        self._sky(rng)
        self._fonts()

    # ------------------------------------------------------------- camera
    def _yaw(self, t):
        return -0.32 + 0.022 * t + 0.08 * np.sin(t * 0.23)

    def _cam_path(self):
        K = np.array([(0.0, 3.0, 0.14, 0.05), (2.0, 2.85, 0.12, 0.06), (8.0, 2.72, 0.17, 0.08),
                      (T_DIVE[0], 2.68, 0.17, 0.08), (T_DIVE[1], 2.72, 0.17, 0.09), (DUR, 2.85, 0.18, 0.06)])
        self._c = [PchipInterpolator(K[:, 0], K[:, j]) for j in range(1, 4)]

    def beat_phase(self, t):
        return phase(t, T_BEAT)

    def camera(self, t):
        D, ty, el = (float(c(t)) for c in self._c)
        yaw = self._yaw(t)
        tgt = np.array([0.0, ty, 0.0])
        pos = tgt + D * np.array([np.sin(yaw) * np.cos(el), np.sin(el), np.cos(yaw) * np.cos(el)])
        k = seg(t, T_DIVE[0], T_DIVE[0] + 2.2) * (1 - seg(t, T_DIVE[1] - 2.0, T_DIVE[1]))
        if k > 0:
            w = self.w
            i = slice(self.hero, self.hero + 1)
            ph = self.beat_phase(t)
            P = deform(w["P"][i], w["part"][i], w["core"][i], ph, 0.6)[0]
            N = unit(w["P"][self.hero] / np.linalg.norm(w["P"][self.hero]) * 0.5 + np.array([0.0, 0.1, 1.0]))
            close = P + N * (0.56 - 0.06 * seg(t, T_DIVE[0] + 2.2, T_DIVE[1] - 2.0))
            pos = pos * (1 - k) + close * k
            tgt = tgt * (1 - k) + P * k
        fwd = unit(tgt - pos)
        right = unit(np.cross(fwd, UP))
        up = np.cross(right, fwd)
        return pos, right, up, fwd, k

    def project(self, P, cam):
        pos, right, up, fwd, _ = cam
        d = P - pos
        xc, yc, z = d @ right, d @ up, d @ fwd
        z = np.maximum(z, 1e-3)
        return self.W / 2 + self.f * xc / z, self.H * 0.50 - self.f * yc / z, z, xc, yc

    def jac(self, T, cam, xc, yc, z):
        pos, right, up, fwd, _ = cam
        tr, tu, tf = T @ right, T @ up, T @ fwd
        return self.f * (tr * z - xc * tf) / (z * z), -self.f * (tu * z - yc * tf) / (z * z)

    # ------------------------------------------------------------- background
    def _sky(self, rng):
        W, H = self.W, self.H
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.hypot(xx - W / 2, yy - H * 0.50) / self.s
        sky = np.zeros((H, W, 3), np.float32)
        sky += (np.exp(-r / 520) * 0.016)[..., None] * np.array([1.0, 0.25, 0.30])
        sky += np.array([0.006, 0.004, 0.007])
        n = int(900 * self.s * self.s) + 200
        x, y = rng.uniform(0, W, n), rng.uniform(0, H, n)
        st = np.zeros((H, W), np.float32)
        np.add.at(st, (y.astype(int), x.astype(int)), rng.pareto(2.8, n) * 0.08)
        sky += cv2.GaussianBlur(st, (0, 0), 0.6 * self.s + 0.3)[..., None] * 3 * np.array([1.0, 0.7, 0.75])
        self.sky = sky
        self.halo = (np.exp(-r / 300) * 0.06)[..., None] * np.array([1.0, 0.22, 0.26])

    # ------------------------------------------------------------- words
    def words(self, t, cam, buf, ph):
        w = self.w
        P = deform(w["P"], self.part, w["core"], ph)
        u = (t - (self.tb - self.fl)) / self.fl
        uu = np.clip(u, 0, 1)
        e = uu * uu * uu * (uu * (uu * 6 - 15) + 10)
        landed = u >= 1
        flying = (u > 0) & ~landed
        S = self.S0 + self.Sv * t
        Pw = S + (P - S) * e[:, None]
        x, y, z, xc, yc = self.project(Pw, cam)
        A, N = w["A"], w["N"]
        D = unit(np.cross(A, N))
        ux, uy = self.jac(A, cam, xc, yc, z)
        vx, vy = self.jac(D, cam, xc, yc, z)
        sc = self.f / z
        big = 1 + 1.5 * (1 - e)
        UX = (ux * e + sc * (1 - e)) * self.size * big
        UY = uy * e * self.size * big
        VX = vx * e * self.size * big
        VY = (vy * e + sc * (1 - e)) * self.size * big
        flip = UX < 0
        UX, UY, VX, VY = np.where(flip, -UX, UX), np.where(flip, -UY, UY), np.where(flip, -VX, VX), np.where(flip, -VY, VY)
        mir = UX * VY - UY * VX < 0
        VX, VY = np.where(mir, -VX, VX), np.where(mir, -VY, VY)
        text_px = np.sqrt(VX * VX + VY * VY)
        view = unit(cam[0] - P)
        facing = np.sum(N * view, 1)
        # the far side of the heart is seen through the near side, dimmer
        shade = np.where(facing > 0, 0.45 + 0.65 * facing, 0.10 + 0.06 * (1 + facing))
        hot = np.exp(-np.maximum(t - self.tb, 0) / 0.45) * landed
        b = np.where(landed, shade * (0.92 + 0.08 * np.sin(t * 1.7 + self.ph)),
                     np.where(flying, 0.6 + 0.9 * np.sin(np.pi * uu), np.where(self.storm & (t < 6), 0.5, 0.0)))
        c = self.col0 * b[:, None] + hot[:, None] * np.array([1.0, 0.9, 0.8]) * 1.3
        if ph >= 0:
            wave = np.exp(-((ph - self.act) / 0.03) ** 2) * landed
            _, sys, _ = beat_curves(ph)
            c = c * (1 + 0.35 * sys) + wave[:, None] * np.array([1.0, 0.85, 0.65]) * 1.6 * shade[:, None]
        near = cam[4]
        if near > 0.01:
            dfoc = np.linalg.norm(Pw[self.hero] - cam[0])
            foc = np.exp(-((z - dfoc) / 0.07) ** 2)
            thin = (self.keep < 1 - 0.6 * near) | (foc > 0.5) & (self.keep < 1 - 0.35 * near)
            c = c * ((1 - near) + near * (0.10 + 0.9 * foc) * thin * (facing > 0))[:, None]
        c = c * (0.19 + 0.02 * near)
        m = (c.max(1) > 1e-4) & (x > -400) & (x < self.W + 400) & (y > -400) & (y < self.H + 400) & (text_px > 0.35) & (z > 0.02)
        self.atlas.draw(buf, x[m].astype(np.float32), y[m].astype(np.float32), UX[m].astype(np.float32), UY[m].astype(np.float32),
                        VX[m].astype(np.float32), VY[m].astype(np.float32), np.minimum(text_px[m], 400).astype(np.float32),
                        c[m].astype(np.float32), self.word[m])
        return int(landed.sum())

    # ------------------------------------------------------------- the soft body under the words
    def fill(self, t, cam, buf, ph):
        f = self.fillp
        P = deform(f["P"], f["part"], f["core"], ph)
        x, y, z, _, _ = self.project(P, cam)
        vis = smooth((t - f["tb"] - 0.3) / 0.5)
        facing = np.sum(f["N"] * unit(cam[0] - P), 1)
        shade = np.where(facing > 0, 0.3 + 0.8 * facing, 0.03)
        rim = (1 - np.abs(facing)) ** 3 * 0.8
        c = self.fcol * (shade + rim)[:, None]
        if ph >= 0:
            wave = np.exp(-((ph - self.fact) / 0.035) ** 2)
            _, sys, _ = beat_curves(ph)
            c = c * (1 + 0.4 * sys) + wave[:, None] * np.array([1.0, 0.8, 0.6]) * 0.9 * (facing > 0)[:, None]
        r = 0.006 * self.f / z / 2
        wgt = vis * np.clip(r / 1.5, 0.3, 40) ** 2
        near = cam[4]
        if near > 0.01:
            dfoc = np.linalg.norm(cam[0] - P[np.argmin(np.linalg.norm(f["P"] - self.w["P"][self.hero], axis=1))])
            wgt = wgt * ((1 - near) + near * (0.10 + 0.9 * np.exp(-((z - dfoc) / 0.06) ** 2)))
        h, w_ = self.H // 2, self.W // 2
        ok = (x >= 0) & (x < self.W) & (y >= 0) & (y < self.H) & (z > 0.03) & (wgt > 1e-4)
        if not ok.any():
            return
        layer = np.zeros((h, w_, 3), np.float32)
        xi, yi = (x[ok] / 2).astype(int), (y[ok] / 2).astype(int)
        for ch in range(3):
            np.add.at(layer[..., ch], (yi, xi), (c[ok, ch] * wgt[ok]).astype(np.float32))
        sig = float(np.clip(np.median(r[ok]) * 0.7, 0.8, 8))
        layer = cv2.GaussianBlur(layer, (0, 0), sig)
        buf += cv2.resize(layer, (self.W, self.H), interpolation=cv2.INTER_LINEAR) * 0.055 * (1 - 0.5 * near)

    # ------------------------------------------------------------- the heart monitor
    def monitor(self, t, buf):
        if t < T_FLAT:
            return None
        a = seg(t, T_FLAT, T_FLAT + 0.6) * (1 - 0.85 * seg(t, T_DIVE[0], T_DIVE[0] + 1.0) * (1 - seg(t, T_DIVE[1] - 1.0, T_DIVE[1])))
        W, H, s = self.W, self.H, self.s
        y0 = H - 250 * s
        amp = 120 * s
        span = 2.6                                     # seconds across the screen
        xs = np.linspace(0, W, int(W / 2))
        ts = t - span + xs / W * span
        vals = np.array([ecg(phase(tt, T_BEAT)) if tt >= T_BEAT else 0.0 for tt in ts])
        pts = np.stack([xs, y0 - vals * amp], 1)
        layer = np.zeros((H, W), np.float32)
        fade = np.clip(xs / (W * 0.85), 0, 1) ** 1.5
        for i in range(len(pts) - 1):
            cv2.line(layer, tuple((pts[i] * 4).astype(int)), tuple((pts[i + 1] * 4).astype(int)), float(fade[i]), max(1, int(2.5 * s)),
                     cv2.LINE_AA, shift=2)
        head = pts[-1]
        cv2.circle(layer, tuple(head.astype(int)), max(2, int(5 * s)), 1.5, -1, cv2.LINE_AA)
        g = cv2.GaussianBlur(layer, (0, 0), 7 * s + 0.5) * 1.8 + layer
        buf += (g * a * 0.55)[..., None] * np.array([1.0, 0.30, 0.38])
        return y0

    # ------------------------------------------------------------- overlay
    def _fonts(self):
        P = lambda v: int(round(v * self.s))
        self.Pz = P
        RA_ = ImageFont.Layout.RAQM
        self.f_cap = ImageFont.truetype(str(FONTS / "NotoSerif-Italic.ttf"), P(50), layout_engine=RA_)
        self.f_lab = ImageFont.truetype(str(FONTS / "Poppins-Regular.ttf"), P(24), layout_engine=RA_)
        self.f_num = ImageFont.truetype(str(FONTS / "Poppins-Bold.ttf"), P(50), layout_engine=RA_)
        self.f_bpm = ImageFont.truetype(str(FONTS / "Poppins-Bold.ttf"), P(34), layout_engine=RA_)
        self.f_q = ImageFont.truetype(str(FONTS / "NotoSerif-Italic.ttf"), P(42), layout_engine=RA_)

    def overlay(self, t, img, landed, y_mon):
        P = self.Pz
        im = Image.fromarray(img)
        d = ImageDraw.Draw(im)
        for i, line in enumerate(("A heart built with", f"{self.n:,} thank-yous in {self.n_lang} languages")):
            bb = d.textbbox((0, 0), line, font=self.f_cap)
            x, y = self.W / 2 - (bb[2] - bb[0]) / 2 - bb[0], P(100) + i * P(64)
            d.text((x + P(2), y + P(3)), line, font=self.f_cap, fill=(0, 0, 0))
            d.text((x, y), line, font=self.f_cap, fill=(252, 240, 236))
        nl = int((self.lang_t <= t).sum())
        x0, y0 = P(54), P(280)
        for j, (lab, val, tot) in enumerate((("thank-yous", f"{landed:,}", f"/ {self.n:,}"), ("languages", f"{nl}", f"/ {self.n_lang}"))):
            yy = y0 + j * P(110)
            d.text((x0, yy), lab, font=self.f_lab, fill=(150, 140, 140))
            d.text((x0 - P(2), yy + P(24)), val, font=self.f_num, fill=(245, 240, 240))
            bb = d.textbbox((0, 0), val, font=self.f_num)
            d.text((x0 + P(8) + bb[2], yy + P(48)), tot, font=self.f_lab, fill=(150, 140, 140))
        if y_mon is not None:
            a = seg(t, T_FLAT, T_FLAT + 0.6)
            ph = self.beat_phase(t)
            bpm = "--" if t < T_BEAT else f"{int(round(60 / PERIOD))}"
            pulse = 1.0 if ph < 0 else 0.7 + 0.3 * np.exp(-((ph - 0.16) / 0.06) ** 2)
            c = (int(255 * a * pulse), int(90 * a * pulse), int(105 * a * pulse))
            txt = f"{bpm} bpm"
            bb = d.textbbox((0, 0), txt, font=self.f_bpm)
            d.text((self.W - P(54) - (bb[2] - bb[0]), y_mon + P(36)), txt, font=self.f_bpm, fill=c)
        qa = seg(t, T_QUOTE, T_QUOTE + 1.2)
        if qa > 0:
            for i, line in enumerate(("Gratitude is the one language", "every heart already speaks.")):
                bb = d.textbbox((0, 0), line, font=self.f_q)
                c = int(240 * qa)
                d.text((self.W / 2 - (bb[2] - bb[0]) / 2 - bb[0], self.H - P(470) + i * P(58)), line, font=self.f_q, fill=(c, int(c * 0.95), int(c * 0.95)))
        return np.asarray(im)

    # ------------------------------------------------------------- frame
    def frame(self, t):
        cam = self.camera(t)
        ph = self.beat_phase(t)
        _, sys, _ = beat_curves(ph)
        img = self.sky * (1 - 0.6 * cam[4]) + self.halo * seg(t, 3, 9) * (1 + 1.5 * sys) * (1 - cam[4])
        img = img.astype(np.float32)
        self.fill(t, cam, img, ph)
        landed = self.words(t, cam, img, ph)
        # the first beat: a flash
        if T_BEAT <= t < T_BEAT + 1.0:
            img += (self.halo * 6 * np.exp(-(t - T_BEAT) / 0.25)).astype(np.float32)
        y_mon = self.monitor(t, img)
        small = cv2.resize(img, (self.W // 4, self.H // 4), interpolation=cv2.INTER_AREA)
        b = np.maximum(small - 0.35, 0)
        glow = cv2.GaussianBlur(b, (0, 0), 2.0 * self.s + 0.5) * 0.5 + cv2.GaussianBlur(b, (0, 0), 8 * self.s + 0.5) * 0.45
        img = img + cv2.resize(glow, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        out = 1 - np.exp(-img * 1.5)
        out = (np.power(np.clip(out, 0, 1), 1 / 1.25) * 255).astype(np.uint8)
        out = self.overlay(t, out, landed, y_mon)
        fade = seg(t, 0, 0.4) * (1 - seg(t, DUR - 0.6, DUR))
        if fade < 1:
            out = (out.astype(np.float32) * fade).astype(np.uint8)
        return out
