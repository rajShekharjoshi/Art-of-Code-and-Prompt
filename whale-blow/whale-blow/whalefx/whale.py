"""A humpback-shaped whale made of dots, and its performance.

Body:   a spine of length L in the x-y plane, described by the head position, the head's
        pitch, and a bend (how much the spine curls from head to tail).  The tail beats up
        and down with a travelling wave.  Around the spine sits an elliptical cross-section
        whose radius follows a whale profile; dots live on that surface as (s, theta)
        with s = 0 at the snout, 1 at the fluke notch, theta = 0 on the back.
Extras: throat grooves, a small dorsal fin, two long pectoral flippers with knobbly
        leading edges, and wide flukes with a serrated trailing edge.

Performance (keyframes, Catmull-Rom):
  0-4.5 s   glides in from the deep, left to right
  4.5-9 s   turns upward and rises to the surface
  9-10.4 s  the head breaks the surface and the back settles at the waterline (the blow)
  10.4-12 s the head dips and the back rolls up into a high arch
  12-13.8 s the tail rises: flukes held high above the water, dripping
  13.8-19 s it slides down, flukes last, and sinks into the deep
"""
import numpy as np

from .palette import M

TAU = 2 * np.pi
L = 1.25                                 # spine length (world units; the screen is 2 wide)

PROFILE_S = np.array([0.0, 0.02, 0.07, 0.16, 0.28, 0.45, 0.62, 0.78, 0.88, 0.95, 1.0])
PROFILE_R = np.array([0.0, 0.030, 0.062, 0.092, 0.104, 0.098, 0.078, 0.048, 0.028, 0.017, 0.013])

#          t      x      y    pitch  bend   wave
KEYS = np.array([
    (0.0, -1.15, -1.30,   6,  0.10, 1.00),
    (4.5, -0.45, -1.05,  10,  0.05, 1.00),
    (7.2, -0.08, -0.32,  48, -0.05, 0.90),
    (9.0,  0.16,  0.58,  20,  0.00, 0.55),
    (10.4, 0.30,  0.60,   3,  0.12, 0.25),
    (12.0, 0.42,  0.44, -32,  1.05, 0.20),
    (13.8, 0.46, -0.32, -80, -0.30, 0.15),
    (15.6, 0.42, -1.05, -88, -0.12, 0.40),
    (19.0, 0.26, -2.60, -84,  0.00, 0.80),
    (22.0, 0.20, -3.30, -84,  0.00, 0.80),
])


def fluke_roll(t):
    """Roll of the tail (radians): 0 normally, ~1.25 while the flukes are up."""
    up = np.clip((t - 12.3) / 1.1, 0, 1)
    down = np.clip((16.6 - t) / 1.6, 0, 1)
    k = min(up, down)
    return 1.25 * k * k * (3 - 2 * k) + 0.0


def radius(s):
    return np.interp(s, PROFILE_S, PROFILE_R)


def pose(t):
    """(head xy, pitch rad, bend rad, wave amplitude) at time t, smooth through the keys."""
    T = KEYS[:, 0]
    t = float(np.clip(t, T[0], T[-1] - 1e-6))
    i = min(int(np.searchsorted(T, t, side="right") - 1), len(T) - 2)
    p0, p1, p2, p3 = KEYS[max(i - 1, 0), 1:], KEYS[i, 1:], KEYS[i + 1, 1:], KEYS[min(i + 2, len(T) - 1), 1:]
    u = (t - T[i]) / (T[i + 1] - T[i])
    v = 0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    return np.array(v[:2]), np.radians(v[2]), v[3], v[4]


