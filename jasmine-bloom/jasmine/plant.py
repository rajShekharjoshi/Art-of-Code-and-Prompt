"""A jasmine bush (Jasminum sambac / grandiflorum style) as a procedural 3D model whose surface is written in
words. Every word has an anchor on a stem, a leaf, a petal, the flower tube or the soil, and a build time.

Stems are Bezier curves that grow from the ground, branch, and end in clusters of three flowers. Leaves sit in
opposite pairs (rotated 90 degrees at every node), unfold from a folded blade and droop as they grow. Flowers
start as long pink-tinged buds and open into five- to seven-petalled white stars with a golden centre."""
import numpy as np

UP = np.array([0.0, 1.0, 0.0])
T_SOIL = 0.7
T_GROW = 1.5


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def perp_basis(T):
    a = np.array([1.0, 0, 0]) if abs(T[0]) < 0.9 else np.array([0, 0, 1.0])
    b1 = unit(np.cross(T, a))
    return b1, np.cross(T, b1)


def bezier(P, n=80):
    s = np.linspace(0, 1, n)[:, None]
    pts = ((1 - s) ** 3 * P[0] + 3 * (1 - s) ** 2 * s * P[1] + 3 * (1 - s) * s * s * P[2] + s ** 3 * P[3])
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    L = np.concatenate([[0], np.cumsum(seg)])
    # resample evenly by arc length
    u = np.linspace(0, L[-1], n)
    pts = np.stack([np.interp(u, L, pts[:, k]) for k in range(3)], 1)
    tan = np.gradient(pts, axis=0)
    return pts, unit(tan), L[-1]


class Curve:
    def __init__(self, P, r0, r1, t0, dur, kind):
        self.pts, self.tan, self.length = bezier(np.asarray(P, float))
        self.r0, self.r1, self.t0, self.dur, self.kind = r0, r1, t0, dur, kind

    def at(self, s):
        i = np.clip(s, 0, 1) * (len(self.pts) - 1)
        j = np.minimum(i.astype(int), len(self.pts) - 2)
        f = (i - j)[..., None]
        p = self.pts[j] * (1 - f) + self.pts[j + 1] * f
        t = unit(self.tan[j] * (1 - f) + self.tan[j + 1] * f)
        return p, t

    def time_at(self, s):
        return self.t0 + self.dur * s ** 0.9


