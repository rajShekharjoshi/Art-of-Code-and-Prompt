"""City Snowfall: snow falling over a city at night. Loops seamlessly.

  python snowfall.py --export city_snowfall.mp4     render the Reel (1080 x 1920, 15 s)
  python snowfall.py --still snowfall.png           one frame as an image
"""
import argparse
import time

import cv2
import numpy as np

W, H, FPS, DUR = 1080, 1920, 30, 15.0
GROUND = 1640                                   # street level


def smooth(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


class City:
    def __init__(self, seed=21):
        rng = np.random.default_rng(seed)
        self.rng = rng
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        # sky: deep winter blue, glowing violet-amber near the city
        t = yy / H
        sky = np.stack([18 + 40 * t ** 2, 24 + 30 * t ** 2, 52 + 40 * t], -1)
        glow = np.exp(-((yy - 1250) / 420) ** 2)[..., None] * np.array([70, 48, 55])
        sky += glow
        # a hazy moon behind the snow clouds
        rm = np.hypot(xx - 790, yy - 360)
        sky += (np.exp(-(rm / 70) ** 4) * 120 + np.exp(-(rm / 260) ** 2) * 35)[..., None] * np.array([0.9, 0.95, 1.0])
        self.bg = sky
        self.windows = []                       # (layer, x, y, w, h, colour, flicker phase)
        self.lamps = []
        far = self._skyline(rng, base=1330, hmin=180, hmax=520, wmin=60, wmax=140, col=(30, 32, 58), layer=0, win_p=0.10)
        mid = self._skyline(rng, base=1480, hmin=220, hmax=700, wmin=90, wmax=190, col=(20, 21, 38), layer=1, win_p=0.22)
        near = self._skyline(rng, base=GROUND, hmin=300, hmax=880, wmin=140, wmax=270, col=(11, 11, 20), layer=2, win_p=0.30)
        self.layers = [far, mid, near]
        # street and lamps
        street = np.zeros((H, W, 3), np.float32); street[GROUND:] = (24, 24, 34)
        self.street = street
        for x in (150, 540, 930):
            self.lamps.append((x, GROUND - 260))
        # snow: three depths; every flake travels an exact whole number of screen heights per loop
        self.snow = []
        for n, size, loops, bright, blur, drift in ((1700, 1.2, 2, 0.55, 0, 14), (700, 2.4, 3, 0.85, 0, 22), (55, 7.5, 5, 0.6, 5, 40)):
            self.snow.append(dict(x=rng.uniform(0, W, n), y=rng.uniform(0, H, n), r=size * rng.uniform(0.7, 1.3, n),
                                  loops=loops, b=bright * rng.uniform(0.6, 1.0, n), ph=rng.uniform(0, 2 * np.pi, n),
                                  sw=rng.uniform(0.5, 1.0, n) * drift, blur=blur, k=rng.integers(1, 4, n)))

    def _skyline(self, rng, base, hmin, hmax, wmin, wmax, col, layer, win_p):
        img = np.zeros((H, W, 4), np.float32)
        x = -rng.uniform(0, wmin)
        while x < W:
            w = rng.uniform(wmin, wmax); h = rng.uniform(hmin, hmax)
            x0, x1, y0 = int(x), int(x + w), int(base - h)
            img[y0:base, max(0, x0):min(W, x1), :3] = col
            img[y0:base, max(0, x0):min(W, x1), 3] = 1
            # roof details: a step, an antenna or a water tank
            r = rng.random()
            if r < 0.3:
                sx0 = int(x0 + w * 0.25); sx1 = int(x0 + w * 0.7); sy = int(y0 - rng.uniform(20, 60))
                img[sy:y0, max(0, sx0):min(W, sx1), :3] = col; img[sy:y0, max(0, sx0):min(W, sx1), 3] = 1
                y_roofs = [(sx0, sx1, sy), (x0, sx0, y0), (sx1, x1, y0)]
            elif r < 0.55:
                ax = int(x0 + w * rng.uniform(0.3, 0.7))
                img[int(y0 - rng.uniform(40, 110)):y0, max(0, ax - 1):min(W, ax + 2), :3] = col
                img[int(y0 - rng.uniform(40, 110)):y0, max(0, ax - 1):min(W, ax + 2), 3] = 1
                y_roofs = [(x0, x1, y0)]
            else:
                y_roofs = [(x0, x1, y0)]
            # snow on the roofs
            for rx0, rx1, ry in y_roofs:
                th = 3 + layer * 2
                a0, a1 = min(max(0, rx0), W), min(max(0, rx1), W)        # a negative end would wrap round the frame
                if a1 > a0:
                    img[ry - th:ry + 1, a0:a1, :3] = (200 + 20 * layer, 210 + 20 * layer, 235)
                    img[ry - th:ry + 1, a0:a1, 3] = 1
            # lit windows in a grid
            ww, wh = 6 + layer * 4, 9 + layer * 5
            gx, gy = ww + 6 + layer * 3, wh + 9 + layer * 4
            for wy in range(int(y0 + 18), base - 20, gy):
                for wx in range(int(x0 + 10), int(x1 - ww - 6), gx):
                    if 0 <= wx < W - ww and rng.random() < win_p:
                        warm = rng.random()
                        c = np.array([255, 200, 120]) if warm < 0.75 else np.array([200, 225, 255])
                        self.windows.append((layer, wx, wy, ww, wh, c * rng.uniform(0.55, 1.0), rng.uniform(0, 6.28), rng.random() < 0.06))
            x += w + rng.uniform(-10, 18)
        return img

    def frame(self, t):
        img = self.bg.copy()
        u = (t % DUR) / DUR                                     # loop phase 0..1
        haze_cols = [np.array([60, 58, 90]), np.array([45, 44, 70]), None]
        for li, layer in enumerate(self.layers):
            a = layer[..., 3:4]
            img = img * (1 - a) + layer[..., :3] * a
            # windows of this layer
            for (lay, x, y, w, h, c, ph, flick) in self.windows:
                if lay != li:
                    continue
                f = 1.0
                if flick:                                       # a few windows switch on and off (looping)
                    f = 1.0 if np.sin(2 * np.pi * 3 * u + ph) > -0.2 else 0.15
                img[y:y + h, x:x + w] = c * f
            # fog between layers
            if haze_cols[li] is not None:
                yy = np.arange(H)[:, None, None]
                band = np.exp(-((yy - (1330 if li == 0 else 1480)) / 160.0) ** 2) * 0.35
                img = img * (1 - band) + haze_cols[li] * band
        # soft glow from all the windows
        glow = cv2.GaussianBlur(cv2.resize(np.clip(img - 90, 0, 255), (W // 4, H // 4)), (0, 0), 6)
        img += cv2.resize(glow, (W, H)) * 0.6
        # the street with snow on it, and the lamps
        img[GROUND:] = self.street[GROUND:] + np.linspace(40, 10, H - GROUND)[:, None, None] * np.array([1.0, 1.0, 1.15])
        light = np.zeros((H, W), np.float32)
        for lx, ly in self.lamps:
            cv2.line(img, (lx, GROUND), (lx, ly), (14, 14, 22), 7)
            cv2.line(img, (lx, ly), (lx + 28, ly - 8), (14, 14, 22), 5)
            cv2.circle(img, (lx + 30, ly - 4), 9, (255, 225, 170), -1, cv2.LINE_AA)
            # light cone down to the street
            cone = np.array([[lx + 30, ly], [lx - 120, GROUND + 60], [lx + 180, GROUND + 60]], np.int32)
            cv2.fillPoly(light, [cone], 1.0)
            cv2.ellipse(light, (lx + 30, GROUND + 20), (170, 26), 0, 0, 360, 1.4, -1)
        light = cv2.GaussianBlur(light, (0, 0), 28)
        img += light[..., None] * np.array([95, 75, 40])
        lamp_glow = np.zeros((H, W), np.float32)
        for lx, ly in self.lamps:
            cv2.circle(lamp_glow, (lx + 30, ly - 4), 40, 1.0, -1)
        img += cv2.GaussianBlur(lamp_glow, (0, 0), 30)[..., None] * np.array([150, 120, 70])
        # snow, three depths
        for s in self.snow:
            layer = np.zeros((H, W), np.float32)
            y = (s["y"] + u * s["loops"] * H) % H
            x = (s["x"] + s["sw"] * np.sin(2 * np.pi * s["k"] * u + s["ph"])) % W
            for xi, yi, r, b in zip(x, y, s["r"], s["b"]):
                cv2.circle(layer, (int(xi), int(yi)), max(1, int(round(r))), float(b), -1, cv2.LINE_AA)
            if s["blur"]:
                layer = cv2.GaussianBlur(layer, (0, 0), s["blur"])
                layer *= 3.0
            # flakes passing through the lamp light glow warmer
            col = np.array([235, 240, 255])[None, None] * (1 - light[..., None] * 0.3) + np.array([255, 220, 160]) * light[..., None] * 0.3
            img = img + layer[..., None] * col * (1 + light[..., None] * 1.2)
        # gentle vignette
        yy, xx = np.ogrid[0:H, 0:W]
        v = 1 - 0.35 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2
        return np.clip(img * v[..., None], 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(description="City Snowfall")
    ap.add_argument("--export", metavar="FILE.mp4")
    ap.add_argument("--still", metavar="FILE.png")
    a = ap.parse_args()
    city = City()
    if a.still:
        cv2.imwrite(a.still, city.frame(4.0)[:, :, ::-1]); print("saved", a.still)
    if a.export:
        from recorder import Recorder
        rec, t0 = Recorder(a.export, W, H, FPS), time.time()
        try:
            for f in range(int(DUR * FPS)):
                rec.write(city.frame(f / FPS))
                if f % FPS == 0:
                    print(f"\r  rendering {f / FPS:4.1f}s / {DUR:.0f}s", end="", flush=True)
        finally:
            rec.close()
        print(f"\r  done in {time.time() - t0:.0f}s -> {a.export}          ")


if __name__ == "__main__":
    main()
