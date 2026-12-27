"""Brahma Kamal: the midnight bloom, drawn with tens of thousands of characters in 3D."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .flower import ORDER, build, dense_char, dir_char, pose

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "fonts"
GOLD = (255, 214, 140)


def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def spring(x):
    x = np.clip(x, 0.0, None)
    return 1 - np.exp(-5.0 * x) * np.cos(7.5 * x)


class Glyphs:
    def __init__(self, sizes=(10, 13)):
        self.masks = {}
        for si, px in enumerate(sizes):
            font = ImageFont.truetype(str(FONTS / "DejaVuSansMono-Bold.ttf"), px)
            for c in set(".:-=+*o%#@|/\\_O"):
                im = Image.new("L", (px, px + 4), 0)
                d = ImageDraw.Draw(im)
                d.text(((px - d.textlength(c, font=font)) / 2, 0), c, font=font, fill=255)
                a = np.asarray(im, np.float32) / 255
                ys, xs = np.nonzero(a > 0.08)
                self.masks[(c, si)] = (ys - a.shape[0] // 2, xs - px // 2, a[ys, xs])


class Film:
    def __init__(self, cfg):
        self.cfg = cfg
        self.k = cfg.width / 1080
        rng = np.random.default_rng(5)
        self.P = build(rng)
        self.N = len(self.P["u"])
        self.glyphs = Glyphs()
        self.duration = 22.0
        self.horizon = 1500.0                      # pond surface (reference px)
        self.centre = np.array([560.0, 930.0])     # where the flower sits on screen
        self.scale = 430.0                         # px per flower unit at the flower's depth
        # where each particle comes from: drifting light
        self.drift = np.stack([rng.uniform(-100, 1180, self.N), rng.uniform(-100, 1500, self.N)], 1)
        # fireflies
        nf = 90
        self.ff = dict(x=rng.uniform(60, 1020, nf), y=rng.uniform(500, 1460, nf), ph=rng.uniform(0, 6.28, nf),
                       sp=rng.uniform(0.3, 0.9, nf), blink=rng.uniform(0.6, 1.8, nf))
        # background: night sky, moon, faint stars, the pond
        W, H = cfg.width, cfg.height
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        sky = np.stack([6 + 14 * (1 - yy / H), 9 + 16 * (1 - yy / H), 22 + 28 * (1 - yy / H)], -1)
        mx, my = 850 * self.k, 300 * self.k
        rm = np.hypot(xx - mx, yy - my)
        sky += np.exp(-(rm / (260 * self.k)) ** 2)[..., None] * np.array([30, 34, 48])
        for x, y in rng.integers(0, [W, int(self.horizon * self.k * 0.95)], (240, 2)):
            sky[y, x] += rng.uniform(25, 90)
        self.bg = sky
        self.moon_xy = (850.0, 300.0)
        self.fonts = {
            "title": ImageFont.truetype(str(FONTS / "DejaVuSerif-Bold.ttf"), int(60 * self.k)),
            "sub": ImageFont.truetype(str(FONTS / "DejaVuSans-Bold.ttf"), int(26 * self.k)),
        }
        # how particles arrive: tube and leaf first, then the bud
        lay = self.P["layer"]
        self.arrive = np.where(lay >= 6, 0.4, 1.0) + self.P["seed"] * 1.6

    # ------------------------------------------------------------- timeline
    def bloom(self, t):
        """Opening (0 closed .. 1 open, with spring) for each petal layer + stamens/style."""
        closing = ease((t - 16.0) / 4.5)
        out = []
        for i, start in enumerate([5.0, 6.0, 7.0, 7.9]):
            o = spring((t - start) / 3.2)
            out.append(float(np.clip(o, 0, 1.12) * (1 - closing * 0.85)))
        return out

    def camera(self, t):
        yaw = np.radians(-28 + 26 * ease((t - 4.0) / 10.0) + 6 * np.sin(t * 0.35))
        pitch = np.radians(-18 + 6 * ease((t - 4.0) / 6.0))     # look slightly down into the flower
        lift = ease((t - 2.5) / 2.5)
        return yaw, pitch, lift

    # ------------------------------------------------------------- project and light
    def project(self, xyz, yaw, pitch):
        cy, sy, cp, sp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
        x = xyz[:, 0] * cy + xyz[:, 2] * sy
        z = -xyz[:, 0] * sy + xyz[:, 2] * cy
        y = xyz[:, 1] * cp - z * sp
        z = xyz[:, 1] * sp + z * cp
        dist = 4.2
        f = dist / (dist - z)                          # nearer = bigger
        sx = self.centre[0] + x * self.scale * f
        sy_ = self.centre[1] - y * self.scale * f
        return np.stack([sx, sy_], 1), z, f

    def render(self, t):
        P = self.P
        yaw, pitch, lift = self.camera(t)
        op = self.bloom(t)
        # the bud tilts its head up toward the moon as it wakes
        xyz, nrm = pose(P, op + [0, 0], t, lift)
        tilt = np.radians(-35 + 35 * lift)
        flower = P["layer"] <= 5
        c, s = np.cos(tilt), np.sin(tilt)
        y, z = xyz[flower, 1].copy(), xyz[flower, 2].copy()
        xyz[flower, 1] = y * c - z * s; xyz[flower, 2] = y * s + z * c
        ny, nz = nrm[flower, 1].copy(), nrm[flower, 2].copy()
        nrm[flower, 1] = ny * c - nz * s; nrm[flower, 2] = ny * s + nz * c
        scr, depth, f = self.project(xyz, yaw, pitch)
        # moonlight from the upper right and in front, plus light passing through thin petals
        light = np.array([0.45, 0.6, 0.65]); light /= np.linalg.norm(light)
        cyw, syw = np.cos(yaw), np.sin(yaw)
        n_cam = np.stack([nrm[:, 0] * cyw + nrm[:, 2] * syw, nrm[:, 1], -nrm[:, 0] * syw + nrm[:, 2] * cyw], 1)
        lam = np.abs(n_cam @ light)
        u = np.clip(P["u"], 0, 1)
        col = P["base"] + (P["tip"] - P["base"]) * u[:, None]
        bright = 0.35 + 0.75 * lam
        kind = P["kind"]
        bright = np.where(kind == 0, bright, 0.9)
        bright = np.where(kind == 6, 0.35 + 0.5 * lam, bright)
        # a pulse of light through the full bloom
        pulse = np.exp(-((t - 12.5) / 1.4) ** 2)
        bright = bright * (1 + 0.6 * pulse * (P["layer"] <= 5))
        rgb = col * bright[:, None]
        # white petals stay hidden inside the bud until their layer opens; the amber sepals make the bud
        lay = P["layer"]
        vis = np.ones(self.N)
        for li in (1, 2, 3):
            vis = np.where(lay == li, 0.08 + 0.92 * min(1.0, op[li]) ** 1.3, vis)
        vis = np.where(lay == 4, 0.05 + 0.95 * min(1.0, op[2]), vis)
        vis = np.where(lay == 5, 0.05 + 0.95 * min(1.0, op[3]), vis)
        rgb = rgb * vis[:, None]
        # the stem and leaf pass behind the open flower: hide them where the petals cover them
        ctr, _, _ = self.project(np.zeros((1, 3)), yaw, pitch)
        rs = np.hypot(*(scr - ctr[0]).T)
        cover = self.scale * 0.95 * min(1.0, op[1])
        behind = (lay >= 6) & (rs < cover)
        rgb = np.where(behind[:, None], rgb * np.clip((rs - cover * 0.75) / (cover * 0.25 + 1), 0, 1)[:, None], rgb)
        # petal edges catch the light: a little brighter than the faces
        rgb = np.where(((np.abs(P["v"]) > 0.82) & (P["kind"] == 0))[:, None], rgb * 1.5, rgb * 0.8)
        # characters: petal edges as strokes along the petal, faces by brightness
        edge = (np.abs(P["v"]) > 0.82) & (kind == 0)
        ch = dense_char(np.clip(lam * 0.9 + 0.1, 0, 1)).astype("<U1")
        nxt_scr = None
        ch[edge] = dir_char(np.arctan2(np.sin(P["phi"][edge]), np.cos(P["phi"][edge])) + yaw * 0)
        ch[kind == 1] = "|"
        ch[kind == 2] = "o"
        ch[kind == 3] = "|"
        ch[kind == 4] = "*"
        ch[kind == 5] = np.where(P["seed"][kind == 5] > 0.5, "%", "#")
        ch[kind == 6] = np.where(np.abs(P["v"][kind == 6]) > 0.85, "/", np.where(P["seed"][kind == 6] > 0.6, "=", "-"))
        size = np.where((kind == 2) | (kind == 4) | (depth > 0.3), 1, 0)
        # arrive from drifting light
        a = ease((t - self.arrive) / 1.6)
        pos = self.drift + (scr - self.drift) * a[:, None]
        rgb = rgb * (0.25 + 0.75 * a[:, None])
        ch = np.where(a < 0.97, np.where(P["seed"] > 0.5, ".", ch), ch)
        # back-to-front order does not matter for additive light; dim the far side a little
        rgb = rgb * (0.75 + 0.25 * np.clip(depth + 0.6, 0, 1))[:, None]
        # final fade of the flower
        fade = 1 - ease((t - 19.5) / 2.0)
        art = self.splat(pos, ch, rgb * 0.15 * fade, size)
        art += self.extras(t)
        small = cv2.resize(art, (art.shape[1] // 4, art.shape[0] // 4), interpolation=cv2.INTER_AREA)
        glow = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3.0 * self.k + 1), (art.shape[1], art.shape[0]))
        layer = art + glow * (0.45 + 0.5 * pulse)
        layer = 255.0 * (1 - np.exp(-layer / 230.0))
        layer = self.reflect(layer, t)
        img = np.clip(self.bg + layer, 0, 255).astype(np.uint8)
        img = self.words(img, t)
        g = min(ease(t / 0.6), 1 - ease((t - (self.duration - 0.7)) / 0.7))
        return (img.astype(np.float32) * g).astype(np.uint8)

    # ------------------------------------------------------------- moon, fireflies, fragrance
    def extras(self, t):
        pts, chs, cols, sizes = [], [], [], []
        # moon: a disc of characters
        rng = np.random.default_rng(9)
        r = np.sqrt(rng.uniform(0, 1, 1500)) * 62; a = rng.uniform(0, 2 * np.pi, 1500)
        mx, my = self.moon_xy
        p = np.stack([mx + r * np.cos(a), my + r * np.sin(a)], 1)
        shade = 1 - 0.25 * (r / 62) ** 2 - 0.12 * (np.sin(p[:, 0] * 0.11) * np.sin(p[:, 1] * 0.13) > 0.4)
        pts.append(p); chs.append(dense_char(shade * 0.8)); cols.append(np.outer(shade, [235, 238, 250]) * 0.16)
        sizes.append(np.zeros(len(p), int))
        # fireflies: wander and blink
        ff = self.ff
        fx = ff["x"] + 60 * np.sin(t * ff["sp"] + ff["ph"]); fy = ff["y"] + 40 * np.sin(t * ff["sp"] * 1.3 + ff["ph"] * 2)
        b = np.clip(np.sin(t * ff["blink"] * 3 + ff["ph"]), 0, 1) ** 2
        pts.append(np.stack([fx, fy], 1)); chs.append(np.full(len(fx), "*")); cols.append(np.outer(b, [230, 255, 120]) * 1.1)
        sizes.append(np.ones(len(fx), int))
        # fragrance glints rising from the open flower
        if t > 9:
            n = 160
            ph = (t * 0.25 + np.arange(n) / n) % 1
            gx = self.centre[0] + np.sin(np.arange(n) * 2.3 + t * 0.8) * (40 + 220 * ph)
            gy = self.centre[1] - 60 - ph * 650
            gb = np.sin(ph * np.pi) * ease((t - 9) / 2) * (1 - ease((t - 17) / 2))
            pts.append(np.stack([gx, gy], 1)); chs.append(np.where(np.arange(n) % 3 == 0, "*", "."))
            cols.append(np.outer(gb, [255, 235, 190]) * 0.9); sizes.append(np.zeros(n, int))
        return self.splat(np.concatenate(pts), np.concatenate(chs), np.concatenate(cols), np.concatenate(sizes))

    def reflect(self, layer, t):
        k = self.k
        hz = int(self.horizon * k)
        H = layer.shape[0]
        n = H - hz
        src = layer[max(0, hz - n):hz][::-1]
        out = layer.copy()
        rows = np.arange(len(src))
        shift = (np.sin(rows * 0.3 / k + t * 2.5) * 4 * k * (rows / max(len(src), 1) + 0.15)).astype(int)
        ref = np.empty_like(src)
        for r in range(0, len(src), 2):
            ref[r:r + 2] = np.roll(src[r], shift[r], axis=0)
        fade = np.linspace(0.45, 0.05, len(ref))[:, None, None]
        out[hz:hz + len(ref)] = out[hz:hz + len(ref)] * 0.2 + ref * fade
        out[hz - 1:hz + 1] += 14
        # a few ripple lines on the pond
        for i in range(12):
            y = hz + int((30 + i * 34) * k)
            if y < H:
                out[y, :, :] += 6 * (0.5 + 0.5 * np.sin(np.arange(layer.shape[1]) * 0.05 + t + i))[:, None]
        return out

    def splat(self, pos, ch, rgb, size):
        k = self.k
        Wd, Hd = self.cfg.width, self.cfg.height
        px = np.round(pos[:, 0] * k).astype(int); py = np.round(pos[:, 1] * k).astype(int)
        idxs, ws = [], []
        for (c, si), (dy, dx, a) in self.glyphs.masks.items():
            sel = np.nonzero((ch == c) & (size == si))[0]
            if len(sel) == 0:
                continue
            X = px[sel, None] + dx[None, :]; Y = py[sel, None] + dy[None, :]
            ok = (X >= 0) & (X < Wd) & (Y >= 0) & (Y < Hd)
            idxs.append((Y * Wd + X)[ok])
            ws.append((rgb[sel][:, None, :] * a[None, :, None])[ok])
        img = np.zeros((Hd * Wd, 3), np.float32)
        if idxs:
            I = np.concatenate(idxs); Wt = np.concatenate(ws)
            for c in range(3):
                img[:, c] = np.bincount(I, weights=Wt[:, c], minlength=Hd * Wd)
        return img.reshape(Hd, Wd, 3)

    def words(self, img, t):
        k = self.k
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        a = ease((t - 0.4) / 1.0) * (1 - ease((t - 20.6) / 0.8))
        txt = "B R A H M A   K A M A L"
        w = d.textlength(txt, font=self.fonts["title"])
        d.text(((self.cfg.width - w) / 2, 80 * k), txt, font=self.fonts["title"], fill=tuple(int(c * a) for c in GOLD))
        sub = "the flower that blooms only at night"
        a2 = ease((t - 1.2) / 1.0) * (1 - ease((t - 20.6) / 0.8))
        w = d.textlength(sub, font=self.fonts["sub"])
        d.text(((self.cfg.width - w) / 2, 160 * k), sub, font=self.fonts["sub"], fill=tuple(int(c * a2) for c in (210, 216, 232)))
        return np.asarray(im)
