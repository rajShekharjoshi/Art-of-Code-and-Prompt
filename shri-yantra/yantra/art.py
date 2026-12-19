"""Turn the yantra into evenly spaced dots, each with a colour, a size, a layer and a time to appear.

Lines are chains of beads at an exact spacing. Fills sit on a hexagonal lattice and keep a clear
margin from every line, so no dots pile up or overlap. Each dot also gets `t_on`: the moment it
appears, which is what draws the yantra on screen (triangles from the bindu outwards, then the
chambers, the lotuses, the circles and the bhupura).
"""
import numpy as np

from . import geometry as G
from .palette import gradient

STEP_LINE = 0.34       # spacing of beads along a line (yantra units; R = 24)
STEP_FILL = 0.66       # spacing of the hexagonal fill lattice
MARGIN = 0.30          # fill dots keep this far from any line

LAYERS = ["bindu", "triangle", "chamber", "circle", "lotus8", "lotus16", "trivritta", "bhupura"]


class Dots:
    def __init__(self):
        self.p, self.c, self.s, self.t, self.layer, self.kind = [], [], [], [], [], []

    def add(self, pts, rgb, size, t_on, layer, kind=0):
        pts = np.asarray(pts, float).reshape(-1, 2)
        n = len(pts)
        self.p.append(pts)
        self.c.append(np.broadcast_to(np.asarray(rgb, float), (n, 3)))
        self.s.append(np.broadcast_to(size, (n,)).astype(float))
        self.t.append(np.broadcast_to(t_on, (n,)).astype(float))
        self.layer.append(np.full(n, LAYERS.index(layer)))
        self.kind.append(np.broadcast_to(kind, (n,)).astype(int))   # 0 line bead, 1 fill, 2 accent

    def done(self):
        cat = lambda L: np.concatenate(L)
        return dict(p=np.vstack(self.p), c=cat(self.c), s=cat(self.s), t=cat(self.t), layer=cat(self.layer), kind=cat(self.kind))


