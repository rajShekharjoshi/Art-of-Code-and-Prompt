"""Flowers made of letters.

Every plant is a cloud of points; every point carries ONE character:
  petals spell the flower's own name (r-o-s-e-r-o-s-e ...),
  stems are written with a sentence that climbs from the soil to the bloom,
  leaves are slashes, flower centres are @ # % o.

Point fields:  pos (N,3)  char (N) uint8  col (N,3)  rad (N) world radius
               h (N) height fraction 0..1 inside its plant (for growth + wind)
               bloom (N) bool, centre (N,3) the bloom centre (petals open around it)
               plant (N) plant index
"""
import numpy as np

TAU = 2 * np.pi
GREEN = np.array([70, 180, 90.0])
LEAF = np.array([60, 150, 75.0])


def codes(s):
    return np.frombuffer(s.encode("ascii"), np.uint8)


def spell(word, n, offset=0, u=None):
    """n characters of `word` repeated; if u (0..1) is given, letters follow u (reading along a petal)."""
    w = codes(word)
    if u is None:
        return w[(np.arange(n) + offset) % len(w)]
    return w[(np.floor(u * len(w) * 1.0).astype(int) + offset) % len(w)]


def rot_to(normal):
    """Rotation matrix taking +z to `normal`."""
    n = normal / np.linalg.norm(normal)
    z = np.array([0, 0, 1.0])
    v = np.cross(z, n)
    c = float(z @ n)
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3) if c > 0 else np.diag([1, -1, -1.0])
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))


