"""The Om medallion as a cloud of stippled dots.

Every dot has a model position (the medallion faces +z, y up), a surface normal for lighting,
and a formation recipe:

  S0, S1   the seconds in which its part forms
  U        its order inside that window (0 = first, 1 = last)
  MODE     0 = GATHER : starts as a speck of ash swirling round the centre, spirals into place
           1 = GROW   : appears in place behind a white-hot front (fire spreading outward)

Parts:
  ring    the solid sun ring, its bead row and engraved circles   (gathers, sweeping round)
  flames  24 flame tongues                                        (grow outward, then flicker)
  om      the body of ॐ                                           (gathers left to right)
  bindu   the crescent and dot (chandrabindu)                     (gathers last; blazes at the awakening)
"""
import cv2
import numpy as np

from .geometry import TAU, smooth, wrap
from .palette import M
from .plate import FLAME_BASE, FLAME_TIP, RING_IN, RING_OUT, Plate, om_mask, sun_mask, to_model

_f = np.float32
SIZES = np.array([1.0, 2.0, 3.0])
FIELDS = ("X", "Y", "Z", "NX", "NY", "NZ", "U", "S0", "S1", "MT", "SZ", "AL", "MODE", "PART", "EDGE")
PARTS = ["ring", "flames", "om", "bindu"]
LIGHT = np.array([-0.45, 0.42, 0.79]) / np.linalg.norm([-0.45, 0.42, 0.79])


def _unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def shade(n):
    d = n[:, 0] * LIGHT[0] + n[:, 1] * LIGHT[1] + n[:, 2] * LIGHT[2]
    rim = (1 - np.abs(n[:, 2])) ** 3
    s = 0.30 + 0.85 * np.clip(d, 0, 1) + 0.4 * rim
    return np.where(n[:, 2] < -0.2, s * 0.55, s)


