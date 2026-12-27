"""Vasuki as a cloud of surface particles (surfels).

Every part of the serpent is a parametric surface sampled at an even spacing ``H`` (world units).
Each particle stores its position, normal, colour and material, plus the data the formation needs:
when it lands (``tb``), how long it flies (``fl``), which neck it belongs to (``grp``) and how much it
bends with that neck (``w``). Scales, ventral plates and the gold inlay are baked into the normals
and colours, so the renderer only has to light them.

Coordinates: y is up, the floor is y = 0, the camera looks from +z towards -z.
"""
import numpy as np

from . import patterns as pat

f32 = np.float32
UP = np.array([0.0, 1.0, 0.0])

# material = (specular, shininess, metal, emission)
PEARL = (0.35, 38.0, 0.0, 0.0)
IVORY = (0.30, 30.0, 0.0, 0.0)
GOLD = (1.00, 90.0, 1.0, 0.0)
JEWEL = (1.10, 260.0, 0.0, 0.0)
EYE = (1.20, 300.0, 0.0, 1.0)
TONGUE = (0.60, 80.0, 0.0, 0.0)

GOLD_RGB = np.array([1.00, 0.74, 0.30])
PEARL_RGB = np.array([0.93, 0.90, 0.84])
IVORY_RGB = np.array([0.96, 0.92, 0.82])


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def bezier(p0, p1, p2, p3, n):
    t = np.linspace(0, 1, n)[:, None]
    return ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3


def resample(pts, n):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, pts[:, k]) for k in range(3)], 1)


# ======================================================================= cloud
class Cloud:
    KEYS = ("P1", "P0", "N", "alb", "mat", "rad", "tb", "fl", "grp", "w", "tt", "part")

    def __init__(self, H):
        self.H = H
        self.parts = []
        self.names = []
        self.groups = {}   # group id -> dict(pivot, fwd, up, head_len)

    def add(self, name, P, N, alb, mat, tb, grp=0, w=0.0, P0=None, tt=None, fl=None, rad=None, rng=None):
        n = len(P)
        if n == 0:
            return
        rng = rng or np.random.default_rng(len(self.parts) * 7919 + 3)
        b = lambda v, k: np.broadcast_to(np.asarray(v, float), (n, k)) if k > 1 else np.broadcast_to(np.asarray(v, float), (n,))
        if name not in self.names:
            self.names.append(name)
        d = dict(
            P1=np.asarray(P, f32), P0=np.asarray(P if P0 is None else P0, f32), N=np.asarray(unit(N), f32),
            alb=np.array(b(alb, 3), f32), mat=np.array(b(mat, 4), f32),
            rad=np.array(b(self.H * 0.78 if rad is None else rad, 1), f32),
            tb=np.array(b(tb, 1), f32),
            fl=np.array(b(fl, 1), f32) if fl is not None else rng.uniform(1.05, 1.75, n).astype(f32),
            grp=np.array(b(grp, 1), np.int32), w=np.array(b(w, 1), f32),
            tt=np.array(b(-1.0 if tt is None else tt, 1), f32),
            part=np.full(n, self.names.index(name), np.int32),
        )
        self.parts.append(d)

    def build(self):
        out = {k: np.concatenate([p[k] for p in self.parts]) for k in self.KEYS}
        for k in ("P1", "P0", "N", "alb", "mat"):
            out[k] = np.ascontiguousarray(out[k], f32)
        return out



def even_angles(speed_fn, ring_params, nth, stagger):
    """Angles that are evenly spaced by arc length around each ring.
    speed_fn(ring_index_array, theta_array) -> |dP/dtheta| for those rings."""
    nr = len(nth)
    K = 256
    th = np.linspace(0, 2 * np.pi, K + 1)
    ri = np.repeat(np.arange(nr), K + 1)
    sp = speed_fn(ri, np.tile(th, nr)).reshape(nr, K + 1)
    seg = 0.5 * (sp[:, 1:] + sp[:, :-1]) * (2 * np.pi / K)
    cum = np.concatenate([np.zeros((nr, 1)), np.cumsum(seg, 1)], 1)
    cum /= cum[:, -1:]
    ridx = np.repeat(np.arange(nr), nth)
    j = np.arange(len(ridx)) - np.repeat(np.cumsum(nth) - nth, nth)
    target = (j + 0.5 * stagger[ridx]) / nth[ridx]
    key = (ridx + np.clip(cum[ridx, 0] * 0, 0, 0)).astype(float)
    flat = (np.arange(nr)[:, None] * 2.0 + cum).ravel()
    q = ridx * 2.0 + target
    k = np.clip(np.searchsorted(flat, q) - 1, 0, len(flat) - 2)
    f0, f1 = flat[k], flat[k + 1]
    u = np.clip((q - f0) / np.maximum(f1 - f0, 1e-12), 0, 1)
    tk = np.tile(th, nr)
    return ridx, tk[k] + (tk[k + 1] - tk[k]) * u