class Garden:
    def __init__(self, rng, stem_text):
        self.rng = rng
        self.stem_text = stem_text
        self.buf = {k: [] for k in ("pos", "char", "col", "rad", "h", "bloom", "centre", "plant")}
        self.plants = []                         # (base xyz, height)
        self.counts = {}

    # ------------------------------------------------------------ plumbing
    def _plant(self, base, height, kind):
        self.plants.append((np.asarray(base, float), height))
        self.counts[kind] = self.counts.get(kind, 0) + 1
        return len(self.plants) - 1

    def _add(self, pid, pos, char, col, rad, h, bloom=False, centre=None):
        n = len(pos)
        B = self.buf
        B["pos"].append(np.asarray(pos, float))
        B["char"].append(np.broadcast_to(np.asarray(char, np.uint8), (n,)).copy())
        c = np.broadcast_to(np.asarray(col, float), (n, 3)) + self.rng.normal(0, 10, (n, 3))
        B["col"].append(np.clip(c, 0, 255))
        B["rad"].append(np.broadcast_to(np.asarray(rad, float), (n,)).copy())
        B["h"].append(np.broadcast_to(np.asarray(h, float), (n,)).copy())
        B["bloom"].append(np.full(n, bloom))
        B["centre"].append(np.broadcast_to(np.asarray(centre if centre is not None else [0, 0, 0], float), (n, 3)).copy())
        B["plant"].append(np.full(n, pid))

    def scale(self, k):
        """Make every plant k times bigger around its own base (grass excluded)."""
        for i in range(len(self.buf["pos"])):
            pid = self.buf["plant"][i][0]
            base, hgt = self.plants[pid]
            if hgt <= 0.1 and pid == len(self.plants) - 1:          # grass
                continue
            self.buf["pos"][i] = base + (self.buf["pos"][i] - base) * k
            self.buf["centre"][i] = base + (self.buf["centre"][i] - base) * k
            self.buf["rad"][i] = self.buf["rad"][i] * k
        self.plants = [(b, h * k) for b, h in self.plants]

    def arrays(self):
        out = {k: np.concatenate(v) for k, v in self.buf.items()}
        out["plants"] = self.plants
        return out

    def stem(self, pid, base, top, n=None, bend=(0.0, 0.0), col=GREEN, rad=0.010):
        r = self.rng
        base, top = np.asarray(base, float), np.asarray(top, float)
        n = n or max(8, int(np.hypot(*(top - base)[[0, 2]]) * 0 + (top[1] - base[1]) * 160))
        s = np.sort(r.random(n))
        pos = base + np.outer(s, top - base)
        pos[:, 0] += bend[0] * s * (1 - s) * 4
        pos[:, 2] += bend[1] * s * (1 - s) * 4
        off = int(r.integers(0, 200))
        txt = codes(self.stem_text)
        char = txt[(np.floor(s * (top[1] - base[1]) / 0.03).astype(int) + off) % len(txt)]   # reads upward
        char = np.where(char == 32, codes("|")[0], char)
        self._add(pid, pos, char, col, rad, s * 0.8)

    def leaf(self, pid, at, angle, length, h, col=LEAF):
        r = self.rng
        n = int(60 * length / 0.12) + 10
        u = r.random(n)
        v = r.uniform(-1, 1, n)
        w = np.sin(np.pi * u) * 0.25 * length
        d = np.array([np.cos(angle), 0.0, np.sin(angle)])
        side = np.array([-np.sin(angle), 0.0, np.cos(angle)])
        pos = np.asarray(at) + np.outer(u * length, d) + np.outer(v * w, side)
        pos[:, 1] += 0.5 * length * u - 0.6 * length * u * u            # arches up, then droops
        slope = 0.5 - 1.2 * u
        char = np.where(slope > 0.15, codes("/")[0], np.where(slope < -0.15, codes("\\")[0], codes("~")[0]))
        if np.cos(angle) < 0:
            char = np.where(char == codes("/")[0], codes("\\")[0], np.where(char == codes("\\")[0], codes("/")[0], char))
        self._add(pid, pos, char, col, 0.010, h)

    # ------------------------------------------------------------ flowers
    def tulip(self, base, col):
        r = self.rng
        hgt = r.uniform(0.32, 0.46)
        pid = self._plant(base, hgt, "tulip")
        top = np.asarray(base) + [r.normal(0, 0.02), hgt, r.normal(0, 0.02)]
        self.stem(pid, base, top, bend=(r.normal(0, 0.03), r.normal(0, 0.03)))
        self.leaf(pid, np.asarray(base) + [0, 0.05, 0], r.uniform(0, TAU), 0.14, 0.2)
        n = 260
        k = r.integers(0, 6, n)
        u = r.random(n); v = r.uniform(-1, 1, n)
        a = k * TAU / 6 + v * 0.42
        rad = 0.022 + 0.022 * np.sin(np.pi * np.clip(u * 0.85 + 0.1, 0, 1))
        pos = top + np.stack([rad * np.cos(a), u * 0.075, rad * np.sin(a)], 1)
        self._add(pid, pos, spell("tulip", n, u=u), col, 0.009, 0.8 + 0.2 * u, True, top)

    def rose(self, base, col):
        r = self.rng
        hgt = r.uniform(0.45, 0.68)
        pid = self._plant(base, hgt, "rose")
        top = np.asarray(base) + [r.normal(0, 0.04), hgt, r.normal(0, 0.04)]
        self.stem(pid, base, top, bend=(r.normal(0, 0.05), r.normal(0, 0.05)), col=(55, 150, 70))
        for i in range(3):
            self.leaf(pid, np.asarray(base) + [0, hgt * (0.3 + 0.2 * i), 0], r.uniform(0, TAU), 0.10, 0.4 + 0.15 * i)
        n = 420
        t = np.sort(r.random(n))
        ang = t * 7 * TAU + r.normal(0, 0.15, n)                       # spiral of petals
        rad = 0.008 + 0.062 * t ** 0.8
        y = 0.045 * (1 - t) ** 0.6 + 0.02 * np.sin(ang * 2.5) * t
        pos = top + np.stack([rad * np.cos(ang), y, rad * np.sin(ang)], 1)
        shade = (0.65 + 0.35 * t)[:, None]
        self._add(pid, pos, spell("rose", n, u=(t * 9) % 1), np.asarray(col) * shade, 0.010, 0.8 + 0.2 * t, True, top)

    def sunflower(self, base, face):
        r = self.rng
        hgt = r.uniform(1.15, 1.65)
        pid = self._plant(base, hgt, "sunflower")
        top = np.asarray(base) + [r.normal(0, 0.06), hgt, r.normal(0, 0.06)]
        self.stem(pid, base, top, bend=(r.normal(0, 0.08), r.normal(0, 0.08)), col=(70, 160, 60), rad=0.014)
        for i in range(5):
            self.leaf(pid, np.asarray(base) + [0, hgt * (0.2 + 0.13 * i), 0], r.uniform(0, TAU), 0.2, 0.3 + 0.1 * i)
        R = rot_to(np.asarray(face, float))
        # seed disc
        n = 700
        rr = np.sqrt(r.random(n)) * 0.10
        a = r.uniform(0, TAU, n)
        loc = np.stack([rr * np.cos(a), rr * np.sin(a), 0.01 * (1 - rr / 0.1)], 1)
        ch = np.where(rr < 0.035, codes("@")[0], np.where(rr < 0.07, codes("#")[0], codes("%")[0]))
        self._add(pid, top + loc @ R.T, ch, (125, 72, 22), 0.010, 1.0, True, top)
        # rays
        n = 900
        k = r.integers(0, 26, n)
        u = r.random(n); v = r.uniform(-1, 1, n)
        a = k * TAU / 26 + v * 0.10 * (1 - u)
        rr = 0.10 + 0.11 * u
        loc = np.stack([rr * np.cos(a), rr * np.sin(a), -0.02 * u * u], 1)
        self._add(pid, top + loc @ R.T, spell("sunflower", n, u=u), (255, 196, 30), 0.010, 1.0, True, top)

    def daisy(self, base):
        r = self.rng
        hgt = r.uniform(0.10, 0.2)
        pid = self._plant(base, hgt, "daisy")
        top = np.asarray(base) + [0, hgt, 0]
        self.stem(pid, base, top, n=14, rad=0.008)
        n = 70
        k = r.integers(0, 12, n)
        u = r.random(n)
        a = k * TAU / 12
        rr = 0.012 + 0.03 * u
        pos = top + np.stack([rr * np.cos(a), 0.004 * u, rr * np.sin(a)], 1)
        self._add(pid, pos, spell("daisy", n, u=u), (245, 245, 240), 0.008, 1.0, True, top)
        self._add(pid, top + r.normal(0, 0.005, (12, 3)), codes("o")[0], (250, 205, 40), 0.008, 1.0, True, top)

    def lavender(self, base):
        r = self.rng
        hgt = r.uniform(0.38, 0.55)
        pid = self._plant(base, hgt, "lavender")
        top = np.asarray(base) + [r.normal(0, 0.03), hgt, r.normal(0, 0.03)]
        self.stem(pid, base, top, n=40, rad=0.008, col=(80, 150, 90))
        n = 90
        u = r.random(n)
        spike = top + np.outer(u * 0.13, [0, 1, 0]) + r.normal(0, 0.012, (n, 3)) * (1 - 0.6 * u)[:, None]
        col = np.array([150, 110, 235.0]) * (0.8 + 0.3 * u)[:, None]
        self._add(pid, spike, spell("lavender", n, u=u), np.clip(col, 0, 255), 0.009, 0.8 + 0.2 * u, True, top)

    def marigold(self, base):
        r = self.rng
        hgt = r.uniform(0.18, 0.28)
        pid = self._plant(base, hgt, "marigold")
        top = np.asarray(base) + [0, hgt, 0]
        self.stem(pid, base, top, n=25, rad=0.009)
        self.leaf(pid, np.asarray(base) + [0, 0.05, 0], r.uniform(0, TAU), 0.09, 0.3)
        n = 260
        d = r.normal(0, 1, (n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
        d[:, 1] = np.abs(d[:, 1]) * 0.8
        rr = 0.055 * (0.85 + 0.15 * r.random(n))
        col = np.where(r.random(n)[:, None] < 0.5, [255, 140, 10], [255, 190, 30])
        self._add(pid, top + d * rr[:, None], spell("marigold", n, int(r.integers(0, 8))), col, 0.010, 1.0, True, top)

    def jasmine(self, base):
        r = self.rng
        pid = self._plant(base, 0.45, "jasmine")
        n = 900                                                           # leafy bush
        d = r.normal(0, 1, (n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
        d[:, 1] = np.abs(d[:, 1])
        pos = np.asarray(base) + d * [0.32, 0.42, 0.32] * (0.7 + 0.3 * r.random(n))[:, None]
        self._add(pid, pos, codes("%")[0], (45, 120, 60), 0.012, np.clip(pos[:, 1] / 0.45, 0, 1))
        k = 40                                                            # white star flowers
        for i in range(k):
            c = pos[r.integers(0, n)] + r.normal(0, 0.01, 3)
            m = 16
            a = np.repeat(np.arange(5) * TAU / 5, m // 5 + 1)[:m] + r.normal(0, 0.15, m)
            rr = r.uniform(0.004, 0.022, m)
            p = c + np.stack([rr * np.cos(a), np.full(m, 0.005), rr * np.sin(a)], 1)
            self._add(pid, p, spell("jasmine", m, i), (250, 250, 245), 0.008, 1.0, True, c)

    def lily(self, centre, col):
        """Water lily floating on the pond, with a pad."""
        r = self.rng
        pid = self._plant(centre, 0.08, "lily")
        c = np.asarray(centre, float)
        n = 240                                                           # pad
        rr = np.sqrt(r.random(n)) * 0.14
        a = r.uniform(0.25, TAU, n)
        pos = c + np.stack([rr * np.cos(a), np.full(n, 0.005), rr * np.sin(a)], 1)
        self._add(pid, pos, codes("o")[0], (50, 140, 70), 0.012, 0.3)
        for layer, (cnt, ln, lift) in enumerate(((8, 0.075, 0.25), (8, 0.055, 0.6), (6, 0.035, 1.0))):
            m = 30 * cnt
            k = r.integers(0, cnt, m)
            u = r.random(m); v = r.uniform(-1, 1, m)
            a = k * TAU / cnt + layer * 0.3 + v * 0.18 * np.sin(np.pi * u)
            rr = 0.01 + ln * u
            pos = c + np.stack([rr * np.cos(a), 0.02 + lift * 0.05 * u, rr * np.sin(a)], 1)
            shade = 0.75 + 0.25 * layer / 2
            self._add(pid, pos, spell("lily", m, u=u), np.asarray(col) * shade, 0.009, 1.0, True, c + [0, 0.03, 0])
        self._add(pid, c + [0, 0.035, 0] + r.normal(0, 0.006, (14, 3)), codes("*")[0], (255, 220, 60), 0.008, 1.0, True, c)

    def grass(self, xz, n):
        """Short blades: single characters , ' ` ; : leaning in the wind."""
        r = self.rng
        pid = self._plant((0, 0, 0), 0.1, "grass")
        base = np.stack([xz[:, 0], np.zeros(len(xz)), xz[:, 1]], 1)
        hh = r.uniform(0.02, 0.09, len(xz))
        pos = base + np.stack([r.normal(0, 0.01, len(xz)), hh, r.normal(0, 0.01, len(xz))], 1)
        ch = codes(",'`;:\"")[r.integers(0, 6, len(xz))]
        col = np.array([38, 115, 55.0]) * r.uniform(0.6, 1.1, (len(xz), 1))
        self._add(pid, pos, ch, col, 0.012, hh / 0.09)