def build(seed=21, n_words=22000):
    rng = np.random.default_rng(seed)
    curves, leaves, flowers = [], [], []

    def add_cluster(c, tip_t):
        p, T = c.at(np.array([1.0]))
        p, T = p[0], T[0]
        Fc = unit(T * 0.6 + UP * 0.6)
        b1, b2 = perp_basis(Fc)
        flowers.append(dict(Q=p, F=Fc, t0=tip_t))
        base, _ = c.at(np.array([0.93]))
        base = base[0]
        az = rng.uniform(0, 2 * np.pi)
        for k in range(rng.choice([1, 2, 2])):
            a = az + k * 2 * np.pi / 3 + rng.normal(0, 0.3)
            out = unit(np.cos(a) * b1 + np.sin(a) * b2)
            d = unit(Fc * 0.55 + out * 0.85)
            ln = rng.uniform(0.035, 0.055)
            tip = base + d * ln
            pc = Curve([base, base + d * ln * 0.4, tip - unit(d + UP * 0.6) * ln * 0.3, tip], 0.0018, 0.0014,
                       tip_t - 0.15, 0.45, "pedicel")
            curves.append(pc)
            pp, pt = pc.at(np.array([1.0]))
            flowers.append(dict(Q=pp[0], F=unit(pt[0] * 0.6 + UP * 0.35 + out * 0.3), t0=tip_t + 0.35 + k * 0.12))

    def leaves_on(c, start, end, step, scale):
        s = start
        node = 0
        az0 = rng.uniform(0, np.pi)
        while s < end:
            p, T = c.at(np.array([s]))
            p, T = p[0], T[0]
            b1, b2 = perp_basis(T)
            for side in (0, 1):
                a = az0 + node * np.pi / 2 + side * np.pi + rng.normal(0, 0.15)
                O0 = np.cos(a) * b1 + np.sin(a) * b2
                O = unit(O0 * 1.0 + T * 0.32)
                S = np.cross(O, UP)
                S = unit(S) if np.linalg.norm(S) > 1e-3 else b1
                N = unit(np.cross(S, O))
                if N @ UP < 0:
                    N = -N
                roll = rng.choice([-1, 1]) * rng.uniform(0.55, 1.05)      # blades tilt toward the light
                S, N = unit(np.cos(roll) * S + np.sin(roll) * N), unit(np.cos(roll) * N - np.sin(roll) * S)
                L = scale * rng.uniform(0.12, 0.155) * (1 - 0.3 * s)
                leaves.append(dict(B=p, O=O, S=S, N=N, L=L, t0=c.time_at(s) + 0.15 + 0.05 * side,
                                   droop=rng.uniform(0.5, 0.9)))
            node += 1
            s += step / c.length * rng.uniform(0.85, 1.15)

    # main stems
    for m in range(4):
        a = m * np.pi / 2 + rng.normal(0, 0.25) + 0.4
        lean = np.array([np.cos(a), 0, np.sin(a)])
        base = lean * rng.uniform(0.02, 0.05)
        H = rng.uniform(0.78, 1.0) * (1.0 if m % 2 == 0 else 0.86)
        bend = lean * rng.uniform(0.12, 0.25)
        P = [base, base + UP * H * 0.35 + bend * 0.15, base + UP * H * 0.75 + bend * 0.6,
             base + UP * H + bend * 1.0 + lean * 0.04]
        c = Curve(P, 0.0085, 0.0035, T_GROW + 0.15 * m, 4.0, "stem")
        curves.append(c)
        leaves_on(c, 0.14, 0.9, 0.10, 1.0)
        add_cluster(c, c.t0 + c.dur)
        nb = 4 if m % 2 == 0 else 3
        for b in range(nb):
            s = 0.32 + 0.52 * b / (nb - 1) + rng.normal(0, 0.03)
            p, T = c.at(np.array([s]))
            p, T = p[0], T[0]
            ab = a + (b % 2 * 2 - 1) * rng.uniform(0.7, 1.4) + rng.normal(0, 0.2)
            out = np.array([np.cos(ab), 0, np.sin(ab)])
            d = unit(out * 0.85 + UP * 0.75)
            ln = rng.uniform(0.22, 0.36) * (1.15 - 0.4 * s)
            tip = p + d * ln + UP * ln * 0.25
            P = [p, p + d * ln * 0.45, tip - UP * ln * 0.1 - out * 0.02, tip + out * 0.02]
            bc = Curve(P, 0.0048, 0.0024, c.time_at(s) + 0.1, 1.7, "branch")
            curves.append(bc)
            leaves_on(bc, 0.2, 0.8, 0.10, 0.85)
            add_cluster(bc, bc.t0 + bc.dur)

    # which flowers bloom, and when
    order = rng.permutation(len(flowers))
    for r, i in enumerate(order):
        f = flowers[i]
        f["bloom"] = (r / len(flowers)) < 0.68
        f["tb"] = 9.0 + rng.uniform(0, 3.6) if f["bloom"] else 1e9
        f["npet"] = int(rng.choice([5, 5, 6, 6, 7]))
        f["Lp"] = rng.uniform(0.046, 0.058)
        f["twist"] = rng.uniform(0, 2 * np.pi)
        f["b1"], f["b2"] = perp_basis(f["F"])
        f["Lt"] = rng.uniform(0.024, 0.032)
    tb_sorted = sorted(f["tb"] for f in flowers if f["bloom"])
    _ = tb_sorted

    # ------------------------------------------------------------- words
    W = dict(kind=[], cid=[], s=[], th=[], u=[], v=[], pet=[], size=[], tb=[], col=[], fl=[])

    def push(kind, cid, s, th, u, v, pet, size, tb):
        n = len(s)
        W["kind"].append(np.full(n, kind)); W["cid"].append(np.full(n, cid) if np.isscalar(cid) else cid)
        W["s"].append(s); W["th"].append(th); W["u"].append(u); W["v"].append(v)
        W["pet"].append(np.full(n, pet) if np.isscalar(pet) else pet)
        W["size"].append(size); W["tb"].append(tb)

    budget = dict(soil=1100, stem=3000, leaf=7900, flower=10000)
    # soil: a low mound of words
    n = budget["soil"]
    r = 0.36 * np.sqrt(rng.random(n))
    th = rng.uniform(0, 2 * np.pi, n)
    push(0, -1, r, th, rng.uniform(0, 2 * np.pi, n), np.zeros(n), 0, 0.0085 * rng.uniform(0.7, 1.2, n),
         T_SOIL + r / 0.36 * 0.9 + rng.uniform(0, 0.3, n))
    # stems, by length x radius
    wts = np.array([c.length * (c.r0 + c.r1) for c in curves])
    cnt = np.maximum(6, np.round(budget["stem"] * wts / wts.sum())).astype(int)
    for ci, c in enumerate(curves):
        n = cnt[ci]
        s = np.sort(rng.random(n))
        push(1, ci, s, rng.uniform(0, 2 * np.pi, n), np.zeros(n), np.zeros(n), 0,
             (0.0050 if c.kind != "pedicel" else 0.0030) * rng.uniform(0.8, 1.2, n),
             c.time_at(s) + rng.uniform(-0.05, 0.12, n))
    # leaves, by area
    wts = np.array([lf["L"] ** 2 for lf in leaves])
    cnt = np.maximum(8, np.round(budget["leaf"] * wts / wts.sum())).astype(int)
    for li, lf in enumerate(leaves):
        n = cnt[li]
        u = []
        while len(u) < n:
            x = rng.random(n * 2)
            u.extend(x[rng.random(n * 2) < leaf_shape(x)])
        u = np.array(u[:n])
        v = rng.uniform(-0.9, 0.9, n)
        mid = rng.random(n) < 0.18
        v[mid] = 0
        u[mid] = rng.uniform(0.03, 0.9, mid.sum())
        push(2, li, u, np.zeros(n), u, v, 0, lf["L"] / 0.13 * 0.0044 * rng.uniform(0.75, 1.15, n),
             lf["t0"] + u * 0.6 + rng.uniform(0, 0.25, n))
    # flowers: petals, tube, golden centre
    per = budget["flower"] // len(flowers)
    for fi, f in enumerate(flowers):
        n_tube = 14
        n_ctr = 8
        n_pet = per - n_tube - n_ctr
        u = np.sqrt(rng.random(n_tube))
        push(3, fi, u, rng.uniform(0, 2 * np.pi, n_tube), u, np.zeros(n_tube), 0, 0.0028 * np.ones(n_tube),
             f["t0"] + 0.05 + u * 0.3)
        pet = rng.integers(0, f["npet"], n_pet)
        u = []
        while len(u) < n_pet:
            x = rng.random(n_pet * 2)
            u.extend(x[rng.random(n_pet * 2) < petal_shape(x)])
        u = np.array(u[:n_pet])
        v = rng.uniform(-0.85, 0.85, n_pet)
        push(4, fi, u, np.zeros(n_pet), u, v, pet, 0.0036 * rng.uniform(0.8, 1.15, n_pet),
             f["t0"] + 0.25 + u * 0.6 + rng.uniform(0, 0.3, n_pet))
        push(5, fi, np.zeros(n_ctr), rng.uniform(0, 2 * np.pi, n_ctr), rng.random(n_ctr), np.zeros(n_ctr), 0,
             0.0024 * np.ones(n_ctr), np.full(n_ctr, f["tb"] + 1.0 if f["bloom"] else f["t0"] + 0.6))
    out = {k: np.concatenate(v) for k, v in W.items() if v}
    # trim or top up to exactly n_words (extra words go to petals, trimmed ones from leaves)
    n = len(out["kind"])
    if n > n_words:
        idx = np.where(out["kind"] == 2)[0]
        drop = rng.choice(idx, n - n_words, replace=False)
        keep = np.setdiff1d(np.arange(n), drop)
        out = {k: v[keep] for k, v in out.items()}
    elif n < n_words:
        idx = np.where(out["kind"] == 4)[0]
        add = rng.choice(idx, n_words - n)
        out = {k: np.concatenate([v, v[add]]) for k, v in out.items()}
        m = len(add)
        out["v"][-m:] = rng.uniform(-0.85, 0.85, m)
        out["u"][-m:] = np.clip(out["u"][-m:] + rng.normal(0, 0.08, m), 0.02, 0.98)
        out["s"][-m:] = out["u"][-m:]
    return dict(curves=curves, leaves=leaves, flowers=flowers, words=out)


