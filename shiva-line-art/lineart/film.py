"""The Reel: pen strokes bloom outward from the third eye and reveal the ink drawing; then the painting's colours
glow in beneath the lines, the title appears, and it fades for a clean loop."""
from pathlib import Path

import cairocffi as cairo
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .ink import make

FONTS = Path(__file__).resolve().parents[1] / "fonts"
GOLD = np.array([255, 212, 135], np.float32)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


class Film:
    def __init__(self, cfg, image):
        self.cfg = cfg
        W, H = cfg.width, cfg.height
        k = W / 1080
        self.k = k
        art_h = int(1500 * k)
        rgb, ink, strokes = make(image, art_h)
        ah, aw = ink.shape
        self.ox, self.oy = (W - aw) // 2, int(230 * k)
        self.art_rgb = rgb.astype(np.float32)
        self.ink = np.clip((ink - 0.28) / 0.72, 0, 1) ** 1.25          # finer, crisper lines
        self.aw, self.ah = aw, ah
        # where the drawing starts: the third eye (found as the strongest ink near the forehead, else a guess)
        self.eye = self._third_eye(ink)
        # timing for each stroke: it starts when the bloom reaches it, drawn from its end nearest the eye
        t0, t1, speed = 0.6, 11.2, 230 * k
        dist = []
        for i, s in enumerate(strokes):
            d0 = np.hypot(*(s[0] - self.eye)); d1 = np.hypot(*(s[-1] - self.eye))
            if d1 < d0:
                strokes[i] = s[::-1]
            dist.append(min(d0, d1))
        dist = np.array(dist)
        reach = (dist / dist.max()) ** 0.85
        self.strokes = strokes
        self.start = t0 + reach * (t1 - t0)
        self.lens = [np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))]) for s in strokes]
        self.dur = np.array([l[-1] / speed for l in self.lens])
        self.t_done = float((self.start + self.dur).max())
        self.duration = self.t_done + 7.0
        # background
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.hypot((xx - W * 0.5) / W, (yy - H * 0.45) / H)
        self.bg = np.stack([16 - 12 * r, 15 - 11 * r, 30 - 20 * r], -1).clip(0, 255).astype(np.float32)
        self.fonts = {
            "hook": ImageFont.truetype(str(FONTS / "DejaVuSans-Bold.ttf"), int(52 * k)),
            "hook2": ImageFont.truetype(str(FONTS / "DejaVuSans-Bold.ttf"), int(40 * k)),
            "title": ImageFont.truetype(str(FONTS / "DejaVuSerif-Bold.ttf"), int(70 * k)),
            "small": ImageFont.truetype(str(FONTS / "DejaVuSans-Bold.ttf"), int(30 * k)),
        }
        self._reset()

    def _third_eye(self, ink):
        h, w = ink.shape
        # the forehead mark sits on the centre line, about a third of the way down the figure
        x0, x1, y0, y1 = int(w * 0.44), int(w * 0.56), int(h * 0.26), int(h * 0.36)
        win = cv2.GaussianBlur(ink[y0:y1, x0:x1], (0, 0), 3)
        yy, xx = np.unravel_index(np.argmax(win), win.shape)
        return np.array([x0 + xx, y0 + yy], np.float32)

    # ----------------------------------------------------------- the reveal mask (what the pen has covered)
    def _reset(self):
        self.surf = cairo.ImageSurface(cairo.FORMAT_A8, self.aw, self.ah)
        self.ctx = cairo.Context(self.surf)
        self.ctx.set_line_width(11 * self.k)
        self.ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        self.ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        self.ctx.set_source_rgba(0, 0, 0, 1)
        self.drawn = np.zeros(len(self.strokes))         # length already drawn per stroke
        self.t_last = -1.0

    def _advance(self, t):
        if t < self.t_last:
            self._reset()
        self.t_last = t
        tips = []
        c = self.ctx
        for i, s in enumerate(self.strokes):
            if t < self.start[i]:
                continue
            target = min(1.0, (t - self.start[i]) / max(self.dur[i], 1e-3)) * self.lens[i][-1]
            if target <= self.drawn[i] + 1e-6:
                continue
            L = self.lens[i]
            a = np.searchsorted(L, self.drawn[i])
            b = np.searchsorted(L, target)
            seg = s[max(a - 1, 0):b + 1]
            if len(seg) >= 2:
                c.move_to(*seg[0])
                for p in seg[1:]:
                    c.line_to(*p)
                c.stroke()
            self.drawn[i] = target
            if target < L[-1]:
                tips.append(s[min(b, len(s) - 1)])
        return tips

    # ----------------------------------------------------------- frame
    def render(self, t):
        W, H, k = self.cfg.width, self.cfg.height, self.k
        tips = self._advance(t)
        mask = np.ndarray((self.ah, self.surf.get_stride()), np.uint8, self.surf.get_data())[:, :self.aw]
        reveal = mask.astype(np.float32) / 255.0
        fin = ease((t - self.t_done) / 1.0)                 # make sure every last mark shows at the end
        reveal = np.maximum(reveal, fin)
        ink = self.ink * reveal
        img = self.bg.copy()
        region = img[self.oy:self.oy + self.ah, self.ox:self.ox + self.aw]
        # the painting's colours glow in beneath the lines at the end
        col = ease((t - (self.t_done + 0.6)) / 2.2)
        if col > 0:
            paint = self.art_rgb * 0.62
            region += (paint - region) * col
        # the lines: gold ink with a soft glow
        line_col = GOLD * (1 - 0.35 * col) + np.array([255, 245, 225], np.float32) * 0.35 * col
        glow = cv2.GaussianBlur(cv2.resize(ink, (self.aw // 3, self.ah // 3), interpolation=cv2.INTER_AREA), (0, 0), 2.2)
        glow = cv2.resize(glow, (self.aw, self.ah))
        region += glow[..., None] * GOLD * (0.42 - 0.2 * col)
        region += (line_col - region) * (ink[..., None] * 0.95)
        # glowing pen tips where lines are being drawn right now
        if tips:
            tip = np.zeros((self.ah, self.aw), np.float32)
            for x, y in tips[:220]:
                cv2.circle(tip, (int(x), int(y)), max(2, int(3 * k)), 1.0, -1, cv2.LINE_AA)
            tg = cv2.GaussianBlur(tip, (0, 0), 6 * k)
            region += tip[..., None] * 255 + tg[..., None] * np.array([255, 225, 160], np.float32) * 4
        img = np.clip(img, 0, 255).astype(np.uint8)
        img = self._words(img, t)
        f = min(ease(t / 0.4), 1 - ease((t - (self.duration - 0.8)) / 0.8))
        return (img.astype(np.float32) * f).astype(np.uint8)

    def _words(self, img, t):
        k, W = self.k, self.cfg.width
        im = Image.fromarray(img)
        d = ImageDraw.Draw(im)
        def centre(y, text, font, rgb, alpha):
            if alpha <= 0.01:
                return
            w = d.textlength(text, font=self.fonts[font])
            d.text(((W - w) / 2, y), text, font=self.fonts[font], fill=tuple(int(c * alpha) for c in rgb))
        hook = ease(t / 0.3) * (1 - ease((t - (self.t_done - 0.4)) / 0.8))
        centre(70 * k, "WATCH MAHADEV APPEAR", "hook", (255, 255, 255), hook)
        centre(138 * k, "FROM HIS THIRD EYE", "hook2", tuple(GOLD.astype(int)), hook * ease((t - 0.7) / 0.5))
        rev = ease((t - (self.t_done + 0.8)) / 1.0)
        centre(64 * k, "HAR HAR MAHADEV", "title", tuple(GOLD.astype(int)), rev)
        centre(152 * k, f"{len(self.strokes)} strokes of code  *  Art of Code & Prompt", "small", (225, 228, 238),
               ease((t - (self.t_done + 1.6)) / 0.8))
        return np.asarray(im)
