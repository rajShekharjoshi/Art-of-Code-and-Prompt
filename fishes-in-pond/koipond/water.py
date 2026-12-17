"""Water: caustic light on the floor, refraction, ripple rings, and what floats on top
(lily pads, a water-lily flower, petals, sky reflection, glints).
Everything moves with whole-number frequencies of the loop period, so frame 0 == frame T."""
import cv2
import numpy as np

TAU = 2 * np.pi
_f = np.float32


class Water:
    def __init__(self, cfg, rng):
        self.cfg = cfg
        W, H, T = cfg.width, cfg.height, cfg.period
        self.W, self.H, self.T = W, H, T
        self.k = W / 1080
        # half-resolution grids for caustics and refraction
        self.hw, self.hh = W // 2, H // 2
        y, x = np.mgrid[0:self.hh, 0:self.hw].astype(_f)
        self.cx, self.cy = x * 2 / (70 * self.k), y * 2 / (70 * self.k)
        self.hx, self.hy = x * 2, y * 2
        self.gx, self.gy = np.meshgrid(np.arange(W, dtype=_f), np.arange(H, dtype=_f))
        self.ang = np.array([0.15, 2.2, 4.25]) + rng.uniform(-0.2, 0.2, 3)
        # ripple rings: (x, y, start time); repeated every period
        self.rings = [(rng.uniform(0.15, 0.85) * W, rng.uniform(0.15, 0.85) * H, rng.uniform(0, T)) for _ in range(5)]
        # lily pads
        self.pads = []
        for cx, cy, r in ((0.10, 0.12, 150), (0.88, 0.30, 120), (0.06, 0.70, 135), (0.92, 0.86, 165), (0.80, 0.05, 95)):
            self.pads.append(dict(c=np.array([cx * W, cy * H]), r=r * self.k, rot=rng.uniform(0, TAU),
                                  notch=rng.uniform(0.25, 0.4), ph=rng.uniform(0, TAU)))
        self.flower_pad = 3
        # petals drifting on small closed loops
        n = 34
        self.pet = dict(c=np.stack([rng.uniform(0, W, n), rng.uniform(0, H, n)], 1), r=rng.uniform(40, 160, n) * self.k,
                        ph=rng.uniform(0, TAU, n), dirn=rng.choice([-1, 1], n), size=rng.uniform(9, 15, n) * self.k,
                        rot=rng.uniform(0, TAU, n), col=rng.uniform(0, 1, n))
        self.glint = np.stack([rng.uniform(0, W, 220), rng.uniform(0, H, 220)], 1)
        self.glint_ph = rng.uniform(0, TAU, 220)
        self.glint_n = rng.integers(1, 4, 220)

    def w(self, t):
        return TAU * (t % self.T) / self.T

    # ------------------------------------------------------------ light
    def caustics(self, t):
        """Bright net of focused light, 0..1, full resolution."""
        w = self.w(t)
        X = self.cx + 0.45 * np.sin(self.cy * 1.3 + 2 * w) + 0.25 * np.sin(self.cy * 2.7 - 3 * w)
        Y = self.cy + 0.45 * np.sin(self.cx * 1.1 - 3 * w) + 0.25 * np.sin(self.cx * 2.3 + 2 * w)
        h = np.zeros_like(X)
        for a, n in zip(self.ang, (1, -2, 3)):
            h += np.sin(X * np.cos(a) + Y * np.sin(a) + n * w)
        c1 = np.exp(-(h ** 2) * 7.0)
        X2, Y2 = X * 1.9 + 3.1, Y * 1.9 + 1.7
        h2 = np.zeros_like(X)
        for a, n in zip(self.ang + 0.9, (-2, 3, 1)):
            h2 += np.sin(X2 * np.cos(a) + Y2 * np.sin(a) + n * w)
        c2 = np.exp(-(h2 ** 2) * 7.0)
        c = np.clip(0.65 * c1 + 0.45 * c2, 0, 1.2).astype(_f)
        return cv2.resize(cv2.GaussianBlur(c, (0, 0), 0.8), (self.W, self.H), interpolation=cv2.INTER_LINEAR)

    def _ring_fields(self, t):
        """Radial displacement and highlight from active ripple rings (half resolution)."""
        x, y = self.hx, self.hy
        dx = np.zeros_like(x); dy = np.zeros_like(x); light = np.zeros_like(x)
        speed = 150 * self.k
        for rx, ry, t0 in self.rings:
            for wrap in (0, -self.T):
                age = (t % self.T) - t0 - wrap
                if not 0 < age < 3.2:
                    continue
                r = np.hypot(x - rx, y - ry) + 1e-3
                front = np.exp(-((r - age * speed) / (55 * self.k)) ** 2)
                wave = np.sin(r * 0.11 / self.k - age * 14) * front * np.exp(-age * 0.9)
                dx += wave * (x - rx) / r * 6 * self.k
                dy += wave * (y - ry) / r * 6 * self.k
                light += np.maximum(wave, 0) * 0.5
        return dx, dy, light

    def refract(self, img, t):
        """Bend the underwater picture with small moving waves and the ripple rings."""
        w = self.w(t)
        x, y = self.hx, self.hy
        a = 2.4 * self.k
        dx = a * (np.sin(y * 0.021 / self.k + 2 * w) + 0.6 * np.sin((x + y) * 0.013 / self.k - 3 * w))
        dy = a * (np.sin(x * 0.019 / self.k - 2 * w) + 0.6 * np.sin((x - y) * 0.015 / self.k + w))
        rdx, rdy, light = self._ring_fields(t)
        dx, dy = dx + rdx, dy + rdy
        DX = cv2.resize(dx.astype(_f), (self.W, self.H)); DY = cv2.resize(dy.astype(_f), (self.W, self.H))
        out = cv2.remap(img, self.gx + DX, self.gy + DY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        out += cv2.resize(light.astype(_f), (self.W, self.H))[..., None] * 60
        return out

    # ------------------------------------------------------------ floating things
    def _pad_poly(self, p, t):
        w = self.w(t)
        rot = p["rot"] + 0.05 * np.sin(w + p["ph"])
        c = p["c"] + 6 * self.k * np.array([np.sin(w + p["ph"]), np.cos(2 * w + p["ph"])])
        a = np.linspace(p["notch"] / 2, TAU - p["notch"] / 2, 90) + rot
        rr = p["r"] * (1 + 0.025 * np.sin(a * 7 + p["ph"]))
        pts = np.vstack([c[None], c + np.stack([np.cos(a), np.sin(a)], 1) * rr[:, None]])
        return pts, c, rot

    def pad_shadows(self, shade, t, off):
        for p in self.pads:
            pts, _, _ = self._pad_poly(p, t)
            q = np.round((pts + off) * 4).astype(np.int32)
            cv2.fillPoly(shade, [q], 0.55, cv2.LINE_AA, shift=2)

    def petal_shadows(self, shade, t, off):
        for P in self._petals(t):
            cv2.fillPoly(shade, [np.round((P[0] + off) * 4).astype(np.int32)], 0.35, cv2.LINE_AA, shift=2)

    def _petals(self, t):
        w = self.w(t)
        pe = self.pet
        out = []
        for i in range(len(pe["r"])):
            ang = pe["ph"][i] + pe["dirn"][i] * w
            c = pe["c"][i] + pe["r"][i] * np.array([np.cos(ang), np.sin(ang)])
            rot = pe["rot"][i] + pe["dirn"][i] * w * 2
            a = np.linspace(0, TAU, 24)
            rr = pe["size"][i] * (0.75 + 0.25 * np.cos(a)) * (1 - 0.3 * np.exp(-((a - np.pi) / 0.25) ** 2))  # notch
            pts = c + np.stack([np.cos(a + rot) * rr * 1.0, np.sin(a + rot) * rr * 0.62], 1) @ np.eye(2)
            col = np.array((250, 214, 226)) * (1 - pe["col"][i] * 0.12) + np.array((0, -20, -10)) * pe["col"][i]
            out.append((pts, col))
        return out

    def _sprite(self, p, flower, rng):
        """A lily pad (and maybe its flower) painted once as an RGBA sprite."""
        r = p["r"]
        S = int(r * 2.4) | 1
        c = np.array([S / 2, S / 2])
        lay = np.zeros((S, S, 3), _f); al = np.zeros((S, S), _f)
        yy, xx = np.mgrid[0:S, 0:S].astype(_f)
        d = np.hypot(xx - c[0], yy - c[1]) / r
        ang = np.arctan2(yy - c[1], xx - c[0])
        a = np.linspace(p["notch"] / 2, TAU - p["notch"] / 2, 120)
        rr = r * (1 + 0.025 * np.sin(a * 7 + p["ph"]))
        poly = np.vstack([c[None], c + np.stack([np.cos(a), np.sin(a)], 1) * rr[:, None]])
        m = np.zeros((S, S), _f)
        cv2.fillPoly(m, [np.round(poly * 4).astype(np.int32)], 1.0, cv2.LINE_AA, shift=2)
        noise = cv2.GaussianBlur(rng.random((S, S)).astype(_f), (0, 0), r * 0.06)
        noise = (noise - noise.mean()) / (noise.std() + 1e-6)
        veins = np.exp(-(np.sin(ang * 11) / 0.06) ** 2) * (d < 0.93) * (d > 0.1) * 0.5
        base = np.array((62, 104, 50), _f) * (1.08 - 0.30 * d[..., None] ** 2) * (1 + 0.06 * noise[..., None])
        base += np.array((24, 30, 8), _f) * veins[..., None]
        sheen = np.clip(1 - np.hypot(xx - (c[0] - r * 0.3), yy - (c[1] - r * 0.35)) / (r * 0.8), 0, 1) ** 2
        base += np.array((46, 52, 44), _f) * sheen[..., None]
        rim = np.clip((d - 0.90) / 0.1, 0, 1)
        base = base * (1 - 0.35 * rim[..., None]) + np.array((120, 70, 50), _f) * 0.35 * rim[..., None]   # reddish waxy rim
        lay, al = base * m[..., None], m
        if flower:
            def put(poly, col, a=1.0):
                nonlocal lay, al
                mm = np.zeros((S, S), _f)
                cv2.fillPoly(mm, [np.round(poly * 4).astype(np.int32)], 1.0, cv2.LINE_AA, shift=2)
                mm *= a
                lay = lay * (1 - mm[..., None]) + np.asarray(col, _f) * mm[..., None]
                al = al + mm * (1 - al)
            self._flower(put, c + np.array([0.12, -0.08]) * r, r * 0.58, 0.0)
        return np.dstack([lay, al]).astype(_f), c

    def _ensure_sprites(self):
        if getattr(self, "_sprites", None) is None:
            rng = np.random.default_rng(99)
            self._sprites = [self._sprite(p, i == self.flower_pad, rng) for i, p in enumerate(self.pads)]

    def _blit(self, img, rgba, centre_sprite, centre, rot):
        """Rotate the sprite about its centre and place it at `centre` (sub-pixel), compositing over img."""
        S = rgba.shape[0]
        H, W = img.shape[:2]
        x0, y0 = int(centre[0] - S / 2) - 2, int(centre[1] - S / 2) - 2
        x1, y1 = x0 + S + 4, y0 + S + 4
        M = cv2.getRotationMatrix2D((float(centre_sprite[0]), float(centre_sprite[1])), -np.degrees(rot), 1.0)
        M[0, 2] += centre[0] - centre_sprite[0] - x0
        M[1, 2] += centre[1] - centre_sprite[1] - y0
        warped = cv2.warpAffine(rgba, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if cx1 <= cx0 or cy1 <= cy0:
            return
        wv = warped[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
        a = wv[..., 3:4]
        img[cy0:cy1, cx0:cx1] = img[cy0:cy1, cx0:cx1] * (1 - a) + wv[..., :3] * a

    def surface(self, img, t):
        """Lily pads, a flower, petals and the sky's reflection, drawn over the water."""
        self._ensure_sprites()
        H, W = self.H, self.W
        w = self.w(t)
        cover = np.zeros((H, W), _f)
        for p, (spr, cs) in zip(self.pads, self._sprites):
            rot = p["rot"] + 0.05 * np.sin(w + p["ph"])
            c = p["c"] + 6 * self.k * np.array([np.sin(w + p["ph"]), np.cos(2 * w + p["ph"])])
            self._blit(img, spr, cs, c, rot)
            cv2.circle(cover, (int(c[0]), int(c[1])), int(p["r"]), 1.0, -1)
        for poly, col in self._petals(t):
            x0, y0 = int(poly[:, 0].min()) - 2, int(poly[:, 1].min()) - 2
            x1, y1 = int(poly[:, 0].max()) + 3, int(poly[:, 1].max()) + 3
            if x1 <= 0 or y1 <= 0 or x0 >= W or y0 >= H:
                continue
            m = np.zeros((y1 - y0, x1 - x0), _f)
            cv2.fillPoly(m, [np.round((poly - [x0, y0]) * 4).astype(np.int32)], 0.95, cv2.LINE_AA, shift=2)
            cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
            mm = m[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0][..., None]
            img[cy0:cy1, cx0:cx1] = img[cy0:cy1, cx0:cx1] * (1 - mm) + np.asarray(col, _f) * mm
        # reflection of a bright sky: a soft band drifting across (quarter resolution), plus glints
        if getattr(self, "_q", None) is None:
            qy, qx = np.mgrid[0:H // 4, 0:W // 4].astype(_f)
            self._q = (qx * 4 * 0.6 + qy * 4 * 0.35) / W
        band = np.exp(-((self._q - 0.55 - 0.25 * np.sin(w)) / 0.22) ** 2).astype(_f)
        band = cv2.resize(band, (W, H))
        img += band[..., None] * np.array((24, 28, 32), _f) * (1 - cover[..., None])
        gl = np.clip(np.sin(self.glint_n * w * 3 + self.glint_ph), 0, 1) ** 12
        for (gx, gy), g in zip(self.glint, gl):
            if g > 0.05:
                cv2.circle(img, (int(gx), int(gy)), max(1, int(2 * self.k)), (255 * g, 255 * g, 255 * g), -1, cv2.LINE_AA)
        return img

    def _flower(self, put, c, r, t):
        for layer_i, (n, ln, col) in enumerate(((12, 1.0, (238, 168, 196)), (10, 0.78, (246, 190, 212)), (8, 0.55, (252, 220, 232)))):
            for k in range(n):
                a = TAU * k / n + layer_i * 0.3
                d = np.array([np.cos(a), np.sin(a)])
                q = np.array([-d[1], d[0]])
                pts = np.array([c + d * r * ln * u + q * r * 0.17 * ln * np.sin(np.pi * u) * s
                                for s in (1, -1) for u in (np.linspace(0, 1, 9) if s == 1 else np.linspace(1, 0, 9))])
                shade = 0.85 + 0.15 * np.cos(a - 2.3)
                put(pts, np.array(col, _f) * shade, 0.96)
        a = np.linspace(0, TAU, 20)
        put(c + np.stack([np.cos(a), np.sin(a)], 1) * r * 0.16, np.array((250, 205, 60), _f))
