"""Scene 1: an observatory terminal on a CRT detects two Earths converging.

Technique: a character grid drawn from a glyph atlas (numpy indexing, no per-character loop), an ASCII
ray-cast of two spheres, then a physical CRT model: barrel distortion, aperture-grille RGB stripes,
scanlines, phosphor bloom, rolling refresh bar, glass glare, noise, and the power-on / power-off collapse.
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .common import FONTS, H, W, bloom, seg

GREEN = np.array([0.42, 1.0, 0.55])
DIM = np.array([0.16, 0.48, 0.24])
AMBER = np.array([1.0, 0.72, 0.25])
RED = np.array([1.0, 0.22, 0.16])
WHITE = np.array([0.85, 1.0, 0.9])

CHARS = (" !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_abcdefghijklmnopqrstuvwxyz{|}~"
         "█▓▒░─│┌┐└┘├┤═║╔╗╚╝▲▼►◄●○◆■·")


class Terminal:
    DUR = 8.6

    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.s = w / 1080
        self.cols, self.rows = 46, 44
        self.cw = w // self.cols
        self.ch = h // self.rows
        self.ox = (w - self.cw * self.cols) // 2
        self.oy = (h - self.ch * self.rows) // 2
        self._atlas()
        self._crt_maps()
        self._banner = self._make_banner("DOOMSDAY")
        rng = np.random.default_rng(4)
        self.tex = rng.random((64, 128)).astype(np.float32)
        self.tex = cv2.GaussianBlur(self.tex, (0, 0), 2.0)
        self.tex = (self.tex - self.tex.min()) / (self.tex.max() - self.tex.min())

    # ------------------------------------------------------------- glyphs
    def _atlas(self):
        font = ImageFont.truetype(str(FONTS / "DejaVuSansMono-Bold.ttf"), int(self.ch * 0.74))
        self.idx = {c: i for i, c in enumerate(CHARS)}
        masks = np.zeros((len(CHARS), self.ch, self.cw), np.float32)
        for i, c in enumerate(CHARS):
            im = Image.new("L", (self.cw, self.ch), 0)
            d = ImageDraw.Draw(im)
            if c in "█▓▒░":
                lvl = {"█": 1.0, "▓": 0.75, "▒": 0.5, "░": 0.25}[c]
                a = np.full((self.ch, self.cw), lvl, np.float32)
                if c != "█":
                    yy, xx = np.mgrid[0:self.ch, 0:self.cw]
                    a = ((xx + yy * 2) % 4 < 4 * lvl).astype(np.float32) * 0.9
                a[:, -1] *= 0.4
                masks[i] = a
                continue
            bb = d.textbbox((0, 0), c, font=font)
            x = (self.cw - (bb[2] - bb[0])) / 2 - bb[0]
            y = (self.ch - (bb[3] - bb[1])) / 2 - bb[1] if c not in "─═" else self.ch / 2 - (bb[3] + bb[1]) / 2
            d.text((x, y), c, font=font, fill=255)
            masks[i] = np.asarray(im, np.float32) / 255
        self.masks = masks

    def _make_banner(self, word):
        """The word in big block letters, sampled from a real font into the character grid."""
        cols, rows = self.cols - 4, 9
        font = ImageFont.truetype(str(FONTS / "DejaVuSans-Bold.ttf"), 200)
        bb = font.getbbox(word)
        im = Image.new("L", (bb[2] - bb[0] + 20, bb[3] - bb[1] + 20), 0)
        ImageDraw.Draw(im).text((10 - bb[0], 10 - bb[1]), word, font=font, fill=255)
        a = np.asarray(im.resize((cols, rows), Image.LANCZOS), np.float32) / 255
        return a

    # ------------------------------------------------------------- CRT model
    def _crt_maps(self):
        w, h = self.w, self.h
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        u = (xx / w - 0.5) * 2
        v = (yy / h - 0.5) * 2
        k = 0.075
        r2 = u * u * 0.55 + v * v * 0.25
        su = u * (1 + k * r2 + 0.02 * r2 * r2)
        sv = v * (1 + k * r2 + 0.02 * r2 * r2)
        self.mapx = ((su / 2 + 0.5) * w).astype(np.float32)
        self.mapy = ((sv / 2 + 0.5) * h).astype(np.float32)
        edge = np.minimum(np.minimum(su + 1, 1 - su) * w / 2, np.minimum(sv + 1, 1 - sv) * h / 2)
        self.edge = np.clip(edge / (26 * self.s), 0, 1)[..., None].astype(np.float32)
        # aperture grille (vertical RGB stripes) and scanlines
        grille = np.zeros((h, w, 3), np.float32)
        ph = (xx % 3).astype(int)
        for c in range(3):
            grille[..., c] = np.where(ph == c, 1.0, 0.62)
        scan = 0.80 + 0.20 * np.cos((yy % 4) / 4 * 2 * np.pi) ** 2
        self.mask = (grille * scan[..., None]).astype(np.float32)
        r = np.sqrt(u * u + v * v * 0.9)
        self.vig = (1 - 0.35 * np.clip(r - 0.4, 0, 1) ** 1.5)[..., None].astype(np.float32)
        # glass: a soft window reflection and a diagonal glare
        glare = np.exp(-(((u + 0.55) * 0.8 + (v + 0.7) * 0.5) / 0.35) ** 2) * 0.05
        glare += np.exp(-((u - 0.5) ** 2 / 0.08 + (v + 0.75) ** 2 / 0.02)) * 0.03
        self.glare = (glare[..., None] * np.array([0.8, 0.9, 1.0])).astype(np.float32)

    # ------------------------------------------------------------- content
    def _put(self, grid, col, r, c, text, color, n=None):
        if n is not None:
            text = text[:max(0, int(n))]
        for k, ch in enumerate(text):
            if 0 <= c + k < self.cols and 0 <= r < self.rows:
                grid[r, c + k] = self.idx.get(ch, 0)
                col[r, c + k] = color

    def _type(self, t, t0, cps=55):
        return (t - t0) * cps

    def content(self, t):
        R, Cn = self.rows, self.cols
        grid = np.zeros((R, Cn), np.int32)
        col = np.zeros((R, Cn, 3), np.float32)
        put = self._put
        rng = np.random.default_rng(int(t * 20))
        alert = t > 4.4
        # header
        put(grid, col, 1, 1, "MULTIVERSAL OBSERVATORY // NODE 7", AMBER, self._type(t, 0.35, 70))
        if t > 0.8:
            put(grid, col, 2, 1, "═" * 44, DIM, self._type(t, 0.8, 160))
        lines = [(1.05, "> boot sequence ................ OK"),
                 (1.45, "> quantum array calibration .... OK"),
                 (1.85, "> scanning adjacent realities"), ]
        for i, (t0, s) in enumerate(lines):
            if t > t0:
                put(grid, col, 4 + i, 1, s, GREEN, self._type(t, t0, 75))
                if s.endswith("OK") and self._type(t, t0, 75) > len(s):
                    put(grid, col, 4 + i, 1 + len(s) - 2, "OK", WHITE)
        # reality list
        realities = [("R-0001", "STABLE", GREEN), ("R-0042", "STABLE", GREEN), ("R-0137", "STABLE", GREEN),
                     ("R-0618", "DRIFTING", AMBER), ("R-0811", "UNSTABLE", RED), ("R-0001b", "CONVERGING", RED)]
        for i, (name, st, c) in enumerate(realities):
            t0 = 2.2 + i * 0.22
            if t > t0:
                bar_n = int(min(1, (t - t0) / 0.25) * 14)
                lvl = "■" * bar_n + "·" * (14 - bar_n)
                put(grid, col, 8 + i, 2, f"{name:<8}", GREEN)
                put(grid, col, 8 + i, 11, lvl, DIM if c is GREEN else c * 0.8)
                if bar_n == 14:
                    blink = c is not RED or (int(t * 4) % 2 == 0)
                    put(grid, col, 8 + i, 27, st if blink else " " * len(st), c)
        # two spheres converging (ASCII ray cast)
        if t > 3.0:
            put(grid, col, 15, 1, "┌" + "─" * 42 + "┐", DIM)
            for r in range(16, 31):
                put(grid, col, r, 1, "│", DIM)
                put(grid, col, r, 44, "│", DIM)
            put(grid, col, 31, 1, "└" + "─" * 42 + "┘", DIM)
            put(grid, col, 15, 3, " ORBITAL VIEW ", AMBER)
            self._spheres(grid, col, t)
            d = max(0.0, 0.0061 * (1 - seg(t, 3.0, 7.4)) ** 1.4)
            tti = max(0.0, 7.4 - t)
            put(grid, col, 33, 2, f"SEPARATION   {d:.4f} AU", GREEN if d > 0.002 else RED)
            put(grid, col, 34, 2, f"TIME TO IMPACT  00:00:{tti:04.1f}", RED if tti < 3 else AMBER)
            put(grid, col, 35, 2, "GRAVITY WELL ", GREEN)
            gw = int(seg(t, 3.0, 7.0) * 20)
            put(grid, col, 35, 15, "■" * gw + "·" * (20 - gw), RED if gw > 12 else AMBER)
        if alert:
            flash = int(t * 5) % 2 == 0
            msg = "!!  INCURSION DETECTED  !!"
            put(grid, col, 37, (Cn - len(msg)) // 2, msg if flash else " " * len(msg), RED)
        # DOOMSDAY banner, decoding in from noise
        if t > 5.2:
            b = self._banner
            u = seg(t, 5.2, 6.2)
            for r in range(b.shape[0]):
                for c in range(b.shape[1]):
                    v = b[r, c]
                    if v > 0.25:
                        settle = (r * 7 + c * 13) % 97 / 97.0 < u
                        ch = ("█" if v > 0.7 else ("▓" if v > 0.5 else "▒")) if settle else CHARS[rng.integers(1, 94)]
                        put(grid, col, 18 + r, 2 + c, ch, RED * (1.0 if settle else 0.6))
        if t > 6.4:
            put(grid, col, 40, 2, "> containment ........ FAILED", RED, self._type(t, 6.4, 80))
        if t > 6.9:
            put(grid, col, 41, 2, "> SIGNAL LOST", WHITE, self._type(t, 6.9, 40))
        # cursor
        if int(t * 2.5) % 2 == 0:
            put(grid, col, 42, 2, "█", GREEN)
        return grid, col

    def _spheres(self, grid, col, t):
        """Two shaded spheres in characters, closing in on each other."""
        ramp = " .:-=+*#%@"
        r0, r1, c0, c1 = 16, 31, 2, 44
        rows = np.arange(r0, r1)
        cols = np.arange(c0, c1)
        cc, rr = np.meshgrid(cols, rows)
        x = (cc - (c0 + c1) / 2) * self.cw
        y = (rr - (r0 + r1) / 2) * self.ch
        u = seg(t, 3.0, 7.4)
        sep = (1 - u ** 1.6) * 210 * self.s + 340 * self.s
        bodies = [(-sep / 2, 30 * self.s, 178 * self.s, GREEN, 0.3), (sep / 2, -30 * self.s, 166 * self.s, RED, -0.5)]
        L = np.array([-0.6, -0.5, 0.62])
        L /= np.linalg.norm(L)
        best = np.full(x.shape, 1e9)
        for bx, by, br, c, spin in bodies:
            dx, dy = (x - bx) / br, (y - by) / br
            r2 = dx * dx + dy * dy
            hit = r2 < 1
            dz = np.sqrt(np.clip(1 - r2, 0, 1))
            lam = np.clip(dx * L[0] + dy * L[1] + dz * L[2], 0, 1)
            lon = np.arctan2(dx, dz) + t * spin
            lat = np.arcsin(np.clip(dy, -1, 1))
            tu = ((lon / (2 * np.pi)) % 1 * 127).astype(int)
            tv = ((lat / np.pi + 0.5) * 63).astype(int)
            land = self.tex[tv, tu] > 0.55
            shade = lam * (0.75 + 0.35 * land) + 0.06
            k = np.clip((shade * (len(ramp) - 1)).astype(int), 0, len(ramp) - 1)
            for (i, j) in zip(*np.nonzero(hit)):
                ch = ramp[k[i, j]]
                if ch != " ":
                    grid[rows[i], cols[j]] = self.idx[ch]
                    col[rows[i], cols[j]] = c * (0.5 + 0.5 * shade[i, j])

    # ------------------------------------------------------------- frame
    def frame(self, t):
        grid, col = self.content(t)
        R, Cn, ch, cw = self.rows, self.cols, self.ch, self.cw
        m = self.masks[grid]                             # R, C, ch, cw
        img = m[..., None] * col[:, :, None, None, :]
        img = img.transpose(0, 2, 1, 3, 4).reshape(R * ch, Cn * cw, 3)
        screen = np.zeros((self.h, self.w, 3), np.float32)
        screen[self.oy:self.oy + R * ch, self.ox:self.ox + Cn * cw] = img
        # glitch: slices slide sideways, red tint pulses on alert
        if 6.6 < t < 7.6:
            rng = np.random.default_rng(int(t * 30))
            for _ in range(int(6 + 10 * seg(t, 6.6, 7.5))):
                y0 = rng.integers(0, self.h - 40)
                hgt = rng.integers(8, 90)
                screen[y0:y0 + hgt] = np.roll(screen[y0:y0 + hgt], int(rng.integers(-60, 60) * self.s), axis=1)
            screen[..., 0] = np.roll(screen[..., 0], int(6 * self.s), axis=1)
        if t > 4.4:
            pulse = 0.5 + 0.5 * np.sin(t * 10)
            screen += np.array([0.10, 0.0, 0.0]) * pulse * seg(t, 4.4, 4.8)
        # phosphor background glow and the rolling refresh bar
        screen += np.array([0.015, 0.035, 0.02])
        bar = ((np.arange(self.h) / self.h - (t * 0.35) % 1.2 + 0.1) / 0.06)
        screen *= (1 + 0.06 * np.exp(-bar ** 2))[:, None, None]
        flick = 1 + 0.025 * np.sin(t * 2 * np.pi * 13.7) + 0.015 * np.sin(t * 2 * np.pi * 7.1)
        screen *= flick
        # blur a touch (electron beam spot), then the CRT
        screen = cv2.GaussianBlur(screen, (0, 0), 0.7 * self.s)
        img = cv2.remap(screen, self.mapx, self.mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        img = img * self.mask * self.vig * self.edge
        # power on / power off
        img = self._power(img, t)
        img = img + self.glare
        rng = np.random.default_rng(int(t * 60) + 7)
        img += rng.normal(0, 0.012, (self.h // 4, self.w // 4, 1)).repeat(4, 0).repeat(4, 1)
        img8 = (np.clip(img, 0, 1.4) / 1.4 * 255 * 1.25).clip(0, 255).astype(np.uint8)
        return bloom(img8, thresh=120, strength=1.05, radii=(3, 9, 26))

    def _power(self, img, t):
        h, w = self.h, self.w
        if t < 0.35:
            # warm up: a bright line opens into the picture
            u = seg(t, 0.0, 0.35)
            hh = max(2, int(h * u))
            sq = cv2.resize(img, (w, hh), interpolation=cv2.INTER_AREA)
            out = np.zeros_like(img)
            y0 = (h - hh) // 2
            out[y0:y0 + hh] = sq * (1 + 2.5 * (1 - u))
            line = np.exp(-((np.arange(h) - h / 2) / (3 + hh / 2)) ** 2)[:, None, None]
            return out + line * (1 - u) * 1.5
        off = 7.55
        if t < off:
            return img
        u1 = seg(t, off, off + 0.16)          # collapse to a line
        u2 = seg(t, off + 0.16, off + 0.36)   # line to a dot
        u3 = seg(t, off + 0.36, off + 1.0)    # dot fades
        hh = max(2, int(h * (1 - u1) + 3 * u1))
        ww = max(2, int(w * (1 - u2) + 4 * u2))
        sq = cv2.resize(img, (ww, hh), interpolation=cv2.INTER_AREA) * (1 + 3 * u1)
        out = np.zeros_like(img)
        y0, x0 = (h - hh) // 2, (w - ww) // 2
        out[y0:y0 + hh, x0:x0 + ww] = sq
        yy = (np.arange(h) - h / 2)[:, None]
        xx = (np.arange(w) - w / 2)[None, :]
        dot = np.exp(-(xx ** 2 + yy ** 2) / (2 * (6 + 30 * (1 - u3)) ** 2 * self.s ** 2)) * u2 * (1 - u3) * 3.0
        out = out * (1 - u3) + dot[..., None] * np.array([0.85, 1.0, 0.9])
        return out
