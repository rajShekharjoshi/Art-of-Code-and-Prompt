import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from omfx.config import T_AWAKE, Config
from omfx.geometry import View
from omfx.medallion import PARTS, Medallion
from omfx.palette import THEMES, lut_rgb
from omfx.plate import N_FLAMES, Plate, om_mask, sun_mask, to_model
from omfx.scene import Scene


def small_cfg(**kw):
    return Config(width=270, height=480, fps=30, density=0.3, **kw)


def run_to(scene, t, fps=30):
    while scene.t < t:
        scene.step(1 / fps)


def test_all_themes_build_valid_luts():
    for name in THEMES:
        rgb = lut_rgb(name)
        assert rgb.shape == (64, 256, 3) and rgb[:, 0].max() == 0


def test_om_glyph_is_drawn_and_centred():
    m = om_mask()
    rows, cols = np.nonzero(m)
    x, y = to_model(cols, rows)
    assert m.sum() > 100000                                   # a real glyph, not an empty box
    assert abs((x.min() + x.max()) / 2) < 0.08 and abs((y.min() + y.max()) / 2) < 0.08
    assert 1.0 < y.max() - y.min() < 1.3


def test_sun_has_a_ring_and_flames():
    m = sun_mask()
    rows, cols = np.nonzero(m)
    x, y = to_model(cols, rows)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    assert r.min() > 0.75 and r.max() > 1.2
    tips = a[r > 1.15]
    hist = np.histogram(tips, bins=96, range=(-np.pi, np.pi))[0]
    assert (hist > 0).sum() >= N_FLAMES                       # tongues spread all round


def test_points_are_finite_and_deterministic():
    v = View(0.3, 0.05, 1.0)
    a = Medallion(seed=4, density=0.3).points(9.0, v, sun_angle=0.2, power=0.3)
    b = Medallion(seed=4, density=0.3).points(9.0, v, sun_angle=0.2, power=0.3)
    for x, y in zip(a, b):
        assert np.isfinite(x).all() and np.allclose(x, y)


def test_om_gathers_from_ash():
    med = Medallion(seed=2, density=0.3)
    om = med.PART == PARTS.index("om")
    early = med.points(0.5, View())[0][om]
    late = med.points(12.0, View())[0][om]
    assert np.hypot(*early.T).mean() > 0.9                   # scattered ash
    assert np.hypot(*late.T).max() < 0.8                     # inside the ring


def test_flames_grow_from_nothing():
    med = Medallion(seed=2, density=0.3)
    fl = med.PART == PARTS.index("flames")
    assert med.points(3.0, View())[1][fl].max() == 0.0
    assert med.points(9.0, View())[1][fl].mean() > 0.1


def test_awakening_happens_and_renders():
    sc = Scene(small_cfg())
    run_to(sc, T_AWAKE + 0.1)
    assert sc._woke
    frame = sc.render()
    assert frame.shape == (480, 270, 3) and frame.mean() > 2


def test_replay_resets():
    sc = Scene(small_cfg())
    run_to(sc, 3.0)
    sc.replay()
    assert sc.t == 0.0 and not sc._woke
