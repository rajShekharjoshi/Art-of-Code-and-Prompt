"""The Trishul: Shiva's trident as a 3D cloud of stippled dots.

Static dots (built once) have a model position with y up, a surface normal for lighting, and a
formation recipe:

  S0, S1   the seconds in which its part forms
  U        its order inside that window (0 = first, 1 = last)
  MODE     0 = GATHER : starts as a speck of ash swirling round the axis and spirals into place
           1 = GROW   : appears in place behind a white-hot front (molten metal spreading out)

Static parts: shaft, ferrule spike, bead rings, wrapped grip, kalash collar, the head (an embossed
plate: outline, two engraved contours, raised ridge, bevelled faces), the ruby (the third eye),
and the damaru (stored in its own frame and turned round the staff every frame).

Dynamic parts (rebuilt every frame): the red cloth ribbons fluttering from the knot, the rudraksha
mala swaying in a loop, and the two knocker cords with their beads.
"""
import numpy as np

from .geometry import TAU, Curve, smooth, wrap
from .head import FORK_BASE, SPEAR_TIP, TIP_R, HeadField, to_model
from .palette import M

_f = np.float32
SIZES = np.array([1.0, 2.0, 3.0])
FIELDS = ("X", "Y", "Z", "NX", "NY", "NZ", "U", "S0", "S1", "MT", "SZ", "AL", "MODE", "PART", "EDGE")
PARTS = ["shaft", "ferrule", "rings", "collar", "head", "ruby", "damaru"]
LIGHT = np.array([-0.45, 0.38, 0.81]) / np.linalg.norm([-0.45, 0.38, 0.81])

# damaru rig (model space): tied in front of the staff at its middle, axis along x
DAM_Y = 0.30
DAM_Z = 0.058                 # how far in front of the staff's axis the waist sits
DAM_H = 0.230                 # half length along its axis
DAM_R = 0.150                 # drum-head radius
DAM_W = 0.030                 # waist radius
KNOT = np.array([0.0, DAM_Y - 0.012, DAM_Z + 0.045])
MALA_END = np.array([0.0, -0.17, 0.034])
FORK_Y = 0.58


def _unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def _sphere(rng, k):
    p = rng.normal(0, 1, (k, 3))
    return _unit(p)


def shade(n, two_sided=False):
    d = n[:, 0] * LIGHT[0] + n[:, 1] * LIGHT[1] + n[:, 2] * LIGHT[2]
    lam = np.abs(d) if two_sided else np.clip(d, 0, 1)
    rim = (1 - np.abs(n[:, 2])) ** 3
    s = 0.30 + 0.85 * lam + 0.4 * rim
    return s if two_sided else np.where(n[:, 2] < -0.2, s * 0.6, s)


