"""A koi seen from above.

Path:  a closed Lissajous-style curve whose frequencies are whole numbers of the loop
       period, so every fish returns to its start exactly when the video loops.
Body:  the spine follows the path behind the head (by arc length), plus a travelling
       wave that grows towards the tail - the S-shaped swimming motion.
Skin:  a straight texture (pattern + scales) is bent onto the spine: for every pixel near
       the fish we find the nearest point of the spine, giving (u along, v across), and
       sample the texture there.  The body is shaded as a rounded shape with a wet
       highlight along the back.
Fins:  translucent pectoral fins that paddle, and a long flowing tail that lags behind the
       body's wave.
"""
import cv2
import numpy as np

from .textures import koi_texture

TAU = 2 * np.pi
_f = np.float32

W_U = np.array([0.0, 0.025, 0.07, 0.16, 0.30, 0.48, 0.66, 0.79, 0.86])
W_W = np.array([0.0, 0.072, 0.112, 0.140, 0.146, 0.124, 0.080, 0.044, 0.032])
BODY_END = 0.86


def smooth_loop(ctrl, n, length):
    """Closed Catmull-Rom curve through ctrl points, then smoothed until no turn is tighter than ~0.6 body lengths."""
    k = len(ctrl)
    out = []
    per = n // k
    for i in range(k):
        p0, p1, p2, p3 = ctrl[(i - 1) % k], ctrl[i], ctrl[(i + 1) % k], ctrl[(i + 2) % k]
        u = np.linspace(0, 1, per, endpoint=False)[:, None]
        out.append(0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    P = np.vstack(out).astype(np.float32)
    for _ in range(60):
        d1 = np.gradient(np.vstack([P[-2:], P, P[:2]]), axis=0)[2:-2]
        d2 = np.gradient(np.gradient(np.vstack([P[-2:], P, P[:2]]), axis=0), axis=0)[2:-2]
        curv = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(np.linalg.norm(d1, axis=1) ** 3, 1e-9)
        if 1 / max(curv.max(), 1e-9) > 0.6 * length:
            break
        g = np.exp(-0.5 * (np.fft.fftfreq(len(P)) * len(P) / (len(P) / (TAU * 40))) ** 2)   # circular gaussian, sigma 40 samples
        P = np.real(np.fft.ifft(np.fft.fft(P, axis=0) * g[:, None], axis=0)).astype(np.float32)
    return P.astype(float)


def halfwidth(u):
    return np.interp(u, W_U, W_W)


class Koi:
    J = 56                                                            # spine samples

    def __init__(self, rng, kind, length, loop_pts, offset, depth, period):
        self.kind, self.L, self.depth, self.T = kind, float(length), float(depth), float(period)
        self.tex = koi_texture(rng, kind)
        th, tw = self.tex.shape[:2]
        for side in (-1, 1):                                          # eyes
            cv2.circle(self.tex, (int(0.07 * tw), int((0.5 + side * 0.33) * th)), max(3, th // 30), (18, 18, 20), -1, cv2.LINE_AA)
        self.fin_col = np.clip(self.tex[:, int(0.8 * tw)].mean(0) * 0.30 + np.array((250, 248, 242)) * 0.70, 0, 255)
        self.beat = round((1.15 + 0.05 * rng.integers(-2, 3)) * period) / period   # whole number of beats per loop
        self.offset = float(offset)
        self.path = smooth_loop(np.asarray(loop_pts, float), 6000, self.L)
        seg = np.linalg.norm(np.diff(np.vstack([self.path, self.path[:1]]), axis=0), axis=1)
        self.arc = np.concatenate([[0], np.cumsum(seg)])
        self.path = np.vstack([self.path, self.path[:1]])
        self.total = self.arc[-1]
        self.flap_ph = rng.uniform(0, TAU)

    # ----------------------------------------------------------------- spine
    def _at_arc(self, a):
        a = np.mod(a, self.total)
        return np.stack([np.interp(a, self.arc, self.path[:, 0]), np.interp(a, self.arc, self.path[:, 1])], 1)

    def head_arc(self, t):
        """Cruising speed with a gentle surge, exactly one lap per period."""
        f = (t / self.T + self.offset) % 1.0
        return self.total * f + 0.02 * self.total * np.sin(TAU * f * 2 + self.offset * 7) / (TAU * 2) * TAU * 0.5

    def spine(self, t):
        head_arc = self.head_arc(t)
        s = np.linspace(0, 1.0, self.J)
        P = self._at_arc(head_arc - s * self.L)
        tan = np.gradient(P, axis=0)
        tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-9)
        nrm = np.stack([-tan[:, 1], tan[:, 0]], 1)
        wave = (0.055 * s ** 1.7 * np.sin(TAU * (1.05 * s - self.beat * t)) -
                0.010 * (1 - s) ** 3 * np.sin(TAU * (-self.beat * t) + 0.6)) * self.L
        P = P + nrm * wave[:, None]
        tan = np.gradient(P, axis=0)
        tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-9)
        nrm = np.stack([-tan[:, 1], tan[:, 0]], 1)
        return s, P, tan, nrm                                          # tan points from head to tail

    # ----------------------------------------------------------------- draw
    def fins(self, t, s, P, tan, nrm):
        """Fin polygons in pixel coordinates (tail, two pectorals) with their opacity."""
        L = self.L
        out = []
        # tail: two lobes that swing with (and slightly behind) the body wave
        i = int(BODY_END * (self.J - 1))
        root, back, n = P[i], tan[i], nrm[i]
        swing = 0.55 * np.sin(TAU * (1.05 * 1.12 - self.beat * t) - 0.5)
        c, sn = np.cos(swing), np.sin(swing)
        b2 = back * c + n * sn
        n2 = np.array([-b2[1], b2[0]])
        pts = []
        for k in np.linspace(0, 1, 18):                                # upper lobe edge, out to the tip and back to the notch
            sp = (k * 2 - 1)
            reach = 0.25 + 0.10 * abs(sp) ** 1.6 - 0.05 * (1 - abs(sp)) ** 6 - 0.06 * abs(sp) ** 12
            flow = 0.035 * np.sin(TAU * (self.beat * t) * -1 + sp * 2.0) * abs(sp)
            pts.append(root + b2 * reach * L + n2 * (sp * 0.19 + flow) * L)
        pts = [root + n2 * 0.028 * L] + pts[::-1] + [root - n2 * 0.028 * L]
        out.append((np.array(pts), 0.80, "tail", root, b2))
        # pectorals: paddle forward and back
        j = int(0.19 * (self.J - 1))
        flap = 0.45 * np.sin(TAU * 0.8 * t + self.flap_ph)
        for side in (-1, 1):
            base = P[j] + nrm[j] * side * halfwidth(0.19) * L * 0.85
            ang = side * (0.95 + 0.25 * flap)
            d = tan[j] * np.cos(ang) + nrm[j] * np.sin(ang) * side * side
            d = tan[j] * np.cos(abs(ang)) + nrm[j] * side * np.sin(abs(ang))
            q = np.array([-d[1], d[0]])
            shape = [base + d * (0.20 * L) * k + q * (0.06 * L) * np.sin(np.pi * k) ** 0.7 * sgn
                     for sgn in (1, -1) for k in (np.linspace(0, 1, 10) if sgn == 1 else np.linspace(1, 0, 10))]
            out.append((np.array(shape), 0.72, "pec", base, d))
        return out

    def render(self, size, shadow, caustic, t, water, shadow_off):
        """Paint this koi: returns (x0, y0, rgb layer, alpha) and adds its shadow into `shadow`."""
        W, H = size
        L = self.L
        s, P, tan, nrm = self.spine(t)
        fins = self.fins(t, s, P, tan, nrm)
        allp = np.vstack([P] + [f[0] for f in fins])
        pad = int(0.14 * L) + 4
        x0, y0 = max(0, int(allp[:, 0].min()) - pad), max(0, int(allp[:, 1].min()) - pad)
        x1, y1 = min(W, int(allp[:, 0].max()) + pad), min(H, int(allp[:, 1].max()) + pad)
        if x1 <= x0 or y1 <= y0:
            return None
        bw, bh = x1 - x0, y1 - y0
        layer = np.zeros((bh, bw, 3), _f)
        alpha = np.zeros((bh, bw), _f)

        # fins first (the body lies over their roots)
        for poly, op, name, root, d in fins:
            m = np.zeros((bh, bw), _f)
            q = np.round((poly - [x0, y0]) * 4).astype(np.int32)
            cv2.fillPoly(m, [q], 1.0, cv2.LINE_AA, shift=2)
            # fin rays: faint lines fanning out from the root
            rays = np.zeros((bh, bw), _f)
            for e in poly[1:-1:2]:
                a = np.round((root - [x0, y0]) * 4).astype(int); b = np.round((e - [x0, y0]) * 4).astype(int)
                cv2.line(rays, tuple(a), tuple(b), 1.0, 1, cv2.LINE_AA, shift=2)
            edge_m = np.zeros((bh, bw), _f)
            cv2.polylines(edge_m, [q], True, 1.0, 2, cv2.LINE_AA, shift=2)
            m = cv2.GaussianBlur(m, (0, 0), 1.6)
            rays = cv2.GaussianBlur(rays, (0, 0), 0.8)
            # thin membrane: more opaque near the root, fading towards the edge, faint rays
            dist = np.zeros((bh, bw), _f)
            cv2.circle(dist, tuple(np.round(root - [x0, y0]).astype(int)), int(0.42 * self.L), 1.0, -1, cv2.LINE_AA)
            fade = 0.55 + 0.45 * cv2.GaussianBlur(dist, (0, 0), 0.15 * self.L)
            a_f = np.clip(m * op * fade * (0.80 + 0.20 * rays) + 0.12 * edge_m * m, 0, 1)
            col = self.fin_col * (1 + 0.04 * rays[..., None])
            layer = layer * (1 - a_f[..., None]) + col * a_f[..., None]
            alpha = alpha + a_f * (1 - alpha)

        # body: (u, v) for each pixel by nearest spine point, computed at half resolution
        hw, hh = (bw + 1) // 2, (bh + 1) // 2
        near = np.zeros((hh, hw), np.uint8)                            # only pixels close to the body
        sp = np.round((P - [x0, y0]) / 2 * 4).astype(np.int32)
        cv2.polylines(near, [sp], False, 1, int(0.26 * L) + 6, cv2.LINE_8, shift=2)
        iy, ix = np.nonzero(near)
        pts = np.stack([ix * 2 + x0 + 0.5, iy * 2 + y0 + 0.5], 1).astype(_f)
        d2 = ((pts[:, None, :] - P[None, :, :].astype(_f)) ** 2).sum(-1)
        j = np.argmin(d2, axis=1)
        best_u = np.ones(len(pts), _f); best_v = np.full(len(pts), 9.0, _f); best_d = np.full(len(pts), 1e9, _f)
        for o in (0, -1):                                              # project onto the segment after / before it
            a_i = np.clip(j + o, 0, self.J - 2)
            A, B = P[a_i], P[a_i + 1]
            AB = B - A
            tt = np.clip(((pts - A) * AB).sum(1) / np.maximum((AB * AB).sum(1), 1e-9), 0, 1)
            Q = A + AB * tt[:, None]
            dd = np.linalg.norm(pts - Q, axis=1)
            u = (a_i + tt) / (self.J - 1)
            sgn = np.sign(AB[:, 0] * (pts[:, 1] - A[:, 1]) - AB[:, 1] * (pts[:, 0] - A[:, 0]))
            hwid = np.maximum(halfwidth(u) * L, 1e-3)
            v = sgn * dd / hwid
            better = dd < best_d
            best_d = np.where(better, dd, best_d); best_u = np.where(better, u, best_u); best_v = np.where(better, v, best_v)
        U = np.ones((hh, hw), _f); V = np.full((hh, hw), 9.0, _f)
        U[iy, ix] = best_u; V[iy, ix] = best_v
        um = cv2.resize(U, (bw, bh), interpolation=cv2.INTER_LINEAR)
        vm = cv2.resize(V, (bw, bh), interpolation=cv2.INTER_LINEAR)
        valid = cv2.resize(near.astype(_f), (bw, bh), interpolation=cv2.INTER_LINEAR) > 0.999   # ignore the sampled area's rim
        th, tw = self.tex.shape[:2]
        mx = (np.clip(um / BODY_END, 0, 1) * (tw - 1)).astype(_f)
        my = ((np.clip(vm, -1, 1) + 1) / 2 * (th - 1)).astype(_f)
        skin = cv2.remap(self.tex, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        hwpx = halfwidth(um) * L
        edge = np.clip((1 - np.abs(vm)) * hwpx / 1.3, 0, 1) * (um <= BODY_END + 0.002) * valid
        round_ = np.sqrt(np.clip(1 - vm ** 2, 0, 1))
        shade = 0.42 + 0.58 * round_
        spec = np.exp(-((vm + 0.22) / 0.20) ** 2) * np.clip(um * 4, 0, 1) * np.clip((BODY_END - um) * 6, 0, 1)
        body = skin * shade[..., None] + 90 * spec[..., None]
        layer = layer * (1 - edge[..., None]) + body * edge[..., None]
        alpha = alpha + edge * (1 - alpha)

        # light dapples from the surface, then the water between us and the fish
        cz = caustic[y0:y1, x0:x1]
        layer *= (0.88 + 0.35 * cz)[..., None]
        k = 0.12 + 0.45 * self.depth
        layer = layer * (1 - k) + water * k
        if self.depth > 0.4:
            layer = cv2.GaussianBlur(layer, (0, 0), 0.6 + 1.6 * (self.depth - 0.4))
            alpha = cv2.GaussianBlur(alpha, (0, 0), 0.6 + 1.6 * (self.depth - 0.4))

        # shadow on the floor: offset away from the light, softer for fish high in the water
        off = shadow_off * (1.4 - self.depth)
        sx0, sy0 = int(x0 + off[0]), int(y0 + off[1])
        a_x0, a_y0 = max(0, sx0), max(0, sy0)
        a_x1, a_y1 = min(W, sx0 + bw), min(H, sy0 + bh)
        if a_x1 > a_x0 and a_y1 > a_y0:
            sm = alpha[a_y0 - sy0:a_y1 - sy0, a_x0 - sx0:a_x1 - sx0]
            shadow[a_y0:a_y1, a_x0:a_x1] = np.maximum(shadow[a_y0:a_y1, a_x0:a_x1], sm * (0.85 - 0.4 * self.depth))
        return x0, y0, layer, alpha
