"""Scene 3: the doomsday clock counts down to midnight, cracks, and opens like an iris onto the portal.

Technique: sphere tracing of signed distance fields in C (clock.c). The numerals, minute track and the
engraved Latin ring are drawn with a real font, turned into 2D signed distance textures, and extruded in
the SDF, so they are true raised and sunken geometry that catch light and cast shadows.
"""
import ctypes as C

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .common import FONTS, H, W, bloom_lin, chroma, grain, lib, look_at, seg, smooth, to8, vignette

F = C.c_float
ROMAN = ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]


class CP(C.Structure):
    _fields_ = [("W", C.c_int), ("H", C.c_int), ("cam", F * 12), ("f", F), ("t", F),
                ("hour", F), ("minute", F), ("second", F), ("crack", F), ("crack_glow", F), ("iris", F),
                ("gear_spin", F), ("gear_drop", F), ("portal_mix", F), ("flash", F), ("texN", C.c_int)]


def sdf_texture(mask, scale):
    m = (mask > 127).astype(np.uint8)
    out = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
    inn = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    return ((out - inn) * scale).astype(np.float32)


def make_textures(N=2048):
    """Raised numerals + minute track (tex0) and engraved ring text (tex1), as signed distances."""
    k = N / 2.0                     # pixels per clock unit
    c = N / 2.0
    big = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(big)
    font = ImageFont.truetype(str(FONTS / "DejaVuSerif-Bold.ttf"), int(0.15 * k))
    for i, txt in enumerate(ROMAN):
        a = np.radians(i * 30)
        bb = font.getbbox(txt)
        gw, gh = bb[2] - bb[0], bb[3] - bb[1]
        g = Image.new("L", (gw + 20, gh + 20), 0)
        ImageDraw.Draw(g).text((10 - bb[0], 10 - bb[1]), txt, font=font, fill=255)
        g = g.rotate(-np.degrees(a), resample=Image.BICUBIC, expand=True)
        r = 0.755
        x, y = c + np.sin(a) * r * k, c - np.cos(a) * r * k
        big.paste(g, (int(x - g.size[0] / 2), int(y - g.size[1] / 2)), g)
    for m in range(60):
        a = np.radians(m * 6)
        five = m % 5 == 0
        r0, r1 = (0.885, 0.945) if five else (0.905, 0.94)
        wdt = 0.010 if five else 0.0045
        p0 = (c + np.sin(a) * r0 * k, c - np.cos(a) * r0 * k)
        p1 = (c + np.sin(a) * r1 * k, c - np.cos(a) * r1 * k)
        d.line([p0, p1], fill=255, width=max(1, int(wdt * k)))
        if five:
            rr = 0.012 * k
            px, py = c + np.sin(a) * 0.86 * k, c - np.cos(a) * 0.86 * k
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=255)
    tex0 = sdf_texture(np.asarray(big), 1.0 / k)
    # engraved text around the inner ring
    ring = Image.new("L", (N, N), 0)
    txt = "TEMPUS · OMNIA · FINIT · TEMPUS · OMNIA · FINIT · "
    f2 = ImageFont.truetype(str(FONTS / "DejaVuSerif-Bold.ttf"), int(0.045 * k))
    r = 0.60
    step = 2 * np.pi / len(txt)
    for i, ch in enumerate(txt):
        if ch == " ":
            continue
        a = i * step
        bb = f2.getbbox(ch)
        g = Image.new("L", (bb[2] - bb[0] + 10, bb[3] - bb[1] + 10), 0)
        ImageDraw.Draw(g).text((5 - bb[0], 5 - bb[1]), ch, font=f2, fill=255)
        g = g.rotate(-np.degrees(a), resample=Image.BICUBIC, expand=True)
        x, y = c + np.sin(a) * r * k, c - np.cos(a) * r * k
        ring.paste(g, (int(x - g.size[0] / 2), int(y - g.size[1] / 2)), g)
    tex1 = sdf_texture(np.asarray(ring), 1.0 / k)
    return np.ascontiguousarray(tex0), np.ascontiguousarray(tex1)