class Trishul:
    def __init__(self, seed=11, density=1.0):
        self.rng = rng = np.random.default_rng(seed)
        self.d = density
        self._buf = {k: [] for k in FIELDS}
        self._build(rng)
        for k in FIELDS:
            setattr(self, k, np.concatenate(self._buf[k]).astype(float))
        del self._buf
        self.MODE = self.MODE.astype(int)
        self.PART = self.PART.astype(int)
        n = len(self.X)
        self.n = n
        self.TW = rng.uniform(0, TAU, n)

        # the damaru's dots are stored in its own frame and placed every frame
        self.dam = np.flatnonzero(self.PART == PARTS.index("damaru"))
        self.DL = np.stack([self.X[self.dam], self.Y[self.dam], self.Z[self.dam]], 1)
        self.DN = np.stack([self.NX[self.dam], self.NY[self.dam], self.NZ[self.dam]], 1)
        p, _ = self._damaru_world(0.0)
        self.X[self.dam], self.Y[self.dam], self.Z[self.dam] = p.T
        self.ruby = np.flatnonzero(self.PART == PARTS.index("ruby"))

        # ash: every gathering dot starts as a speck swirling round the vertical axis
        rs = 0.12 + 1.25 * np.sqrt(rng.random(n))
        ps = rng.uniform(0, TAU, n)
        ys = rng.uniform(-2.25, 2.25, n)
        self.RS, self.PS, self.YS = rs, ps, ys
        self.OM = 0.22 / (rs + 0.25)                                   # swirl speed (inner = faster)
        self.TD = self.S0 + self.U * 0.72 * (self.S1 - self.S0)        # departure time
        self.DUR = 0.28 * (self.S1 - self.S0)                          # travel time
        rf, pf = np.hypot(self.X, self.Z), np.arctan2(self.Z, self.X)
        pdep = ps + self.OM * self.TD
        self.DELTA = wrap(pf - pdep - 2.4) + 2.4                       # swirl ~2.4 rad extra on the way in
        self.WOB = rng.uniform(0, TAU, n)

        # handy dot sets for lightning and embers: the head's outline above the crescent
        hd = (self.PART == PARTS.index("head")) & (self.EDGE > 0)
        self.blade = np.flatnonzero(hd & (self.Y > 0.95))
        self.tips = {"c": [0.0, SPEAR_TIP, 0.0], "l": [-TIP_R[0], TIP_R[1], 0.0], "r": [TIP_R[0], TIP_R[1], 0.0]}

        self._build_dynamic(rng)

    # ----------------------------------------------------------------- build
    def _add(self, part, x, y, z, nrm, *, stage, u, mat, al, mode=0, sizes=(0.55, 0.33, 0.12), edge=0.0):
        rng, B, n = self.rng, self._buf, len(x)
        B["X"].append(np.asarray(x, float)); B["Y"].append(np.asarray(y, float)); B["Z"].append(np.asarray(z, float))
        nrm = _unit(np.asarray(nrm, float))
        B["NX"].append(nrm[:, 0]); B["NY"].append(nrm[:, 1]); B["NZ"].append(nrm[:, 2])
        B["U"].append(np.clip(np.broadcast_to(u, (n,)).astype(float), 0, 1))
        B["S0"].append(np.full(n, stage[0])); B["S1"].append(np.full(n, stage[1]))
        B["MT"].append(np.clip(np.broadcast_to(mat, (n,)) + rng.normal(0, 0.006, n), 0, 1))
        B["SZ"].append(rng.choice(SIZES, n, p=sizes))
        B["AL"].append(np.broadcast_to(al, (n,)) * (0.75 + 0.25 * rng.random(n)))
        B["MODE"].append(np.full(n, mode))
        B["PART"].append(np.full(n, PARTS.index(part)))
        B["EDGE"].append(np.broadcast_to(edge, (n,)).astype(float))

    def _cyl(self, part, y0, y1, r, k, stage, mat, al, u=None, mode=0, sheen=0.35, keep=None):
        rng = self.rng
        y = rng.uniform(y0, y1, k)
        if keep is not None:
            y = y[keep(y)]
            k = len(y)
        a = rng.uniform(0, TAU, k)
        rr = np.broadcast_to(r(y) if callable(r) else r, (k,))
        nrm = np.stack([np.cos(a), np.zeros(k), np.sin(a)], 1)
        bright = rng.random(k) < sheen                                 # a few brighter specks = sheen
        self._add(part, rr * np.cos(a), y, rr * np.sin(a), nrm, stage=stage,
                  u=(y - y0) / max(y1 - y0, 1e-6) if u is None else u,
                  mat=np.where(bright, mat + 0.04, mat), al=np.where(bright, al, al * 0.55), mode=mode)

    def _ring(self, part, y, r, k, stage, mat, al, w=0.004):
        rng = self.rng
        a = rng.uniform(0, TAU, k)
        rr = r + rng.normal(0, w, k)
        yy = y + rng.normal(0, w, k)
        self._add(part, rr * np.cos(a), yy, rr * np.sin(a), np.stack([np.cos(a), np.zeros(k), np.sin(a)], 1),
                  stage=stage, u=a / TAU, mat=mat, al=al, sizes=(0.35, 0.45, 0.2))

    def _head(self, n):
        """The embossed head plate, grown outward from the fork."""
        rng = self.rng
        hf = self.hf = HeadField()
        stage = (5.8, 9.4)
        reach = 1.45

        def put(rows, cols, side, zf, mat, al, edge=0.0, sizes=(0.55, 0.33, 0.12), nrm=None):
            r, c = hf.sample(rows, cols)
            x, y = to_model(cols, rows)
            h = hf.h[r, c]
            z = side * (0.004 + zf * h)
            if nrm is None:
                nrm = hf.normals(rows, cols, side)
            u = np.hypot(x - FORK_BASE[0], (y - FORK_BASE[1]) * 0.9) / reach
            self._add("head", x, y, z, nrm, stage=stage, u=u, mat=mat, al=al, mode=1, sizes=sizes, edge=edge)

        # faces (front and back), brighter on the bevel crest
        k = n(26000)
        rows, cols = hf.pick(hf.mask > 0, k, rng)
        side = rng.choice([-1.0, 1.0], k)
        r, c = hf.sample(rows, cols)
        h = hf.h[r, c]
        put(rows, cols, side, 0.011, M["metal"] - 0.02 + 0.03 * h, 0.22 + 0.16 * h)

        # outline: the bright rim of the plate, normals pointing outward
        k = n(9000)
        i = rng.integers(0, len(hf.contour), k)
        cols, rows = hf.contour[i, 0] + rng.normal(0, 0.4, k), hf.contour[i, 1] + rng.normal(0, 0.4, k)
        r, c = hf.sample(rows, cols)
        out = np.stack([-hf.gx[r, c], hf.gy[r, c], np.zeros(k)], 1)
        out[np.linalg.norm(out, axis=1) < 1e-6] = [0, 1, 0]
        side = rng.uniform(-1, 1, k)
        put(rows, cols, side, 0.0, M["edge"], 0.95, edge=1.0, sizes=(0.4, 0.45, 0.15), nrm=out)

        # two engraved contours (filigree) and the raised ridge, on both faces
        for dist, k, al, mt in ((15.0, 7000, 0.85, M["edge"]), (33.0, 4200, 0.70, M["edge"] - 0.02)):
            rows, cols = hf.pick(np.abs(hf.dist - dist) < 0.7, n(k), rng)
            put(rows, cols, rng.choice([-1.0, 1.0], len(rows)), 0.012, mt, al, sizes=(0.5, 0.4, 0.1))
        rows, cols = hf.pick(hf.ridge, n(3200), rng)
        put(rows, cols, rng.choice([-1.0, 1.0], len(rows)), 0.016, M["edge"], 0.9, sizes=(0.3, 0.5, 0.2))

        # beading along the crescent: a row of small domes between the engraved lines
        sel = (np.abs(hf.dist - 24.0) < 0.7)
        rr, cc = np.nonzero(sel)
        xm, ym = to_model(cc, rr)
        keep = ym < 0.86
        rr, cc = rr[keep], cc[keep]
        order = np.argsort(np.arctan2(to_model(cc, rr)[1] - 1.1, to_model(cc, rr)[0]))
        rr, cc = rr[order], cc[order]
        step = max(1, len(rr) // 46)
        centres = np.stack([rr[::step], cc[::step]], 1)
        kb = 26
        for side in (-1.0, 1.0):
            rows = np.repeat(centres[:, 0], kb) + rng.normal(0, 3.2, len(centres) * kb)
            cols = np.repeat(centres[:, 1], kb) + rng.normal(0, 3.2, len(centres) * kb)
            put(rows, cols, np.full(len(rows), side), 0.016, M["edge"], 0.75, sizes=(0.3, 0.5, 0.2))

    def _build(self, rng):
        d = self.d
        n = lambda k: max(16, int(k * d))

        # shaft: a long staff, gathering from the bottom up (hidden where the damaru's knot is)
        keep = lambda y: np.abs(y - DAM_Y) > 0.03
        self._cyl("shaft", -1.72, 0.47, 0.030, n(15000), (1.0, 5.6), M["shaft"], 0.55, keep=keep)
        k = n(2400)
        a = rng.choice(np.linspace(0, TAU, 10, endpoint=False), k) + rng.normal(0, 0.03, k)
        y = rng.uniform(-1.72, 0.47, k)
        self._add("shaft", 0.0305 * np.cos(a), y, 0.0305 * np.sin(a), np.stack([np.cos(a), 0 * a, np.sin(a)], 1),
                  stage=(1.0, 5.6), u=(y + 1.72) / 2.19, mat=M["metal"], al=0.5)

        # ferrule: a pointed spike at the foot
        self._cyl("ferrule", -1.98, -1.72, lambda y: 0.004 + 0.038 * smooth((y + 1.98) / 0.26) ** 0.7,
                  n(2600), (1.0, 3.0), M["metal"], 0.8)
        self._ring("ferrule", -1.72, 0.046, n(700), (1.6, 3.2), M["edge"], 0.9)

        # bead rings along the staff and a wrapped grip
        for y0 in (-1.12, -0.48):
            for dy in (-0.022, 0.0, 0.022):
                self._ring("rings", y0 + dy, 0.040 if dy else 0.046, n(520), (2.4 + (y0 + 1.7) * 1.3, 4.4 + (y0 + 1.7) * 1.3),
                           M["edge"] if dy == 0 else M["metal"], 0.85)
        self._cyl("rings", -0.36, -0.02, lambda y: 0.0335 + 0.0025 * np.cos((y + 0.36) * 160),
                  n(3000), (3.6, 5.2), M["metal"] - 0.03, 0.6)
        for y0 in (0.10, 0.20):
            self._ring("rings", y0, 0.040, n(450), (4.6, 5.6), M["edge"], 0.85)

        # kalash collar under the head, with a lotus lip
        self._cyl("collar", 0.44, 0.575, lambda y: 0.042 + 0.020 * np.sin(np.pi * (y - 0.44) / 0.135),
                  n(3400), (5.0, 6.4), M["metal"], 0.75)
        self._ring("collar", 0.575, 0.050, n(700), (5.4, 6.6), M["edge"], 0.95)
        self._ring("collar", 0.44, 0.046, n(600), (5.0, 6.2), M["edge"], 0.9)
        self._ring("collar", 0.508, 0.063, n(600), (5.2, 6.4), M["edge"], 0.8)

        # the head
        self._head(n)

        # the ruby at the heart of the crescent (it becomes the third eye at the strike)
        k = n(1500)
        a = rng.uniform(0, TAU, k)
        rr = np.sqrt(rng.random(k))
        kind = rng.random(k)
        side = rng.choice([-1.0, 1.0], k)
        facet = np.abs(np.cos(a * 4)) ** 8 > 0.5
        rx, ry = 0.036, 0.046
        x, y = rx * rr * np.cos(a), 0.672 + ry * rr * np.sin(a)
        setting = kind < 0.3
        x = np.where(setting, (rx + 0.006) * np.cos(a), x)
        y = np.where(setting, 0.672 + (ry + 0.006) * np.sin(a), y)
        z = side * (0.018 + 0.010 * np.sqrt(np.clip(1 - rr * rr, 0, 1)))
        nrm = np.stack([x / rx * 0.6, (y - 0.672) / ry * 0.6, side], 1)
        self._add("ruby", x, y, z, nrm, stage=(8.8, 10.0), u=rr,
                  mat=np.where(setting, M["edge"], np.where(facet, M["cloth"] + 0.02, M["cloth"])),
                  al=np.where(setting, 0.95, np.where(facet, 1.0, 0.75)), sizes=(0.3, 0.45, 0.25))

        # damaru, in its own frame: axis along x, waist at the origin
        st = (8.6, 10.6)
        k = n(10000)
        a = rng.uniform(-1, 1, k)
        ph = rng.uniform(0, TAU, k)
        prof = lambda q: DAM_W + (DAM_R - DAM_W) * np.abs(q) ** 0.85
        rad = prof(a)
        dx, dy, dz = a * DAM_H, rad * np.cos(ph), rad * np.sin(ph)
        slope = (DAM_R - DAM_W) / DAM_H
        nrm = np.stack([-np.sign(a) * slope * 0.8, np.cos(ph), np.sin(ph)], 1)
        stripe = (np.cos(ph * 14) > 0.75)
        self._add("damaru", dx, dy, dz, nrm, stage=st, u=(a + 1) / 2, mat=np.where(stripe, M["wood"] + 0.03, M["wood"]),
                  al=np.where(stripe, 0.9, 0.55))
        # drum heads: hide, a painted ring, and a double gold rim
        for sgn in (-1.0, 1.0):
            k = n(3200)
            rr = np.sqrt(rng.random(k)) * DAM_R
            ph = rng.uniform(0, TAU, k)
            ring = np.abs(rr / DAM_R - 0.62) < 0.04
            self._add("damaru", np.full(k, sgn * DAM_H), rr * np.cos(ph), rr * np.sin(ph), np.tile([sgn, 0, 0], (k, 1)),
                      stage=st, u=0.5 + 0.5 * sgn * rr / DAM_R, mat=np.where(ring, M["wood"], M["hide"]),
                      al=np.where(ring, 0.85, 0.40))
            for off, rad2 in ((0.0, DAM_R + 0.004), (-sgn * 0.014, DAM_R - 0.002)):
                k = n(900)
                ph = rng.uniform(0, TAU, k)
                self._add("damaru", np.full(k, sgn * DAM_H + off) + rng.normal(0, 0.002, k),
                          rad2 * np.cos(ph), rad2 * np.sin(ph), np.stack([0 * ph, np.cos(ph), np.sin(ph)], 1),
                          stage=st, u=0.5 + 0.5 * sgn, mat=M["edge"], al=0.95, sizes=(0.35, 0.45, 0.2))
        # red lacing zig-zags from rim to rim across the waist
        k = n(1300)
        j = rng.integers(0, 12, k)
        s = rng.uniform(-1, 1, k)
        ph = j * TAU / 12 + 0.5 * TAU / 12 * (1 - np.abs(s))
        rad = prof(s) + 0.004
        self._add("damaru", s * DAM_H, rad * np.cos(ph), rad * np.sin(ph), np.stack([0 * s, np.cos(ph), np.sin(ph)], 1),
                  stage=(9.0, 10.8), u=(s + 1) / 2, mat=M["cloth"] + 0.03, al=0.45)
        # the red cloth wrapped round the waist, with a knot in front
        k = n(1800)
        ph = rng.uniform(0, TAU, k)
        xx = rng.uniform(-0.05, 0.05, k)
        rad = DAM_W + 0.012 + 0.006 * np.cos(xx * 140 + ph * 2)
        self._add("damaru", xx, rad * np.cos(ph), rad * np.sin(ph), np.stack([0 * ph, np.cos(ph), np.sin(ph)], 1),
                  stage=(9.4, 11.0), u=0.5, mat=M["cloth"], al=0.75)
        k = n(900)
        q = _sphere(rng, k) * (rng.random((k, 1)) ** 0.3)
        self._add("damaru", q[:, 0] * 0.036, q[:, 1] * 0.03 - 0.012, 0.046 + q[:, 2] * 0.022, q,
                  stage=(9.6, 11.0), u=0.5, mat=M["cloth"], al=0.85)

    def _build_dynamic(self, rng):
        n = lambda k: max(16, int(k * self.d))
        # ribbons: fixed (s, v) per dot so the cloth does not shimmer
        self.ribbons = []
        for j, (L, w0, ph) in enumerate(((0.95, 0.052, 0.0), (1.20, 0.064, 1.9), (0.78, 0.045, 3.7))):
            k = n(2800)
            s = rng.random(k) ** 0.9
            edge = rng.random(k) < 0.38
            v = np.where(edge, rng.choice([-1.0, 1.0], k), rng.uniform(-1, 1, k))
            self.ribbons.append(dict(L=L, w0=w0, ph=ph, j=j, s=s, v=v, edge=edge,
                                     al=np.where(edge, 0.9, 0.38) * (0.75 + 0.25 * rng.random(k)),
                                     sz=rng.choice(SIZES, k, p=(0.5, 0.38, 0.12))))
        # mala: 50 rudraksha beads in a loop
        self.mala_curve = Curve([(KNOT[0], KNOT[1]), (-0.16, 0.13), (-0.30, -0.05), (-0.36, -0.24),
                                 (-0.30, -0.42), (-0.16, -0.47), (-0.05, -0.36), (MALA_END[0], MALA_END[1])])
        self.n_beads = 50
        kb = 44
        self.bead_q = _sphere(rng, n(kb) * self.n_beads).reshape(self.n_beads, -1, 3)
        self.bead_r = 0.0175
        self.knock_q = _sphere(rng, n(60) * 2).reshape(2, -1, 3)

    # ------------------------------------------------------------ the damaru rig
    @staticmethod
    def damaru_pose(twist):
        a = twist
        ca, sa = np.cos(a), np.sin(a)
        return np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])

    def _damaru_world(self, twist):
        R = self.damaru_pose(twist)
        p = (self.DL + np.array([0, 0, DAM_Z])) @ R.T + np.array([0, DAM_Y, 0])
        return p, self.DN @ R.T

    def damaru_heads(self, twist):
        R = self.damaru_pose(twist)
        return [R @ np.array([s * DAM_H, 0, DAM_Z]) + np.array([0, DAM_Y, 0]) for s in (-1.0, 1.0)]

    # ------------------------------------------------------------- dynamic
    def _dynamic(self, t, twist, grow):
        """Ribbons, mala and knockers: positions, normals, alpha, material, size."""
        P, N, A, Mt, S = [], [], [], [], []
        R = self.damaru_pose(twist)
        knot = R @ (KNOT - np.array([0, DAM_Y, 0])) + np.array([0, DAM_Y, 0])

        # cloth ribbons hanging from the knot, fluttering
        g_rib = smooth((t - 10.0) / 1.6)
        for rb in self.ribbons:
            gj = float(smooth((t - 10.0 - 0.2 * rb["j"]) / 1.4))
            if gj <= 0:
                continue
            s, v = rb["s"] * gj, rb["v"]
            ph, L, j = rb["ph"], rb["L"], rb["j"]
            amp = 0.05 + 0.02 * j
            x = knot[0] - (0.05 + 0.06 * j) * s - 0.10 * s * s + amp * s * np.sin(TAU * 1.2 * s - 2.1 * t + ph)
            y = knot[1] - L * s
            z = knot[2] + 0.04 * s + 0.06 * s * np.sin(TAU * 0.9 * s - 1.7 * t + ph * 1.3)
            th = 0.3 + 1.7 * s + 0.8 * np.sin(TAU * 0.7 * s - 1.5 * t + ph)
            across = np.stack([np.cos(th), np.zeros_like(th), np.sin(th)], 1)
            w = rb["w0"] * (0.55 + 0.6 * s) * np.clip((1 - rb["s"]) / 0.14, 0, 1) * np.clip(s / 0.03, 0.4, 1)
            pos = np.stack([x, y, z], 1) + across * (v * w)[:, None]
            tan = _unit(np.stack([-(0.05 + 0.06 * j) - 0.2 * s, np.full_like(s, -L), 0.04 + 0 * s], 1))
            nrm = _unit(np.cross(tan, across))
            P.append(pos); N.append(nrm); A.append(rb["al"] * g_rib)
            Mt.append(np.where(rb["edge"], M["cloth"] + 0.01, M["cloth"])); S.append(rb["sz"])

        # rudraksha mala swinging in a loop
        gm = smooth((t - 10.3) / 1.4)
        if gm > 0:
            u = (np.arange(self.n_beads) + 0.5) / self.n_beads
            c, _ = self.mala_curve.at(u)
            sw = 0.05 * np.sin(1.3 * t) + 0.6 * twist
            dz = 0.05 * np.sin(1.1 * t + 0.5) * np.sin(np.pi * u)
            rel = c - np.array([knot[0], knot[1]])
            hang = np.sin(np.pi * u)                                    # ends are tied, the middle swings
            ca, sa = np.cos(sw * hang), np.sin(sw * hang)
            cx = knot[0] + rel[:, 0] * ca - rel[:, 1] * sa
            cy = knot[1] + rel[:, 0] * sa + rel[:, 1] * ca
            cz = KNOT[2] - 0.015 + (MALA_END[2] - KNOT[2] + 0.015) * u + dz + 0.06 * hang
            vis = smooth((gm * 1.15 - u) / 0.06)                        # beads appear one after another
            q = self.bead_q
            pos = np.stack([cx, cy, cz], 1)[:, None, :] + q * self.bead_r
            P.append(pos.reshape(-1, 3)); N.append(q.reshape(-1, 3))
            A.append((np.repeat(vis, q.shape[1]) * 1.1))
            big = np.repeat(np.arange(self.n_beads) % 9 == 0, q.shape[1])
            Mt.append(np.where(big, M["wood"] + 0.03, M["wood"])); S.append(np.full(q.shape[0] * q.shape[1], 2.0))

        # the two knocker cords with their beads, swinging with the twist
        gk = smooth((t - 10.6) / 0.8)
        if gk > 0:
            base = R @ np.array([0, -DAM_W - 0.01, DAM_Z]) + np.array([0, DAM_Y, 0])
            for i, sgn in enumerate((-1.0, 1.0)):
                ang = 0.55 + 1.6 * twist * sgn + 0.12 * np.sin(2.3 * t + i)
                dirm = R @ _unit(np.array([sgn * np.sin(ang), -np.cos(ang), 0.35]))
                s = np.linspace(0, 1, 70)
                cord = base + dirm * 0.19 * s[:, None]
                P.append(cord); N.append(np.tile([0, 0, 1.0], (len(s), 1))); A.append(np.full(len(s), 0.7 * gk))
                Mt.append(np.full(len(s), M["cloth"])); S.append(np.full(len(s), 1.0))
                q = self.knock_q[i]
                P.append(base + dirm * 0.205 + q * 0.022); N.append(q); A.append(np.full(len(q), 0.9 * gk))
                Mt.append(np.full(len(q), M["wood"])); S.append(np.full(len(q), 2.0))
        if not P:
            return None
        return np.vstack(P), np.vstack(N), np.concatenate(A), np.concatenate(Mt), np.concatenate(S)

    # ------------------------------------------------------------------ frame
    def points(self, t, view, power=0.0, flare=0.0, twist=0.0, intro=1.0, glow=0.0):
        """World 2D positions, alpha, material, size for every trishul dot this frame."""
        X, Y, Z = self.X.copy(), self.Y.copy(), self.Z.copy()
        NX, NY, NZ = self.NX.copy(), self.NY.copy(), self.NZ.copy()
        dp, dn = self._damaru_world(twist)
        X[self.dam], Y[self.dam], Z[self.dam] = dp.T
        NX[self.dam], NY[self.dam], NZ[self.dam] = dn.T

        p = np.clip((t - self.TD) / self.DUR, 0.0, 1.0)
        e = p * p * (3 - 2 * p)
        gather = self.MODE == 0

        # gathering dots: cylindrical spiral from the ash to their place
        rf, pf = np.hypot(X, Z), np.arctan2(Z, X)
        before = p <= 0
        phi = np.where(before, self.PS + self.OM * t, pf - self.DELTA * (1 - e))
        r = self.RS + (rf - self.RS) * e
        yy = self.YS + (Y - self.YS) * (e ** 0.85)
        wob = (1 - e) * 0.035
        gx = r * np.cos(phi) + wob * np.sin(t * 1.3 + self.WOB)
        gz = r * np.sin(phi)
        gy = yy + wob * np.cos(t * 1.1 + self.WOB) + np.where(before, 0.03 * np.sin(t * 0.4 + self.WOB), 0)
        X = np.where(gather, gx, X)
        Y = np.where(gather, gy, Y)
        Z = np.where(gather, gz, Z)

        pos, _ = view.project(X, Y, Z)
        n = np.stack(view.rotate(NX, NY, NZ), 1)
        al = self.AL * shade(n)
        mt = self.MT.copy()
        sz = self.SZ.copy()

        # gathering: dim ash that warms into metal as it lands
        ash_a = 0.5 * intro * (0.6 + 0.4 * np.sin(t * 2 + self.TW))
        al = np.where(gather, ash_a + (al - ash_a) * e ** 1.5, al)
        mt = np.where(gather, M["ash"] + (mt - M["ash"]) * e ** 2, mt)
        sz = np.where(gather & (e < 0.9), np.minimum(sz, 2.0), sz)
        land = gather & (p > 0.75) & (p < 1)
        al = np.where(land, al * 1.6, al)

        # growing dots: invisible until the molten front reaches them
        grow = ~gather
        front = grow & (p > 0) & (p < 1)
        al = np.where(grow, al * smooth(p * 2.5), al)
        mt = np.where(front, M["core"] - 0.04 * p, mt)
        al = np.where(front, al + 0.45 * (1 - p), al)
        sz = np.where(front, 3.0, sz)

        # energy: once awake the head's rim hums with blue light
        if power > 0:
            edge = self.EDGE > 0
            hum = power * (0.55 + 0.45 * np.sin(t * 5.0 - self.U * 9.0 + self.TW * 0.3))
            mt = np.where(edge, mt + (M["bolt"] - mt) * np.clip(hum * 0.7, 0, 1), mt)
            al = np.where(edge, al + 0.45 * hum * np.clip(self.U, 0.2, 1), al)
        # the ruby becomes the third eye: it blazes white-blue at the strike
        if flare > 0:
            rb = self.ruby
            mt[rb] = mt[rb] + (M["core"] - mt[rb]) * min(1.0, flare)
            al[rb] = al[rb] * (1 + 1.5 * flare)
            sz[rb] = np.where(flare > 0.3, 3.0, sz[rb])
        if glow > 0:
            al = al * (1 + glow)

        tw = 0.85 + 0.15 * np.sin(t * 3.0 + self.TW)
        out = [(pos, al * tw, mt, sz)]

        dyn = self._dynamic(t, twist, 1.0)
        if dyn is not None:
            dP, dN, dA, dM, dS = dyn
            wp, _ = view.project(dP[:, 0], dP[:, 1], dP[:, 2])
            dn = np.stack(view.rotate(dN[:, 0], dN[:, 1], dN[:, 2]), 1)
            out.append((wp, dA * shade(dn, two_sided=True) * (1 + glow), dM, dS))

        return (np.vstack([o[0] for o in out]), np.concatenate([o[1] for o in out]).astype(_f),
                np.concatenate([o[2] for o in out]).astype(_f), np.concatenate([o[3] for o in out]).astype(_f))

    def model_of(self, idx):
        return self.X[idx], self.Y[idx], self.Z[idx]
