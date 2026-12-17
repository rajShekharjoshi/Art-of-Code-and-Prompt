"""An original wandering swordsman, drawn as stipple dots on a 2D rig.

Rig: pelvis -> torso -> neck -> hooded head, two arms (2-bone IK to the hand targets),
two legs (2-bone IK to the feet), a long coat with a slit, a rust scarf with two tails
blowing back in the wind, a straight sword and its scabbard on the left hip.

Every body part is a fixed cloud of dots in its own parametric coordinates (u along,
v across); each frame they are placed onto the current bones.  Parts are drawn in three
layers (back, body, front) so the sword arm passes in front of the coat.
"""
import numpy as np

from . import palette as P

L_UP, L_FORE = 0.25, 0.24
L_THIGH, L_SHIN = 0.37, 0.37
TORSO, NECK_UP = 0.46, 0.105
BLADE, GRIP, GUARD_OFF = 0.66, 0.15, 0.065
SCAB_REL, SCAB_LEN, SCAB_ANG = np.array([0.12, 0.04]), 0.70, 200.0
LIGHT = np.array([0.6, 0.8])


def unit(deg):
    r = np.radians(deg)
    return np.array([np.cos(r), np.sin(r)])


def perp(d):
    return np.array([-d[1], d[0]])


def ik_both(a, target, l1, l2):
    """Two-bone IK: both possible middle joints and the reachable end point."""
    d = target - a
    n = max(np.hypot(*d), 1e-9)
    dist = float(np.clip(n, 1e-6, (l1 + l2) * 0.999))
    end = a + d / n * dist
    base = np.arctan2(d[1], d[0])
    off = np.arccos(np.clip((l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist), -1, 1))
    j1 = a + l1 * np.array([np.cos(base + off), np.sin(base + off)])
    j2 = a + l1 * np.array([np.cos(base - off), np.sin(base - off)])
    return j1, j2, end


def ik(a, target, l1, l2, prev=None):
    """Elbow: hangs down at first, then stays on the side it was on (no flipping)."""
    j1, j2, end = ik_both(a, target, l1, l2)
    if prev is None:
        return (j1 if j1[1] < j2[1] else j2), end
    return (j1 if np.hypot(*(j1 - prev)) < np.hypot(*(j2 - prev)) else j2), end


def solve(p, prev=None):
    """Joint positions for a pose dict.  prev = previous joints (keeps elbows/knees from flipping)."""
    prev = prev or {}
    pel = np.array([p["px"], p["py"]])
    td = unit(90 - p["lean"])                      # torso direction (up, leaning forward = right)
    fw = -perp(td)                                 # forward (to the right)
    neck = pel + td * TORSO
    head = neck + unit(90 - p["lean"] * 0.6 + p["head"] * 0.35) * NECK_UP
    sh_r = neck - td * 0.05 + fw * 0.012
    sh_l = neck - td * 0.05 - fw * 0.035
    rh = pel + np.array([p["rhx"], p["rhy"]])
    lh = pel + np.array([p["lhx"], p["lhy"]])
    el_r, rh = ik(sh_r, rh, L_UP, L_FORE, prev.get("el_r"))
    el_l, lh = ik(sh_l, lh, L_UP, L_FORE, prev.get("el_l"))

    hip_r, hip_l = pel + fw * 0.03, pel - fw * 0.03
    an_r = np.array([p["frx"], p["fry"] + 0.04])
    an_l = np.array([p["flx"], p["fly"] + 0.04])
    kn_r = _knee(hip_r, an_r, prev.get("kn_r"))
    kn_l = _knee(hip_l, an_l, prev.get("kn_l"))
    an_r = hip_r + _reach(hip_r, an_r)
    an_l = hip_l + _reach(hip_l, an_l)

    scab_a = SCAB_ANG + p["lean"] * 0.3
    scab_d = unit(scab_a)
    scab_h = pel + SCAB_REL
    held_u = unit(p["sw"])
    if p["attach"] > 0.5:
        u, guard = held_u, rh + held_u * GUARD_OFF
    else:
        u, guard = scab_d, scab_h
    return dict(pel=pel, td=td, fw=fw, neck=neck, head=head, head_ang=p["head"] - p["lean"] * 0.6,
                sh_r=sh_r, sh_l=sh_l, el_r=el_r, el_l=el_l, rh=rh, lh=lh,
                hip_r=hip_r, hip_l=hip_l, kn_r=kn_r, kn_l=kn_l, an_r=an_r, an_l=an_l,
                scab_h=scab_h, scab_d=scab_d, guard=guard, u=u, tip=guard + u * BLADE)