class Medallion:
    def __init__(self, seed=11, density=1.0):
        self.rng = rng = np.random.default_rng(seed)
        self.d = density
        self._buf = {k: [] for k in FIELDS}
        self._build(rng)
        for k in FIELDS:
            setattr(self, k, np.concatenate(self._buf[k]).astype(float))
        del self._buf
        self.MODE, self.PART = self.MODE.astype(int), self.PART.astype(int)
        n = self.n = len(self.X)
        self.TW = rng.uniform(0, TAU, n)
        self.R0 = np.hypot(self.X, self.Y)
        self.A0 = np.arctan2(self.Y, self.X)
        self.is_sun = (self.PART == PARTS.index("ring")) | (self.PART == PARTS.index("flames"))
        self.is_flame = self.PART == PARTS.index("flames")
        self.is_om = (self.PART == PARTS.index("om")) | (self.PART == PARTS.index("bindu"))
        self.is_bindu = self.PART == PARTS.index("bindu")
        self.FL = np.clip((self.R0 - FLAME_BASE) / (FLAME_TIP - FLAME_BASE), 0, 1) * self.is_flame

        # ash: every gathering dot starts as a speck in a wide vortex round the centre (in the x-y plane)
        rs = 0.25 + 2.1 * np.sqrt(rng.random(n))
        ps = rng.uniform(0, TAU, n)
        self.RS, self.PS, self.ZS = rs, ps, rng.normal(0, 0.45, n)
        self.OM = 0.30 / (rs + 0.3)
        self.TD = self.S0 + self.U * 0.72 * (self.S1 - self.S0)
        self.DUR = 0.28 * (self.S1 - self.S0)
        pdep = ps + self.OM * self.TD
        self.DELTA = wrap(self.A0 - pdep - 2.6) + 2.6
        self.WOB = rng.uniform(0, TAU, n)

        # dot sets for effects
        self.flame_tips = np.flatnonzero(self.is_flame & (self.FL > 0.75) & (self.EDGE > 0))
        self.bindu_c = np.array([self.X[self.is_bindu].mean(), self.Y[self.is_bindu].max() - 0.06, 0.0])

    # ----------------------------------------------------------------- build
    def _add(self, part, x, y, z, nrm, *, stage, u, mat, al, mode=0, sizes=(0.55, 0.33, 0.12), edge=0.0):
        rng, B, n = self.rng, self._buf, len(x)
        for k, v in (("X", x), ("Y", y), ("Z", z)):
            B[k].append(np.asarray(v, float))
        nrm = _unit(np.asarray(nrm, float))
        B["NX"].append(nrm[:, 0]); B["NY"].append(nrm[:, 1]); B["NZ"].append(nrm[:, 2])
        B["U"].append(np.clip(np.broadcast_to(u, (n,)).astype(float), 0, 1))
        B["S0"].append(np.broadcast_to(stage[0], (n,)).astype(float)); B["S1"].append(np.broadcast_to(stage[1], (n,)).astype(float))
        B["MT"].append(np.clip(np.broadcast_to(mat, (n,)) + rng.normal(0, 0.006, n), 0, 1))
        B["SZ"].append(rng.choice(SIZES, n, p=sizes))
        B["AL"].append(np.broadcast_to(al, (n,)) * (0.75 + 0.25 * rng.random(n)))
        B["MODE"].append(np.broadcast_to(mode, (n,)).astype(float))
        B["PART"].append(np.broadcast_to(part, (n,)).astype(float))
        B["EDGE"].append(np.broadcast_to(edge, (n,)).astype(float))

    def _plate(self, plate, n, recipe):
        """Stipple one plate: faces, rim, engravings and ridge. recipe(x, y) -> part, stage, u, mode, mat_shift."""
        rng = self.rng

        def put(rows, cols, side, zf, mat, al, edge=0.0, sizes=(0.55, 0.33, 0.12), nrm=None):
            r, c = plate.sample(rows, cols)
            x, y = to_model(cols, rows)
            h = plate.h[r, c]
            z = side * (0.004 + zf * h)
            if nrm is None:
                nrm = plate.normals(rows, cols, side)
            part, stage, u, mode, shift = recipe(x, y)
            self._add(part, x, y, z, nrm, stage=stage, u=u, mat=mat + shift, al=al, mode=mode, sizes=sizes, edge=edge)

        k = n(1.0)
        rows, cols = plate.pick(plate.mask > 0, k, rng)
        r, c = plate.sample(rows, cols)
        h = plate.h[r, c]
        put(rows, cols, rng.choice([-1.0, 1.0], k), 0.012, M["metal"] - 0.02 + 0.03 * h, 0.22 + 0.16 * h)
        k = n(0.32)
        i = rng.integers(0, len(plate.contour), k)
        cols, rows = plate.contour[i, 0] + rng.normal(0, 0.4, k), plate.contour[i, 1] + rng.normal(0, 0.4, k)
        put(rows, cols, rng.uniform(-1, 1, k), 0.0, M["edge"], 0.95, edge=1.0, sizes=(0.4, 0.45, 0.15), nrm=plate.outward(rows, cols))
        for dist, frac, al, mt in ((14.0, 0.24, 0.85, M["edge"]), (32.0, 0.14, 0.7, M["edge"] - 0.02)):
            rows, cols = plate.pick(np.abs(plate.dist - dist) < 0.7, n(frac), rng)
            put(rows, cols, rng.choice([-1.0, 1.0], len(rows)), 0.013, mt, al, sizes=(0.5, 0.4, 0.1))
        rows, cols = plate.pick(plate.ridge, n(0.12), rng)
        put(rows, cols, rng.choice([-1.0, 1.0], len(rows)), 0.018, M["edge"], 0.9, sizes=(0.3, 0.5, 0.2))

    def _build(self, rng):
        d = self.d
        R, F, O, B = (PARTS.index(p) for p in PARTS)

        # --- the sun plate: ring + flames
        sun = Plate(sun_mask())

        def sun_recipe(x, y):
            r, a = np.hypot(x, y), np.arctan2(y, x)
            flame = r > RING_OUT + 0.005
            part = np.where(flame, F, R)
            stage0 = np.where(flame, 4.2, 1.0); stage1 = np.where(flame, 7.6, 4.6)
            u = np.where(flame, np.clip((r - FLAME_BASE) / (FLAME_TIP - FLAME_BASE), 0, 1) * 0.85 + 0.15 * ((a % TAU) / TAU),
                         ((-a + np.pi / 2) % TAU) / TAU)
            mode = np.where(flame, 1, 0)
            fl = np.clip((r - FLAME_BASE) / (FLAME_TIP - FLAME_BASE), 0, 1)
            shift = np.where(flame, (M["glow"] - M["metal"]) * (0.45 + 0.55 * smooth(fl / 0.8)), 0.0)
            return part, (stage0, stage1), u, mode, shift
        self._plate(sun, lambda f: max(16, int(36000 * f * d)), sun_recipe)

        # --- beads and engraved circles just inside the ring
        k = max(16, int(60 * 30 * d))
        j = np.repeat(np.arange(60), k // 60)
        q = rng.normal(0, 1, (len(j), 3)); q /= np.linalg.norm(q, axis=1, keepdims=True)
        a = j / 60 * TAU
        cx, cy = (RING_IN - 0.035) * np.cos(a), (RING_IN - 0.035) * np.sin(a)
        rr = 0.011 * rng.random(len(j)) ** 0.4
        self._add(R, cx + q[:, 0] * rr, cy + q[:, 1] * rr, 0.01 + np.abs(q[:, 2]) * 0.012, np.column_stack([q[:, 0], q[:, 1], np.abs(q[:, 2])]),
                  stage=(2.0, 5.0), u=((-a + np.pi / 2) % TAU) / TAU, mat=M["edge"], al=0.8, sizes=(0.3, 0.5, 0.2))
        for rad, k in ((RING_IN - 0.07, 2600), (RING_IN - 0.012, 2600)):
            k = max(16, int(k * d)); a = rng.uniform(0, TAU, k)
            rr = rad + rng.normal(0, 0.0025, k)
            self._add(R, rr * np.cos(a), rr * np.sin(a), np.full(k, 0.008), np.tile([0, 0, 1.0], (k, 1)),
                      stage=(2.2, 5.2), u=((-a + np.pi / 2) % TAU) / TAU, mat=M["edge"] - 0.02, al=0.6)

        # --- the Om plate; the crescent and dot are their own components
        mask = om_mask()
        ncomp, lab, stats, cent = cv2.connectedComponentsWithStats(mask, 8)
        top = np.zeros(ncomp, bool)
        for i in range(1, ncomp):
            _, cyc = to_model(cent[i][0], cent[i][1])
            top[i] = cyc > 0.25 and stats[i][cv2.CC_STAT_AREA] < 0.25 * mask.sum()
        om = Plate(mask)
        self._lab, self._top = lab, top

        def om_recipe(x, y):
            cols = np.clip(np.round((x + 1.32) / 0.001).astype(int), 0, lab.shape[1] - 1)
            rows = np.clip(np.round((1.32 - y) / 0.001).astype(int), 0, lab.shape[0] - 1)
            b = top[lab[rows, cols]]
            part = np.where(b, B, O)
            s0 = np.where(b, 9.8, 6.4); s1 = np.where(b, 11.0, 10.0)
            u = np.where(b, rng.random(len(x)), np.clip((x + 0.62) / 1.24 * 0.85 + 0.15 * rng.random(len(x)), 0, 1))
            return part, (s0, s1), u, 0, 0.0
        self._plate(om, lambda f: max(16, int(34000 * f * d)), om_recipe)

    # ------------------------------------------------------------------ frame
    def points(self, t, view, *, sun_angle=0.0, power=0.0, flare=0.0, pulse=0.0, vibr=0.0, intro=1.0, glow=0.0, burst=0.0):
        """World 2D positions, alpha, material, size for every dot this frame."""
        r, a = self.R0.copy(), self.A0.copy()
        # flames flicker: tongues sway and stretch, more towards their tips
        fl = self.FL
        a = a + 0.035 * fl * np.sin(t * 4.5 + self.R0 * 11 + self.A0 * 3)
        r = r * (1 + fl * (0.035 * np.sin(t * 6.0 + self.A0 * 7) + 0.12 * burst))
        # the sun wheel turns; the Om stays upright
        a = a + np.where(self.is_sun, sun_angle, 0.0)
        # resonance: a radial ripple runs through everything
        if vibr > 0:
            r = r * (1 + vibr * 0.008 * np.sin(r * 38 - t * 28))
        X, Y, Z = r * np.cos(a), r * np.sin(a), self.Z.copy()
        rot = np.where(self.is_sun, sun_angle, 0.0)
        c, s = np.cos(rot), np.sin(rot)
        NX, NY, NZ = self.NX * c - self.NY * s, self.NX * s + self.NY * c, self.NZ

        p = np.clip((t - self.TD) / self.DUR, 0.0, 1.0)
        e = p * p * (3 - 2 * p)
        gather = self.MODE == 0
        before = p <= 0
        phi = np.where(before, self.PS + self.OM * t, a - self.DELTA * (1 - e))
        rr = self.RS + (r - self.RS) * e
        wob = (1 - e) * 0.04
        gx = rr * np.cos(phi) + wob * np.sin(t * 1.3 + self.WOB)
        gy = rr * np.sin(phi) + wob * np.cos(t * 1.1 + self.WOB)
        gz = self.ZS + (Z - self.ZS) * e
        X, Y, Z = np.where(gather, gx, X), np.where(gather, gy, Y), np.where(gather, gz, Z)

        pos, _ = view.project(X, Y, Z)
        n = np.stack(view.rotate(NX, NY, NZ), 1)
        al = self.AL * shade(n)
        mt = self.MT.copy()
        sz = self.SZ.copy()

        ash_a = 0.45 * intro * (0.6 + 0.4 * np.sin(t * 2 + self.TW))
        al = np.where(gather, ash_a + (al - ash_a) * e ** 1.5, al)
        mt = np.where(gather, M["ash"] + (mt - M["ash"]) * e ** 2, mt)
        sz = np.where(gather & (e < 0.9), np.minimum(sz, 2.0), sz)
        al = np.where(gather & (p > 0.75) & (p < 1), al * 1.6, al)

        grow = ~gather
        front = grow & (p > 0) & (p < 1)
        al = np.where(grow, al * smooth(p * 2.5), al)
        mt = np.where(front, M["core"] - 0.04 * p, mt)
        al = np.where(front, al + 0.5 * (1 - p), al)
        sz = np.where(front, 3.0, sz)

        # living fire: flame edges and tips burn hotter once awake
        if power > 0:
            edge = (self.EDGE > 0) | (fl > 0.6)
            hum = power * (0.55 + 0.45 * np.sin(t * 5.0 - fl * 7.0 + self.TW * 0.3)) * np.where(self.is_flame, 1.0, 0.45)
            mt = np.where(edge, mt + (M["bolt"] - mt) * np.clip(hum * 0.75, 0, 1), mt)
            al = np.where(edge, al + 0.4 * hum, al)
        # the chant pulse lights the Om from its rim inward
        if pulse > 0:
            om_edge = self.is_om & (self.EDGE > 0)
            mt = np.where(om_edge, mt + (M["core"] - mt) * min(1.0, pulse * 0.8), mt)
            al = np.where(self.is_om, al * (1 + 0.6 * pulse), al)
        # the awakening: the chandrabindu blazes white
        if flare > 0:
            b = self.is_bindu
            mt = np.where(b, mt + (M["core"] - mt) * min(1.0, flare), mt)
            al = np.where(b, al * (1 + 0.8 * flare), al)
        if glow > 0:
            al = al * (1 + glow)
        tw = 0.85 + 0.15 * np.sin(t * 3.0 + self.TW)
        return pos, (al * tw).astype(_f), mt.astype(_f), sz.astype(_f)

    def world_of(self, idx, sun_angle, view):
        """World 2D positions of chosen dots (in their final place)."""
        r, a = self.R0[idx], self.A0[idx] + np.where(self.is_sun[idx], sun_angle, 0.0)
        return view.project(r * np.cos(a), r * np.sin(a), self.Z[idx])[0]
