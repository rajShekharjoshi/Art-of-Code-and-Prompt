"""The Shri Yantra, constructed exactly.

Nine interlocking isosceles triangles inside a circle: five pointing down (Shakti) and four
pointing up (Shiva). The two largest touch the circle with all three corners; every other apex
rests on the base of another triangle; the lines meet in triple points (the marma sthanas). The
interlocking makes the 43 chambers arranged round the bindu.

Construction: the five-parameter method published in Zpravodaj CSTUG 19 (2009), pp. 211-220 ("Shri
Yantra"), with A = 0.63295, B = 0.22896, C = 0.13113, D = 0.44115, E = 0.68517 (unit circle).
Every later point is an intersection or a midpoint of earlier ones, mirrored about the vertical axis.
Units here: the circle has radius R = 24.

Around it: the 8-petal lotus, the 16-petal lotus, three circles (trivritta) and the bhupura, a
square of three lines with a T-shaped gate on each side.
"""
import numpy as np

R = 24.0
PARAMS = dict(A=0.63295, B=0.22896, C=0.13113, D=0.44115, E=0.68517)


def _x(p, q, r, s):
    """Intersection of line p-q with line r-s."""
    p, q, r, s = (np.asarray(v, float) for v in (p, q, r, s))
    d = (q[0] - p[0]) * (s[1] - r[1]) - (q[1] - p[1]) * (s[0] - r[0])
    t = ((r[0] - p[0]) * (s[1] - r[1]) - (r[1] - p[1]) * (s[0] - r[0])) / d
    return p + t * (q - p)


def construct(A=0.63295, B=0.22896, C=0.13113, D=0.44115, E=0.68517):
    """All construction points (unit circle) and the nine triangles as point-number triples."""
    H = lambda y: ((-5.0, y), (5.0, y))
    V = ((0.0, -5.0), (0.0, 5.0))
    M = lambda p: np.array([-p[0], p[1]])
    P = {}
    P[1] = np.array([D, A]); P[2] = M(P[1]); P[3] = np.array([0.0, -C])
    P[4] = np.array([np.sqrt(1 - B * B), -B]); P[5] = M(P[4]); P[6] = np.array([0.0, 1.0])
    P[7] = _x(P[1], P[3], P[4], P[6]); P[8] = M(P[7]); P[9] = np.array([0.0, P[7][1]])
    P[10] = np.array([0.0, -B]); P[11] = np.array([0.0, -A])
    P[12] = np.array([E, P[7][1]]); P[13] = _x(P[11], P[12], P[4], P[6])
    P[14] = np.array([np.sqrt(1 - P[13][1] ** 2), P[13][1]]); P[15] = M(P[14]); P[16] = np.array([0.0, -1.0])
    P[17] = M(P[12])
    P[18] = _x(P[1], P[3], *H(P[14][1])); P[19] = _x(P[11], P[12], P[4], P[5])
    P[20] = np.array([0.0, P[13][1]]); P[21] = _x(P[19], P[20], *H(-A)); P[22] = M(P[21])
    P[23] = _x(P[14], P[16], P[4], P[5]); P[24] = _x(P[20], P[21], P[14], P[16])
    P[25] = _x(P[18], P[23], *V); P[26] = _x(P[3], P[7], *H(P[25][1])); P[27] = M(P[26])
    P[28] = _x(P[23], P[25], *H(P[24][1])); P[29] = M(P[28])
    P[30] = _x(P[3], (1.0, -C), P[11], P[13]); P[31] = M(P[30])
    P[32] = np.array([0.0, P[28][1]]); P[33] = _x(P[1], P[3], P[30], P[9]); P[34] = M(P[33])
    P[35] = _x(P[25], P[28], P[33], P[34]); P[36] = M(P[35])
    P[37] = _x(P[20], P[21], P[1], P[3]); P[38] = M(P[37])
    P[39] = _x(P[37], P[38], P[30], P[9]); P[40] = M(P[39])
    tris = [(4, 5, 6), (14, 15, 16), (11, 12, 17), (20, 21, 22), (26, 27, 3), (25, 28, 29),
            (30, 31, 9), (32, 35, 36), (10, 39, 40)]
    return P, tris


def triangles():
    """The nine triangles (scaled to R): dicts with up (bool), verts (3x2: two base corners, apex), size rank."""
    P, tris = construct(**PARAMS)
    out = []
    for t in tris:
        v = np.array([P[i] for i in t]) * R
        apex = v[np.argmin(np.abs(v[:, 0]))]
        base = v[np.abs(v[:, 0]) > 1e-9]
        base = base[np.argsort(base[:, 0])]
        out.append(dict(up=bool(apex[1] > base[0, 1]), verts=np.vstack([base, apex]),
                        area=0.5 * abs(base[1, 0] - base[0, 0]) * abs(apex[1] - base[0, 1])))
    out.sort(key=lambda d: -d["area"])               # largest first
    return out


def edges():
    """All 27 triangle edges as (p, q) pairs."""
    out = []
    for t in triangles():
        v = t["verts"]
        out += [(v[0], v[1]), (v[1], v[2]), (v[2], v[0])]
    return out


