"""Samudra Manthan, the Churning of the Ocean, told in coloured ASCII characters.

Everything is drawn on a fixed 135 x 137 character grid (1080 x 1920 at 8 x 14 px per character).
Geometry is worked out in reference pixels of a 1080 x 1920 frame, then each cell picks a character
and a colour. Layers are written with a depth value so the nearest thing wins.
"""
import numpy as np

from .bigtext import banner
from PIL import Image, ImageDraw, ImageFont

from .glyphs import FONTS, Atlas, Grid


class TextAtlas:
    """Glyph masks on a shared baseline, for readable lines of text (descenders stay below the line)."""

    def __init__(self, cw, ch):
        font = ImageFont.truetype(str(FONTS / "DejaVuSansMono-Bold.ttf"), max(6, int(ch * 0.78)))
        asc, desc = font.getmetrics()
        top = (ch - (asc + desc)) // 2
        self.cw, self.ch = cw, ch
        self.masks = np.zeros((128, ch, cw), np.float32)
        for c in range(33, 127):
            im = Image.new("L", (cw, ch), 0)
            d = ImageDraw.Draw(im)
            w = d.textlength(chr(c), font=font)
            d.text(((cw - w) / 2, top), chr(c), font=font, fill=255)
            self.masks[c] = np.asarray(im, np.float32) / 255.0

COLS, ROWS = 135, 137
CW, CH = 8.0, 1920 / 137                    # reference cell size (px)
HZ = 1000.0                                  # horizon
WATER = 1090.0                               # where the mountain meets the water
CX = 540.0                                   # the churning axis
PEAK, BASE = 430.0, WATER

# ---------------------------------------------------------------- timeline (seconds)
T_TITLE = (0.0, 4.6)
T_RISE = (4.2, 9.0)
T_KURMA = (8.6, 12.0)
T_VASUKI = (11.6, 16.0)
T_CHURN = 15.4
T_POISON = (21.0, 27.0)
TREASURES = [  # name, caption, start, slot (x, y), kind
    ("CHANDRA", "the moon rose, cool and silver, and took its place in the sky", 27.0, (905, 215), "moon"),
    ("KAUSTUBHA", "the jewel of jewels, later worn by Vishnu", 29.7, (165, 270), "gem"),
    ("KALPAVRIKSHA", "the wish-fulfilling tree", 32.4, (160, 600), "tree"),
    ("LAKSHMI", "the goddess of fortune, seated on a lotus", 35.1, (925, 590), "lotus"),
]
T_AMRIT = 38.6
DURATION = 47.0

GOLD = np.array([255, 205, 95], np.float32)
TXT = np.array([226, 232, 242], np.float32)
DIM = np.array([140, 150, 170], np.float32)


def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def span(t, a, b):
    return float(np.clip((t - a) / (b - a), 0.0, 1.0))