# ======================================================================= tube
class Tube:
    """A swept elliptic tube: centre line, half-width ``a`` (sideways), half-depth ``b`` (towards the
    belly, the 'ventral' vector ``V``) and a hood bend ``kap`` that curls wide hoods into a shield."""

    def __init__(self, cl, a, b, V, kap=None, a_closed=None):
        cl = np.asarray(cl, float)
        seg = np.linalg.norm(np.diff(cl, axis=0), axis=1)
        self.S = np.r_[0, np.cumsum(seg)]
        self.L = self.S[-1]
        self.c = cl
        T = np.gradient(cl, self.S, axis=0)
        self.T = unit(T)
        Vt = np.asarray(V, float) - (np.sum(V * self.T, 1, keepdims=True)) * self.T
        self.V = unit(Vt)
        self.Lat = unit(np.cross(self.T, self.V))
        self.a = np.asarray(a, float)
        self.b = np.asarray(b, float)
        self.kap = np.zeros_like(self.a) if kap is None else np.asarray(kap, float)
        self.a0 = self.a if a_closed is None else np.asarray(a_closed, float)

    def _i(self, arr, s):
        if arr.ndim == 1:
            return np.interp(s, self.S, arr)
        return np.stack([np.interp(s, self.S, arr[:, k]) for k in range(arr.shape[1])], -1)

    def eval(self, s, th, closed=False):
        c, L, V = self._i(self.c, s), unit(self._i(self.Lat, s)), unit(self._i(self.V, s))
        a = self._i(self.a0 if closed else self.a, s)
        b, k = self._i(self.b, s), self._i(self.kap, s)
        ct, st = np.cos(th), np.sin(th)
        return c + (a * ct)[:, None] * L + (b * st - k * a * ct * ct)[:, None] * V

    def sample(self, H, s0=0.0, s1=None, th_keep=None):
        """Points every H along and around. Returns dict with P, P0, N, s, th, per (perimeter)."""
        s1 = self.L if s1 is None else s1
        rings = np.arange(s0 + H * 0.5, s1, H)
        a = np.interp(rings, self.S, self.a)
        b = np.interp(rings, self.S, self.b)
        per = np.pi * (3 * (a + b) - np.sqrt((3 * a + b) * (a + 3 * b)))
        nth = np.maximum(10, np.ceil(per / H)).astype(int)
        kap = np.interp(rings, self.S, self.kap)

        def speed(ri, t):
            aa, bb, kk = a[ri], b[ri], kap[ri]
            dx = -aa * np.sin(t)
            dy = bb * np.cos(t) + 2 * kk * aa * np.cos(t) * np.sin(t)
            return np.sqrt(dx * dx + dy * dy) + 1e-6

        ridx, th = even_angles(speed, None, nth, (np.arange(len(rings)) % 2).astype(float))
        s = rings[ridx]
        if th_keep is not None:
            m = th_keep(s, th)
            s, th, ridx = s[m], th[m], ridx[m]
        P = self.eval(s, th)
        e = H * 0.35
        ds = self.eval(np.minimum(s + e, self.L), th) - self.eval(np.maximum(s - e, 0), th)
        dth = self.eval(s, th + 0.02) - self.eval(s, th - 0.02)
        N = unit(np.cross(dth, ds))
        out = P - self._i(self.c, s)
        flip = np.sum(N * out, 1) < 0
        N[flip] *= -1
        return dict(P=P, P0=self.eval(s, th, closed=True), N=N, s=s, th=th, per=per[ridx],
                    Ts=unit(ds), Tth=unit(dth))


def ventral_field(T, F, Hdown, beta):
    """Belly direction: towards the viewer on the upright neck, turning to 'down' through the bend."""
    v = (1 - beta)[:, None] * F + beta[:, None] * Hdown
    return v


