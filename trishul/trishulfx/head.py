"""The trishul head as a 2D silhouette, turned into an embossed metal plate of dots.

The outline is drawn into a fine mask: a crescent base with two flame-shaped side prongs
(an outward-curling tip and an inner barb) and a tall leaf-shaped centre spear.
From the mask's distance field we get:
  - the outline                  (bright edge dots)
  - two engraved inner contours  (the filigree lines)
  - the medial ridge             (the raised spine of each blade)
  - a bevel height and normals   (so the plate shades like beaten metal when it turns)
"""
import cv2
import numpy as np

from .geometry import Curve, leaf, smooth

RES = 0.001                          # model units per mask pixel
X0, X1, Y0, Y1 = -0.66, 0.66, 0.50, 2.02
FORK_BASE = np.array([0.0, 0.60])    # where the molten growth starts

# right half; the left is mirrored.  Corners (tip, barb) split the smooth chains.
OUTER = [(0.0, 0.570), (0.13, 0.585), (0.28, 0.640), (0.39, 0.730), (0.450, 0.850), (0.472, 0.970),
         (0.446, 1.060), (0.482, 1.140), (0.556, 1.232), (0.592, 1.345), (0.565, 1.480)]
INNER_TOP = [(0.565, 1.480), (0.497, 1.362), (0.442, 1.280), (0.362, 1.240)]          # tip -> barb
INNER_LOW = [(0.362, 1.240), (0.392, 1.172), (0.346, 1.070), (0.310, 0.955), (0.262, 0.855),
             (0.175, 0.790), (0.085, 0.768), (0.0, 0.762)]                              # barb -> centre
TIP_R = (0.565, 1.480)
SPEAR_TIP = 1.965


def _chain(pts, n=300):
    return Curve(pts).at(np.linspace(0, 1, n))[0]


def outline_side():
    """Closed polygon of the right half of the crescent + side prong."""
    return np.vstack([_chain(OUTER), _chain(INNER_TOP, 120)[1:], _chain(INNER_LOW)[1:]])


def spear_polygon():
    y = np.linspace(0.70, SPEAR_TIP, 900)
    yb = 0.99                                                    # where the blade begins
    s = (y - yb) / (SPEAR_TIP - yb)
    neck = 0.032 + 0.018 * np.exp(-((y - 0.955) / 0.016) ** 2) + 0.012 * np.exp(-((y - 0.80) / 0.03) ** 2)
    blade = 0.128 * leaf(s, 0.30, 1.3)
    hw = np.where(y < yb, neck, np.maximum(neck * (1 - smooth(s / 0.12)), blade))
    hw[-1] = 0.0
    return np.vstack([np.stack([hw, y], 1), np.stack([-hw[::-1], y[::-1]], 1)])


def to_px(p):
    return np.stack([(p[:, 0] - X0) / RES, (Y1 - p[:, 1]) / RES], 1)


def to_model(cols, rows):
    return X0 + cols * RES, Y1 - rows * RES


def build_mask():
    W, H = int((X1 - X0) / RES), int((Y1 - Y0) / RES)
    mask = np.zeros((H, W), np.uint8)
    side = outline_side()
    left = side * np.array([-1, 1])
    for poly in (side, left, spear_polygon()):
        cv2.fillPoly(mask, [np.round(to_px(poly) * 16).astype(np.int32)], 255, cv2.LINE_AA, shift=4)
    mask = (mask > 127).astype(np.uint8)
    return mask


class HeadField:
    def __init__(self):
        self.mask = build_mask()
        self.dist = cv2.distanceTransform(self.mask, cv2.DIST_L2, 5)            # pixels to the edge
        bev = 20.0
        self.h = smooth(self.dist / bev)                                       # bevel height 0..1
        hb = cv2.GaussianBlur(self.h.astype(np.float32), (0, 0), 3)
        self.gx = cv2.Sobel(hb, cv2.CV_32F, 1, 0, ksize=3) / 8.0
        self.gy = cv2.Sobel(hb, cv2.CV_32F, 0, 1, ksize=3) / 8.0
        dil = cv2.dilate(self.dist, np.ones((5, 5), np.uint8))
        self.ridge = (self.dist >= dil - 1e-3) & (self.dist > 9)
        cs, _ = cv2.findContours(self.mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        self.contour = np.vstack([c[:, 0, :] for c in cs]).astype(float)       # (col, row)

    def sample(self, rows, cols):
        r = np.clip(np.round(rows).astype(int), 0, self.mask.shape[0] - 1)
        c = np.clip(np.round(cols).astype(int), 0, self.mask.shape[1] - 1)
        return r, c

    def normals(self, rows, cols, side):
        r, c = self.sample(rows, cols)
        k = 9.0
        nx = -self.gx[r, c] * k * side
        ny = self.gy[r, c] * k                      # rows grow downward
        nz = np.ones_like(nx) * side
        n = np.stack([nx, ny, nz], 1)
        return n / np.linalg.norm(n, axis=1, keepdims=True)

    def pick(self, sel, k, rng):
        rows, cols = np.nonzero(sel)
        i = rng.integers(0, len(rows), k)
        return rows[i] + rng.uniform(-0.5, 0.5, k), cols[i] + rng.uniform(-0.5, 0.5, k)