def _reach(a, t):
    d = t - a
    n = np.hypot(*d)
    return d / max(n, 1e-9) * min(n, (L_THIGH + L_SHIN) * 0.999)


def _knee(hip, ankle, prev):
    """Knees always bend forward (to the right)."""
    j1, j2, _ = ik_both(hip, ankle, L_THIGH, L_SHIN)
    return j1 if j1[0] > j2[0] else j2


# ---------------------------------------------------------------------- dot templates
class Part:
    """Dots of one part in (u, v) coordinates with two colours (shadow side, lit side)."""

    def __init__(self, rng, n, dark, lit, edge=0.3, alpha=(0.55, 1.0), size_p=(0.55, 0.35, 0.10),
                 u_pow=1.0, edge_dark=None):
        self.n = n
        self.u = rng.random(n) ** u_pow
        is_edge = rng.random(n) < edge
        self.v = np.where(is_edge, rng.choice([-1.0, 1.0], n) * (1 - rng.random(n) * 0.06), rng.uniform(-1, 1, n))
        self.edge = is_edge
        self.alpha = rng.uniform(*alpha, n) * np.where(is_edge, 1.0, 0.75)
        jitter = rng.normal(0, 6, (n, 3))
        self.dark = np.clip(np.asarray(dark, float) + jitter, 0, 255)
        self.lit = np.clip(np.asarray(lit, float) + jitter, 0, 255)
        if edge_dark is not None:
            self.dark[is_edge] = edge_dark
            self.lit[is_edge] = edge_dark
        self.size = rng.choice(np.array([1.0, 2.0, 3.0]), n, p=size_p)


def _shade(part, nrm, mask=None):
    """Colour per dot: lit side faces the top-right light."""
    s = float(np.dot(nrm, LIGHT))
    w = np.clip(part.v * np.sign(s if s != 0 else 1.0), 0, 1) * abs(s)
    col = part.dark + (part.lit - part.dark) * w[:, None]
    return col


