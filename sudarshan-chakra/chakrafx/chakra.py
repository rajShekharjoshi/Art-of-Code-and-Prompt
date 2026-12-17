"""The Sudarshan Chakra: a stippled, spinning disc of fire.

Every part is a cloud of dots stored in the disc's own polar coordinates
(radius r, angle th).  Each dot also carries:

  stage (S0, S1)  the window of the formation value g in which its part forms
  B               its order inside that window (0 = first, 1 = last)
  GATHER          True  -> the dot starts as floating dust and spirals into place
                  False -> the dot extrudes outward from a base radius RB
  SPIN            how it follows the wheel's spin (1 = with it, -0.35 = halo counter-spins)

Parts, inside to outside:
  core, hub ring, inner double ring, lotus petals, spokes with beads,
  beaded ring, rim (two rings + band), saw-tooth blades, flame aura, halo + marks.
"""
import numpy as np

from .palette import M

TAU = 2.0 * np.pi
_f = np.float32
CAM = 3.5
SIZES = np.array([1.0, 2.0, 3.0])
FIELDS = ("R", "TH", "RB", "Z", "B", "S0", "S1", "MT", "SZ", "AL", "SPIN", "GATHER", "PART")
PART_NAMES = ["core", "hub", "inner", "petals", "spokes", "beads", "rim", "teeth", "halo", "flames"]


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def wrap(a):
    return (a + np.pi) % TAU - np.pi


def rot(x, y, z, yaw, tilt):
    c, s = np.cos(yaw), np.sin(yaw)
    x1, z1 = x * c + z * s, -x * s + z * c
    ct, st = np.cos(tilt), np.sin(tilt)
    return x1, y * ct - z1 * st, y * st + z1 * ct


def project(x, y, z):
    f = CAM / (CAM - z)
    return x * f, y * f, f