def beads(a, b, step=STEP_LINE):
    """Evenly spaced points from a to b (both ends included)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = max(2, int(round(np.linalg.norm(b - a) / step)) + 1)
    u = np.linspace(0, 1, n)[:, None]
    return a + (b - a) * u, u[:, 0]


def polyline_beads(pts, step=STEP_LINE):
    """Evenly spaced points along a polyline, and the fraction of its length at each."""
    pts = np.asarray(pts, float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    L = np.concatenate([[0], np.cumsum(seg)])
    n = max(2, int(round(L[-1] / step)) + 1)
    s = np.linspace(0, L[-1], n)
    x = np.interp(s, L, pts[:, 0]); y = np.interp(s, L, pts[:, 1])
    return np.stack([x, y], 1), s / L[-1]


def circle_beads(r, step=STEP_LINE, start=np.pi / 2, sign=1):
    n = int(round(2 * np.pi * r / step))
    a = np.arange(n) / n
    ang = start - sign * a * 2 * np.pi
    return np.stack([r * np.cos(ang), r * np.sin(ang)], 1), a


def hex_lattice(xmin, xmax, ymin, ymax, step=STEP_FILL):
    h = step * np.sqrt(3) / 2
    ys = np.arange(ymin, ymax + h, h)
    pts = []
    for j, y in enumerate(ys):
        xs = np.arange(xmin + (step / 2 if j % 2 else 0), xmax + step, step)
        pts.append(np.stack([xs, np.full(len(xs), y)], 1))
    return np.vstack(pts)


def dist_to_segments(P, segs):
    d = np.full(len(P), np.inf)
    for a, b in segs:
        a, b = np.asarray(a, float), np.asarray(b, float)
        ab = b - a
        t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
        d = np.minimum(d, np.linalg.norm(P - (a + t[:, None] * ab), axis=1))
    return d


def inside_poly(P, poly):
    """Even-odd point-in-polygon test."""
    x, y = P[:, 0], P[:, 1]
    inside = np.zeros(len(P), bool)
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        cond = ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1)
        inside ^= cond
    return inside


def build(theme):
    D = Dots()
    R = G.R
    tris = G.triangles()
    b0 = G.bindu()

    # ---- bindu: a small luminous cluster
    k = 1 + 6 + 12
    ang = np.concatenate([[0], np.arange(6) / 6 * 2 * np.pi, np.arange(12) / 12 * 2 * np.pi + 0.26])
    rad = np.concatenate([[0], np.full(6, 0.32), np.full(12, 0.62)])
    D.add(b0 + np.stack([rad * np.cos(ang), rad * np.sin(ang)], 1), theme["bindu"], np.where(rad == 0, 2.6, 1.5), 0.6 + rad * 0.8, "bindu", 2)

    # ---- the nine triangles, drawn by a pen from the bindu outwards (smallest first)
    order = sorted(range(len(tris)), key=lambda i: tris[i]["area"])
    segs = []
    for rank, i in enumerate(order):
        v = tris[i]["verts"]                          # base-left, base-right, apex
        path = [v[2], v[1], v[0], v[2]]               # apex -> right -> left -> apex
        pts, u = polyline_beads(path)
        start = 2.0 + rank * 0.5
        D.add(pts, theme["lines"], 1.25, start + u * 1.1, "triangle", 0)
        segs += [(v[0], v[1]), (v[1], v[2]), (v[2], v[0])]

    # ---- the chambers: a lattice inside the triangles, coloured by distance from the bindu
    P = hex_lattice(-R, R, -R, R)
    cover = np.zeros(len(P), int)
    for t in tris:
        cover += inside_poly(P, t["verts"])
    keep = (cover > 0) & (dist_to_segments(P, segs) > MARGIN) & (np.hypot(*P.T) < R - MARGIN)
    P, cover = P[keep], cover[keep]
    d = np.hypot(*(P - b0).T) / R
    col = gradient(theme["chambers"], d * 1.05) * np.where(cover % 2 == 1, 1.0, 0.72)[:, None]
    D.add(P, col * 1.12, 1.0, 7.0 + d * 2.4, "chamber", 1)

    # ---- the circle round the triangles
    pts, a = circle_beads(R + 0.15)
    D.add(pts, theme["circle"], 1.2, 9.4 + a * 1.0, "circle", 0)

    # ---- the two lotuses: outlines, a vein, and a lattice fill
    def lotus(n, r0, r1, sharp, offset, cols, layer, t0):
        line, fill = cols
        for i in range(n):
            poly = G.petal(i, n, r0, r1, sharp, offset)
            ts = t0 + (i / n) * 1.0
            pts, u = polyline_beads(poly)
            rr = np.hypot(*pts.T)
            grow = (rr - r0) / (r1 - r0)
            D.add(pts, line, 1.2, ts + grow * 0.8, layer, 0)
            ang = np.pi / 2 + (i + offset) / n * 2 * np.pi
            c = np.array([np.cos(ang), np.sin(ang)])          # the petal's direction
            vein, uv = beads(c * (r0 + 0.5), c * (r1 - 0.9), STEP_LINE * 1.4)
            D.add(vein, np.asarray(line) * 0.85, 0.95, ts + 0.3 + uv * 0.6, layer, 2)
            box = hex_lattice(poly[:, 0].min(), poly[:, 0].max(), poly[:, 1].min(), poly[:, 1].max(), STEP_FILL * 1.05)
            m = inside_poly(box, poly)
            box = box[m]
            dd = dist_to_segments(box, list(zip(poly[:-1], poly[1:])) + [(c * (r0 + 0.5), c * (r1 - 0.9))])
            box = box[(dd > MARGIN * 1.1) & (np.hypot(*box.T) > r0 + MARGIN)]      # stay outside the base circle
            g = (np.hypot(*box.T) - r0) / (r1 - r0)
            D.add(box, np.asarray(fill) * (0.85 + 0.4 * g)[:, None], 0.95, ts + 0.5 + g * 0.6, layer, 1)

    lotus(8, *G.LOTUS8[:2], 1.0, 0.0, theme["lotus8"], "lotus8", 9.9)
    pts, a = circle_beads(G.CIRCLE_A, sign=-1)
    D.add(pts, theme["circle"], 1.15, 11.0 + a * 1.0, "circle", 0)
    lotus(16, *G.LOTUS16[:2], 1.3, 0.5, theme["lotus16"], "lotus16", 11.6)
    pts, a = circle_beads(G.CIRCLE_B)
    D.add(pts, theme["circle"], 1.15, 13.0 + a * 0.9, "circle", 0)
    # beads between the lotus rings: 64 small accents
    for r, n, t0 in ((G.CIRCLE_A + 0.0, 64, 11.2), (G.CIRCLE_B + 0.0, 96, 13.2)):
        a = np.arange(n) / n * 2 * np.pi + np.pi / n
        D.add(np.stack([r * np.cos(a), r * np.sin(a)], 1), theme["marma"], 1.6, t0 + np.arange(n) / n, "circle", 2)

    # ---- trivritta: three circles, swept in alternating directions
    for k, (r, col) in enumerate(zip(G.TRIVRITTA, theme["trivritta"])):
        pts, a = circle_beads(r, sign=1 if k % 2 == 0 else -1, start=-np.pi / 2)
        D.add(pts, col, 1.15, 13.6 + k * 0.25 + a * 0.9, "trivritta", 0)

    # ---- bhupura: three square lines with gates, drawn outwards from the gates
    for k, s in enumerate(G.BHUPURA):
        path = G.bhupura_path(s, k)
        pts, u = polyline_beads(path)
        frac = (u * 4) % 1.0                           # each side drawn from its gate outwards
        t_on = 14.6 + k * 0.3 + np.abs(frac - 0.5) * 2 * 0.9           # gate first, corners last
        D.add(pts, np.asarray(theme["bhupura"]) * (1.0 - 0.12 * k), 1.2, t_on, "bhupura", 0)
    return D.done(), G.marma_points(0.06), b0