class Figure:
    def __init__(self, rng, density=1.0):
        d = density
        n = lambda k: max(20, int(k * d))
        C, Pp = P.CLOTH_DARK, P.CLOTH_MID
        self.torso = Part(rng, n(3600), C, Pp, edge=0.32)
        self.belt = Part(rng, n(500), P.INK, P.CLOTH_MID, edge=0.2)
        self.coat = Part(rng, n(9500), C, Pp, edge=0.18, u_pow=0.9)
        self.coat_hem = rng.random(self.coat.n) < 0.06              # extra dots right on the hem
        self.coat.u[self.coat_hem] = 1.0 - rng.random(self.coat_hem.sum()) * 0.02
        self.coat_slit = (self.coat.v > 0.18) & (self.coat.v < 0.34) & (self.coat.u > 0.42)
        self.up_r = Part(rng, n(1100), C, P.CLOTH_LIGHT, edge=0.35)
        self.fo_r = Part(rng, n(1000), P.CLOTH_MID, P.CLOTH_LIGHT, edge=0.35)
        self.up_l = Part(rng, n(900), P.INK, C, edge=0.35)
        self.fo_l = Part(rng, n(800), P.INK, Pp, edge=0.35)
        self.th_r = Part(rng, n(900), P.INK, Pp, edge=0.35)
        self.sh_r = Part(rng, n(800), P.INK, C, edge=0.35)
        self.th_l = Part(rng, n(800), P.INK, C, edge=0.35)
        self.sh_l = Part(rng, n(700), P.INK, C, edge=0.35)
        self.boot_r = Part(rng, n(300), P.INK, P.INK, edge=0.4)
        self.boot_l = Part(rng, n(300), P.INK, P.INK, edge=0.4)
        self.scarf1 = Part(rng, n(1500), (138, 46, 26), P.SCARF, edge=0.25, alpha=(0.6, 1.0))
        self.scarf2 = Part(rng, n(1100), (138, 46, 26), P.SCARF, edge=0.25, alpha=(0.6, 1.0))
        self.wrap = Part(rng, n(600), (138, 46, 26), P.SCARF, edge=0.3, alpha=(0.6, 1.0))
        self.blade = Part(rng, n(1100), P.STEEL, P.STEEL_EDGE, edge=0.45, alpha=(0.6, 1.0), size_p=(0.7, 0.3, 0.0))
        self.blade.dark[self.blade.v > 0.9] = P.STEEL_EDGE                     # bright cutting edge
        self.grip = Part(rng, n(260), P.INK, P.CLOTH_MID, edge=0.3)
        self.scab = Part(rng, n(700), P.INK, P.CLOTH_DARK, edge=0.4)
        self.mantle = Part(rng, n(2200), P.CLOTH_DARK, P.CLOTH_LIGHT, edge=0.3)
        self.hand_r = rng.normal(0, 1, (n(160), 2)); self.hand_l = rng.normal(0, 1, (n(140), 2))
        self.guard = rng.normal(0, 1, (n(120), 2))
        self._head(rng, n)
        disc = rng.random((n(260), 2))
        self.disc = np.stack([np.sqrt(disc[:, 0]) * np.cos(disc[:, 1] * 2 * np.pi),
                              np.sqrt(disc[:, 0]) * np.sin(disc[:, 1] * 2 * np.pi)], 1)
        self.disc_al = rng.uniform(0.55, 1.0, len(self.disc))
        self.disc_sz = rng.choice(np.array([1.0, 2.0, 3.0]), len(self.disc), p=[0.5, 0.38, 0.12])
        self.prev = None
        self.prev_blade = None
        self.vel = np.zeros(2)

    def _head(self, rng, n):
        """Hood + face in head-local coordinates (x forward, y up)."""
        k = n(4600)
        pts = rng.uniform(-1, 1, (k * 2, 2))
        pts = pts[(pts ** 2).sum(1) < 1][:k] * np.array([0.100, 0.112])
        pts[:, 0] -= 0.012
        k = len(pts)
        face = (pts[:, 0] > 0.035) & (pts[:, 1] < 0.022) & (pts[:, 1] > -0.065)
        edge = rng.random(k) < 0.10
        ang = rng.uniform(0, 2 * np.pi, k)
        pts[edge] = np.stack([np.cos(ang[edge]) * 0.100 - 0.012, np.sin(ang[edge]) * 0.112], 1)
        face &= ~edge
        # hood drape onto the shoulders, behind the head
        kd = n(900)
        a = rng.random(kd)
        b = rng.uniform(-1, 1, kd)
        drape = np.stack([-0.03 + b * (0.06 + 0.05 * a) - 0.02 * a, -0.06 - 0.12 * a], 1)
        self.hood = np.vstack([pts, drape])
        nh = len(self.hood)
        self.hood_face = np.concatenate([face, np.zeros(kd, bool)])
        col = np.tile(np.asarray(P.CLOTH_DARK, float), (nh, 1)) + rng.normal(0, 6, (nh, 3))
        lit = self.hood[:, 0] > 0.0
        col[lit & ~self.hood_face] = np.asarray(P.CLOTH_MID, float) + rng.normal(0, 6, (int((lit & ~self.hood_face).sum()), 3))
        shade = np.clip((self.hood[:, 1] + 0.09) / 0.09, 0.25, 1)               # hood shadow over the eyes
        skin = np.asarray(P.SKIN, float) * (1 - 0.55 * shade[:, None]) + np.asarray(P.INK, float) * 0.55 * shade[:, None]
        col[self.hood_face] = skin[self.hood_face]
        self.hood_col = np.clip(col, 0, 255)
        self.hood_al = np.where(self.hood_face, 0.7, rng.uniform(0.75, 1.0, nh))
        self.hood_al[edge.nonzero()[0]] = 1.0
        self.hood_sz = rng.choice(np.array([1.0, 2.0, 3.0]), nh, p=[0.5, 0.38, 0.12])

    # ------------------------------------------------------------------ placing parts
    @staticmethod
    def _capsule(part, a, b, r0, r1, bulge=0.0):
        d = b - a
        ln = max(np.hypot(*d), 1e-9)
        nrm = perp(d / ln)
        r = r0 + (r1 - r0) * part.u + bulge * np.sin(np.pi * part.u)
        r = r * np.sqrt(np.clip(1 - (2 * part.u - 1) ** 8, 0, 1))          # rounded ends
        pos = a + np.outer(part.u, d) + np.outer(part.v * r, nrm)
        return pos, _shade(part, nrm)

    def _joint(self, c, r, col):
        cols = np.tile(np.asarray(col, float), (len(self.disc), 1)) + (self.disc[:, :1] * 18)
        return c + self.disc * r, self.disc_al, cols, self.disc_sz

    def _blob(self, pts, c, r, col, al=0.9):
        pos = c + pts * r
        cols = np.tile(np.asarray(col, float), (len(pts), 1))
        return pos, np.full(len(pts), al), cols, np.full(len(pts), 2.0)

    def _ribbon(self, part, base, length, droop, t, phase, wind, width):
        s = part.u
        lagx = -self.vel[0] * 0.30 * s
        lagy = -self.vel[1] * 0.30 * s
        x = base[0] - length * s * wind + 0.025 * s * np.sin(3.0 * t - 5 * s + phase) + lagx
        y = base[1] - droop * s * s + 0.06 * s * np.sin(4.2 * t - 7 * s + phase) + lagy
        # direction of the ribbon to offset across it
        dx = -length * wind + 0.025 * (np.sin(3.0 * t - 5 * s + phase) - 5 * s * np.cos(3.0 * t - 5 * s + phase))
        dy = -2 * droop * s + 0.06 * (np.sin(4.2 * t - 7 * s + phase) - 7 * s * np.cos(4.2 * t - 7 * s + phase))
        nn = np.hypot(dx, dy) + 1e-9
        nx, ny = -dy / nn, dx / nn
        w = width * (1 - 0.55 * s) * part.v
        pos = np.stack([x + nx * w, y + ny * w], 1)
        lit = np.clip(np.sin(4.2 * t - 7 * s + phase + part.v), 0, 1)              # folds catch the light
        col = part.dark + (part.lit - part.dark) * lit[:, None]
        return pos, col

    def update(self, p, t, dt):
        j = solve(p, self.prev)
        if self.prev is not None:
            self.prev_blade = (self.prev["guard"].copy(), self.prev["u"].copy())
        if self.prev is not None and dt > 0:
            v = (j["pel"] - self.prev["pel"]) / dt
            self.vel += (v - self.vel) * min(1.0, dt * 6)
        self.prev = j
        self.j, self.t, self.dt = j, t, dt
        return j

    def layers(self, wind=1.0):
        """[(pos, alpha, colour, size), ...] for back, body and front layers."""
        j, t = self.j, self.t
        back, body, front = [], [], []

        def add(dst, part, pos, col, keep=None):
            al = part.alpha if keep is None else part.alpha * keep
            dst.append((pos, al, col, part.size))

        # legs and boots (left = far side, drawn behind)
        for side, th, sh, boot, dst in (("l", self.th_l, self.sh_l, self.boot_l, back),
                                        ("r", self.th_r, self.sh_r, self.boot_r, body)):
            hip, kn, an = j["hip_" + side], j["kn_" + side], j["an_" + side]
            add(dst, th, *self._capsule(th, hip, kn, 0.060, 0.047))
            add(dst, sh, *self._capsule(sh, kn, an, 0.047, 0.036))
            add(dst, boot, *self._capsule(boot, an, an + np.array([0.095, -0.035]), 0.036, 0.026))
            dst.append(self._joint(kn, 0.046, P.INK))
            dst.append(self._joint(an, 0.034, P.INK))

        # far arm
        add(back, self.up_l, *self._capsule(self.up_l, j["sh_l"], j["el_l"], 0.052, 0.045))
        add(back, self.fo_l, *self._capsule(self.fo_l, j["el_l"], j["lh"], 0.045, 0.040))
        back.append(self._blob(self.hand_l, j["lh"], 0.012, P.INK))
        back.append(self._joint(j["el_l"], 0.044, P.INK))
        back.append(self._joint(j["sh_l"], 0.05, P.INK))

        # scarf tails (behind the body, blowing back)
        nb = j["neck"] - j["fw"] * 0.04 - j["td"] * 0.03
        add(back, self.scarf1, *self._ribbon(self.scarf1, nb, 0.58, 0.20, t, 0.0, wind, 0.034))
        add(back, self.scarf2, *self._ribbon(self.scarf2, nb - j["td"] * 0.02, 0.44, 0.26, t, 1.9, wind, 0.028))

        # scabbard
        sh, sd = j["scab_h"], j["scab_d"]
        add(body, self.scab, *self._capsule(self.scab, sh, sh + sd * SCAB_LEN, 0.018, 0.014))

        # coat
        body.append(self._coat(j, t, wind))
        add(body, self.torso, *self._capsule(self.torso, j["pel"] - j["td"] * 0.03, j["neck"], 0.092, 0.100, 0.016))
        add(body, self.belt, *self._capsule(self.belt, j["pel"] + j["td"] * 0.02, j["pel"] + j["td"] * 0.075, 0.094, 0.092))

        # short mantle over the shoulders (gives him his silhouette)
        m = self.mantle
        a = (m.u - 0.5) * np.pi * 1.15                                   # across the shoulders
        rr = 0.5 + 0.5 * np.abs(m.v)
        loc = np.stack([np.sin(a) * 0.135 * rr, -np.cos(a) * 0.095 * rr + 0.035], 1)
        loc[:, 1] -= 0.02 * np.sin(2.5 * self.t + m.u * 4) * (np.abs(a) > 1.0)
        td, fw = j["td"], j["fw"]
        pos = j["neck"] - td * 0.07 + np.outer(loc[:, 0], fw) + np.outer(loc[:, 1], td)
        lit = np.clip(loc[:, 0] / 0.135 + 0.2, 0, 1) * np.clip(loc[:, 1] / 0.06 + 0.6, 0, 1)
        body.append((pos, m.alpha, m.dark + (m.lit - m.dark) * (lit * 0.6)[:, None], m.size))

        # scarf wrap at the neck, hood
        wr = self.wrap
        a = wr.u * 2 * np.pi
        c = j["neck"] - j["td"] * 0.035
        pos = c + np.outer(np.cos(a) * 0.08, j["fw"]) + np.outer(np.sin(a) * 0.026 + wr.v * 0.014, j["td"])
        body.append((pos, wr.alpha, wr.lit * 0.85 + wr.dark * 0.15, wr.size))
        ha = np.radians(j["head_ang"])
        R = np.array([[np.cos(ha), -np.sin(ha)], [np.sin(ha), np.cos(ha)]])
        body.append((j["head"] + self.hood @ R.T, self.hood_al, self.hood_col, self.hood_sz))

        # sword arm, sword
        add(front, self.up_r, *self._capsule(self.up_r, j["sh_r"], j["el_r"], 0.054, 0.046))
        add(front, self.fo_r, *self._capsule(self.fo_r, j["el_r"], j["rh"], 0.046, 0.040))
        front.append(self._joint(j["sh_r"], 0.055, P.CLOTH_DARK))
        front.append(self._joint(j["el_r"], 0.046, P.CLOTH_DARK))
        front.extend(self._sword(j))
        front.append(self._blob(self.hand_r, j["rh"], 0.013, (52, 44, 40)))
        return back, body, front

    def _coat(self, j, t, wind):
        c = self.coat
        dn = unit(-90 - (90 - np.degrees(np.arctan2(j["td"][1], j["td"][0]))) * 0.4)   # hangs mostly down
        e = -perp(dn)                                                                     # towards the front
        top = j["pel"] + j["td"] * 0.06
        length = 0.62
        half = 0.098 + 0.13 * c.u + np.where(c.v < 0, 0.05, 0.0) * c.u
        lag = -np.outer(c.u ** 1.5 * 0.12, np.clip(self.vel, -2.5, 2.5))
        flap = -(0.06 + 0.04 * np.sin(2.1 * t + 3 * c.u + 1.5 * c.v)) * c.u ** 1.7 * wind
        pos = top + np.outer(c.u * length, dn) + np.outer(c.v * half, e)
        pos[:, 0] += flap + lag[:, 0]
        pos[:, 1] += 0.015 * c.u ** 2 * np.sin(3 * t + 2 * c.v) + lag[:, 1] * 0.5
        col = _shade(c, e)
        al = c.alpha * np.where(self.coat_slit, 0.0, 1.0)
        al = np.where(self.coat_hem, 1.0, al)
        return pos, al, col, c.size

    def _sword(self, j):
        out = []
        b, g = self.blade, self.grip
        # motion blur: several sub-steps when the blade moves fast
        prev = self.prev_blade or (j["guard"], j["u"])
        sweep = np.hypot(*(j["guard"] + j["u"] * BLADE - prev[0] - prev[1] * BLADE))
        steps = int(np.clip(sweep / 0.03, 1, 7))
        for k in range(steps):
            f = (k + 1) / steps
            guard = prev[0] + (j["guard"] - prev[0]) * f
            u = prev[1] + (j["u"] - prev[1]) * f
            u = u / max(np.hypot(*u), 1e-9)
            n = perp(u)
            w = 0.012 * np.where(b.u > 0.9, (1 - b.u) / 0.1, 1.0)
            pos = guard + np.outer(b.u * BLADE, u) + np.outer(b.v * w, n)
            col = _shade(b, n)
            al = b.alpha / steps ** 0.7
            if j["u"] is not None:
                # hide the part of the blade that is still inside the scabbard
                rel = pos - j["scab_h"]
                along = rel @ j["scab_d"]
                across = np.abs(rel @ perp(j["scab_d"]))
                al = np.where((along > -0.005) & (along < SCAB_LEN + 0.01) & (across < 0.03), 0.0, al)
            out.append((pos, al, col, b.size))
        u, guard = j["u"], j["guard"]
        n = perp(u)
        out.append((guard - np.outer(g.u * GRIP + 0.01, u) + np.outer(g.v * 0.012, n),
                    g.alpha, g.dark + (g.lit - g.dark) * (np.sin(g.u * 60) > 0)[:, None], g.size))
        gp = guard + np.outer(self.guard[:, 0] * 0.012, n) * 3.0 + np.outer(self.guard[:, 1] * 0.004, u)
        out.append((gp, np.full(len(gp), 0.9), np.tile(np.asarray(P.CLOTH_MID, float), (len(gp), 1)),
                    np.full(len(gp), 2.0)))
        pommel = guard - u * (GRIP + 0.02)
        out.append(self._blob(self.guard[:40], pommel, 0.009, P.INK))
        return out
