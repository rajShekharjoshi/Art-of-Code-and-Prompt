"""Turn a picture into clean line art, then into pen strokes (polylines) that can be animated.

1. upscale, smooth flat areas while keeping edges (bilateral filter)
2. XDoG (eXtended Difference of Gaussians): the classic 'ink drawing' edge filter
3. drop specks, thin every line to one pixel (skeleton)
4. walk the skeleton into polylines, smooth them, drop the very short ones
"""
import cv2
import numpy as np
from skimage.morphology import remove_small_objects, skeletonize

NB = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def load(path, height=1500):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    w = round(im.width * height / im.height)
    return cv2.resize(np.asarray(im), (w, height), interpolation=cv2.INTER_LANCZOS4)


def xdog(rgb, sigma=1.7, k=1.6, p=28, eps=0.0, phi=12):
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    g = cv2.bilateralFilter(g, 9, 0.08, 7)
    a, b = cv2.GaussianBlur(g, (0, 0), sigma), cv2.GaussianBlur(g, (0, 0), sigma * k)
    d = (1 + p) * a - p * b
    return np.where(d >= eps, 1.0, 1 + np.tanh(phi * (d - eps)))   # 1 = paper, 0 = ink


def ink_mask(rgb, sigma=1.7, min_area=40):
    ink = xdog(rgb, sigma) < 0.5
    ink = remove_small_objects(ink, min_area)
    return ink


def trace(mask, min_len=14):
    """Skeleton -> list of polylines (N x 2 arrays of x, y)."""
    sk = skeletonize(mask)
    H, W = sk.shape
    pts = set(zip(*np.nonzero(sk)))
    def nbrs(p):
        r, c = p
        return [(r + dr, c + dc) for dr, dc in NB if (r + dr, c + dc) in pts]
    deg = {p: len(nbrs(p)) for p in pts}
    seen_edge = set()
    strokes = []
    def walk(a, b):
        path = [a, b]
        prev, cur = a, b
        while deg[cur] == 2:
            nxt = [q for q in nbrs(cur) if q != prev]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
            if (prev, cur) in seen_edge:
                break
            seen_edge.add((prev, cur)); seen_edge.add((cur, prev))
            path.append(cur)
            if cur == a:
                break
        return path
    # start from ends and junctions
    for p in [q for q in pts if deg[q] != 2]:
        for n in nbrs(p):
            if (p, n) in seen_edge:
                continue
            seen_edge.add((p, n)); seen_edge.add((n, p))
            strokes.append(walk(p, n))
    # closed loops with no ends
    for p in pts:
        for n in nbrs(p):
            if (p, n) not in seen_edge:
                seen_edge.add((p, n)); seen_edge.add((n, p))
                strokes.append(walk(p, n))
    out = []
    for s in strokes:
        a = np.array([(c, r) for r, c in s], np.float32)
        if len(a) < 2:
            continue
        L = np.hypot(*np.diff(a, axis=0).T).sum()
        if L < min_len:
            continue
        if len(a) >= 5:                                          # soften the pixel staircase
            k = np.ones(5) / 5
            sm = np.stack([np.convolve(np.pad(a[:, i], 2, mode="edge"), k, "valid") for i in range(2)], 1)
            sm[0], sm[-1] = a[0], a[-1]
            a = sm
        out.append(a)
    return out


def merge(strokes, join=3.0):
    """Join strokes whose ends touch, so the pen draws longer, more natural lines."""
    strokes = [s for s in strokes]
    changed = True
    while changed:
        changed = False
        ends = {}
        for i, s in enumerate(strokes):
            for which, p in ((0, s[0]), (1, s[-1])):
                ends.setdefault((round(p[0] / join), round(p[1] / join)), []).append((i, which))
        used = set()
        new = []
        for key, lst in ends.items():
            if len(lst) != 2:
                continue
            (i, wi), (j, wj) = lst
            if i == j or i in used or j in used:
                continue
            a = strokes[i] if wi == 1 else strokes[i][::-1]
            b = strokes[j] if wj == 0 else strokes[j][::-1]
            new.append(np.vstack([a, b]))
            used |= {i, j}
            changed = True
        strokes = [s for k, s in enumerate(strokes) if k not in used] + new
    return strokes