class Clock:
    DUR = 10.6
    MIDNIGHT = 5.0
    BELLS = (5.0, 6.05, 7.1)
    IRIS = (7.7, 9.9)

    def __init__(self, w=W, h=H, portal=None):
        self.w, self.h = w, h
        self.s = w / 1080
        self.lib = lib("clock")
        self.lib.render.argtypes = [C.POINTER(CP), C.c_void_p, C.c_void_p, C.c_void_p, C.c_void_p]
        self.tex0, self.tex1 = make_textures(2048)
        self.out = np.zeros((h, w, 3), np.float32)
        self.portal = portal       # callable(t_portal) -> uint8 frame
        rng = np.random.default_rng(8)
        n = 900
        self.dust = dict(p=np.c_[rng.uniform(-3, 3, n), rng.uniform(-5, 5, n), rng.uniform(-2, 3, n)],
                         v=rng.normal(0, 0.03, (n, 3)) + [0, 0.05, 0], b=rng.uniform(0.2, 1, n))

    def time_of_day(self, t):
        """Seconds tick from 11:59:55 to midnight, each tick a quick snap with a little bounce."""
        sec_f = 55 + t
        whole = np.floor(sec_f)
        frac = sec_f - whole
        snap = smooth(frac / 0.09) if frac < 0.09 else 1.0
        bounce = 0.06 * np.exp(-(frac - 0.09) * 30) * np.sin((frac - 0.09) * 60) if frac >= 0.09 else 0
        sec = min(60.0, whole - 1 + snap + bounce)
        if t >= self.MIDNIGHT:
            sec = 60.0
        minute = 59 + sec / 60
        hour = 11 + minute / 60
        return (hour % 12) / 12 * 2 * np.pi, (minute % 60) / 60 * 2 * np.pi, (sec % 60) / 60 * 2 * np.pi

    def camera(self, t):
        i0, i1 = self.IRIS
        push = seg(t, 0, self.MIDNIGHT)
        dist = 6.3 - 1.1 * push
        ty = 0.05 + 0.25 * push
        orbit = -0.16 + 0.10 * push
        through = seg(t, i0 + 0.5, self.DUR)
        dist = dist * (1 - through) + 0.25 * through
        ty = ty * (1 - through)
        orbit = orbit * (1 - through)
        pos = np.array([np.sin(orbit) * dist, ty + 0.1 + np.sin(orbit * 0.5) * 0.2, np.cos(orbit) * dist])
        tgt = np.array([0.0, ty, 0.0])
        shake = 0
        for b in self.BELLS:
            if t > b:
                shake += np.exp(-(t - b) * 5) * 0.025
        pos = pos + np.array([np.sin(t * 71) * shake, np.sin(t * 53 + 2) * shake, 0])
        pos, r, u, f = look_at(pos, tgt, roll=0.03 * np.sin(t * 0.4))
        return pos, r, u, f, 2150.0 * self.s

    def state(self, t):
        crack, glow = 0.0, 0.0
        for k, b in enumerate(self.BELLS):
            if t > b:
                crack = 0.16 * (k + 1) * smooth((t - b) / 0.35) + 0.16 * k * (1 - smooth((t - b) / 0.35))
                glow = max(glow, 0.55 + 0.9 * np.exp(-(t - b) / 0.4))
        i0, i1 = self.IRIS
        iris = smooth((t - i0) / (i1 - i0)) ** 1.3 if t > i0 else 0.0
        return crack, glow, iris

    def frame(self, t):
        cam = self.camera(t)
        pos, r, u, f, fl = cam
        p = CP()
        p.W, p.H = self.w, self.h
        p.cam = (F * 12)(*np.r_[r, u, f, pos].astype(float))
        p.f, p.t = fl, t
        p.hour, p.minute, p.second = self.time_of_day(t)
        crack, glow, iris = self.state(t)
        p.crack, p.crack_glow, p.iris = crack, glow, iris
        p.gear_spin = t * 0.25 + iris * 3.0
        p.gear_drop = iris * 1.8
        pm = seg(t, self.IRIS[0] - 0.2, self.IRIS[0] + 1.0)
        p.portal_mix = pm
        p.flash = max(0.0, 1 - t / 1.2) ** 2
        p.texN = self.tex0.shape[0]
        portal = None
        if pm > 0 and self.portal is not None:
            portal = np.ascontiguousarray(self.portal(t - self.DUR))
        self.lib.render(C.byref(p), self.tex0.ctypes.data, self.tex1.ctypes.data,
                        portal.ctypes.data if portal is not None else None, self.out.ctypes.data)
        img = self.out.copy()
        # floating embers in front of the clock
        img += self._dust(t, cam)
        img = bloom_lin(img, thresh=0.8, strength=0.6)
        out = to8(img, 1.0)
        out = chroma(out, 1.2)
        out = vignette(out, 0.4)
        # the impact's white light fades as the scene begins
        wf = (1 - seg(t, 0.0, 1.1))
        if wf > 0:
            out = (out.astype(np.float32) * (1 - wf) + 255 * wf).astype(np.uint8)
        return grain(out, t, 4.0)

    def _dust(self, t, cam):
        pos, r, u, f, fl = cam
        d = self.dust
        P = d["p"] + d["v"] * t
        q = P - pos
        z = q @ f
        ok = z > 0.3
        x = self.w / 2 + fl * (q @ r) / np.where(ok, z, 1)
        y = self.h / 2 - fl * (q @ u) / np.where(ok, z, 1)
        layer = np.zeros((self.h, self.w), np.float32)
        xi, yi = x.astype(int), y.astype(int)
        m = ok & (xi >= 0) & (xi < self.w) & (yi >= 0) & (yi < self.h)
        np.add.at(layer, (yi[m], xi[m]), (d["b"][m] * (0.6 + 0.4 * np.sin(t * 3 + d["b"][m] * 20))) * 2.5 / np.maximum(z[m], 1) * 3)
        layer = cv2.GaussianBlur(layer, (0, 0), 1.3 * self.s)
        red = seg(t, self.MIDNIGHT, self.MIDNIGHT + 1)
        col = np.array([1.0, 0.55 - 0.35 * red, 0.22 - 0.15 * red])
        return layer[..., None] * col