def _seg_intersect(p, q, r, s):
    d = (q[0] - p[0]) * (s[1] - r[1]) - (q[1] - p[1]) * (s[0] - r[0])
    if abs(d) < 1e-12:
        return None
    t = ((r[0] - p[0]) * (s[1] - r[1]) - (r[1] - p[1]) * (s[0] - r[0])) / d
    u = ((r[0] - p[0]) * (q[1] - p[1]) - (r[1] - p[1]) * (q[0] - p[0])) / d
    if -1e-9 <= t <= 1 + 1e-9 and -1e-9 <= u <= 1 + 1e-9:
        return p + t * (q - p)
    return None


def marma_points(tol=0.35):
    """Points where three or more lines (nearly) meet: the marma sthanas."""
    E = edges()
    pts = []
    for i in range(len(E)):
        for j in range(i + 1, len(E)):
            x = _seg_intersect(*E[i], *E[j])
            if x is not None:
                pts.append((x, i, j))
    groups = []
    for x, i, j in pts:
        for g in groups:
            if np.linalg.norm(g["x"] - x) < tol:
                g["lines"] |= {i, j}; g["pts"].append(x); g["x"] = np.mean(g["pts"], 0)
                break
        else:
            groups.append(dict(x=x, lines={i, j}, pts=[x]))
    return np.array([g["x"] for g in groups if len(g["lines"]) >= 3])


def bindu():
    """The bindu: the centre of the innermost (smallest, downward) triangle."""
    return triangles()[-1]["verts"].mean(0)


def region_map(res=0.04):
    """Rasterise the triangles inside the circle and label the cells between the lines.
    Returns (labels, n_cover, extent): labels of connected cells, how many triangles cover each pixel."""
    import cv2
    n = int(2 * R / res) + 1
    ys, xs = np.mgrid[0:n, 0:n]
    X, Y = xs * res - R, R - ys * res
    cover = np.zeros((n, n), np.int32)
    for t in triangles():
        v = t["verts"]
        inside = np.ones((n, n), bool)
        for a, b in ((v[0], v[1]), (v[1], v[2]), (v[2], v[0])):
            c = v.mean(0)
            s = np.sign((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
            inside &= s * ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) > 0
        cover += inside
    line = np.zeros((n, n), np.uint8)
    for p, q in edges():
        P = ((p[0] + R) / res, (R - p[1]) / res)
        Q = ((q[0] + R) / res, (R - q[1]) / res)
        cv2.line(line, tuple(int(round(v)) for v in P), tuple(int(round(v)) for v in Q), 1, 2)
    free = ((cover > 0) & (line == 0)).astype(np.uint8)
    k, lab = cv2.connectedComponents(free, connectivity=4)
    return lab, cover, (X, Y), k - 1


def small_triangles(res=0.04, min_area=0.15):
    """The small triangles formed by the interlocking: list of (centroid, area, cover count)."""
    lab, cover, (X, Y), k = region_map(res)
    out = []
    for i in range(1, k + 1):
        m = lab == i
        a = m.sum() * res * res
        if a >= min_area:
            out.append((np.array([X[m].mean(), Y[m].mean()]), a, int(np.bincount(cover[m]).argmax())))
    return out


# ---------------------------------------------------------------- the outer parts
LOTUS8 = (R + 0.6, 31.0, 8)          # inner radius, tip radius, petals
CIRCLE_A = 31.6
LOTUS16 = (CIRCLE_A + 0.5, 38.6, 16)
CIRCLE_B = 39.2
TRIVRITTA = (40.8, 42.0, 43.2)
BHUPURA = (45.5, 47.5, 49.5)          # half-sizes of the three square lines
GATE = 7.0                            # gate half-width on the innermost line


def petal(i, n, r0, r1, sharp=1.0, offset=0.0):
    """One lotus petal outline (closed), centred at angle i/n of a turn, pointing up first."""
    a0 = np.pi / 2 + (i + offset) / n * 2 * np.pi
    w = np.pi / n * 0.985
    t = np.linspace(0, 1, 60)
    r = r0 + (r1 - r0) * t
    # a pointed arch: full width at the base (neighbours touch), a gentle swell, then a sharp tip
    width = w * np.cos(t * np.pi / 2) ** (0.85 * sharp) * (1 + 0.22 * np.sin(np.pi * t))
    width = np.minimum(width, w)
    left = np.stack([r * np.cos(a0 - width), r * np.sin(a0 - width)], 1)
    right = np.stack([r * np.cos(a0 + width), r * np.sin(a0 + width)], 1)
    tip = np.array([[r1 * np.cos(a0), r1 * np.sin(a0)]])
    return np.vstack([left, tip, right[::-1]])


def bhupura_path(s, k):
    """One square line of the bhupura with a T-shaped gate on every side (k = 0 inner .. 2 outer)."""
    g = GATE + 1.6 * k                   # gate half-width
    d = 2.6                              # how far the gate stands out
    e = 1.6                              # the T's shoulders
    side = [(-s, s), (-g, s), (-g, s + d), (-g - e, s + d), (-g - e, s + d + 1.6),
            (g + e, s + d + 1.6), (g + e, s + d), (g, s + d), (g, s), (s, s)]
    pts = []
    for q in range(4):                   # rotate the top side round the four sides
        a = -q * np.pi / 2
        c, sn = np.cos(a), np.sin(a)
        pts += [(x * c - y * sn, x * sn + y * c) for x, y in side[:-1]]
    pts.append(pts[0])
    return np.array(pts)
