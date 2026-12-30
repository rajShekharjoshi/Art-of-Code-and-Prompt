"""Jasmine: a jasmine bush written in the word for jasmine in 74 languages.

The words fall out of a night sky and build the plant from the ground up: soil, stems, branches, leaves
in opposite pairs, long pink-tinged buds. The buds open into white stars, the camera dives into one flower
where the words can be read, fragrance drifts upward as glowing motes, and the bush sways in the breeze."""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator

from .atlas import FONTS, Atlas
from .plant import Plant, smooth, unit
from .words import WORDS

W0, H0, FPS = 1080, 1920, 30
DUR = 33.0
T_BLOOM = (9.0, 14.0)
T_DIVE = (14.2, 19.6)
T_QUOTE = 26.5
UP = np.array([0.0, 1.0, 0.0])


def seg(t, a, b):
    return float(smooth((t - a) / max(b - a, 1e-6)))


class Film:
    def __init__(self, scale=1.0, seed=21, n_words=22000):
        s = self.s = scale
        self.W, self.H = int(round(W0 * s / 2) * 2), int(round(H0 * s / 2) * 2)
        self.f = 2350.0 * s
        rng = np.random.default_rng(seed + 1)
        self.plant = Plant(seed, n_words)
        self.n = self.plant.n
        self.atlas = Atlas()
        self.n_lang = len(WORDS)
        self.word = rng.integers(0, self.n_lang, self.n).astype(np.int32)
        # every language appears early enough to be counted while the plant builds
        rank = np.empty(self.n); rank[np.argsort(self.plant.w["tb"])] = np.arange(self.n) / self.n
        lim = np.clip(4 + rank * self.n_lang * 1.8, 4, self.n_lang).astype(int)
        self.word = (rng.random(self.n) * lim).astype(np.int32)
        self.tb = self.plant.w["tb"].astype(np.float64)
        self.fl = rng.uniform(0.9, 1.6, self.n)
        self.S0 = np.stack([rng.uniform(-0.9, 0.9, self.n), rng.uniform(-0.2, 1.35, self.n), rng.uniform(-0.7, 0.9, self.n)], 1)
        self.Sv = rng.normal(0, 0.02, (self.n, 3))
        self.storm = rng.random(self.n) < 0.10
        self.keep = rng.random(self.n)
        self.ph = rng.uniform(0, 6.28, self.n)
        self.lang_t = np.array([self.tb[self.word == i].min() for i in range(self.n_lang)])
        self._choose_hero()
        self._cam_path()
        self._sky(rng)
        self._motes(rng)
        self._fonts()

    # ------------------------------------------------------------- camera
    def _choose_hero(self):
        p = self.plant
        yaw = self._yaw_at(T_DIVE[0] + 2.4)
        view = np.array([np.sin(yaw), 0.15, np.cos(yaw)])      # from the plant toward the camera
        score = p.fF @ unit(view)
        ok = p.fbloom & (p.fQ[:, 1] > 0.45) & (p.fQ[:, 1] < 0.95) & (p.ftb < T_DIVE[0] - 1.5)
        score = np.where(ok, score, -9)
        self.hero = int(np.argmax(score))

    def _yaw_at(self, t):
        return -0.45 + 0.030 * t + 0.10 * np.sin(t * 0.21)

    def _cam_path(self):
        K = np.array([  # t, distance, target y, elevation
            (0.0, 2.30, 0.50, 0.10), (2.0, 2.05, 0.46, 0.12), (8.5, 1.82, 0.58, 0.17),
            (T_DIVE[0], 1.75, 0.61, 0.17), (T_DIVE[1], 1.78, 0.61, 0.19),
            (24.0, 1.74, 0.61, 0.21), (DUR, 2.0, 0.62, 0.15)])
        self._c = [PchipInterpolator(K[:, 0], K[:, j]) for j in range(1, 4)]

    def wind_amp(self, t):
        return 0.012 + 0.05 * seg(t, 18.5, 22) * (1 - 0.4 * seg(t, 28, DUR))

    def camera(self, t):
        D, ty, el = (float(c(t)) for c in self._c)
        yaw = self._yaw_at(t)
        tgt = np.array([0.0, ty, 0.0])
        pos = tgt + D * np.array([np.sin(yaw) * np.cos(el), np.sin(el), np.cos(yaw) * np.cos(el)])
        # dive into the hero flower
        k = seg(t, T_DIVE[0], T_DIVE[0] + 2.2) * (1 - seg(t, T_DIVE[1] - 2.0, T_DIVE[1]))
        if k > 0:
            p = self.plant
            M = p.mouth(t)[self.hero:self.hero + 1]
            M = p.wind(t, M, self.wind_amp(t))[0]
            F = p.fF[self.hero]
            towards = unit(pos - M)
            d = unit(F * 0.75 + towards * 0.25 + UP * 0.08)
            close = M + d * (0.19 - 0.02 * seg(t, T_DIVE[0] + 2.2, T_DIVE[1] - 2.0))
            ctgt = M + F * 0.004
            pos = pos * (1 - k) + close * k
            tgt = tgt * (1 - k) + ctgt * k
        fwd = unit(tgt - pos)
        right = unit(np.cross(fwd, UP))
        up = np.cross(right, fwd)
        return pos, right, up, fwd, k

    # ------------------------------------------------------------- sky
    def _sky(self, rng):
        W, H = self.W, self.H
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        y = yy / H
        sky = np.zeros((H, W, 3), np.float32)
        sky += (1 - y)[..., None] * np.array([0.010, 0.008, 0.026]) + y[..., None] * np.array([0.004, 0.006, 0.006])
        # moon glow, upper right
        mx, my = W * 0.84, H * 0.175
        r = np.hypot(xx - mx, yy - my) / self.s
        sky += (np.exp(-r / 34) * 1.6 * (r < 46) + np.exp(-r / 90) * 0.10 + np.exp(-r / 380) * 0.04)[..., None] * np.array([0.85, 0.88, 1.0])
        n = int(2400 * self.s * self.s) + 400
        sx, sy = rng.uniform(0, W, n), rng.uniform(0, H * 0.8, n)
        b = rng.pareto(2.6, n) * 0.15
        st = np.zeros((H, W), np.float32)
        np.add.at(st, (sy.astype(int), sx.astype(int)), b)
        sky += cv2.GaussianBlur(st, (0, 0), 0.5 * self.s + 0.3)[..., None] * 3 * np.array([0.9, 0.92, 1.0])
        # faint ground haze behind the soil
        self.sky = sky

    def _motes(self, rng):
        n = 900
        p = self.plant
        bl = np.where(p.fbloom)[0]
        self.m_f = rng.choice(bl, n)
        self.m_t0 = p.ftb[self.m_f] + 1.2 + rng.uniform(0, DUR, n)
        self.m_life = rng.uniform(2.5, 5.0, n)
        self.m_v = rng.uniform(0.04, 0.09, n)
        self.m_ph = rng.uniform(0, 6.28, n)
        self.m_r = rng.uniform(0.01, 0.04, n)
        self.m_b = rng.uniform(0.4, 1.0, n)

    # ------------------------------------------------------------- projection
    def project(self, P, cam):
        pos, right, up, fwd, _ = cam
        d = P - pos
        xc, yc, z = d @ right, d @ up, d @ fwd
        z = np.maximum(z, 1e-3)
        return self.W / 2 + self.f * xc / z, self.H * 0.5 - self.f * yc / z, z, xc, yc

    def jac(self, T, cam, xc, yc, z):
        pos, right, up, fwd, _ = cam
        tr, tu, tf = T @ right, T @ up, T @ fwd
        return self.f * (tr * z - xc * tf) / (z * z), -self.f * (tu * z - yc * tf) / (z * z)

    # ------------------------------------------------------------- words
    def words(self, t, cam, buf):
        p = self.plant
        P, A, N, col = p.eval(t)
        amp = self.wind_amp(t)
        P = p.wind(t, P, amp)
        u = (t - (self.tb - self.fl)) / self.fl
        uu = np.clip(u, 0, 1)
        e = uu * uu * uu * (uu * (uu * 6 - 15) + 10)
        landed = u >= 1
        flying = (u > 0) & ~landed
        S = self.S0 + self.Sv * t
        Pw = S + (P - S) * e[:, None]
        x, y, z, xc, yc = self.project(Pw, cam)
        size = p.w["size"]
        D = unit(np.cross(A, N))
        ux, uy = self.jac(A, cam, xc, yc, z)
        vx, vy = self.jac(D, cam, xc, yc, z)
        # in flight, words face the camera
        sc = self.f / z
        k = e
        big = 1 + 1.5 * (1 - e)
        UX = (ux * k + sc * (1 - k)) * size * big
        UY = uy * k * size * big
        VX = vx * k * size * big
        VY = (vy * k + sc * (1 - k)) * size * big
        # keep every word readable: never mirrored, never upside down
        flip = UX < 0
        UX, UY, VX, VY = np.where(flip, -UX, UX), np.where(flip, -UY, UY), np.where(flip, -VX, VX), np.where(flip, -VY, VY)
        mir = UX * VY - UY * VX < 0
        VX, VY = np.where(mir, -VX, VX), np.where(mir, -VY, VY)
        text_px = np.sqrt(VX * VX + VY * VY)
        # light: landing flash, faces turned to the camera a little brighter
        facing = np.abs(np.sum(N * unit(cam[0] - P), 1))
        shade = 0.55 + 0.45 * facing
        hot = np.exp(-np.maximum(t - self.tb, 0) / 0.45) * landed
        b = np.where(landed, shade * (0.92 + 0.08 * np.sin(t * 1.7 + self.ph)),
                     np.where(flying, 0.6 + 0.9 * np.sin(np.pi * uu), np.where(self.storm & (t < 6), 0.5, 0.0)))
        c = col * b[:, None] + hot[:, None] * np.array([1.0, 1.0, 0.9]) * 1.4
        # inside the flower: focus plane and thinning so each word can be read
        near = cam[4]
        if near > 0.01:
            dfoc = np.linalg.norm(p.mouth(t)[self.hero] - cam[0])
            foc = np.exp(-((z - dfoc) / 0.035) ** 2)
            thin = (self.keep < 1 - 0.55 * near) | (foc > 0.5) & (self.keep < 1 - 0.3 * near)
            c = c * ((1 - near) + near * (0.12 + 0.88 * foc) * thin)[:, None]
        gain = 0.085 + 0.05 * near
        c = c * gain
        m = (c.max(1) > 1e-4) & (x > -400) & (x < self.W + 400) & (y > -400) & (y < self.H + 400) & (text_px > 0.35) & (z > 0.02)
        self.atlas.draw(buf, x[m].astype(np.float32), y[m].astype(np.float32), UX[m].astype(np.float32), UY[m].astype(np.float32),
                        VX[m].astype(np.float32), VY[m].astype(np.float32), np.minimum(text_px[m], 400).astype(np.float32),
                        c[m].astype(np.float32), self.word[m])
        return int(landed.sum())

    # ------------------------------------------------------------- soft body under the lettering
    def fill(self, t, cam, buf):
        p = self.plant
        amp = self.wind_amp(t)
        h, w = self.H // 2, self.W // 2
        layer = np.zeros((h, w, 3), np.float32)
        j, u, v = p.fill_leaf
        P1, _, N1, _ = p.leaf_at(j, u, v, t)
        vis1 = smooth((t - (p.lf_arr["t0"][j] + u * 0.6 + 0.35)) / 0.5)
        c1 = np.tile(np.array([[0.10, 0.48, 0.20]]), (len(u), 1)) * (0.75 + 0.5 * np.abs(v))[:, None]
        f, pet, u2, v2 = p.fill_pet
        P2, _, N2, c2 = p.petal_at(f, pet, u2, v2, t)
        vis2 = smooth((t - (p.ft0[f] + 0.3 + u2 * 0.6 + 0.3)) / 0.5)
        P = p.wind(t, np.concatenate([P1, P2]), amp)
        N = np.concatenate([N1, N2])
        c = np.concatenate([c1, c2 * 0.42])
        vis = np.concatenate([vis1, vis2 * 1.0])
        x, y, z, _, _ = self.project(P, cam)
        facing = np.abs(np.sum(N * unit(cam[0] - P), 1))
        r = 0.006 * self.f / z / 2
        wgt = vis * (0.35 + 0.65 * facing) * np.clip(r / 1.5, 0.3, 40) ** 2
        near = cam[4]
        if near > 0.01:
            dfoc = np.linalg.norm(p.mouth(t)[self.hero] - cam[0])
            wgt = wgt * ((1 - near) + near * (0.10 + 0.9 * np.exp(-((z - dfoc) / 0.04) ** 2)))
        ok = (x >= 0) & (x < self.W) & (y >= 0) & (y < self.H) & (z > 0.03) & (wgt > 1e-4)
        if not ok.any():
            return
        xi, yi = (x[ok] / 2).astype(int), (y[ok] / 2).astype(int)
        for ch in range(3):
            np.add.at(layer[..., ch], (yi, xi), (c[ok, ch] * wgt[ok]).astype(np.float32))
        sig = float(np.clip(np.median(r[ok]) * 0.7, 0.8, 8))
        layer = cv2.GaussianBlur(layer, (0, 0), sig)
        buf += cv2.resize(layer, (self.W, self.H), interpolation=cv2.INTER_LINEAR) * 0.035 * (1 - 0.55 * near)

    # ------------------------------------------------------------- glow-ups: bloom flashes, fragrance motes
    def glows(self, t, cam, buf):
        p = self.plant
        layer = np.zeros((self.H // 2, self.W // 2), np.float32)
        M = p.wind(t, p.mouth(t), self.wind_amp(t))
        # a soft burst of light as each flower opens
        fl = np.exp(-((t - p.ftb - 1.2) / 0.8) ** 2) * p.fbloom
        sel = fl > 0.02
        if sel.any():
            x, y, z, _, _ = self.project(M[sel], cam)
            for xi, yi, zi, a in zip(x, y, z, fl[sel]):
                r = max(1, int(0.010 * self.f / zi / 2))
                if 0 <= xi < self.W and 0 <= yi < self.H:
                    cv2.circle(layer, (int(xi / 2), int(yi / 2)), r, float(a * 0.6), -1, cv2.LINE_AA)
        # fragrance: motes that rise and curl from the open flowers
        age = t - self.m_t0
        live = (age > 0) & (age < self.m_life)
        mot = np.zeros_like(layer)
        if live.any():
            a = age[live]
            f = self.m_f[live]
            h = a * self.m_v[live]
            ph = self.m_ph[live] + a * 1.3
            r = self.m_r[live] * (0.3 + a)
            Pm = M[f] + np.stack([np.cos(ph) * r, h, np.sin(ph) * r], 1) + np.stack([np.sin(a * 0.7) * 0.03 * a, 0 * a, 0 * a], 1)
            x, y, z, _, _ = self.project(Pm, cam)
            life = np.sin(np.pi * a / self.m_life[live]) * self.m_b[live]
            ok = (x >= 0) & (x < self.W) & (y >= 0) & (y < self.H) & (z > 0.05)
            np.add.at(mot, ((y[ok] / 2).astype(int), (x[ok] / 2).astype(int)), life[ok] * 1.5)
        glow = cv2.GaussianBlur(layer, (0, 0), 10 * self.s + 1) * 1.6
        mg = cv2.GaussianBlur(mot, (0, 0), 1.0 * self.s + 0.4) * 4.0 + cv2.GaussianBlur(mot, (0, 0), 6 * self.s + 1) * 3.0
        g = cv2.resize(glow * 0.6 + mg * 0.45, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        buf += g[..., None] * np.array([1.0, 0.92, 0.78])
        # a faint glow over the soil, where the plant began
        if t > 0.7:
            x, y, z, _, _ = self.project(np.array([[0, 0.01, 0]]), cam)
            yy, xx = np.ogrid[0:self.H, 0:self.W]
            gl = np.exp(-(((xx - x[0]) / (0.45 * self.f / z[0])) ** 2 + ((yy - y[0]) / (0.07 * self.f / z[0])) ** 2))
            buf += (gl * 0.05 * seg(t, 0.7, 2.0) * (1 - cam[4]))[..., None] * np.array([1.0, 0.75, 0.5])

    # ------------------------------------------------------------- overlay
    def _fonts(self):
        P = lambda v: int(round(v * self.s))
        self.Pz = P
        RA = ImageFont.Layout.RAQM
        self.f_cap = ImageFont.truetype(str(FONTS / "NotoSerif-Italic.ttf"), P(50), layout_engine=RA)
        self.f_lab = ImageFont.truetype(str(FONTS / "Poppins-Regular.ttf"), P(24), layout_engine=RA)
        self.f_num = ImageFont.truetype(str(FONTS / "Poppins-Bold.ttf"), P(50), layout_engine=RA)
        self.f_q = ImageFont.truetype(str(FONTS / "NotoSerif-Italic.ttf"), P(40), layout_engine=RA)

    def overlay(self, t, img, landed):
        P = self.Pz
        im = Image.fromarray(img)
        d = ImageDraw.Draw(im)
        for i, line in enumerate(("Jasmine plant built with", f"{self.n:,} words in {self.n_lang} languages")):
            bb = d.textbbox((0, 0), line, font=self.f_cap)
            x, y = self.W / 2 - (bb[2] - bb[0]) / 2 - bb[0], P(110) + i * P(64)
            d.text((x + P(2), y + P(3)), line, font=self.f_cap, fill=(0, 0, 0))
            d.text((x, y), line, font=self.f_cap, fill=(250, 244, 232))
        nl = int((self.lang_t <= t).sum())
        x0, y0 = P(54), P(290)
        for j, (lab, val, tot) in enumerate((("jasmines", f"{landed:,}", f"/ {self.n:,}"), ("languages", f"{nl}", f"/ {self.n_lang}"))):
            yy = y0 + j * P(110)
            d.text((x0, yy), lab, font=self.f_lab, fill=(150, 150, 150))
            d.text((x0 - P(2), yy + P(24)), val, font=self.f_num, fill=(245, 245, 245))
            bb = d.textbbox((0, 0), val, font=self.f_num)
            d.text((x0 + P(8) + bb[2], yy + P(48)), tot, font=self.f_lab, fill=(150, 150, 150))
        qa = seg(t, T_QUOTE, T_QUOTE + 1.2)
        if qa > 0:
            for i, line in enumerate(("Every language gives it a different name.", "Its fragrance needs no translation.")):
                bb = d.textbbox((0, 0), line, font=self.f_q)
                c = int(235 * qa)
                d.text((self.W / 2 - (bb[2] - bb[0]) / 2 - bb[0], self.H - P(250) + i * P(60)), line, font=self.f_q, fill=(c, c, int(c * 0.95)))
        return np.asarray(im)

    # ------------------------------------------------------------- frame
    def frame(self, t):
        cam = self.camera(t)
        img = self.sky * (1 - 0.7 * cam[4])
        img = img.copy()
        self.fill(t, cam, img)
        landed = self.words(t, cam, img)
        self.glows(t, cam, img)
        small = cv2.resize(img, (self.W // 4, self.H // 4), interpolation=cv2.INTER_AREA)
        b = np.maximum(small - 0.35, 0)
        glow = cv2.GaussianBlur(b, (0, 0), 2.0 * self.s + 0.5) * 0.5 + cv2.GaussianBlur(b, (0, 0), 8 * self.s + 0.5) * 0.4
        img = img + cv2.resize(glow, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        out = 1 - np.exp(-img * 1.5)
        out = (np.power(np.clip(out, 0, 1), 1 / 1.5) * 255).astype(np.uint8)
        out = self.overlay(t, out, landed)
        fade = seg(t, 0, 0.4) * (1 - seg(t, DUR - 0.6, DUR))
        if fade < 1:
            out = (out.astype(np.float32) * fade).astype(np.uint8)
        return out
