"""Mayura: the film. Dust assembles a peacock, its tail fans open, it shimmers, dissolves and becomes a lotus.

Rendering: every particle is a real character from a glyph atlas, splatted additively with np.bincount,
then a soft glow, a mirrored reflection in the water, the title and a panel of scrolling code.
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .forms import BASE, HORIZON, W as AW, H as AH, dir_char, feathers, lotus_points, peacock_parts

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "fonts"
GOLD = (255, 205, 110)


def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def spring(x):
    """0 -> 1 with a little overshoot, like a fan snapping open."""
    x = np.clip(x, 0.0, None)
    return 1 - np.exp(-6.0 * x) * np.cos(9.0 * x)


class Glyphs:
    """Sparse masks of each character at a few sizes."""

    def __init__(self, sizes=(11, 14)):
        self.sizes = sizes
        self.masks = {}
        for si, px in enumerate(sizes):
            font = ImageFont.truetype(str(FONTS / "DejaVuSansMono-Bold.ttf"), px)
            for c in set(".:-=+*o%#@|/\\_vO("):
                im = Image.new("L", (px, px + 4), 0)
                d = ImageDraw.Draw(im)
                w = d.textlength(c, font=font)
                d.text(((px - w) / 2, 0), c, font=font, fill=255)
                a = np.asarray(im, np.float32) / 255
                ys, xs = np.nonzero(a > 0.08)
                self.masks[(c, si)] = (ys - a.shape[0] // 2, xs - px // 2, a[ys, xs])


class Film:
    def __init__(self, cfg):
        self.cfg = cfg
        self.k = cfg.width / 1080
        rng = np.random.default_rng(11)
        P = peacock_parts(rng)
        self.N = len(P["xy"])
        L = lotus_points(rng, self.N)
        self.P, self.L = P, L
        self.fe = feathers()
        # pair each peacock particle with a lotus particle: both sorted by angle round their centre
        ap = np.arctan2(P["xy"][:, 1] - 820, P["xy"][:, 0] - 540)
        al = np.arctan2(L["xy"][:, 1] - 1000, L["xy"][:, 0] - 540)
        order_p, order_l = np.argsort(ap), np.argsort(al)
        self.to_lotus = np.empty(self.N, int); self.to_lotus[order_p] = order_l
        # dust: where everything starts and where it swirls through
        self.dust = np.stack([rng.uniform(-80, AW + 80, self.N), rng.uniform(-360, AH - 100, self.N)], 1)
        self.seed = rng.random(self.N)
        self.glyphs = Glyphs()
        self.duration = 20.0
        self.OY = 300.0                                   # shift the scene down to centre it in the full frame
        # timeline
        self.T = dict(assemble=(0.8, 5.2), fan=(6.0, 8.6), rattle=(10.3, 11.3), dissolve=(12.6, 14.6), lotus=(14.6, 17.8))
        # arrival order: from the body outward to the tail tips
        d = np.hypot(*(P["xy"] - np.array([540, 760])).T)
        self.arrive = 0.85 + (d / d.max()) * 2.9 + self.seed * 0.5
        # backgrounds
        W, Hh = cfg.width, cfg.height
        yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
        r = np.hypot((xx - W / 2) / W, (yy - 1060 * self.k) / Hh)
        self.bg = np.stack([6 + 10 * (1 - r), 8 + 12 * (1 - r), 18 + 20 * (1 - r)], -1).clip(0, 60)
        st = rng.integers(0, [W, int((HORIZON + 300) * self.k * 0.92)], (200, 2))
        for x, y in st:
            self.bg[y, x] += rng.uniform(20, 70)
        self.fonts = {
            "title": ImageFont.truetype(str(FONTS / "DejaVuSerif-Bold.ttf"), int(64 * self.k)),
            "sub": ImageFont.truetype(str(FONTS / "DejaVuSans-Bold.ttf"), int(26 * self.k)),
            "code": ImageFont.truetype(str(FONTS / "DejaVuSansMono.ttf"), int(21 * self.k)),
            "codeb": ImageFont.truetype(str(FONTS / "DejaVuSansMono-Bold.ttf"), int(21 * self.k)),
        }


    # ------------------------------------------------------------------ where every particle is
    def positions(self, t):
        P = self.P
        T = self.T
        # 1. the fan: feathers fold down-and-back into a train, then spring open
        fanned = np.full(self.N, 0.0)
        fa0, fa1 = T["fan"]
        fid = P["fid"]
        feather = fid >= 0
        R = np.array([f[0] for f in self.fe]); TH = np.array([f[1] for f in self.fe]); FR = np.array([f[3] for f in self.fe])
        delay = np.abs(FR - 0.5) * 0.9                              # the middle feathers rise first
        o = spring((t - fa0 - delay) / (fa1 - fa0))                 # 0 = folded, 1 = open (with overshoot)
        if t > T["rattle"][0] and t < T["rattle"][1]:
            o = o + 0.012 * np.sin((t - T["rattle"][0]) * 80 + FR * 9)
        sway = 0.09 * np.sin(t * 0.9) * ease((t - fa1) / 1.5)
        th_fold = np.pi + (TH * 0.12)                                # hanging down behind
        th = th_fold + (TH - th_fold) * np.clip(o, 0, 1.15)
        length = 0.42 + 0.58 * np.clip(o, 0, 1.1)
        width = 0.35 + 0.65 * np.clip(o, 0, 1.0)
        f = np.where(feather, fid, 0)
        ang = th[f] + sway
        Rf = R[f] * length[f]
        u, v = P["fu"], P["fv"] * width[f]
        d = np.stack([np.sin(ang), -np.cos(ang)], 1)
        p = np.stack([np.cos(ang), np.sin(ang)], 1)
        home = P["xy"].copy()
        home[feather] = (BASE + d * (u * Rf)[:, None] + p * v[:, None])[feather]
        # gentle 3D yaw of the whole fan: squeeze x a little as it turns
        yaw = 0.10 * np.sin(t * 0.7) * ease((t - fa1) / 2)
        home[feather, 0] = BASE[0] + (home[feather, 0] - BASE[0]) * np.cos(yaw)
        # head turn after assembly
        headp = (P["part"] >= 2) & (P["part"] <= 3) & (P["xy"][:, 1] < 600)
        home[headp, 0] += 10 * np.sin(np.clip((t - 5.2) / 0.8, 0, 1) * np.pi) * np.sign(np.sin(t * 0.5) + 0.3)

        # 2. assemble from dust
        a0, a1 = T["assemble"]
        k = ease((t - self.arrive) / 1.3)
        swirl = (1 - k) * 0.9 * (self.seed - 0.5)
        pos = self.dust + (home - self.dust) * k[:, None]
        pos[:, 0] += np.sin(swirl * 6 + t) * (1 - k) * 40

        # 3. dissolve into a vortex, then 4. reform as the lotus
        d0, d1 = T["dissolve"]
        if t > d0:
            s = ease((t - d0) / (d1 - d0))
            c = np.array([540.0, 820.0])
            rel = pos - c
            r = np.hypot(*rel.T) + 1e-3
            a = np.arctan2(rel[:, 1], rel[:, 0]) + s * (2.2 + self.seed * 2.5)
            rr = r * (1 + 0.35 * s) + s * 60 * self.seed
            pos = c + np.stack([np.cos(a) * rr, np.sin(a) * rr * 0.9], 1)
            l0, l1 = T["lotus"]
            if t > l0:
                q = ease((t - l0 - self.seed * 0.8) / (l1 - l0 - 0.8))
                target = self.L["xy"][self.to_lotus]
                # bloom: petals open from a closed bud while particles land
                bloom = spring((t - l0 - 1.2) / 2.2)
                tc = np.array([540.0, 1000.0])
                target = tc + (target - tc) * (0.35 + 0.65 * np.clip(bloom, 0, 1.1))
                pos = pos + (target - pos) * q[:, None]
        return pos

    def styles(self, t):
        """Character, colour and size per particle (peacock -> lotus)."""
        P, L = self.P, self.L
        ch, rgb, size = P["ch"].copy(), P["rgb"].copy(), P["size"].copy()
        rgb = np.where((P["part"] == 2)[:, None], rgb * 0.5, rgb)          # the dense body would burn white
        # eyes shimmer: a wave of light rolls across the fan
        if t > self.T["fan"][1] - 0.5:
            fid = np.maximum(P["fid"], 0)
            FR = np.array([f[3] for f in self.fe])[fid]
            wave = np.exp(-((FR - ((t - 8.6) * 0.32 % 1.4 - 0.2)) / 0.08) ** 2) * (P["fid"] >= 0)
            rgb = rgb * (1 + 0.9 * wave[:, None])
        l0 = self.T["lotus"][0] - 0.6
        if t > l0:
            q = ease((t - l0 - self.seed * 1.2) / 1.6)
            idx = self.to_lotus
            sw = q > 0.5
            ch = np.where(sw, L["ch"][idx], ch); size = np.where(sw, L["size"][idx], size)
            rgb = rgb + (L["rgb"][idx] * 0.28 - rgb) * q[:, None]
        # dust glints gold before it lands
        k = ease((t - self.arrive) / 1.3)
        dusty = k < 0.98
        ch = np.where(dusty & (self.seed > 0.4), ".", ch)
        rgb = np.where(dusty[:, None], rgb * k[:, None] + np.array([255, 200, 120]) * (1 - k[:, None]) * 0.6, rgb)
        alpha = np.clip(0.35 + 0.65 * k, 0, 1)
        # folded feathers overlap heavily: keep them dim until the fan opens
        fid = np.maximum(P["fid"], 0)
        FR = np.array([f[3] for f in self.fe])[fid]
        o = np.clip(spring((t - self.T["fan"][0] - np.abs(FR - 0.5) * 0.9) / (self.T["fan"][1] - self.T["fan"][0])), 0, 1)
        alpha = alpha * np.where(P["fid"] >= 0, 0.006 + 0.994 * o ** 1.5, 1.0)
        if self.T["dissolve"][0] < t < self.T["lotus"][0] + 1.0:
            alpha = alpha * (0.6 + 0.4 * np.sin(t * 9 + self.seed * 40) ** 2)
        return ch, rgb * alpha[:, None], size

    # ------------------------------------------------------------------ drawing
    def splat(self, pos, ch, rgb, size):
        k = self.k
        Wd, Hd = self.cfg.width, self.cfg.height
        S = 1.12                                                       # a little bigger, anchored at the water line
        x = 540 + (pos[:, 0] - 540) * S; y = HORIZON + (pos[:, 1] - HORIZON) * S
        px = np.round(x * k).astype(int); py = np.round((y + self.OY) * k).astype(int)
        idxs, ws = [], []
        for (c, si), (dy, dx, a) in self.glyphs.masks.items():
            sel = np.nonzero((ch == c) & (size == si))[0]
            if len(sel) == 0:
                continue
            X = px[sel, None] + dx[None, :]; Y = py[sel, None] + dy[None, :]
            ok = (X >= 0) & (X < Wd) & (Y >= 0) & (Y < Hd)
            flat = (Y * Wd + X)[ok]
            wgt = (a[None, :] * np.ones((len(sel), 1)))[ok]
            idxs.append(flat); ws.append((rgb[sel][:, None, :] * wgt.reshape(-1, 1)[..., None][:, 0] if False else
                                          np.repeat(rgb[sel], len(a), axis=0).reshape(len(sel), len(a), 3)[ok] * wgt[:, None]))
        img = np.zeros((Hd * Wd, 3), np.float32)
        if idxs:
            I = np.concatenate(idxs); Wt = np.concatenate(ws)
            for c in range(3):
                img[:, c] = np.bincount(I, weights=Wt[:, c], minlength=Hd * Wd)
        return img.reshape(Hd, Wd, 3)

    def render(self, t):
        k = self.k
        pos = self.positions(t)
        ch, rgb, size = self.styles(t)
        art = self.splat(pos, ch, rgb * 0.30, size)
        small = cv2.resize(art, (art.shape[1] // 4, art.shape[0] // 4), interpolation=cv2.INTER_AREA)
        glow = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3.0 * k + 1), (art.shape[1], art.shape[0]))
        layer = art + glow * 0.55
        layer = 255.0 * (1.0 - np.exp(-layer / 210.0))                 # filmic roll-off: dense areas stay coloured
        # reflection: everything above the water line, mirrored, darker, rippled
        hz = int((HORIZON + self.OY) * k)
        ah = art.shape[0]
        top = layer[max(0, 2 * hz - ah):hz][::-1]
        ref = np.zeros_like(layer[hz:])
        n = min(len(top), len(ref))
        rows = np.arange(n)
        shift = (np.sin(rows * 0.35 / k + t * 3) * 3 * k * (rows / max(n, 1) + 0.2)).astype(int)
        for r in range(0, n, 2):
            ref[r:r + 2] = np.roll(top[r], shift[r], axis=0)
        fade = np.linspace(0.42, 0.08, len(ref))[:, None, None]
        layer[hz:] = layer[hz:] * 0.15 + ref * fade
        frame_art = np.clip(self.bg + layer, 0, 255)
        # water line glint
        frame_art[hz - 1:hz + 1] += 18
        img = np.clip(frame_art, 0, 255).astype(np.uint8)
        img = self._title(img, t)
        f = min(ease(t / 0.5), 1 - ease((t - (self.duration - 0.8)) / 0.8))
        return (img.astype(np.float32) * f).astype(np.uint8)

    # ------------------------------------------------------------------ words and code
    def _title(self, img, t):
        k = self.k
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        a = ease((t - 0.3) / 1.0)
        txt = "M A Y U R A"
        w = d.textlength(txt, font=self.fonts["title"])
        d.text(((self.cfg.width - w) / 2, 70 * k), txt, font=self.fonts["title"], fill=tuple(int(c * a) for c in GOLD))
        sub = "a peacock made of %s characters" % f"{self.N:,}"
        if t > self.T["lotus"][0]:
            sub = "and every character becomes a lotus"
        a2 = ease((t - 1.0) / 1.0)
        w = d.textlength(sub, font=self.fonts["sub"])
        d.text(((self.cfg.width - w) / 2, 152 * k), sub, font=self.fonts["sub"], fill=tuple(int(c * a2) for c in (205, 210, 225)))
        return np.asarray(im)