class Film:
    def __init__(self, cfg):
        self.cfg = cfg
        self.cw, self.ch = cfg.width // COLS, cfg.height // ROWS
        self.atlas = Atlas(self.cw, self.ch)
        self.duration = DURATION
        rng = np.random.default_rng(cfg.seed)
        c, r = np.meshgrid(np.arange(COLS), np.arange(ROWS))
        self.X = (c + 0.5) * CW
        self.Y = (r + 0.5) * CH
        self.cell_rand = rng.random((ROWS, COLS))
        # stars
        n = 230
        self.stars = np.stack([rng.uniform(0, 1080, n), rng.uniform(0, HZ - 30, n) ** 1.0,
                               rng.uniform(0, 6.28, n), rng.uniform(0.6, 2.2, n), rng.random(n)], 1)
        # big lettering (made in grid cells: 8 x 14 reference)
        bw, bh = 8, 14
        self.title1 = banner("SAMUDRA", 120, 11, bw, bh, font="DejaVuSerif-Bold.ttf")
        self.title2 = banner("MANTHAN", 120, 11, bw, bh, font="DejaVuSerif-Bold.ttf")
        self.amrit = banner("AMRIT", 100, 12, bw, bh, font="DejaVuSerif-Bold.ttf")
        self._atlases = {}

    # ------------------------------------------------------------ readable text
    # Captions and labels are drawn as a second layer of larger characters on top of the scene,
    # so they stay readable on a phone. Sizes are reference character cells (px at 1080 wide).
    SIZES = {"head": (19, 32), "body": (15, 26), "label": (13, 22)}

    def _say(self, x, y, text, rgb, size, t_on, t, rate=45, back=0.6):
        """Queue a centred line of large text at reference (x, y), typed from t_on."""
        n = int(max(0.0, t - t_on) * rate)
        if n > 0 and text:
            self.overlays.append((x, y, text, text[:n], np.asarray(rgb, np.float32), size, back))

    def _say_block(self, y, lines, t_on, t, rate=60, gap=34):
        """Several caption lines; each starts typing when the previous one is done."""
        start = t_on
        for i, (text, rgb, size) in enumerate(lines):
            self._say(540, y + i * gap, text, rgb, size, start, t, rate=rate)
            start += len(text) / rate

    def _overlay_atlas(self, size):
        key = (size, self.cfg.width)
        if key not in self._atlases:
            cw, ch = self.SIZES[size]
            k = self.cfg.width / 1080
            self._atlases[key] = TextAtlas(max(4, round(cw * k)), max(6, round(ch * k)))
        return self._atlases[key]

    def _draw_overlays(self, img):
        k = self.cfg.width / 1080
        out = img.astype(np.float32)
        H, W = out.shape[:2]
        for x, y, full, shown, rgb, size, back in self.overlays:
            a = self._overlay_atlas(size)
            w = len(full) * a.cw
            x0 = int(round(x * k - w / 2))
            y0 = int(round(y * k - a.ch / 2))
            if back > 0:                                          # soft dark backing for legibility
                pad = a.cw // 2
                bx0, bx1 = max(0, x0 - pad), min(W, x0 + w + pad)
                by0, by1 = max(0, y0 - 2), min(H, y0 + a.ch + 2)
                out[by0:by1, bx0:bx1] *= (1 - back)
            for i, chr_ in enumerate(shown):
                c = ord(chr_)
                if c == 32 or not 32 < c < 127:
                    continue
                cx = x0 + i * a.cw
                if cx < 0 or cx + a.cw > W or y0 < 0 or y0 + a.ch > H:
                    continue
                m = a.masks[c][..., None]
                reg = out[y0:y0 + a.ch, cx:cx + a.cw]
                out[y0:y0 + a.ch, cx:cx + a.cw] = reg * (1 - m) + rgb * m
        return np.clip(out, 0, 255).astype(np.uint8)

    # ------------------------------------------------------------ helpers
    def _new(self):
        self.overlays = []
        self.code = np.full((ROWS, COLS), 32, np.int32)
        self.rgb = np.zeros((ROWS, COLS, 3), np.float32)
        self.z = np.full((ROWS, COLS), -1e9, np.float32)

    def _put(self, mask, code, rgb, z):
        """Write where mask is true and z is nearer than what is there."""
        z = np.broadcast_to(np.asarray(z, np.float32), mask.shape)
        m = mask & (z >= self.z)
        if not m.any():
            return
        code = np.broadcast_to(np.asarray(code), mask.shape)
        rgb = np.broadcast_to(np.asarray(rgb, np.float32), mask.shape + (3,))
        self.code[m] = code[m]
        self.rgb[m] = rgb[m]
        self.z[m] = z[m]

    def _stamp(self, xs, ys, codes, rgbs, zs, w=1, h=0):
        """Draw points (reference px) as characters, w cells either side, h rows either side."""
        cs = np.floor(xs / CW).astype(int)
        rs = np.floor(ys / CH).astype(int)
        for dr in range(-h, h + 1):
            for dc in range(-w, w + 1):
                c, r = cs + dc, rs + dr
                ok = (c >= 0) & (c < COLS) & (r >= 0) & (r < ROWS)
                c, r = c[ok], r[ok]
                z, code, rgb = zs[ok], codes[ok], rgbs[ok]
                order = np.argsort(z)                     # nearest written last
                c, r, z, code, rgb = c[order], r[order], z[order], code[order], rgb[order]
                win = z >= self.z[r, c]
                self.code[r[win], c[win]] = code[win]
                self.rgb[r[win], c[win]] = rgb[win]
                self.z[r[win], c[win]] = z[win]

    def _text(self, row, text, rgb, t_on, t, rate=55, z=100, col=None, pad=True):
        """Type text onto a row (centered unless col given), on a cleared band for legibility."""
        n = int(max(0, t - t_on) * rate)
        if n <= 0:
            return
        s = text[:n]
        c0 = (COLS - len(text)) // 2 if col is None else col
        if pad:
            lo, hi = max(0, c0 - 1), min(COLS, c0 + len(text) + 1)
            self.code[row, lo:hi] = 32
            self.z[row, lo:hi] = z
        for i, chr_ in enumerate(s):
            c = c0 + i
            if 0 <= c < COLS:
                self.code[row, c] = ord(chr_)
                self.rgb[row, c] = rgb
                self.z[row, c] = z

    def _banner(self, b, row, rgb, k, t, z=90, reveal=1.0):
        codes, cov = b
        h, w = codes.shape
        c0 = (COLS - w) // 2
        for i in range(h):
            for j in range(w):
                if codes[i, j] == 32:
                    continue
                rr, cc = row + i, c0 + j
                if not (0 <= rr < ROWS and 0 <= cc < COLS):
                    continue
                if self.cell_rand[rr, cc] > reveal:
                    continue
                sh = 0.65 + 0.35 * cov[i, j]
                self.code[rr, cc] = codes[i, j]
                self.rgb[rr, cc] = rgb * sh * k
                self.z[rr, cc] = z

    # ------------------------------------------------------------ the story
    def churn_angle(self, t):
        """Mountain rotation: back and forth as each side pulls in turn."""
        if t < T_CHURN:
            return 0.0
        u = t - T_CHURN
        ramp = min(1.0, u / 2.0)
        return ramp * 1.7 * np.sin(u * 1.25) + 0.15 * u

    def churn_strength(self, t):
        return ease(span(t, T_CHURN, T_CHURN + 4.0))

    def milk(self, t):
        return ease(span(t, T_CHURN + 1.0, T_CHURN + 7.0))

    def mountain_offset(self, t):
        return (1.0 - ease(span(t, *T_RISE))) * 760.0

    def half_width(self, y):
        k = np.clip((y - PEAK) / (BASE - PEAK), 0, 1)
        crag = 22 * np.sin(y * 0.031 + 0.6) + 12 * np.sin(y * 0.083 + 2.0) + 6 * np.sin(y * 0.21)
        shoulder = 46 * np.exp(-((y - 700) / 70) ** 2)
        return 26 + 290 * k ** 0.8 + (crag * k ** 0.6) + shoulder * k

    # sky ---------------------------------------------------------------
    def _sky(self, t):
        s = self.stars
        tw = 0.55 + 0.45 * np.sin(t * s[:, 3] + s[:, 2])
        b = tw * (0.4 + 0.6 * s[:, 4])
        codes = np.where(b > 0.85, ord("*"), np.where(b > 0.6, ord("+"), ord(".")))
        rgb = (np.array([170, 190, 255], np.float32)[None] * (0.35 + 0.65 * b[:, None]))
        self._stamp(s[:, 0], s[:, 1], codes, rgb, np.full(len(s), -10.0), w=0)
        # a faint glow above the horizon
        band = (self.Y > HZ - 70) & (self.Y < HZ) & (self.cell_rand < 0.22)
        self._put(band, ord("."), np.array([60, 80, 140]) * (1 - (HZ - self.Y)[..., None] / 70), -9)

    # ocean -------------------------------------------------------------
    def _ocean(self, t):
        X, Y = self.X, self.Y
        sea = Y > HZ
        d = np.clip((Y - HZ) / (1920 - HZ), 0, 1)
        # horizontal rolling swells: wavelength grows from ~14 px at the horizon to ~75 px at the bottom
        lam0, lam1 = 14.0, 61.0
        ph = 2 * np.pi * (920 / lam1) * np.log(lam0 + lam1 * d)
        bend = 0.55 * np.sin(X * 0.011 + t * 0.5) + 0.3 * np.sin(X * 0.029 - t * 0.9 + 1.3)
        w = np.sin(ph - t * 1.7 + bend) + 0.25 * np.sin(X * 0.05 + ph * 0.5 - t) + 0.25 * (self.cell_rand - 0.5)
        m = self.milk(t)
        deep = np.array([18, 52, 115]) * (1 - m) + np.array([150, 165, 190]) * m
        crest = np.array([95, 190, 235]) * (1 - m) + np.array([240, 245, 250]) * m
        k = np.clip((w + 1.2) / 2.6, 0, 1)
        rgb = (deep[None, None] + (crest - deep)[None, None] * k[..., None]) * (0.55 + 0.45 * d[..., None])
        code = np.where(w > 0.78, ord("~"), np.where(w > 0.35, ord("-"), np.where((w > -0.2) & (self.cell_rand > 0.55), ord("."), 32)))
        self._put(sea & (code != 32), code, rgb, 0)
        # moon reflection once the moon is up
        mk = self._treasure_progress(t, 0)
        if mk > 0.6:
            mx = TREASURES[0][3][0]
            col = (np.abs(X - mx + 14 * np.sin(Y * 0.05 + t * 2)) < 14 + (Y - HZ) * 0.05) & sea & (np.sin(Y * 0.45 + t * 3) > 0.2)
            a = (mk - 0.6) / 0.4 * (0.4 + 0.35 * np.sin(X * 0.2 + t * 4))
            self._put(col & (self.cell_rand > 0.5), ord("-"), np.array([255, 235, 170]) * a[..., None] * (1.1 - d[..., None] * 0.5), 0.5)

    def _whirlpool(self, t):
        s = self.churn_strength(t)
        if s <= 0:
            return
        X, Y = self.X, self.Y
        cy = WATER + 10
        ry = 0.26
        dx, dy = X - CX, (Y - cy) / ry
        rho = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)
        R = 560 * s
        dirn = np.sign(np.cos((t - T_CHURN) * 1.25)) if t > T_CHURN + 1 else 1.0
        v = np.sin(3 * th + rho * 0.03 - (t - T_CHURN) * 3.5 * dirn)
        inside = (rho < R) & (Y > HZ + 8)
        fall = np.clip(1 - rho / R, 0, 1)
        # tangent direction on screen picks the stroke
        tx, ty = -np.sin(th), np.cos(th) * ry
        ang = (np.degrees(np.arctan2(ty, tx)) + 180) % 180
        side = np.where(dx < 0, ord("("), ord(")"))
        stroke = np.where((ang < 30) | (ang >= 150), ord("~"), np.where((ang > 60) & (ang < 120), side, np.where(ang < 90, ord("\\"), ord("/"))))
        foam = inside & (v > 0.6 - 0.55 * fall) & (self.cell_rand > 0.15)
        m = self.milk(t)
        col = (np.array([120, 210, 240]) * (1 - m) + np.array([250, 250, 252]) * m)
        rgb = col[None, None] * (0.45 + 0.75 * fall[..., None]) * s
        code = np.where(fall > 0.82, np.where(self.cell_rand > 0.5, ord("o"), ord("*")), stroke)
        self._put(foam, code, rgb, 1 + fall)

    # mountain ------------------------------------------------------------
    def _mountain(self, t):
        off = self.mountain_offset(t)
        X, Y = self.X, self.Y - off                          # mountain-space y
        hw = self.half_width(Y)
        dx = X - CX
        inside = (Y > PEAK) & (np.abs(dx) < hw) & (self.Y < WATER + 6)
        if not inside.any():
            return
        u = np.arcsin(np.clip(dx / hw, -1, 1))              # around the mountain
        rot = self.churn_angle(t)
        lit = 0.5 + 0.5 * np.cos(u + 0.7)                   # moonlight from the upper left
        ridge = 0.5 + 0.5 * np.sin(u * 7 + rot * 3.2 + np.sin(Y * 0.03) * 1.3)
        strata = 0.5 + 0.5 * np.sin(Y * 0.11 + 2.2 * np.sin(u * 3 + rot * 3.2))
        b = np.clip(lit * (0.4 + 0.48 * ridge + 0.12 * strata) + 0.08 * (self.cell_rand - 0.5), 0, 1)
        ramp = np.array([ord(c) for c in ".:;^*#%@"])
        code = ramp[np.clip((b * (len(ramp) - 1)).astype(int), 0, len(ramp) - 1)]
        edge = np.abs(dx) > hw - 9
        code = np.where(edge, np.where(dx < 0, ord("/"), ord("\\")), code)
        stone = np.array([150, 125, 105], np.float32)
        moon = np.array([150, 170, 220], np.float32)
        rgb = stone[None, None] * (0.35 + 0.75 * b[..., None]) * 0.85 + moon * 0.18 * lit[..., None]
        glow = self.churn_strength(t) * np.clip(1 - (WATER - Y) / 260, 0, 1)   # foam glow on its base
        rgb = rgb + np.array([120, 160, 180]) * glow[..., None] * 0.6
        rgb = np.where(edge[..., None], rgb * 1.25, rgb)
        self._put(inside, code, rgb, 3)
        # summit spark
        if off < 5:
            pk = (np.abs(X - CX) < 10) & (np.abs(self.Y - PEAK + 6) < 10)
            self._put(pk, ord("A"), np.array([235, 225, 200]), 3.5)

    # Kurma, the tortoise, beneath ----------------------------------------
    def _kurma(self, t):
        k = ease(span(t, *T_KURMA)) * (1 - 0.6 * ease(span(t, T_KURMA[1] + 1.0, T_KURMA[1] + 3.0)))
        if k <= 0:
            return
        X, Y = self.X, self.Y
        cy, rx, ry = WATER + 120, 360.0, 95.0
        e = ((X - CX) / rx) ** 2 + ((Y - cy) / ry) ** 2
        shell = (e < 1) & (Y > WATER - 4)
        # hexagonal plates
        q = (X - CX) / 70.0
        r = (Y - cy) / 40.0
        a = np.abs(((q + r * 0.5) % 1) - 0.5) + np.abs(((r) % 1) - 0.5) * 0.9
        edge = (a > 0.66) & (self.cell_rand > 0.35)
        pulse = 0.75 + 0.25 * np.sin(t * 2.0)
        rim = e > 0.82
        code = np.where(rim & (self.cell_rand > 0.3), ord("o"), np.where(edge, ord("+"), np.where(self.cell_rand > 0.85, ord("."), 32)))
        shell = shell & (code != 32)
        col = np.array([95, 175, 120], np.float32)
        rgb = col * (0.35 + 0.65 * (edge | rim)[..., None]) * k * pulse * (1 - 0.45 * self.milk(t))
        self._put(shell, code, rgb, 0.8)
        # head and front flippers
        head = ((((X - CX) / 46) ** 2 + ((Y - (cy + 112)) / 26) ** 2) < 1) & (self.cell_rand > 0.4)
        self._put(head, ord("o"), col * 0.8 * k, 0.85)
        for sgn in (-1, 1):
            fl = (((X - CX - sgn * 330) / 70) ** 2 + ((Y - (cy + 60)) / 20) ** 2) < 1
            self._put(fl, ord("="), col * 0.7 * k, 0.82)

    # Vasuki ---------------------------------------------------------------
    def _vasuki(self, t):
        k = ease(span(t, *T_VASUKI))
        if k <= 0:
            return
        rot = self.churn_angle(t)
        y0, y1, turns = 590.0, 1035.0, 3.25
        n = 1500
        s = np.linspace(0, 1, n)
        s = s[s <= k]
        if len(s) < 2:
            return
        y = y0 + s * (y1 - y0)
        th = s * turns * 2 * np.pi + rot * 1.4
        R = self.half_width(y) + 10
        x = CX + R * np.cos(th)
        depth = np.sin(th)
        y = y + 16 * depth
        slide = rot * 22
        idx = ((s * 260 + slide) % 4).astype(int)
        codes = np.array([ord("S"), ord("$"), ord("S"), ord("8")])[idx]
        scale_hi = (idx % 2 == 0)
        green = np.array([70, 175, 95], np.float32)
        belly = np.array([215, 200, 105], np.float32)
        rgb = np.where(scale_hi[:, None], green[None], belly[None]) * (0.55 + 0.65 * (depth[:, None] + 1) / 2)
        z = np.where(depth > -0.15, 5 + depth, -2 + depth)              # behind the mountain at the back
        self._stamp(x, y, codes, rgb, z, w=1, h=0)
        self._stamp(x, y + CH * 0.55, codes, rgb * 0.8, z - 0.01, w=1, h=0)
        if k < 1:
            return
        # the two ends of the rope run out to the Devas (left, tail) and the Asuras (right, head)
        e = ease(span(t, T_VASUKI[1] - 0.6, T_VASUKI[1] + 1.0))
        pull = np.sin((t - T_CHURN) * 1.25) if t > T_CHURN else 0.0
        top = (CX + (self.half_width(y0) + 10) * np.cos(rot * 1.4), y0 + 16 * np.sin(rot * 1.4))
        th1 = turns * 2 * np.pi + rot * 1.4
        bot = (CX + (self.half_width(y1) + 10) * np.cos(th1), y1 + 16 * np.sin(th1))
        for (sx, sy), (ex, ey), sgn in ((top, (205 - 12 * pull, 905), -1), (bot, (880 + 12 * pull, 915), 1)):
            m = int(400 * e)
            if m < 2:
                continue
            u = np.linspace(0, e, m)
            xs = sx + (ex - sx) * u
            ys = sy + (ey - sy) * u + 40 * np.sin(np.pi * u) * (1 - abs(pull) * 0.5)
            idx = ((u * 160 + sgn * pull * 6) % 4).astype(int)
            codes = np.array([ord("S"), ord("$"), ord("S"), ord("8")])[idx]
            rgb = np.where((idx % 2 == 0)[:, None], green[None], belly[None]) * 0.95
            self._stamp(xs, ys, codes, rgb, np.full(m, 6.0), w=0, h=0)
        if e >= 1:
            self._serpent_head(t, 880 + 12 * pull, 915)

    def _serpent_head(self, t, x, y):
        sway = 2.5 * np.sin(t * 2.2)
        hood = [" .--=--. ", "(  * *  )", " \\  v  / ", "  \\___/  ", "   | |   "]
        green = np.array([80, 190, 105], np.float32)
        for i, line in enumerate(hood):
            for j, chr_ in enumerate(line):
                if chr_ == " ":
                    continue
                col = np.array([255, 70, 60], np.float32) if chr_ == "*" else green
                c = int((x + sway + 40) / CW) + j - 4
                r = int((y - 80) / CH) + i
                if 0 <= r < ROWS and 0 <= c < COLS:
                    self.code[r, c] = ord(chr_); self.rgb[r, c] = col; self.z[r, c] = 7

    # Devas and Asuras ------------------------------------------------------
    def _teams(self, t):
        k = ease(span(t, T_VASUKI[1] - 0.2, T_VASUKI[1] + 1.4))
        if k <= 0:
            return
        X, Y = self.X, self.Y
        # rocky shores they stand on
        for cx, w in ((118, 175), (962, 175)):
            mound = (Y > 955 + 85 * ((X - cx) / w) ** 2 + 8 * np.sin(X * 0.09)) & (np.abs(X - cx) < w) & (Y < 1045)
            self._put(mound, np.where(self.cell_rand > 0.5, ord("%"), ord("#")), np.array([95, 85, 80]) * (0.6 + 0.4 * self.cell_rand[..., None]) * k, 2)
        pull = np.sin((t - T_CHURN) * 1.25) if t > T_CHURN else 0.0
        deva = [" * ", " o ", "/|=", "/ \\"]
        asura = ["^ ^", " o ", "=|\\", "/ \\"]
        for team, x0, step, sprite, col, lean in (("deva", 24, 6, deva, np.array([255, 205, 95]), -pull),
                                                    ("asura", 98, 6, asura, np.array([235, 75, 60]), pull)):
            for f in range(4):
                c0 = x0 + f * step + int(round(lean * 1.2 if f % 2 == 0 else lean * 0.8))
                r0 = int(905 / CH) - 1 + (f % 2)
                for i, line in enumerate(sprite):
                    for j, chr_ in enumerate(line):
                        if chr_ == " ":
                            continue
                        r, c = r0 + i, c0 + j
                        if 0 <= r < ROWS and 0 <= c < COLS:
                            shade = col * (1.0 if chr_ != "*" else 1.2) * k
                            self.code[r, c] = ord(chr_); self.rgb[r, c] = np.minimum(shade, 255); self.z[r, c] = 8
        self._say(140, 1068, "DEVAS", np.array([255, 205, 95]) * k, "label", T_VASUKI[1] + 0.4, t, rate=20, back=0.5)
        self._say(940, 1068, "ASURAS", np.array([240, 85, 70]) * k, "label", T_VASUKI[1] + 0.4, t, rate=20, back=0.5)

    # Halahala --------------------------------------------------------------
    def _poison(self, t):
        a, b = T_POISON
        if not a <= t <= b + 0.5:
            return
        X, Y = self.X, self.Y
        grow = ease(span(t, a, a + 2.6))
        absorb = ease(span(t, a + 3.2, b))
        top = WATER - grow * 900
        bottom = WATER - absorb * 880
        wid = 40 + (WATER - Y) * 0.42 * (1 - absorb * 0.85)
        sway = 50 * np.sin(Y * 0.006 + t * 1.6) * (1 - absorb)
        q = (0.5 + 0.18 * np.sin(X * 0.031 + Y * 0.022 - t * 3) + 0.16 * np.sin(X * 0.017 - Y * 0.035 + t * 2.1)
             + 0.12 * np.sin(X * 0.071 + Y * 0.05 + t * 1.3) + 0.09 * np.sin(X * 0.11 - Y * 0.09 - t * 2.6)
             + 0.08 * (self.cell_rand - 0.5))
        cloud = (Y < bottom) & (Y > top) & (np.abs(X - CX - sway) < wid * (0.55 + 0.6 * q)) & (q > 0.4)
        green, violet = np.array([90, 210, 95]), np.array([150, 70, 190])
        mix = np.clip(q, 0, 1)[..., None]
        blue = np.array([90, 150, 255])
        rgb = (green * mix + violet * (1 - mix)) * (1 - absorb * 0.6) + blue * absorb * 0.6
        rgb = rgb * (0.55 + 0.45 * q[..., None])
        code = np.where(q > 0.8, ord("@"), np.where(q > 0.68, ord("%"), np.where(q > 0.56, ord("&"), np.where(q > 0.47, ord(";"), ord(":")))))
        self._put(cloud, code, rgb, 9)
        # the blue light that takes it in
        if absorb > 0:
            oy = 140.0
            rr = np.hypot((X - CX) / 1.0, (Y - oy) / 1.0)
            orb = rr < 40 + 60 * absorb * (1 - span(t, b - 0.4, b + 0.5))
            br = np.clip(1 - rr / 110, 0, 1)
            self._put(orb, np.where(br > 0.6, ord("@"), ord("o")), blue * (0.6 + 0.6 * br[..., None]), 10)
            rays = (rr < 180 * absorb) & (np.sin(np.arctan2(Y - oy, X - CX) * 12 + t * 2) > 0.85) & (rr > 40)
            self._put(rays, ord("."), blue * 0.8, 9.5)

    # treasures -------------------------------------------------------------
    def _treasure_progress(self, t, i):
        return ease(span(t, TREASURES[i][2], TREASURES[i][2] + 1.9))

    def _shape(self, kind, lx, ly, s, t):
        """Field for one treasure in local coords (px from its centre) at scale s -> (mask, code, rgb)."""
        X, Y = lx / s, ly / s
        R = self.cell_rand
        if kind == "moon":
            r1 = np.hypot(X, Y)
            r2 = np.hypot(X + 34, Y - 14)
            m = (r1 < 74) & (r2 > 66)
            b = np.clip(1 - r1 / 90, 0.2, 1)
            code = np.where(r1 > 66, ord("("), np.where(b > 0.5, ord("@"), ord("O")))
            rgb = np.array([250, 240, 205])[None, None] * (0.7 + 0.4 * b[..., None])
            halo = (r1 > 82) & (r1 < 96) & (R > 0.7)
            return m, code, rgb, halo, np.array([200, 210, 255])
        if kind == "gem":
            d = np.abs(X) / 56 + np.abs(Y + (Y < 0) * 0) / np.where(Y < 0, 34, 70)
            m = d < 1
            facet = np.where(Y < -12, np.where(X < 0, ord("/"), ord("\\")), np.where(np.abs(X) < 10, ord("|"), np.where(X < 0, ord("\\"), ord("/"))))
            code = np.where(np.abs(Y + 12) < 6, ord("="), np.where(d > 0.86, ord("#"), facet))
            spark = 0.75 + 0.25 * np.sin(X * 0.1 + Y * 0.08 + t * 6)
            rgb = np.array([90, 200, 255])[None, None] * spark[..., None]
            rgb = np.where(((np.abs(X - 14) < 9) & (np.abs(Y + 24) < 7))[..., None], np.array([255, 255, 255]), rgb)
            rr = np.hypot(X, Y)
            halo = ((np.abs(X) < 6) | (np.abs(Y + 5) < 5)) & (rr > 80) & (rr < 120) & (np.sin(t * 5) > -0.3)
            return m, code, rgb, halo, np.array([170, 230, 255])
        if kind == "tree":
            can = np.zeros_like(X, bool)
            for cx, cy, r in ((0, -40, 62), (-52, -10, 44), (52, -12, 44), (-26, -78, 40), (28, -80, 40)):
                can |= np.hypot(X - cx, Y - cy) < r
            trunk = (np.abs(X + 4 * np.sin(Y * 0.05)) < 10) & (Y > -10) & (Y < 80)
            m = can | trunk
            fruit = can & (R > 0.86)
            code = np.where(trunk & ~can, ord("|"), np.where(fruit, ord("*"), np.where(R > 0.45, ord("@"), ord("&"))))
            rgb = np.where(trunk[..., None] & ~can[..., None], np.array([150, 105, 70]),
                           np.where(fruit[..., None], np.array([255, 210, 90]) * (0.7 + 0.3 * np.sin(t * 4 + R * 20))[..., None],
                                    np.array([80, 200, 110]) * (0.6 + 0.4 * R[..., None])))
            halo = (np.hypot(X, Y + 30) > 110) & (np.hypot(X, Y + 30) < 125) & (R > 0.8)
            return m, code, rgb, halo, np.array([200, 255, 200])
        if kind == "lotus":
            m = np.zeros_like(X, bool)
            shade = np.zeros_like(X, np.float32)
            for a in np.radians([-70, -45, -22, 0, 22, 45, 70]):
                px, py = X * np.cos(a) + (Y + 10) * np.sin(a), -X * np.sin(a) + (Y + 10) * np.cos(a)
                pet = (px / 22) ** 2 + ((py + 48) / 52) ** 2 < 1
                m |= pet
                shade = np.where(pet, np.maximum(shade, 1 - np.abs(px) / 22), shade)
            pad = ((X / 110) ** 2 + ((Y - 24) / 16) ** 2 < 1) & ~m
            core = np.hypot(X, Y + 16) < 14
            code = np.where(core, ord("*"), np.where(pad, ord("="), np.where(shade > 0.6, ord("@"), ord("("))))
            rgb = np.where(core[..., None], np.array([255, 220, 110]),
                           np.where(pad[..., None], np.array([70, 170, 110]), np.array([255, 140, 185]) * (0.6 + 0.4 * shade[..., None])))
            m = m | pad | core
            rr = np.hypot(X, Y + 20)
            halo = (rr > 95) & (rr < 112) & (R > 0.6)
            return m, code, rgb, halo, np.array([255, 210, 150])
        if kind == "kalash":
            belly = (X / 92) ** 2 + ((Y - 30) / 80) ** 2 < 1
            neck = (np.abs(X) < 34) & (Y > -78) & (Y <= -40)
            rim = (np.abs(X) < 56) & (Y > -96) & (Y <= -78)
            base = (np.abs(X) < 50) & (Y > 100) & (Y < 116)
            leaves = np.zeros_like(X, bool)
            for a in np.radians([-50, -25, 0, 25, 50]):
                px, py = X * np.cos(a) + (Y + 100) * np.sin(a), -X * np.sin(a) + (Y + 100) * np.cos(a)
                leaves |= (px / 12) ** 2 + ((py + 44) / 40) ** 2 < 1
            m = belly | neck | rim | base | leaves
            light = np.clip(0.55 + 0.45 * np.cos(np.arctan2(Y - 30, X) + 2.3) * np.clip(np.hypot(X / 92, (Y - 30) / 80), 0, 1), 0, 1)
            band = belly & (np.abs(Y - 20) < 7)
            code = np.where(leaves & ~(rim | neck | belly), ord("&"), np.where(rim | base | band, ord("="), np.where(light > 0.75, ord("@"), np.where(light > 0.5, ord("%"), ord("#")))))
            rgb = np.where((leaves & ~(rim | neck | belly))[..., None], np.array([90, 190, 90]),
                           np.array([255, 196, 70]) * (0.5 + 0.6 * light[..., None]))
            rgb = np.where(band[..., None], np.array([255, 120, 70]), rgb)
            halo = np.zeros_like(m)
            return m, code, rgb, halo, np.array([255, 220, 120])
        raise ValueError(kind)

    def _treasure(self, t, kind, slot, start, rise=1.9, z=11, scale=1.0, dim=1.0):
        k = ease(span(t, start, start + rise))
        if t < start:
            return 0.0
        sx, sy = CX, WATER - 20
        ex, ey = slot
        # rise straight up out of the vortex, then glide to its place
        up = ease(span(t, start, start + rise * 0.45))
        glide = ease(span(t, start + rise * 0.35, start + rise))
        x = sx + (ex - sx) * glide
        y = sy - up * 260 + (ey - (sy - 260)) * glide
        s = (0.35 + 0.65 * k) * scale
        lx, ly = self.X - x, self.Y - y
        near = (np.abs(lx) < 260 * s) & (np.abs(ly) < 260 * s)
        if not near.any():
            return k
        m, code, rgb, halo, hcol = self._shape(kind, lx, ly, s, t)
        a = min(1.0, 0.25 + 0.9 * k) * dim
        self._put(m & near, code, rgb * a, z)
        self._put(halo & near, ord("."), hcol * a * 0.8, z - 0.5)
        return k

    def _labels(self, t, dim):
        for name, cap, start, (x, y), kind in TREASURES:
            if t > start + 1.9:
                below = {"moon": 112, "gem": 100, "tree": 108, "lotus": 64}[kind]
                self._say(min(max(x, 105), 975), y + below, name, GOLD * 0.9 * dim, "label", start + 1.9, t, rate=24, back=0.45)

    # captions ---------------------------------------------------------------
    CAPTIONS = [
        (4.6, 8.8, "MOUNT MANDARA", "rose from the ocean to become the churning rod"),
        (8.9, 11.8, "KURMA", "Vishnu, as a great tortoise, held the mountain on his back"),
        (11.9, 15.6, "VASUKI", "the king of serpents became the rope"),
        (15.7, 20.9, "THE CHURNING", "Devas pulled one way, Asuras the other, and the ocean turned to milk"),
        (21.0, 27.0, "HALAHALA", "first rose a poison that could end the worlds. Shiva held it in his throat"),
    ]

    def _captions(self, t):
        y = 1395                                              # above Instagram's caption and buttons
        for a, b, head, line in self.CAPTIONS:
            if a <= t < b:
                self._caption(head, line, a, t, y)
        for name, cap, start, slot, kind in TREASURES:
            if start <= t < start + 2.7:
                self._caption(name, cap, start + 0.1, t, y)
        if T_AMRIT <= t < T_AMRIT + 3.2:
            self._caption("AMRIT KALASH", "and at last, the pot of amrit, the nectar of immortality", T_AMRIT + 0.3, t, y)

    def _caption(self, head, line, t_on, t, y, width=46):
        words, rows, cur = line.split(), [], ""
        for w in words:
            if len(cur) + len(w) + 1 > width:
                rows.append(cur); cur = w
            else:
                cur = (cur + " " + w).strip()
        rows.append(cur)
        self._say(540, y, head, GOLD, "head", t_on, t, rate=34)
        self._say_block(y + 46, [(r, TXT, "body") for r in rows], t_on + len(head) / 34 * 0.6, t, rate=62, gap=33)

    # ------------------------------------------------------------------ frame
    def render(self, t):
        self._new()
        self._sky(t)
        self._ocean(t)
        self._whirlpool(t)
        self._kurma(t)
        self._mountain(t)
        self._vasuki(t)
        self._teams(t)
        self._poison(t)
        fin = ease(span(t, T_AMRIT + 1.0, T_AMRIT + 3.0))
        dim = 1 - 0.55 * fin
        for i, (name, cap, start, slot, kind) in enumerate(TREASURES):
            self._treasure(t, kind, slot, start, dim=dim)
        self._labels(t, dim)
        if t >= T_AMRIT:
            self._amrit(t)
        self._captions(t)
        self._title(t)
        if t > T_AMRIT + 3.2:
            self._ending(t)
        # whole-frame fades
        k = min(span(t, 0, 0.8), 1 - span(t, DURATION - 0.9, DURATION))
        self.rgb *= k
        g = Grid(ROWS, COLS)
        g.code, g.rgb = self.code, self.rgb
        img = g.to_image(self.atlas, self.cfg.theme, self.cfg.glow)
        out = np.zeros((self.cfg.height, self.cfg.width, 3), np.uint8)
        h, w = img.shape[:2]
        oy, ox = (self.cfg.height - h) // 2, (self.cfg.width - w) // 2
        out[oy:oy + h, ox:ox + w] = img
        if self.overlays:
            fade = min(span(t, 0, 0.8), 1 - span(t, DURATION - 0.9, DURATION))
            self.overlays = [(x, y, f, sh, rgb * fade, sz, bk) for x, y, f, sh, rgb, sz, bk in self.overlays]
            out = self._draw_overlays(out)
        return out

    def _amrit(self, t):
        k = ease(span(t, T_AMRIT, T_AMRIT + 2.6))
        X, Y = self.X, self.Y
        slot = (CX, 235)
        # golden rays behind it
        if k > 0.3:
            ang = np.arctan2(Y - slot[1], X - slot[0])
            rr = np.hypot(X - slot[0], Y - slot[1])
            ray = (np.sin(ang * 14 + t * 0.8) > 0.78) & (rr > 170) & (rr < 170 + 520 * (k - 0.3) / 0.7) & (Y < PEAK + 40)
            fade = np.clip(1 - (rr - 150) / 560, 0, 1)
            self._put(ray & (self.cell_rand > 0.35), np.where(self.cell_rand > 0.7, ord("*"), ord(".")),
                      GOLD[None, None] * fade[..., None] * 0.8, 10.5)
        self._treasure(t, "kalash", slot, T_AMRIT, rise=2.6, z=13, scale=1.1)
        # drops of nectar
        if k > 0.8:
            for i in range(7):
                ph = (t * 0.7 + i / 7) % 1
                x = CX + (i - 3) * 22
                y = 235 - 115 - ph * 80
                r, c = int(y / CH), int(x / CW)
                if 0 <= r < ROWS:
                    self.code[r, c] = ord("*"); self.rgb[r, c] = np.array([255, 240, 180]) * (1 - ph); self.z[r, c] = 14

    def _title(self, t):
        a, b = T_TITLE
        if t > b + 0.8:
            return
        rev = span(t, 0.3, 1.6)
        out = span(t, b - 0.3, b + 0.8)
        k = 1.0
        self._banner(self.title1, 9, GOLD, k, t, reveal=rev * (1 - out))
        self._banner(self.title2, 21, np.array([255, 170, 80]), k, t, reveal=rev * (1 - out))
        if out < 1:
            self._say(540, 505, "the churning of the ocean of milk", TXT * (1 - out), "body", 1.6, t, rate=40, back=0)

    def _ending(self, t):
        k = ease(span(t, T_AMRIT + 3.2, T_AMRIT + 4.6))
        # a dark band over the sea, then the word
        band = (self.Y > 84 * CH) & (self.Y < 99 * CH)
        self._put(band, 32, np.zeros(3), 59 * k)
        self._banner(self.amrit, 85, GOLD, 1.0, t, z=60, reveal=k)
        self._say(540, 1430, "the nectar of immortality", TXT, "head", T_AMRIT + 4.0, t, rate=30)
        self._say(540, 1490, "SAMUDRA MANTHAN  *  from the Puranas", DIM, "body", T_AMRIT + 4.8, t, rate=45)
        self._say(540, 1560, "Art of Code & Prompt", GOLD * 0.9, "head", T_AMRIT + 5.6, t, rate=30)