# ======================================================================= the serpent
class Vasuki:
    """Seven hooded heads on one body coiled on a temple floor."""

    BODY_R = 118.0

    def __init__(self, H=1.5, seed=11, timing=None):
        self.H = H
        self.rng = np.random.default_rng(seed)
        self.cloud = Cloud(H)
        self.tm = dict(coil0=2.2, coil1=6.4, neck0=6.2, side0=7.4, side_gap=0.55, neck_dur=1.9,
                       crown0=11.2, crown1=13.6, eyes=13.9)
        if timing:
            self.tm.update(timing)
        self.heads = []
        self._body()
        self._necks()

    # ------------------------------------------------------------- body
    def _body(self):
        R0, R1, rb = 560.0, 250.0, self.BODY_R
        turns = 2.25
        phi = np.linspace(-1.25, turns * 2 * np.pi, 1400)
        u = np.clip(phi / (turns * 2 * np.pi), 0, 1)
        r = R0 - (R0 - R1) * u + np.where(phi < 0, -phi * 70, 0)
        # body radius: thin tail tip -> full body
        rad = np.interp(phi, [-1.25, -0.6, 1.0, 4.0, 14.2], [6, 22, 52, rb, rb * 0.97])
        lift = 1.22 * rb * np.clip((phi - 3.4) / (2 * np.pi), 0, None)
        y = rad * 0.92 + lift
        x = r * np.sin(phi + 0.35)
        z = r * np.cos(phi + 0.35)
        spiral = np.stack([x, y, z], 1)
        end = spiral[-1]
        Tend = unit(spiral[-1] - spiral[-8])
        J = np.array([0.0, 700.0, -40.0])
        rise = bezier(end, end + Tend * 260 + UP * 40, J - UP * 330, J, 260)[1:]
        cl = np.vstack([spiral, rise])
        cl = resample(cl, 2400)
        n_sp = len(spiral)
        # radius along the resampled line
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cl, axis=0), axis=1))]
        d_sp = np.r_[0, np.cumsum(np.linalg.norm(np.diff(spiral, axis=0), axis=1))][-1]
        a = np.where(seg <= d_sp, np.interp(seg, np.r_[0, np.cumsum(np.linalg.norm(np.diff(spiral, axis=0), axis=1))], rad),
                     np.interp(seg, [d_sp, seg[-1]], [rad[-1], 110.0]))
        # belly faces the floor on the coils and the viewer on the rising trunk
        rise_frac = smooth((seg - d_sp) / (seg[-1] - d_sp) * 1.4)
        V = ventral_field(None, np.tile([0, 0, 1.0], (len(cl), 1)), np.tile([0, -1.0, 0], (len(cl), 1)), 1 - rise_frac)
        self.body = Tube(cl, a, a * 0.93, V)
        self.J = J
        self.body_len = self.body.L
        self.coil_len = d_sp

        def keep(s, th):
            # drop the belly that rests on the floor / on the coil below (never seen)
            on_floor = (s < d_sp) & (np.sin(th) > 0.82)
            return ~on_floor

        smp = self.body.sample(self.H, th_keep=keep)
        s = smp["s"]
        frac = s / self.body.L
        tb = np.interp(frac, [0, d_sp / self.body.L, 1], [self.tm["coil0"], self.tm["coil1"] - 0.6, self.tm["coil1"]])
        tb = tb + self.rng.uniform(0, 0.35, len(s))
        alb, mat, N = pat.skin(smp, self.rng, kind="body", gold_region=self._body_gold(smp))
        self.cloud.add("body", smp["P"], N, alb, mat, tb, grp=0, w=0.0, rng=self.rng)

    def _body_gold(self, smp):
        """Gold inlay: vines on the back of the coils and rings of filigree every few turns."""
        return "vine"

    # ------------------------------------------------------------- necks
    def _neck_specs(self):
        C0 = np.array([0.0, 1050.0, -120.0])
        R = 370.0
        specs = [dict(id=1, ang=0.0, central=True)]
        for k, ang in enumerate((27, -27, 62, -62, 98, -98)):
            specs.append(dict(id=k + 2, ang=np.radians(ang), central=False, rank=k // 2))
        for sp in specs:
            if sp["central"]:
                sp.update(Q=np.array([0.0, 1075.0, 55.0]), U=unit([0, 1, 0.10]), F=unit([0, -0.30, 1.0]),
                          scale=1.42, hood=225.0, base=110.0)
            else:
                a = sp["ang"]
                Q = C0 + R * np.array([np.sin(a), np.cos(a), 0.0]) + np.array([0, 0, -18.0 * sp["rank"]])
                sp.update(Q=Q, U=unit([np.sin(a) * 0.6, np.cos(a) * 0.6 + 0.7, 0.05]),
                          F=unit([np.sin(a) * 0.30, -0.28, 1.0]), scale=1.18 - 0.05 * sp["rank"],
                          hood=132.0 - 6 * sp["rank"], base=78.0)
        return specs

    def _necks(self):
        tm = self.tm
        order = [1, 2, 3, 4, 5, 6, 7]
        for sp in self._neck_specs():
            gid = sp["id"]
            sc = sp["scale"]
            F, U, Q = sp["F"], sp["U"], sp["Q"]
            Hu = unit(UP - np.dot(UP, F) * F)
            if sp["central"]:
                B = self.J
                P1 = B + UP * 120 + np.array([0, 0, 30.0])
            else:
                side = np.sign(np.sin(sp["ang"]))
                B = self.J + np.array([side * (20 + 12 * sp["rank"]), 110.0 + 20 * sp["rank"], -60.0 - 12 * sp["rank"]])
                P1 = B + UP * 150 + np.array([np.sin(sp["ang"]) * 90, 0, -10])
            P2 = Q - U * (230 if sp["central"] else 170)
            up_part = bezier(B, P1, P2, Q, 220)
            # bend from U to F over a short arc
            rb = 48.0 * sc
            ang = np.arccos(np.clip(np.dot(U, F), -1, 1))
            axis = unit(np.cross(U, F))
            nb = 40
            bend = []
            pos = Q.copy()
            d = U.copy()
            step = rb * ang / nb
            for i in range(nb):
                th = ang * (i + 1) / nb
                d = U * np.cos(th) + np.cross(axis, U) * np.sin(th) + axis * np.dot(axis, U) * (1 - np.cos(th))
                pos = pos + d * step
                bend.append(pos.copy())
            cl = np.vstack([up_part, np.array(bend)])
            cl = resample(cl, 600)
            S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cl, axis=0), axis=1))]
            L = S[-1]
            Lup = np.r_[0, np.cumsum(np.linalg.norm(np.diff(up_part, axis=0), axis=1))][-1]
            u = S / L
            hw, hh = 66.0 * sc, 38.0 * sc   # head half-width / half-height at its back
            base = sp["base"]
            neck_r = np.interp(S, [0, Lup * 0.55, Lup, L], [base, base * 0.86, hw * 0.92, hw * 0.98])
            # hood: wide, thin shield on the upright part just below the bend
            hs0 = Lup * 0.40
            hx = np.clip((S - hs0) / (L - hs0), 0, 1)
            bump = np.interp(hx, [0, 0.25, 0.55, 0.78, 0.9, 1.0], [0, 0.55, 1.0, 0.92, 0.55, 0.0])
            bump = bump * bump * (3 - 2 * bump)
            hood = sp["hood"]
            a = neck_r + (hood - neck_r) * bump
            b = np.interp(S, [0, Lup * 0.5, Lup, L], [base * 0.9, base * 0.62, hh * 0.95, hh * 0.98]) * (1 - 0.45 * bump)
            kap = 0.22 * bump
            a_closed = neck_r + (a - neck_r) * 0.38
            beta = smooth((S - Lup) / max(L - Lup, 1))
            Hdown = np.tile(-Hu, (len(cl), 1))
            V = ventral_field(None, np.tile(F, (len(cl), 1)), Hdown, beta)
            tube = Tube(cl, a, b, V, kap=kap, a_closed=a_closed)
            smp = tube.sample(self.H)
            s = smp["s"]
            # timing: necks grow from the base up
            if sp["central"]:
                t0 = tm["neck0"]
            else:
                t0 = tm["side0"] + tm["side_gap"] * (gid - 2) * 0.5 + 0.12 * ((gid - 2) % 2)
            t1 = t0 + tm["neck_dur"]
            tb = t0 + (t1 - t0) * (s / L) + self.rng.uniform(0, 0.25, len(s))
            w = smooth(s / L) ** 1.2
            gold = "hood_border"
            alb, mat, N = pat.skin(smp, self.rng, kind="neck", hood=np.interp(s, S, bump), central=sp["central"])
            self.cloud.add(f"neck{gid}", smp["P"], N, alb, mat, tb, grp=gid, w=w, P0=smp["P0"], rng=self.rng)
            # head frame at the end of the neck
            end = cl[-1]
            Hf = unit(cl[-1] - cl[-4])
            Hu2 = unit(Hu - np.dot(Hu, Hf) * Hf)
            Hl = unit(np.cross(Hu2, Hf))
            head = dict(id=gid, origin=end - Hf * 18 * sc, f=Hf, u=Hu2, l=Hl, sc=sc, t1=t1,
                        central=sp["central"], pivot=B + (Q - B) * 0.25)
            self.heads.append(head)
            self.cloud.groups[gid] = dict(pivot=B, fwd=Hf, up=Hu2, lat=Hl, head=end, sc=sc)
            self._collar(tube, Lup, gid, sc, t1, sp["central"])
            self._head(head)

    # ------------------------------------------------------------- jewellery
    def _collar(self, tube, Lup, gid, sc, t1, central):
        """A jewelled gold band around the neck just under the hood."""
        H = self.H
        s0 = Lup * (0.30 if central else 0.36)
        width = 22.0 * sc
        smp = tube.sample(H, s0, s0 + width)
        th = smp["th"]
        P = smp["P"] + smp["N"] * (4.0 * sc)
        x = (smp["s"] - s0) / width
        bead = np.abs(np.sin(th * (30 if central else 24)))
        prof = np.sin(np.pi * x)
        Nn = unit(smp["N"] - smp["Ts"][:, :] * np.cos(np.pi * x)[:, None] * 0.6 - smp["Tth"] * (np.cos(th * (30 if central else 24)) * 0.35 * (np.abs(x - 0.5) < 0.22))[:, None])
        P = P + smp["N"] * (prof * 3.0 * sc)[:, None]
        alb = np.tile(GOLD_RGB, (len(P), 1)) * (0.85 + 0.15 * bead)[:, None]
        tb = t1 + 1.0 + self.rng.uniform(0, 0.4, len(P))
        self.cloud.add(f"collar{gid}", P, Nn, alb, GOLD, tb, grp=gid, w=0.0, rng=self.rng)
        # jewels on the front of the band
        nj = 7 if central else 5
        for k in range(nj):
            thk = np.pi / 2 + (k - (nj - 1) / 2) * (0.34 if central else 0.42)
            c = tube.eval(np.array([s0 + width * 0.5]), np.array([thk]))[0]
            n = unit(c - tube._i(tube.c, np.array([s0 + width * 0.5]))[0])
            r = (9.0 if k == (nj - 1) // 2 else 6.0) * sc
            col = (0.85, 0.06, 0.10) if k % 2 == 0 else (0.94, 0.93, 0.90)
            self._sphere(f"jewel{gid}", c + n * (6 + r * 0.6) * sc, r, col, JEWEL, tb.max() + 0.1, gid, 0.0)
        if central:
            # a pendant drop under the central band
            c = tube.eval(np.array([s0 - 6]), np.array([np.pi / 2]))[0]
            n = unit(c - tube._i(tube.c, np.array([s0]))[0])
            self._sphere("pendant", c + n * 10 - UP * 18, 11.0, (0.85, 0.06, 0.10), JEWEL, tb.max() + 0.2, gid, 0.0)
            self._sphere("pendant", c + n * 8 - UP * 2, 6.0, GOLD_RGB, GOLD, tb.max() + 0.2, gid, 0.0)

    def _sphere(self, name, c, r, col, mat, tb, grp, w, rng=None):
        H = self.H
        n = max(30, int(4 * np.pi * r * r / (H * H) * 1.1))
        i = np.arange(n) + 0.5
        phi = np.arccos(1 - 2 * i / n)
        th = np.pi * (1 + 5 ** 0.5) * i
        N = np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)
        P = np.asarray(c) + N * r
        self.cloud.add(name, P, N, col, mat, tb + self.rng.uniform(0, 0.2, n), grp=grp, w=w,
                       rad=min(self.H * 0.78, r * 0.35), rng=self.rng)
        return P, N

    # ------------------------------------------------------------- head
    def _head(self, hd):
        H, sc = self.H, hd["sc"]
        Lh, hw, hh = 210.0 * sc, 62.0 * sc, 33.0 * sc
        O, F, U, Lt = hd["origin"], hd["f"], hd["u"], hd["l"]

        def width(z):
            # broad jaws at the back, a rounded snout at the front
            base = np.interp(z, [-0.15, 0.0, 0.16, 0.42, 0.62, 0.80, 0.92, 1.0], [0.92, 0.98, 1.03, 0.90, 0.78, 0.62, 0.46, 0.0])
            return hw * base

        def height(z):
            return hh * np.interp(z, [-0.15, 0.0, 0.3, 0.6, 0.82, 0.93, 1.0], [0.98, 1.0, 0.95, 0.84, 0.66, 0.46, 0.0])

        def surf(z, th):
            z = np.asarray(z, float)
            cap = np.sqrt(np.clip(1 - ((z - 0.9) / 0.1).clip(0, None) ** 2, 0, 1))
            w = width(np.minimum(z, 0.9)) * np.where(z > 0.9, cap, 1)
            h = height(np.minimum(z, 0.9)) * np.where(z > 0.9, cap, 1)
            c, s = np.cos(th), np.sin(th)
            p = 2.0 / 3.3
            x = w * np.sign(c) * np.abs(c) ** p
            y = h * np.sign(s) * np.abs(s) ** p
            y = np.where(y < 0, y * 0.9, y)
            # brows: a ridge over each eye; a slight dip down the middle of the crown
            brow = np.exp(-((z - 0.58) / 0.11) ** 2) * np.exp(-((np.abs(c) - 0.72) / 0.16) ** 2) * (s > 0) * hh * 0.26
            mid = np.exp(-(c / 0.25) ** 2) * (s > 0) * hh * 0.05
            y = y + brow - mid
            zz = z * Lh
            return x, y, zz

        # sample on an even grid in arc length
        zd = np.linspace(-0.15, 1.0, 2000)
        xw, yw, zw = surf(zd, np.full_like(zd, 0.6))
        xh, yh, _ = surf(zd, np.full_like(zd, np.pi / 2))
        spd = np.sqrt(np.gradient(zw) ** 2 + np.maximum(np.gradient(xw) ** 2, np.gradient(yh) ** 2))
        cum = np.r_[0, np.cumsum(0.5 * (spd[1:] + spd[:-1]))]
        nz = int(cum[-1] / H) + 1
        z = np.interp(np.linspace(0, cum[-1], nz), cum, zd)
        x0, y0, _ = surf(z, np.zeros_like(z))
        per = np.pi * (3 * (width(np.minimum(z, 0.9)) + height(np.minimum(z, 0.9))) -
                       np.sqrt((3 * width(np.minimum(z, 0.9)) + height(np.minimum(z, 0.9))) * (width(np.minimum(z, 0.9)) + 3 * height(np.minimum(z, 0.9)))))
        per = per * np.where(z > 0.9, np.sqrt(np.clip(1 - ((z - 0.9) / 0.1) ** 2, 0.05, 1)), 1)
        nth = np.maximum(12, np.ceil(per / H)).astype(int)

        def hspeed(ri, t):
            xa, ya, _ = surf(z[ri], t + 0.01)
            xb, yb, _ = surf(z[ri], t - 0.01)
            return np.hypot(xa - xb, ya - yb) / 0.02 + 1e-6

        zi, th = even_angles(hspeed, None, nth, (np.arange(nz) % 2).astype(float))
        zz = z[zi]
        x, y, zl = surf(zz, th)
        e = 0.004
        xa, ya, za = surf(zz + e, th); xb, yb, zb = surf(zz - e, th)
        xc, yc, zc = surf(zz, th + 0.02); xd, yd, zd = surf(zz, th - 0.02)
        dz = np.stack([xa - xb, ya - yb, za - zb], 1)
        dt = np.stack([xc - xd, yc - yd, zc - zd], 1)
        Nl = unit(np.cross(dz, dt))
        outward = np.stack([x, y, np.zeros_like(x)], 1)
        tipdir = np.stack([np.zeros_like(x), np.zeros_like(x), np.clip(zz - 0.85, 0, None)], 1)
        flip = np.sum(Nl * (outward + tipdir * 200), 1) < 0
        Nl[flip] *= -1
        loc = np.stack([x, y, zl], 1)
        alb, mat, Nl = pat.head_skin(loc, Nl, zz, th, hw, hh, Lh, self.rng)
        R = np.stack([Lt, U, F], 1)          # local -> world
        P = O + loc @ R.T
        N = Nl @ R.T
        tb = hd["t1"] - 0.25 + (zz + 0.15) * 0.55 + self.rng.uniform(0, 0.2, len(P))
        self.cloud.add(f"head{hd['id']}", P, N, alb, mat, tb, grp=hd["id"], w=1.0, rng=self.rng)
        self._eyes(hd, surf, Lh, hw, hh, R, O)
        self._tongue(hd, Lh, hw, hh, R, O)
        self._crown(hd, surf, Lh, hw, hh, R, O)

    def _eyes(self, hd, surf, Lh, hw, hh, R, O):
        sc = hd["sc"]
        ze = 0.62
        for side in (-1, 1):
            x, y, z = surf(np.array([ze]), np.array([np.pi / 2 - side * 0.78 + (0 if side > 0 else 0)]))
            th = 0.42 if side > 0 else np.pi - 0.42
            x, y, z = surf(np.array([ze]), np.array([th]))
            c_loc = np.array([x[0], y[0], z[0]])
            r = 13.0 * sc
            look = unit(np.array([side * 0.70, 0.12, 0.70]))
            c_loc = c_loc - unit(np.array([side * 1.0, 0.25, 0.0])) * r * 0.40
            n = max(40, int(4 * np.pi * r * r / (self.H ** 2) * 1.2))
            i = np.arange(n) + 0.5
            phi = np.arccos(1 - 2 * i / n)
            t = np.pi * (1 + 5 ** 0.5) * i
            Nl = np.stack([np.cos(t) * np.sin(phi), np.cos(phi), np.sin(t) * np.sin(phi)], 1)
            P_loc = c_loc + Nl * r
            cosl = Nl @ look
            iris = np.array([1.0, 0.58, 0.07])
            alb = np.where((cosl > 0.86)[:, None], [0.02, 0.01, 0.0],
                           iris * (0.55 + 0.45 * np.clip((cosl + 0.2) / 1.0, 0, 1))[:, None] *
                           (1 + 0.25 * np.sin(np.arctan2(Nl[:, 1], Nl[:, 0]) * 26))[:, None])
            alb = np.where((cosl > 0.82)[:, None] & (cosl <= 0.86)[:, None], [0.35, 0.12, 0.0], alb)
            mat = np.tile(EYE, (n, 1)).astype(float)
            mat[:, 3] = np.where(cosl > 0.86, 0.0, np.clip(cosl + 0.3, 0, 1))
            P = O + P_loc @ R.T
            N = Nl @ R.T
            self.cloud.add(f"eye{hd['id']}", P, N, np.clip(alb, 0, 1), mat, self.tm["eyes"] + 0.05 * hd["id"],
                           grp=hd["id"], w=1.0, rad=self.H * 0.6, rng=self.rng)

    def _tongue(self, hd, Lh, hw, hh, R, O):
        """A forked tongue that slides out of the mouth (driven by tt along its length)."""
        sc = hd["sc"]
        Lt = 120.0 * sc
        r0 = 3.4 * sc
        n_len = int(Lt / (self.H * 0.7))
        pts, nrm, tts = [], [], []
        for k in range(n_len):
            t = k / (n_len - 1)
            prongs = (0,) if t < 0.55 else (-1, 1)
            for pr in prongs:
                spread = 0.0 if pr == 0 else pr * (t - 0.55) * 0.55 * Lt * 0.35
                r = r0 * (1 - 0.55 * t) * (0.8 if pr else 1.0)
                c = np.array([spread, -hh * 0.18 - t * 6 * sc, Lh * 0.9 + t * Lt])
                m = max(6, int(2 * np.pi * r / (self.H * 0.6)))
                a = np.linspace(0, 2 * np.pi, m, endpoint=False) + k * 0.3
                n = np.stack([np.cos(a), np.sin(a), np.zeros(m)], 1)
                pts.append(c + n * r); nrm.append(n); tts.append(np.full(m, t))
        P_loc = np.vstack(pts); N_loc = np.vstack(nrm); tt = np.concatenate(tts)
        P = O + P_loc @ R.T
        N = N_loc @ R.T
        alb = np.tile([0.30, 0.03, 0.05], (len(P), 1))
        self.cloud.add(f"tongue{hd['id']}", P, N, alb, TONGUE, self.tm["eyes"], grp=hd["id"], w=1.0,
                       tt=tt, rad=self.H * 0.55, rng=self.rng)

    def _crown(self, hd, surf, Lh, hw, hh, R, O):
        """A gold mukut: a jewelled band with leaf-shaped spikes, the front spike tallest."""
        H, sc = self.H, hd["sc"]
        rng = self.rng
        tm = self.tm
        zc = 0.34
        cx, cy, cz = 0.0, float(surf(np.array([zc]), np.array([np.pi / 2]))[1][0]) - 2 * sc, zc * Lh
        rx, rz = 44.0 * sc, 39.0 * sc
        band_h = 17.0 * sc
        t_start = tm["crown0"] + 0.18 * (hd["id"] - 1)
        pts, nrm, alb, mat, tbs = [], [], [], [], []

        def add(P, N, A, M, T):
            pts.append(P); nrm.append(N); alb.append(np.broadcast_to(A, P.shape).copy() if np.ndim(A) == 1 else A)
            mat.append(np.tile(M, (len(P), 1))); tbs.append(T)

        # band (outer surface, slightly flared), with beaded rims
        per = np.pi * (3 * (rx + rz) - np.sqrt((3 * rx + rz) * (rx + 3 * rz)))
        nth = int(per / H)
        nh = int(band_h / H) + 1
        a = np.linspace(0, 2 * np.pi, nth, endpoint=False)
        hv = np.linspace(0, 1, nh)
        A, HV = np.meshgrid(a, hv)
        A, HV = A.ravel(), HV.ravel()
        flare = 1 + 0.08 * HV
        rim = (np.exp(-((HV - 0.06) / 0.07) ** 2) + np.exp(-((HV - 0.94) / 0.07) ** 2)) * np.abs(np.sin(A * nth / 6.0)) ** 0.5
        P = np.stack([rx * flare * np.sin(A), cy + HV * band_h, rz * flare * np.cos(A) + cz], 1)
        Nn = unit(np.stack([np.sin(A) / rx, -0.08 * np.ones_like(A) / rx * 0 - 0.1 * (1 - 2 * HV) * rim, np.cos(A) / rz], 1))
        P = P + Nn * (rim * 2.5 * sc)[:, None]
        engr = 0.82 + 0.18 * (np.sin(A * 40) * np.sin(HV * 9) > 0.2)
        add(P, Nn, GOLD_RGB * engr[:, None], GOLD, t_start + HV * 0.4 + rng.uniform(0, 0.25, len(P)))
        # inner back wall (so the crown is not hollow when seen from above)
        Pi = np.stack([rx * 0.94 * np.sin(A), cy + HV * band_h * 0.9, rz * 0.94 * np.cos(A) + cz], 1)
        Ni = -unit(np.stack([np.sin(A) / rx, np.zeros_like(A), np.cos(A) / rz], 1))
        add(Pi, Ni, GOLD_RGB * 0.7, GOLD, t_start + rng.uniform(0, 0.4, len(Pi)))
        # jewels around the band
        for k in range(10):
            ak = 2 * np.pi * k / 10
            c = np.array([rx * 1.06 * np.sin(ak), cy + band_h * 0.5, rz * 1.06 * np.cos(ak) + cz])
            col = [(0.85, 0.05, 0.09), (0.05, 0.55, 0.30), (0.94, 0.93, 0.90)][k % 3]
            rj = (7.0 if k == 0 else 4.6) * sc
            n = max(30, int(4 * np.pi * rj * rj / H ** 2 * 1.2))
            i = np.arange(n) + 0.5
            ph = np.arccos(1 - 2 * i / n); tt = np.pi * (1 + 5 ** 0.5) * i
            Nn = np.stack([np.cos(tt) * np.sin(ph), np.cos(ph), np.sin(tt) * np.sin(ph)], 1)
            add(c + Nn * rj, Nn, np.array(col), JEWEL, np.full(n, t_start + 0.6))
        # spikes
        n_sp = 9
        for k in range(n_sp):
            ak = 2 * np.pi * k / n_sp
            front = np.cos(ak)
            Hs = (40 + 40 * max(front, 0) ** 1.5 + 10 * max(-front, 0)) * sc
            Ws = (15 if k == 0 else 11.5) * sc
            base = np.array([rx * np.sin(ak), cy + band_h * 0.96, rz * np.cos(ak) + cz])
            O_ = unit(np.array([np.sin(ak) / rx, 0, np.cos(ak) / rz]))
            T_ = unit(np.cross(UP, O_))
            nh = int(Hs * 1.1 / H) + 2
            nw = int(Ws * 2.2 / H) + 2
            hgrid, tgrid = np.meshgrid(np.linspace(0, 1, nh), np.linspace(-1, 1, nw))
            hgrid, tgrid = hgrid.ravel(), tgrid.ravel()

            def leaf(h, t, back=False):
                wv = Ws * (1 - h) * (1 + 1.9 * h) * (1 - 0.35 * h ** 2)
                ridge = (1 - np.abs(t)) ** 1.2 * wv * 0.42
                lean = 0.10 * Hs * h + 0.18 * Hs * h ** 2.2
                off = lean + (0 if back else ridge) - (2.5 * sc if back else 0)
                return (base[None] + UP[None] * (Hs * h)[:, None] + T_[None] * (wv * t)[:, None] + O_[None] * off[:, None])

            for back in (False, True):
                P = leaf(hgrid, tgrid, back)
                dh = leaf(np.clip(hgrid + 0.01, 0, 1), tgrid, back) - leaf(np.clip(hgrid - 0.01, 0, 1), tgrid, back)
                dt = leaf(hgrid, np.clip(tgrid + 0.02, -1, 1), back) - leaf(hgrid, np.clip(tgrid - 0.02, -1, 1), back)
                Nn = unit(np.cross(dt, dh))
                tip = np.linalg.norm(Nn, axis=1) < 0.5          # the very tip: no width, face outward
                Nn[tip] = O_
                s = np.sign(np.sum(Nn * O_, 1)) * (-1 if back else 1)
                s[s == 0] = 1
                Nn = Nn * s[:, None]
                filig = (np.abs(np.sin(hgrid * 22 + np.abs(tgrid) * 6)) < 0.25) & (np.abs(tgrid) < 0.8)
                edge = np.abs(tgrid) > 0.86
                col = np.where((filig | edge)[:, None], GOLD_RGB * 1.05, GOLD_RGB * 0.86)
                add(P, Nn, col, GOLD, t_start + 0.5 + hgrid * 1.1 + rng.uniform(0, 0.2, len(P)))
            # a jewel set in each spike, a pearl on its tip
            jc = base + UP * (Hs * 0.36) + O_ * (0.1 * Hs * 0.36 + Ws * 0.5)
            rj = 4.5 * sc if k else 7.5 * sc
            n = max(30, int(4 * np.pi * rj * rj / H ** 2 * 1.2))
            i = np.arange(n) + 0.5
            ph = np.arccos(1 - 2 * i / n); tt = np.pi * (1 + 5 ** 0.5) * i
            Nn = np.stack([np.cos(tt) * np.sin(ph), np.cos(ph), np.sin(tt) * np.sin(ph)], 1)
            add(jc + Nn * rj, Nn, np.array((0.85, 0.05, 0.09) if k % 2 == 0 else (0.05, 0.55, 0.30)), JEWEL,
                np.full(n, t_start + 1.3))
            tip = base + UP * Hs + O_ * (0.28 * Hs)
            rp = 3.6 * sc
            n = max(20, int(4 * np.pi * rp * rp / H ** 2 * 1.2))
            i = np.arange(n) + 0.5
            ph = np.arccos(1 - 2 * i / n); tt = np.pi * (1 + 5 ** 0.5) * i
            Nn = np.stack([np.cos(tt) * np.sin(ph), np.cos(ph), np.sin(tt) * np.sin(ph)], 1)
            add(tip + Nn * rp, Nn, np.array((0.96, 0.95, 0.92)), JEWEL, np.full(n, t_start + 1.7))
        P = np.vstack(pts); N = np.vstack(nrm)
        A = np.vstack(alb); M = np.vstack(mat); T = np.concatenate(tbs)
        P = O + P @ R.T
        N = N @ R.T
        self.cloud.add(f"crown{hd['id']}", P, N, np.clip(A, 0, 1), M, T, grp=hd["id"], w=1.0,
                       rad=self.H * 0.7, rng=self.rng)


def build(H=1.5, seed=11):
    v = Vasuki(H=H, seed=seed)
    return v, v.cloud.build()
