"""Countries from Natural Earth (world-atlas TopoJSON) -> an equirectangular country map, and 24,000 hellos
placed inside their countries, each in the language spoken there."""
import json
from pathlib import Path

import cv2
import numpy as np

from .greetings import C, L, REGIONS, SKIP

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "countries-50m.json"


def decode_topojson(path=DATA):
    d = json.loads(Path(path).read_text())
    sx, sy = d["transform"]["scale"]
    tx, ty = d["transform"]["translate"]
    arcs = []
    for a in d["arcs"]:
        q = np.cumsum(np.asarray(a, float), axis=0)
        arcs.append(np.c_[q[:, 0] * sx + tx, q[:, 1] * sy + ty])

    def ring(idx):
        pts = []
        for i in idx:
            a = arcs[i] if i >= 0 else arcs[~i][::-1]
            pts.append(a if not pts else a[1:])
        return np.vstack(pts)

    countries = []
    for g in d["objects"]["countries"]["geometries"]:
        name = g["properties"]["name"]
        polys = []
        if g["type"] == "Polygon":
            polys = [[ring(r) for r in g["arcs"]]]
        elif g["type"] == "MultiPolygon":
            polys = [[ring(r) for r in p] for p in g["arcs"]]
        countries.append((name, polys))
    return countries


def country_map(W=4096, H=2048):
    """Label image (0 = ocean); labels index into the returned names list (1-based)."""
    countries = decode_topojson()
    # draw big countries first so enclaves (Lesotho, San Marino...) end up on top
    def area(polys):
        return sum(cv2.contourArea(p[0].astype(np.float32)) for p in polys if len(p))
    order = sorted(range(len(countries)), key=lambda i: -area(countries[i][1]))
    lab = np.zeros((H, W * 3), np.int32)
    names = [None]
    for i in order:
        name, polys = countries[i]
        names.append(name)
        k = len(names) - 1
        for p in polys:
            rings = []
            for r in p:
                lon = np.degrees(np.unwrap(np.radians(r[:, 0])))
                x = (lon + 180 + 360) / 360 * W
                y = (90 - r[:, 1]) / 180 * H
                rings.append(np.round(np.c_[x, y] * 4).astype(np.int32))
            canvas = np.zeros((H, W * 3), np.uint8)
            cv2.fillPoly(canvas, rings, 1, lineType=cv2.LINE_8, shift=2)
            lab[canvas > 0] = k
    # fold the 3 copies back into one world
    out = lab[:, W:2 * W].copy()
    for off in (0, 2 * W):
        part = lab[:, off:off + W]
        out = np.where((out == 0) & (part > 0), part, out)
    return out, names


def sample_hellos(n=24000, seed=5, lab=None, names=None):
    """Positions (lat, lon in degrees), country and language key for each hello."""
    rng = np.random.default_rng(seed)
    if lab is None:
        lab, names = country_map()
    H, W = lab.shape
    lats, lons, cidx = [], [], []
    got = 0
    while got < n:
        m = n * 4
        lon = rng.uniform(-180, 180, m)
        lat = np.degrees(np.arcsin(rng.uniform(-1, 1, m)))       # uniform on the sphere
        x = np.clip(((lon + 180) / 360 * W).astype(int), 0, W - 1)
        y = np.clip(((90 - lat) / 180 * H).astype(int), 0, H - 1)
        k = lab[y, x]
        ok = k > 0
        # Antarctica (and other skipped places) much sparser
        sk = np.array([names[i] in SKIP if i > 0 else False for i in k])
        ok &= ~(sk & (rng.random(m) > 0.25))
        lats.append(lat[ok]); lons.append(lon[ok]); cidx.append(k[ok])
        got += ok.sum()
    lat = np.concatenate(lats)[:n]
    lon = np.concatenate(lons)[:n]
    ci = np.concatenate(cidx)[:n]
    keys = list(L)
    lang = np.empty(n, object)
    for i in range(n):
        nm = names[ci[i]]
        if nm in C:
            opts = C[nm]
            r = rng.random() * sum(w for _, w in opts)
            for k_, w in opts:
                r -= w
                if r <= 0:
                    lang[i] = k_
                    break
            else:
                lang[i] = opts[-1][0]
        else:
            lang[i] = keys[rng.integers(0, len(keys))]       # Antarctica: everybody's hello
    for key, lo0, lo1, la0, la1, country, p in REGIONS:
        inside = (lon >= lo0) & (lon <= lo1) & (lat >= la0) & (lat <= la1)
        if country is not None:
            inside &= np.array([names[c] == country for c in ci])
        inside &= rng.random(n) < p
        lang[inside] = key
    return lat.astype(np.float32), lon.astype(np.float32), ci, lang, names
