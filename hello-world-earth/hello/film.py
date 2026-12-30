"""Hello, World: 24,000 hellos in 142 languages fly in and settle on the countries that speak them.

The wave starts in India and spreads around the planet as the Earth turns. The camera dives low over
India, where every state is written in its own script. Then glowing arcs carry hellos between continents,
the sun rises over the edge of the Earth, and the screen types: Hello, World.
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator

from .atlas import FONTS, Atlas
from .earth import local_xyz, rot, textures
from .geo import sample_hellos
from .earth import load_map
from .greetings import L

W0, H0, FPS = 1080, 1920, 30
DUR = 34.0
INDIA = (21.5, 79.0)
T_WAVE = (1.0, 11.6)
T_DIVE = (11.6, 16.9)
T_ARCS = (16.9, 24.0)
T_SUN = (23.6, 29.0)
T_END = 29.0


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def seg(t, a, b):
    return float(smooth((t - a) / max(b - a, 1e-6)))


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


ARCS = [((21.5, 79.0), (39.0, -98.0)), ((-10.0, -52.0), (36.0, 138.0)), ((0.5, 37.5), (53.5, -1.5)),
        ((-25.0, 134.0), (46.5, 2.5)), ((23.0, -102.0), (34.5, 104.0)), ((26.5, 30.0), (60.0, 90.0)),
        ((-2.0, 117.0), (9.0, 8.0)), ((56.0, -106.0), (36.0, 127.8)), ((-34.0, -64.0), (40.0, -4.0)),
        ((39.0, 35.0), (-29.0, 24.0)), ((35.7, 139.7), (19.0, 72.8)), ((-41.0, 174.0), (64.0, -19.0))]


class Film:
    def __init__(self, scale=1.0, seed=3, n_hellos=24000):
        s = self.s = scale
        self.W, self.H = int(round(W0 * s / 2) * 2), int(round(H0 * s / 2) * 2)
        self.f = 1520.0 * s
        rng = np.random.default_rng(seed)
        self.tex = textures(4096, 2048)
        lab, names = load_map()
        lat, lon, ci, lang, names = sample_hellos(n_hellos, lab=lab, names=names)
        self.n = len(lat)
        self.atlas = Atlas()
        self.word = np.array([self.atlas.index[k] for k in lang], np.int32)
        self.lang_keys = lang
        self.n_lang = len(set(lang))
        self.lat, self.lon = lat, lon
        self.P = local_xyz(lat, lon)
        la, lo = np.radians(lat), np.radians(lon)
        self.E = np.stack([np.cos(lo), np.zeros_like(lo), -np.sin(lo)], -1)
        self.N = np.stack([-np.sin(la) * np.sin(lo), np.cos(la), -np.sin(la) * np.cos(lo)], -1)
        self.size = (0.0105 * rng.uniform(0.85, 1.25, self.n)).astype(np.float32)
        self.rot_jit = rng.normal(0, 0.12, self.n)                    # slight tilt of each word
        # the wave: angular distance from India decides when each hello lands
        ip = local_xyz(*INDIA)
        self.india = ip
        ang = np.arccos(np.clip(self.P @ ip, -1, 1))
        self.ang = ang
        u = ang / np.pi
        self.tb = (T_WAVE[0] + (T_WAVE[1] - T_WAVE[0] - 0.6) * u ** 0.85 + rng.uniform(0, 0.4, self.n)).astype(np.float32)
        self.fl = rng.uniform(0.8, 1.5, self.n).astype(np.float32)
        # where each hello waits in space before it flies in
        d = rng.normal(0, 1, (self.n, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        d[:, 2] = np.abs(d[:, 2]) * 0.6 + 0.2
        self.S0 = d * rng.uniform(1.4, 3.2, self.n)[:, None]
        self.Sv = rng.normal(0, 0.03, (self.n, 3))
        self.storm = rng.random(self.n) < 0.045
        self.keep = rng.random(self.n)
        self.ph = rng.uniform(0, 6.28, self.n)
        self._cam_path()
        self._sky(rng)
        self._fonts()
        self.lang_count_at = np.sort(np.array([self.tb[np.array(lang) == k].min() for k in set(lang)]))
        self.arc_lang = [self._lang_at(*a[0]) for a in ARCS]

    def _lang_at(self, lat, lon):
        d = (self.lat - lat) ** 2 + ((self.lon - lon) * np.cos(np.radians(lat))) ** 2
        return int(self.word[np.argmin(d)])

    # ------------------------------------------------------------- camera / earth orientation
    def _cam_path(self):
        # t, lat facing the camera, lon facing the camera, camera distance, screen y of the globe centre
        lon0 = INDIA[1]
        K = np.array([
            (0.0, 18, lon0 + 25, 3.55, 0.47), (T_WAVE[0], 18, lon0, 3.35, 0.47),
            (6.0, 14, lon0 - 170, 3.25, 0.47), (T_WAVE[1] - 0.1, 18, lon0 - 360, 3.15, 0.47),
            (13.0, 20, lon0 - 360, 1.66, 0.50), (14.3, 14, lon0 - 360 - 2, 1.55, 0.50),
            (15.6, 24, lon0 - 360 + 6, 1.60, 0.50), (T_DIVE[1], 18, lon0 - 360 - 10, 3.10, 0.47),
            (T_ARCS[1], 16, lon0 - 360 - 95, 3.30, 0.47), (T_SUN[1], 14, lon0 - 360 - 130, 3.40, 0.47),
            (DUR, 14, lon0 - 360 - 145, 3.90, 0.40),
        ])
        self._cam = [PchipInterpolator(K[:, 0], K[:, j]) for j in range(1, 5)]

    def view(self, t):
        lat_c, lon_c, D, hc = (float(c(t)) for c in self._cam)
        R = rot(lat_c, lon_c, roll=np.radians(-8))
        return R, D, hc * self.H

    def sun(self, t):
        a = unit([-0.80, 0.32, 0.42])           # low sun from the left: most of the face is night
        b = unit([0.24, 0.26, -1.0])            # behind the Earth, just past the upper-right limb
        c = unit([0.07, 0.08, -1.0])            # hidden behind the Earth
        u = seg(t, T_SUN[0], T_SUN[0] + 2.2)
        v = seg(t, T_SUN[0] + 2.0, T_SUN[1])
        L = a * (1 - u) + c * u
        L = L * (1 - v) + b * v
        return unit(L)

    # ------------------------------------------------------------- sky
    def _sky(self, rng):
        W, H = self.W, self.H
        sky = np.zeros((H, W, 3), np.float32)
        n = int(5000 * self.s * self.s) + 800
        x, y = rng.uniform(0, W, n), rng.uniform(0, H, n)
        b = rng.pareto(2.5, n) * 0.25
        tint = rng.uniform(0, 1, n)
        col = np.stack([0.85 + 0.15 * tint, 0.88 + 0.0 * tint, 1.0 - 0.2 * tint], 1) * b[:, None]
        np.add.at(sky, (y.astype(int), x.astype(int)), col)
        sky = cv2.GaussianBlur(sky, (0, 0), 0.6 * self.s + 0.2) * 3
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        band = np.exp(-(((xx / W - 0.15) * 0.8 + (yy / H - 0.25) * -0.6) / 0.16) ** 2)
        g = cv2.resize(rng.random((24, 14)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        sky += (band * (0.5 + g))[..., None] * np.array([0.020, 0.016, 0.030])
        self.sky = sky

    # ------------------------------------------------------------- globe pixels
    def globe(self, t, R, D, hc, L, front):
        W, H, f = self.W, self.H, self.f
        img = self.sky.copy()
        rs = f / np.sqrt(max(D * D - 1, 1e-3)) * 1.25
        x0, x1 = int(max(0, W / 2 - rs)), int(min(W, W / 2 + rs))
        y0, y1 = int(max(0, hc - rs)), int(min(H, hc + rs))
        if x1 <= x0 or y1 <= y0:
            return img, np.zeros((H, W), bool)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx, dy = (xx + 0.5 - W / 2) / f, -(yy + 0.5 - hc) / f
        inv = 1 / np.sqrt(dx * dx + dy * dy + 1)
        d = np.stack([dx * inv, dy * inv, -inv], -1)
        od = D * d[..., 2]                       # o . d with o = (0, 0, D)
        disc = od * od - (D * D - 1)
        hit = disc > 0
        tt = -od - np.sqrt(np.maximum(disc, 0))
        p = np.array([0, 0, D]) + d * tt[..., None]
        p /= np.linalg.norm(p, axis=-1, keepdims=True)
        loc = p @ R                              # world -> local (R is orthonormal)
        lat = np.degrees(np.arcsin(np.clip(loc[..., 1], -1, 1)))
        lon = np.degrees(np.arctan2(loc[..., 0], loc[..., 2]))
        tw, th = self.tex["W"], self.tex["H"]
        mx = ((lon + 180) / 360 * tw - 0.5).astype(np.float32)
        my = ((90 - lat) / 180 * th - 0.5).astype(np.float32)
        samp = lambda a: cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        alb = samp(self.tex["alb"])
        land = samp(self.tex["land"])
        bord = samp(self.tex["borders"])
        mxc = ((((lon + 180 - t * 1.2) % 360) / 360) * tw - 0.5).astype(np.float32)
        clouds = cv2.remap(self.tex["clouds"], mxc, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        V = -d
        ndl = p @ L
        day = smooth((ndl + 0.10) / 0.35)
        light = np.clip(ndl, 0, 1) * 2.6 * day + 0.015
        col = alb * light[..., None]
        Hh = V + L
        Hh /= np.linalg.norm(Hh, axis=-1, keepdims=True)
        nh = np.clip(np.sum(p * Hh, -1), 0, 1)
        glint = (nh ** 900 * 2.2 + nh ** 70 * 0.06) * (1 - land) * day
        col += glint[..., None] * np.array([1.0, 0.92, 0.78])
        cl = clouds * 0.62
        ccol = np.array([0.92, 0.93, 0.96]) * (np.clip(ndl, 0, 1) * 1.9 * day + 0.008)[..., None]
        col = col * (1 - cl[..., None]) + ccol * cl[..., None]
        col += bord[..., None] * np.array([1.0, 0.70, 0.35]) * (0.010 + 0.025 * (1 - day))[..., None]
        # the golden wave front of hellos
        if 0 < front < np.pi + 0.2:
            ang = np.arccos(np.clip(loc @ self.india, -1, 1))
            ring = np.exp(-((ang - front) / 0.035) ** 2)
            col += ring[..., None] * np.array([1.0, 0.70, 0.30]) * (0.9 + 0.6 * land)[..., None] * 0.9
            col += (land * (ang < front) * 0.010)[..., None] * np.array([1.0, 0.75, 0.4])
        nv = np.clip(np.sum(p * V, -1), 0, 1)
        fres = (1 - nv) ** 3
        col += fres[..., None] * np.array([0.25, 0.50, 1.0]) * (0.06 + 1.1 * np.clip(ndl + 0.25, 0, 1))[..., None]
        # halo outside the disc
        b = np.sqrt(np.maximum(D * D - od * od, 0))
        c = np.array([0, 0, D]) + d * (-od)[..., None]
        c /= np.maximum(np.linalg.norm(c, axis=-1, keepdims=True), 1e-6)
        sunside = np.clip(c @ L + 0.25, 0, 1.25)
        hx = np.maximum(b - 1, 0) / 0.022
        halo = (np.exp(-hx) * 1.1 + np.exp(-hx * 0.18) * 0.06) * (0.08 + sunside)
        warm = np.clip(c @ L, 0, 1) ** 3 * seg(t, T_SUN[0] + 1.5, T_SUN[1])
        hcol = np.array([0.30, 0.55, 1.0]) * (1 - warm[..., None]) + np.array([1.0, 0.55, 0.22]) * warm[..., None]
        out = np.where(hit[..., None], col, img[y0:y1, x0:x1] + halo[..., None] * hcol)
        img[y0:y1, x0:x1] = out
        mask = np.zeros((H, W), bool)
        mask[y0:y1, x0:x1] = hit
        return img, mask

    # ------------------------------------------------------------- hellos
    def project(self, Pw, D, hc):
        z = D - Pw[:, 2]
        z = np.maximum(z, 0.02)
        x = self.W / 2 + self.f * Pw[:, 0] / z
        y = hc - self.f * Pw[:, 1] / z
        return x, y, z

    def jac(self, Pw, dP, D):
        z = np.maximum(D - Pw[:, 2], 0.02)
        dx = self.f * (dP[:, 0] * z + Pw[:, 0] * dP[:, 2]) / (z * z)
        dy = -self.f * (dP[:, 1] * z + Pw[:, 1] * dP[:, 2]) / (z * z)
        return dx, dy

    def occluded(self, Pw, D):
        """Is the point behind the Earth as seen from the camera?"""
        o = np.array([0, 0, D])
        v = Pw - o
        dist = np.linalg.norm(v, axis=1)
        d = v / dist[:, None]
        od = d @ o
        disc = od * od - (D * D - 1)
        tt = -od - np.sqrt(np.maximum(disc, 0))
        return (disc > 0) & (tt < dist - 1e-3)

    def hellos(self, t, R, D, hc, L, buf):
        Pt = self.P @ R.T
        Et = self.E @ R.T
        Nt = self.N @ R.T
        u = (t - (self.tb - self.fl)) / self.fl
        uu = np.clip(u, 0, 1)
        e = uu * uu * uu * (uu * (uu * 6 - 15) + 10)
        landed = u >= 1
        flying = (u > 0) & ~landed
        S = self.S0 + self.Sv * t
        Pw = S + (Pt - S) * e[:, None]
        Pw = Pw + np.sin(np.pi * uu)[:, None] * 0.15 * self.S0 / np.linalg.norm(self.S0, axis=1, keepdims=True)
        x, y, z = self.project(Pw, D, hc)
        # facing the camera?
        cosv = np.sum(Pt * (np.array([0, 0, D]) - Pt), 1) / np.linalg.norm(np.array([0, 0, D]) - Pt, axis=1)
        vis_surface = smooth((cosv - 0.02) / 0.30)
        vis = np.where(landed, vis_surface, 1.0)
        vis = np.where(flying | ~landed, vis * (~self.occluded(Pw, D)), vis)
        # text axes: on the surface the word follows east and south; in flight it faces the camera
        c, s_ = np.cos(self.rot_jit), np.sin(self.rot_jit)
        Ea = Et * c[:, None] + Nt * s_[:, None]
        Na = Nt * c[:, None] - Et * s_[:, None]
        ux_s, uy_s = self.jac(Pw, Ea, D)
        vx_s, vy_s = self.jac(Pw, -Na, D)
        sc = self.f / z
        k = e[:, None]
        UX = (ux_s * k[:, 0] + sc * (1 - k[:, 0])) * self.size * np.where(landed, 1, 1 + 1.6 * (1 - e))
        UY = uy_s * k[:, 0] * self.size
        VX = vx_s * k[:, 0] * self.size
        VY = (vy_s * k[:, 0] + sc * (1 - k[:, 0])) * self.size * np.where(landed, 1, 1 + 1.6 * (1 - e))
        text_px = np.sqrt(VX * VX + VY * VY)
        # light: amber city glow at night, warm white by day, a flash on landing
        ndl = np.sum(Pt * L, 1)
        day = smooth((ndl + 0.1) / 0.35)
        night_c = np.array([1.0, 0.62, 0.26])
        day_c = np.array([1.0, 0.86, 0.62]) * 1.45
        base = night_c * (1 - day[:, None]) + day_c * day[:, None]
        hot = np.exp(-np.maximum(t - self.tb, 0) / 0.5) * landed
        b = np.where(landed, 0.9 + 0.1 * np.sin(t * 1.3 + self.ph), np.where(flying, 0.8 + 0.8 * np.sin(np.pi * uu), np.where(self.storm & (t < 9), 0.55, 0.0)))
        col = base * (b * vis)[:, None] + hot[:, None] * np.array([1.0, 0.8, 0.5]) * 1.6 * vis[:, None]
        # close to the ground: thin out and brighten so each hello can be read
        near = 1 - seg(D, 1.75, 2.5)
        thin = np.where(self.keep < 1 - 0.86 * near, 1.0, 0.0)
        col = col * (thin * near + (1 - near))[:, None] * (1 + 1.6 * near)
        gain = 0.16
        col *= gain
        m = (col.max(1) > 1e-4) & (x > -300) & (x < self.W + 300) & (y > -300) & (y < self.H + 300) & (text_px > 0.4)
        self.atlas.draw(buf, x[m].astype(np.float32), y[m].astype(np.float32), UX[m].astype(np.float32), UY[m].astype(np.float32),
                        VX[m].astype(np.float32), VY[m].astype(np.float32), np.minimum(text_px[m], 400).astype(np.float32),
                        col[m].astype(np.float32), self.word[m])
        return int(landed.sum())

    # ------------------------------------------------------------- arcs carrying hellos between continents
    def arcs(self, t, R, D, hc, buf):
        layer = np.zeros(buf.shape[:2], np.float32)
        heads = []
        for i, (a, b) in enumerate(ARCS):
            t0 = T_ARCS[0] + 0.15 + i * 0.52
            u = (t - t0) / 1.7
            if u < 0 or u > 2.6:
                continue
            pa, pb = local_xyz(*a), local_xyz(*b)
            om = np.arccos(np.clip(pa @ pb, -1, 1))
            ss = np.linspace(0, 1, 90)
            sl = (np.sin((1 - ss) * om)[:, None] * pa + np.sin(ss * om)[:, None] * pb) / np.sin(om)
            alt = 1 + (0.06 + 0.16 * om / np.pi) * np.sin(np.pi * ss)
            P = (sl * alt[:, None]) @ R.T
            head = min(u, 1.0)
            tail = max(0.0, u - 1.0) / 1.6
            on = (ss <= head) & (ss >= tail)
            occ = self.occluded(P, D)
            x, y, z = self.project(P, D, hc)
            fade = 1 - seg(u, 1.6, 2.6)
            for j in range(len(ss) - 1):
                if on[j] and on[j + 1] and not occ[j] and not occ[j + 1]:
                    w = 0.35 + 0.65 * (ss[j] - tail) / max(head - tail, 1e-3)
                    cv2.line(layer, (int(x[j] * 4), int(y[j] * 4)), (int(x[j + 1] * 4), int(y[j + 1] * 4)), float(w * fade),
                             max(1, int(2 * self.s)), cv2.LINE_AA, shift=2)
            if u <= 1.0:
                jh = int(head * (len(ss) - 1))
                if not occ[jh]:
                    heads.append((x[jh], y[jh], z[jh], i))
            if 1.0 < u < 1.8:                   # a ring where it lands
                if not occ[-1]:
                    r = (u - 1.0) * 60 * self.s
                    cv2.circle(layer, (int(x[-1] * 4), int(y[-1] * 4)), int(r * 4), float(1.2 * (1.8 - u)), max(1, int(2 * self.s)),
                               cv2.LINE_AA, shift=2)
        glow = cv2.GaussianBlur(layer, (0, 0), 6 * self.s) * 2.2 + layer * 1.2
        buf += glow[..., None] * np.array([1.0, 0.72, 0.36]) * 0.9
        if heads:
            hx = np.array([h[0] for h in heads], np.float32)
            hy = np.array([h[1] for h in heads], np.float32)
            hz = np.array([h[2] for h in heads])
            px = (0.030 * self.f / hz).astype(np.float32)
            wd = np.array([self.arc_lang[h[3]] for h in heads], np.int32)
            col = np.tile(np.array([[1.0, 0.85, 0.6]], np.float32) * 1.2, (len(heads), 1))
            self.atlas.draw(buf, hx, hy - px * 0.9, px, np.zeros_like(px), np.zeros_like(px), px, px, col, wd)
            dots = np.zeros(buf.shape[:2], np.float32)
            for x_, y_ in zip(hx, hy):
                cv2.circle(dots, (int(x_), int(y_)), max(2, int(4 * self.s)), 1.0, -1, cv2.LINE_AA)
            buf += (cv2.GaussianBlur(dots, (0, 0), 5 * self.s) * 3 + dots * 2)[..., None] * np.array([1.0, 0.9, 0.7])

    # ------------------------------------------------------------- the sun rising over the limb
    def sunrise(self, t, L, D, hc, buf, mask):
        if L[2] >= -0.05:
            return
        sx = self.W / 2 + self.f * L[0] / -L[2]
        sy = hc - self.f * L[1] / -L[2]
        rs = self.f / np.sqrt(D * D - 1)
        dist = np.hypot(sx - self.W / 2, sy - hc)
        vis = smooth((dist - rs * 1.0) / (18 * self.s))
        if vis <= 0:
            # light leaking around the edge before it appears
            vis = 0.0
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        r = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2) / self.s
        ang = np.arctan2(yy - sy, xx - sx)
        core = np.exp(-r / 9) * 30 + np.exp(-r / 60) * 3.0 + np.exp(-r / 260) * 0.5
        streak = np.exp(-np.abs((yy - sy) / self.s) / 2.0) * np.exp(-np.abs(xx - sx) / (500 * self.s)) * 1.4
        rays = ((0.5 + 0.5 * np.cos(ang * 6 + 0.3)) ** 40 * 0.55 + (0.5 + 0.5 * np.cos(ang * 11 + 1.1 + t * 0.05)) ** 30 * 0.25) * np.exp(-r / 260)
        flare = (core + streak + rays) * vis
        pre = np.exp(-np.maximum(dist - rs, 0) / 40) * (1 - vis) * seg(t, T_SUN[0] + 1.5, T_SUN[0] + 3.5)
        flare = flare + np.exp(-r / 120) * pre * 2.0
        flare = flare * (1 - 0.97 * cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 2))
        buf += flare[..., None] * np.array([1.0, 0.82, 0.62])
        # ghost rings along the line through the centre
        if vis > 0:
            for k, (fr, rr, a) in enumerate(((-0.45, 26, 0.05), (-0.9, 14, 0.07))):
                gx = self.W / 2 + (sx - self.W / 2) * fr
                gy = self.H / 2 + (sy - self.H / 2) * fr
                d2 = np.sqrt((xx - gx) ** 2 + (yy - gy) ** 2) / self.s
                buf += (np.exp(-((d2 - rr) / 4) ** 2) * a * vis)[..., None] * np.array([0.6, 0.9, 1.0])

    # ------------------------------------------------------------- text overlays
    def _fonts(self):
        P = lambda v: int(round(v * self.s))
        self.Pz = P
        RA = ImageFont.Layout.RAQM
        self.f_cap = ImageFont.truetype(str(FONTS / "Poppins-Bold.ttf"), P(42), layout_engine=RA)
        self.f_lab = ImageFont.truetype(str(FONTS / "Poppins-Regular.ttf"), P(24), layout_engine=RA)
        self.f_num = ImageFont.truetype(str(FONTS / "Poppins-Bold.ttf"), P(50), layout_engine=RA)
        self.f_mono = ImageFont.truetype(str(FONTS / "DejaVuSansMono.ttf"), P(64))
        self.f_sub = ImageFont.truetype(str(FONTS / "Poppins-Regular.ttf"), P(30), layout_engine=RA)

    def overlay(self, t, img, landed):
        P = self.Pz
        im = Image.fromarray(img)
        d = ImageDraw.Draw(im)
        a = 1 - seg(t, T_DIVE[0] - 0.6, T_DIVE[0])
        if a > 0:
            for i, line in enumerate(("pov: i wrote “hello” 24,000 times…", f"in {self.n_lang} languages")):
                bb = d.textbbox((0, 0), line, font=self.f_cap)
                x, y = self.W / 2 - (bb[2] - bb[0]) / 2 - bb[0], P(120) + i * P(58)
                c = int(250 * a)
                d.text((x + P(2), y + P(2)), line, font=self.f_cap, fill=(0, 0, 0))
                d.text((x, y), line, font=self.f_cap, fill=(c, c, c))
            nl = int((self.lang_count_at <= t).sum())
            x0, y0 = P(54), self.H - P(330)
            for j, (lab, val, tot) in enumerate((("hellos", f"{landed:,}", "/ 24,000"), ("languages", f"{nl}", f"/ {self.n_lang}"))):
                yy = y0 + j * P(110)
                g = int(150 * a)
                d.text((x0, yy), lab, font=self.f_lab, fill=(g, g, g))
                d.text((x0 - P(2), yy + P(24)), val, font=self.f_num, fill=(int(245 * a),) * 3)
                bb = d.textbbox((0, 0), val, font=self.f_num)
                d.text((x0 + P(8) + bb[2], yy + P(48)), tot, font=self.f_lab, fill=(g, g, g))
        if t > T_END:
            txt = 'Hello, World.'
            n = int(np.clip((t - T_END - 0.2) / 0.11, 0, len(txt)))
            shown = txt[:n]
            bb = d.textbbox((0, 0), txt, font=self.f_mono)
            x, y = self.W / 2 - (bb[2] - bb[0]) / 2 - bb[0], self.H - P(430)
            d.text((x, y), shown, font=self.f_mono, fill=(255, 238, 210))
            if int(t * 2.5) % 2 == 0 or n < len(txt):
                cx = x + d.textlength(shown, font=self.f_mono) + P(6)
                d.rectangle([cx, y + P(8), cx + P(30), y + P(74)], fill=(255, 200, 120))
            sa = seg(t, T_END + 1.9, T_END + 2.8)
            sub = f"one planet  ·  {self.n_lang} languages  ·  24,000 hellos"
            bb = d.textbbox((0, 0), sub, font=self.f_sub)
            c = int(200 * sa)
            if sa <= 0.01:
                sub = ''
            d.text((self.W / 2 - (bb[2] - bb[0]) / 2 - bb[0], self.H - P(320)), sub, font=self.f_sub, fill=(c, c, c))
        return np.asarray(im)

    # ------------------------------------------------------------- frame
    def frame(self, t):
        R, D, hc = self.view(t)
        L = self.sun(t)
        fr = (t - T_WAVE[0]) / (T_WAVE[1] - T_WAVE[0] - 0.4)
        front = np.pi * float(np.clip(fr, 0, 1)) ** 0.85 * 1.02 if t > T_WAVE[0] else -1
        if t > T_WAVE[1] + 0.3:
            front = -1
        img, mask = self.globe(t, R, D, hc, L, front)
        words = np.zeros_like(img)
        landed = self.hellos(t, R, D, hc, L, words)
        img += words
        if T_ARCS[0] < t < T_ARCS[1] + 3:
            self.arcs(t, R, D, hc, img)
        if t > T_SUN[0]:
            self.sunrise(t, L, D, hc, img, mask)
        img = img * (1 + 0.0)
        small = cv2.resize(img, (self.W // 4, self.H // 4), interpolation=cv2.INTER_AREA)
        b = np.maximum(small - 0.6, 0)
        glow = cv2.GaussianBlur(b, (0, 0), 2.5 * self.s + 0.5) * 0.45 + cv2.GaussianBlur(b, (0, 0), 9 * self.s + 0.5) * 0.35
        img = img + cv2.resize(glow, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        out = 1 - np.exp(-img * 1.35)
        out = (np.power(np.clip(out, 0, 1), 1 / 1.6) * 255).astype(np.uint8)
        out = self.overlay(t, out, landed)
        fade = seg(t, 0, 0.4) * (1 - seg(t, DUR - 0.6, DUR))
        if fade < 1:
            out = (out.astype(np.float32) * fade).astype(np.uint8)
        return out