class Whale:
    NS = 240                                     # spine samples

    def __init__(self, rng, density=1.0):
        d = density
        n = lambda k: max(50, int(k * d))
        self.rng = rng
        parts = []

        # body skin: density follows the circumference
        k = n(17000)
        s = np.interp(rng.random(k), np.cumsum(radius(np.linspace(0, 1, 400)) + 0.004) /
                      np.sum(radius(np.linspace(0, 1, 400)) + 0.004), np.linspace(0, 1, 400))
        th = rng.uniform(-np.pi, np.pi, k)
        parts.append(dict(kind=np.zeros(k, int), s=s, th=th, a=np.zeros(k), b=np.zeros(k),
                          al=rng.uniform(0.35, 0.8, k), mat=np.full(k, M["body"])))
        # throat grooves: bright lines along the belly
        k = n(2600)
        g = rng.integers(-7, 8, k)
        s = rng.uniform(0.03, 0.42, k)
        th = np.pi + g * 0.11 + rng.normal(0, 0.012, k)
        parts.append(dict(kind=np.zeros(k, int), s=s, th=th, a=np.zeros(k), b=np.zeros(k),
                          al=rng.uniform(0.5, 0.9, k), mat=np.full(k, M["light"])))
        # dorsal outline (a bright ridge) and the small dorsal fin
        k = n(1500)
        s = rng.uniform(0.02, 0.97, k)
        parts.append(dict(kind=np.zeros(k, int), s=s, th=rng.normal(0, 0.05, k), a=np.zeros(k), b=np.zeros(k),
                          al=rng.uniform(0.6, 1.0, k), mat=np.full(k, M["light"])))
        k = n(500)
        u, v = rng.random(k), rng.random(k)
        parts.append(dict(kind=np.full(k, 1), s=0.64 + 0.06 * u - 0.03 * v * u, th=np.zeros(k), a=v * (1 - u),
                          b=np.zeros(k), al=rng.uniform(0.6, 1.0, k), mat=np.full(k, M["light"])))
        # two pectoral flippers (kind 2): a = along the flipper, b = across
        for side in (-1.0, 1.0):
            k = n(1700)
            a = rng.random(k)
            b = np.where(rng.random(k) < 0.35, rng.choice([-1.0, 1.0], k), rng.uniform(-1, 1, k))
            parts.append(dict(kind=np.full(k, 2), s=np.full(k, 0.22), th=np.full(k, side), a=a, b=b,
                              al=np.where(np.abs(b) > 0.95, 0.95, 0.5) * rng.uniform(0.7, 1.0, k),
                              mat=np.where(np.abs(b) > 0.95, M["light"], M["body"])))
        # flukes (kind 3): a = 0..1 out to the tip, b = 0..1 from leading to trailing edge
        for side in (-1.0, 1.0):
            k = n(2600)
            a = rng.random(k) ** 0.8
            b = np.where(rng.random(k) < 0.4, rng.choice([0.0, 1.0], k), rng.random(k))
            parts.append(dict(kind=np.full(k, 3), s=np.ones(k), th=np.full(k, side), a=a, b=b,
                              al=np.where((b == 0) | (b == 1), 0.95, 0.5) * rng.uniform(0.7, 1.0, k),
                              mat=np.where((b == 0) | (b == 1), M["light"], M["body"])))
        # eye
        k = n(60)
        parts.append(dict(kind=np.zeros(k, int), s=0.115 + rng.normal(0, 0.004, k), th=np.full(k, 1.75) + rng.normal(0, 0.06, k),
                          a=np.zeros(k), b=np.zeros(k), al=np.full(k, 1.0), mat=np.full(k, M["glow"])))

        cat = lambda key: np.concatenate([p[key] for p in parts])
        self.kind, self.s, self.th = cat("kind"), cat("s"), cat("th")
        self.a, self.b, self.al, self.mat = cat("a"), cat("b"), cat("al"), cat("mat")
        self.tw = rng.uniform(0, TAU, len(self.s))
        self.size = rng.choice(np.array([1.0, 2.0, 3.0]), len(self.s), p=[0.55, 0.38, 0.07])
        self.prev_spine = None

    # ------------------------------------------------------------------ spine
    def spine(self, t):
        head, pitch, bend, wave = pose(t)
        s = np.linspace(0, 1, self.NS)
        # direction of travel along the body, from the head backwards
        ang = pitch + np.pi + bend * s + wave * 0.16 * np.sin(TAU * (0.85 * s - 0.42 * t)) * s ** 2
        step = np.stack([np.cos(ang), np.sin(ang)], 1) * (L / (self.NS - 1))
        pts = head + np.vstack([[0, 0], np.cumsum(step[:-1], 0)])
        fwd = -np.stack([np.cos(ang), np.sin(ang)], 1)                 # tangent pointing to the head
        up = np.stack([-fwd[:, 1], fwd[:, 0]], 1)                      # dorsal side
        return s, pts, fwd, up

    def points(self, t, yaw):
        """3D dot positions, rotated for the view, plus normals (for light) and spine info."""
        s_grid, P, F, U = self.spine(t)
        idx = np.clip((self.s * (self.NS - 1)).astype(int), 0, self.NS - 1)
        p, f, u = P[idx], F[idx], U[idx]
        r = radius(self.s)
        n = len(self.s)
        pos = np.zeros((n, 3)); nrm = np.zeros((n, 3))

        k0 = self.kind == 0                                            # skin, grooves, ridge, eye
        th = self.th[k0]
        belly = 1.0 + 0.14 * (np.cos(th) < 0) * np.clip(1 - self.s[k0] / 0.45, 0, 1)
        ry, rz = r[k0] * belly, r[k0] * 0.93
        pos[k0, :2] = p[k0] + u[k0] * (ry * np.cos(th))[:, None]
        pos[k0, 2] = rz * np.sin(th)
        nrm[k0, :2] = u[k0] * np.cos(th)[:, None]
        nrm[k0, 2] = np.sin(th)

        k1 = self.kind == 1                                            # dorsal fin
        h = 0.05 * self.a[k1]
        pos[k1, :2] = p[k1] + u[k1] * (radius(self.s[k1]) + h)[:, None]
        nrm[k1, :2] = u[k1]

        k2 = self.kind == 2                                            # pectoral flippers
        side = self.th[k2]
        a, b = self.a[k2], self.b[k2]
        flap = 0.25 * np.sin(1.1 * t + side) - 0.15
        length = 0.42
        width = 0.088 * (1 - 0.78 * a) ** 0.8 + 0.008 * np.sin(a * 38) * (b < 0)     # knobbly leading edge
        dir_back, dir_down = -f[k2], -u[k2]
        along = dir_back * (0.80 + 0.2 * flap)[:, None] + dir_down * (0.45 - 0.2 * flap)[:, None]
        root = p[k2] - u[k2] * 0.05
        pos[k2, :2] = root + along * (a * length)[:, None] + dir_back * (b * width * 0.5)[:, None]
        pos[k2, 2] = side * (0.07 + a * length * 0.45) + side * 0.02 * b
        nrm[k2, :2] = -u[k2] * 0.3
        nrm[k2, 2] = side

        k3 = self.kind == 3                                            # flukes
        side = self.th[k3]
        a, b = self.a[k3], self.b[k3]
        span = 0.34
        sweep = 0.12 * a ** 1.4                                        # tips swept back
        chord = 0.10 * (1 - 0.7 * a) + 0.014
        serr = 0.008 * np.sin(a * 30) * (b > 0.9)
        tail = P[-1]
        ft, fu = F[-1], U[-1]
        flex = 0.35 * np.sin(TAU * (0.85 - 0.42 * t))                  # flukes bend with the beat
        back = -ft * np.cos(flex) + fu * np.sin(flex)
        roll = fluke_roll(t)                                           # the whale rolls as it lifts its tail,
        span_xy = fu * np.sin(roll)                                    # showing the flukes broadside
        pos[k3, :2] = tail + back[None] * (sweep + b * chord + serr)[:, None] + span_xy[None] * (side * a * span)[:, None]
        pos[k3, 2] = side * a * span * np.cos(roll)
        nrm[k3, :2] = fu
        nrm[k3, 2] = 0.0

        # view: turn the world a little so we see the whale three-quarters on
        cy, sy = np.cos(yaw), np.sin(yaw)
        x = pos[:, 0] * cy - pos[:, 2] * sy
        z = pos[:, 0] * sy + pos[:, 2] * cy
        nx = nrm[:, 0] * cy - nrm[:, 2] * sy
        nz = nrm[:, 0] * sy + nrm[:, 2] * cy
        f3 = 4.0 / (4.0 - z)
        screen = np.stack([x * f3, pos[:, 1] * f3], 1)
        normal = np.stack([nx, nrm[:, 1], nz], 1)
        normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
        self.last = dict(P=P, F=F, U=U, s=s_grid, screen=screen, world_y=pos[:, 1])
        return screen, normal, z

    def blowhole(self, t, yaw):
        s, P, F, U = self.spine(t)
        i = int(0.10 * (self.NS - 1))
        p = P[i] + U[i] * radius(0.10)
        return np.array([p[0] * np.cos(yaw), p[1]]), U[i]