def leaf_shape(u):
    """Ovate blade with a pointed tip, widest at about 40 % of its length."""
    return np.sin(np.pi * np.clip(u, 0, 1) ** 0.75) ** 0.9


def petal_shape(u):
    """Narrow at the throat, rounded and widest near 60 %, soft point at the tip."""
    return np.sin(np.pi * np.clip(u, 0, 1) ** 1.25) ** 0.7


class Plant:
    """Evaluates the animated position, text direction and surface normal of every word at time t."""

    def __init__(self, seed=21, n_words=22000):
        m = build(seed, n_words)
        self.curves, self.leaves, self.flowers, w = m["curves"], m["leaves"], m["flowers"], m["words"]
        self.w = w
        self.n = len(w["kind"])
        k = w["kind"]
        self.kind = k
        # static stems: positions don't change except for the wind
        P = np.zeros((self.n, 3)); A = np.zeros((self.n, 3)); N = np.zeros((self.n, 3))
        st = np.where(k == 1)[0]
        for ci, c in enumerate(self.curves):
            i = st[w["cid"][st] == ci]
            if len(i) == 0:
                continue
            s = w["s"][i]
            p, T = c.at(s)
            b1, b2 = perp_basis(T.mean(0))
            nrm = unit(np.cos(w["th"][i])[:, None] * b1 + np.sin(w["th"][i])[:, None] * b2)
            nrm = unit(nrm - (nrm * T).sum(1, keepdims=True) * T)
            r = c.r0 * (1 - s) + c.r1 * s
            P[i] = p + nrm * r[:, None]
            A[i] = T
            N[i] = nrm
        so = np.where(k == 0)[0]
        r, th = w["s"][so], w["th"][so]
        P[so] = np.stack([r * np.cos(th), 0.018 * (1 - (r / 0.36) ** 2) + 0.002 * np.sin(th * 7), r * np.sin(th)], 1)
        A[so] = np.stack([np.cos(w["u"][so]), np.zeros(len(so)), np.sin(w["u"][so])], 1)
        N[so] = UP
        self.P0, self.A0, self.N0 = P, A, N
        # leaf and flower parameter arrays per word
        lf = self.leaves
        self.li = np.where(k == 2)[0]
        j = w["cid"][self.li]
        g = lambda key: np.array([lf[x][key] for x in range(len(lf))])
        self.LB, self.LO, self.LS, self.LN = g("B")[j], g("O")[j], g("S")[j], g("N")[j]
        self.LL, self.Lt0, self.Ldr = g("L")[j], g("t0")[j], g("droop")[j]
        self.lf_arr = {key: g(key) for key in ("B", "O", "S", "N", "L", "t0", "droop")}
        fl = self.flowers
        gf = lambda key: np.array([fl[x][key] for x in range(len(fl))])
        self.fQ, self.fF, self.fb1, self.fb2 = gf("Q"), gf("F"), gf("b1"), gf("b2")
        self.ft0, self.ftb, self.fnp, self.fLp = gf("t0"), gf("tb"), gf("npet"), gf("Lp")
        self.ftw, self.fLt, self.fbloom = gf("twist"), gf("Lt"), gf("bloom")
        self.fi = {kk: np.where(k == kk)[0] for kk in (3, 4, 5)}
        col = np.zeros((self.n, 3))
        col[k == 0] = (0.62, 0.40, 0.24)
        col[k == 1] = (0.20, 0.68, 0.38)
        col[k == 2] = (0.30, 1.05, 0.45)
        col[(k == 2) & (w["v"] == 0)] = (0.42, 1.0, 0.58)
        col[k == 3] = (0.95, 0.86, 0.86)
        col[k == 5] = (1.0, 0.76, 0.28)
        self.col0 = col
        self.make_fill()

    def flower_bloom(self, t):
        g = smooth((t - self.ft0) / 1.0)
        k = smooth((t - self.ftb) / 2.2)
        return g, k

    def mouth(self, t):
        g, _ = self.flower_bloom(t)
        return self.fQ + self.fF * (self.fLt * (0.5 + 0.5 * g))[:, None]

    def leaf_at(self, j, u, v, t):
        """Leaf j at blade coordinates (u along the midrib, v across): position, text direction, normal, unfold."""
        lf = self.lf_arr
        kk = smooth((t - lf["t0"][j]) / 1.3)
        LL, O, S, N, B = lf["L"][j], lf["O"][j], lf["S"][j], lf["N"][j], lf["B"][j]
        L = LL * (0.25 + 0.75 * kk)
        d = lf["droop"][j] * kk
        dirU = unit(O - UP * (d * u)[:, None])
        dirH = unit(O - UP * (d * u * 0.5)[:, None])
        wd = LL * 0.27 * (0.3 + 0.7 * kk) * leaf_shape(u)
        th = (1 - kk) * 1.2 + 0.22
        P = B + dirH * (L * u)[:, None] + S * (np.cos(th) * wd * v)[:, None] + N * (np.sin(th) * wd * np.abs(v))[:, None]
        sg = np.sign(v)
        A = np.where((v == 0)[:, None], dirU, unit(dirU + S * (sg * 0.45 * np.cos(th))[:, None] + N * (np.sin(th) * 0.45)[:, None]))
        return P, A, N, kk

    def petal_at(self, f, pet, u, v, t):
        g, k = self.flower_bloom(t)
        M = self.mouth(t)
        kf, gf_ = k[f], g[f]
        phi = 2 * np.pi * pet / self.fnp[f] + self.ftw[f] + 0.7 * (1 - kf) + 0.25 * (1 - kf) * u
        R = unit(np.cos(phi)[:, None] * self.fb1[f] + np.sin(phi)[:, None] * self.fb2[f])
        Fv = self.fF[f]
        T = np.cross(Fv, R)
        alpha = 0.05 + kf * (1.32 + 0.45 * u)
        alpha_h = 0.05 + kf * (1.32 + 0.22 * u)
        Dp = np.cos(alpha)[:, None] * Fv + np.sin(alpha)[:, None] * R
        Dh = np.cos(alpha_h)[:, None] * Fv + np.sin(alpha_h)[:, None] * R
        Lp = self.fLp[f] * (0.62 + 0.38 * kf) * (0.35 + 0.65 * gf_)
        wd = self.fLp[f] * 0.25 * petal_shape(u) * (0.45 + 0.55 * kf) * (0.35 + 0.65 * gf_)
        Nn = unit(np.cross(T, Dp))
        bulge = 0.0075 * np.sin(np.pi * u ** 0.8) * (1 - kf) * gf_
        P = M[f] + Dh * (Lp * u)[:, None] + T * (wd * v)[:, None] + R * bulge[:, None] - Nn * (0.25 * wd * v * v * kf)[:, None]
        bud = np.array([1.0, 0.50, 0.66])
        white = np.array([1.0, 0.97, 0.93]) * 2.2
        cream = np.array([1.0, 0.86, 0.62])
        c = bud * (1 - kf)[:, None] + white * kf[:, None]
        e = (kf * np.exp(-u / 0.18))[:, None]
        c = c * (1 - e) + cream * e
        return P, Dp, Nn, c

    def eval(self, t):
        w = self.w
        P, A, N = self.P0.copy(), self.A0.copy(), self.N0.copy()
        col = self.col0.copy()
        i = self.li
        P[i], A[i], N[i], _ = self.leaf_at(w["cid"][i], w["u"][i], w["v"][i], t)
        g, k = self.flower_bloom(t)
        M = self.mouth(t)
        i = self.fi[3]
        f = w["cid"][i]
        a = w["th"][i]
        rr = unit(np.cos(a)[:, None] * self.fb1[f] + np.sin(a)[:, None] * self.fb2[f])
        P[i] = self.fQ[f] + self.fF[f] * (self.fLt[f] * (0.5 + 0.5 * g[f]) * w["u"][i])[:, None] + rr * 0.0042
        A[i] = self.fF[f]
        N[i] = rr
        i = self.fi[4]
        P[i], A[i], N[i], col[i] = self.petal_at(w["cid"][i], w["pet"][i], w["u"][i], w["v"][i], t)
        i = self.fi[5]
        f = w["cid"][i]
        a = w["th"][i]
        rr = unit(np.cos(a)[:, None] * self.fb1[f] + np.sin(a)[:, None] * self.fb2[f])
        P[i] = M[f] + rr * 0.0035 * w["u"][i][:, None] + self.fF[f] * 0.004
        A[i] = rr
        N[i] = self.fF[f]
        return P, A, N, col

    def make_fill(self, n_leaf=60000, n_pet=50000, seed=5):
        """Dense untexted sample points on every blade and petal: the soft body under the lettering."""
        rng = np.random.default_rng(seed)
        nl = len(self.leaves)
        area = self.lf_arr["L"] ** 2
        j = rng.choice(nl, n_leaf, p=area / area.sum())
        u = rng.random(n_leaf * 2)
        u = u[rng.random(n_leaf * 2) < leaf_shape(u)][:n_leaf]
        j = j[:len(u)]
        self.fill_leaf = (j, u, rng.uniform(-1, 1, len(u)))
        f = rng.integers(0, len(self.flowers), n_pet)
        pet = (rng.random(n_pet) * self.fnp[f]).astype(int)
        u = rng.random(n_pet * 2)
        u = u[rng.random(n_pet * 2) < petal_shape(u)][:n_pet]
        n = len(u)
        self.fill_pet = (f[:n], pet[:n], u, rng.uniform(-0.95, 0.95, n))

    def wind(self, t, P, amp):
        y = np.clip(P[:, 1], 0, None)
        sway = (np.sin(0.9 * t + P[:, 0] * 2) * 0.7 + np.sin(2.1 * t + P[:, 2] * 5 + y * 3) * 0.3) * amp * y * y
        Q = P.copy()
        Q[:, 0] += sway
        Q[:, 2] += sway * 0.35 * np.sin(0.6 * t)
        return Q