class Chakra:
    def __init__(self, seed=7, density=1.0, spokes=16, teeth=32):
        self.rng = rng = np.random.default_rng(seed)
        self.seed, self.d = seed, density
        self.spokes, self.teeth = int(spokes), int(teeth)
        self._buf = {k: [] for k in FIELDS}
        self._build(rng)

        for k in FIELDS:
            setattr(self, k, np.concatenate(self._buf[k]))
        del self._buf
        self.GATHER = self.GATHER.astype(bool)
        self.PART = self.PART.astype(int)
        n = len(self.R)
        self.TW = rng.uniform(0, TAU, n)                       # twinkle phase
        self.FPH = rng.uniform(0, TAU, n)                      # flame flicker phase

        # dust: every gathering dot starts somewhere on screen and spirals in
        sx, sy = rng.uniform(-1.25, 1.25, n), rng.uniform(-2.0, 2.0, n)
        self.RS, self.THS = np.hypot(sx, sy), np.arctan2(sy, sx)
        self.DELTA0 = wrap(self.TH - self.THS - 2.2) + 2.2      # starts exactly at THS, swirls ~2 rad extra
        self.DPH = rng.uniform(0, TAU, n)

        self.is_flame = self.PART == PART_NAMES.index("flames")
        self.fl_u = np.clip((self.R - 0.9) / 0.16, 0, 1)        # 0 at flame root, 1 at tip
        self.tips = np.flatnonzero((self.PART == PART_NAMES.index("teeth")) & (self.R > 0.86))
        self.flames = np.flatnonzero(self.is_flame)

        # background stars (always there, very faint)
        ns = int(700 * density)
        self.star_pos = np.stack([rng.uniform(-1.3, 1.3, ns), rng.uniform(-2.2, 2.2, ns)], 1)
        self.star_al = rng.uniform(0.05, 0.35, ns)
        self.star_tw = rng.uniform(0, TAU, ns)
        self.star_sz = rng.choice(SIZES, ns, p=[0.85, 0.13, 0.02])

        self.kick = self.kick_v = 0.0
        self.emit_pos = np.zeros((0, 2)); self.emit_vel = np.zeros((0, 2))
        self.flame_pos = np.zeros((0, 2))

    # ----------------------------------------------------------------- build
    def _add(self, part, r, th, *, stage, b, mat, al, sizes=(0.5, 0.35, 0.15),
             z=0.0, rb=None, spin=1.0, gather=True):
        rng, B, n = self.rng, self._buf, len(r)
        B["R"].append(np.asarray(r, float))
        B["TH"].append(np.asarray(th, float))
        B["RB"].append(np.asarray(r, float) if rb is None else np.full(n, float(rb)))
        B["Z"].append(np.broadcast_to(z, (n,)).astype(float) + rng.normal(0, 0.004, n))
        B["B"].append(np.clip(np.broadcast_to(b, (n,)).astype(float), 0, 1))
        B["S0"].append(np.full(n, stage[0])); B["S1"].append(np.full(n, stage[1]))
        B["MT"].append(np.clip(np.broadcast_to(mat, (n,)) + rng.normal(0, 0.012, n), 0, 1))
        B["SZ"].append(rng.choice(SIZES, n, p=sizes))
        B["AL"].append(np.broadcast_to(al, (n,)) * (0.7 + 0.3 * rng.random(n)))
        B["SPIN"].append(np.full(n, spin))
        B["GATHER"].append(np.full(n, gather))
        B["PART"].append(np.full(n, PART_NAMES.index(part)))

    def _blob(self, cx_r, phi, radius, n):
        """Small filled disc (a bead / jewel) centred at polar (cx_r, phi)."""
        rr = np.sqrt(self.rng.random(n)) * radius
        a = self.rng.uniform(0, TAU, n)
        x, y = cx_r + rr * np.cos(a), rr * np.sin(a)
        return np.hypot(x, y), phi + np.arctan2(y, x), rr / radius

    def _ring(self, part, rad, count, stage, mat, al, width=0.003, **kw):
        rng = self.rng
        k = max(16, int(count * self.d))
        th = rng.uniform(0, TAU, k)
        self._add(part, rad + rng.normal(0, width, k), th, stage=stage, b=th / TAU, mat=mat, al=al, **kw)

    def _build(self, rng):
        d, P, T = self.d, self.spokes, self.teeth
        n = lambda k: max(8, int(k * d))

        # core: a glowing jewel
        k = n(520)
        r = np.sqrt(rng.random(k)) * 0.065
        self._add("core", r, rng.uniform(0, TAU, k), stage=(0.0, 0.08), b=r / 0.065,
                  mat=M["core"] - 0.05 * r / 0.065, al=0.8, sizes=(0.3, 0.4, 0.3))

        # hub + inner double ring
        self._ring("hub", 0.095, 700, (0.03, 0.16), M["blade"], 0.85)
        self._ring("inner", 0.170, 900, (0.12, 0.30), M["ring"], 0.85, width=0.0025)
        self._ring("inner", 0.195, 900, (0.12, 0.30), M["spoke"], 0.85, width=0.0025)

        # lotus petals between the spokes
        kp = n(170)
        for i in range(P):
            phi = TAU * (i + 0.5) / P
            s = rng.random(kp)
            kind = rng.choice(3, kp, p=[0.60, 0.15, 0.25])          # outline, midrib, fill
            half = (np.pi / P) * 0.82 * np.sin(np.pi * s) ** 0.8
            v = np.where(kind == 0, rng.choice([-1.0, 1.0], kp),
                         np.where(kind == 1, rng.normal(0, 0.05, kp), rng.uniform(-1, 1, kp)))
            r = 0.215 + 0.15 * s
            th = phi + v * half * (0.215 / r)
            self._add("petals", r, th, stage=(0.24, 0.44), b=0.5 * s + 0.5 * i / P,
                      mat=M["petal"] + 0.06 * s, al=np.where(kind == 2, 0.30, 0.90))

        # spokes (tapered, bright edges) + a jewel bead on each
        ks = n(260)
        for i in range(P):
            phi = TAU * i / P
            u = rng.random(ks)
            r = 0.20 + 0.42 * u
            off = rng.uniform(-1, 1, ks)
            edge = rng.random(ks) < 0.5
            off = np.where(edge, np.sign(off), off)
            th = phi + off * 0.013 * (1 - 0.55 * u) / r
            self._add("spokes", r, th, stage=(0.34, 0.54), b=0.8 * u + 0.2 * rng.random(ks),
                      mat=M["spoke"] + 0.05 * (1 - np.abs(off)), al=np.where(edge, 0.95, 0.45))
            r, th, rr = self._blob(0.50, phi, 0.022, n(60))
            self._add("spokes", r, th, stage=(0.42, 0.58), b=rr, mat=M["glow"], al=0.9, sizes=(0.2, 0.4, 0.4))

        # beaded ring just outside the petals
        k = n(1100)
        beads = 96
        th = np.round(rng.uniform(0, TAU, k) * beads / TAU) * TAU / beads + rng.normal(0, 0.004, k)
        self._add("beads", 0.39 + rng.normal(0, 0.003, k), th, stage=(0.40, 0.58),
                  b=(th % TAU) / TAU, mat=M["blade"], al=0.8)

        # rim: two rings and a faint band between them
        self._ring("rim", 0.620, 1500, (0.48, 0.66), M["ring"], 0.9)
        self._ring("rim", 0.665, 1700, (0.48, 0.66), M["blade"], 0.9)
        k = n(1600)
        th = rng.uniform(0, TAU, k)
        self._add("rim", rng.uniform(0.625, 0.66, k), th, stage=(0.50, 0.68), b=th / TAU,
                  mat=M["deep"] + 0.10, al=0.35, sizes=(0.7, 0.25, 0.05))

        # saw-tooth blades: they extrude out of the rim one after another
        kt, r0, r1, dth = n(200), 0.67, 0.90, TAU / T
        for i in range(T):
            phi = TAU * i / T
            kind = rng.choice(3, kt, p=[0.35, 0.35, 0.30])          # steep edge, curved edge, fill
            u = rng.random(kt)
            tip = phi + 0.92 * dth
            lead = phi + dth + (tip - (phi + dth)) * u
            trail = phi + (tip - phi) * u ** 0.55
            th = np.where(kind == 0, lead, np.where(kind == 1, trail, trail + (lead - trail) * rng.random(kt)))
            self._add("teeth", r0 + (r1 - r0) * u, th, stage=(0.60, 0.82),
                      b=0.75 * i / T + 0.25 * rng.random(kt), mat=M["blade"] + 0.10 * u,
                      al=np.where(kind == 2, 0.35, 0.95), rb=r0, gather=False)

        # flame aura around the blades
        k = n(3200)
        u = rng.random(k) ** 1.7
        self._add("flames", 0.90 + 0.16 * u, rng.uniform(0, TAU, k), stage=(0.70, 0.95), b=rng.random(k),
                  mat=M["glow"] - 0.08 * u, al=0.55 * (1 - u) + 0.10, rb=0.86, gather=False,
                  sizes=(0.6, 0.3, 0.1))

        # halo: a thin counter-rotating ring with twelve jewels
        self._ring("halo", 1.08, 1400, (0.80, 0.96), M["glow"], 0.7, spin=-0.35, sizes=(0.75, 0.22, 0.03))
        for i in range(12):
            r, th, rr = self._blob(1.125, TAU * i / 12, 0.018, n(50))
            self._add("halo", r, th, stage=(0.84, 0.98), b=np.full(len(r), i / 12), mat=M["core"], al=0.9,
                      spin=-0.35, sizes=(0.2, 0.4, 0.4))

    # --------------------------------------------------------------- physics
    def pop(self, strength=2.4):
        self.kick_v += strength

    def step_kick(self, dt):
        self.kick_v += (-55.0 * self.kick - 5.5 * self.kick_v) * dt
        self.kick += self.kick_v * dt

    # ---------------------------------------------------------------- points
    def points(self, t, g, psi, omega, yaw, tilt, intro=1.0):
        """Positions (N,2), alpha, material, size for formation g, spin angle psi, spin speed omega."""
        qp = np.clip((g - self.S0) / (self.S1 - self.S0), 0, 1)
        q = smooth((qp - 0.6 * self.B) / 0.4)

        th = self.TH + psi * self.SPIN
        r = np.where(self.GATHER, self.R, self.RB + (self.R - self.RB) * q)

        fl, u = self.is_flame, self.fl_u[self.is_flame]
        r[fl] += 0.05 * q[fl] * (0.5 + 0.5 * np.sin(7.0 * t + self.FPH[fl] + 5.0 * self.TH[fl])) * (0.3 + u)
        th[fl] -= 0.18 * omega * u                                  # flames trail behind the spin

        r = r * (1 + 0.015 * np.sin(1.3 * t) + 0.08 * self.kick)
        x3, y3, z3 = rot(r * np.cos(th), r * np.sin(th), self.Z, yaw, tilt)
        px, py, _ = project(x3, y3, z3)
        dep = 0.65 + 0.35 * np.clip((z3 + 0.8) / 1.6, 0, 1)

        # dust -> place: spiral in along a polar path
        G = self.GATHER
        tr, tt = np.hypot(px[G], py[G]), np.arctan2(py[G], px[G])
        qg = q[G]
        rr = self.RS[G] + (tr - self.RS[G]) * qg + 0.03 * np.sin(0.4 * t + self.DPH[G]) * (1 - qg)
        ang = tt - (1 - qg) * self.DELTA0[G]
        px[G], py[G] = rr * np.cos(ang), rr * np.sin(ang)

        vis = np.where(G, 0.2 * intro * (1 - q) + q, q)
        tw = 0.8 + 0.2 * np.sin(2.3 * t + self.TW)
        alpha = self.AL * vis * tw * dep
        pos = np.stack([px, py], 1)

        # where sparks and embers come from (read by the scene)
        tips = self.tips[q[self.tips] > 0.9]
        self.emit_pos = pos[tips]
        self.emit_vel = omega * np.stack([-pos[tips, 1], pos[tips, 0]], 1)     # tangential, counter-clockwise
        fls = self.flames[q[self.flames] > 0.5]
        self.flame_pos = pos[fls]

        # stars
        sa = self.star_al * (0.6 + 0.4 * np.sin(1.7 * t + self.star_tw)) * intro
        pos = np.vstack([pos, self.star_pos])
        alpha = np.concatenate([alpha, sa])
        mat = np.concatenate([self.MT, np.full(len(sa), M["star"])])
        size = np.concatenate([self.SZ, self.star_sz])
        return pos.astype(_f), alpha.astype(_f), mat.astype(_f), size.astype(_f)
