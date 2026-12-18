import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from trishulfx.config import T_STRIKE, Config
from trishulfx.effects import bolt_path
from trishulfx.geometry import Curve, View
from trishulfx.palette import THEMES, lut_rgb
from trishulfx.scene import Scene
from trishulfx.trishul import PARTS, Trishul


def small_cfg(**kw):
    return Config(width=270, height=480, fps=30, density=0.4, **kw)


def run_to(scene, t, fps=30):
    while scene.t < t:
        scene.step(1 / fps)


def test_all_themes_build_valid_luts():
    for name in THEMES:
        rgb = lut_rgb(name)
        assert rgb.shape == (64, 256, 3)
        assert rgb[:, 0].max() == 0                        # zero intensity is black


def test_points_are_finite_and_deterministic():
    v = View(0.3, 0.05, 1.0)
    a = Trishul(seed=4, density=0.4).points(11.5, v, 0.3, 0.5, 0.2)
    b = Trishul(seed=4, density=0.4).points(11.5, v, 0.3, 0.5, 0.2)
    for x, y in zip(a, b):
        assert np.isfinite(x).all()
        assert np.allclose(x, y)


def test_ash_gathers_onto_the_shaft():
    tri = Trishul(seed=2, density=0.4)
    shaft = tri.PART == PARTS.index("shaft")
    v = View()
    early = tri.points(0.5, v)[0][:tri.n][shaft]
    late = tri.points(12.0, v)[0][:tri.n][shaft]
    assert np.abs(early[:, 0]).mean() > 0.3            # scattered ash
    assert np.abs(late[:, 0]).max() < 0.06             # a thin staff


def test_head_grows_from_nothing():
    tri = Trishul(seed=2, density=0.4)
    pr = tri.PART == PARTS.index("head")
    v = View()
    assert tri.points(5.0, v)[1][:tri.n][pr].max() == 0.0
    assert tri.points(10.0, v)[1][:tri.n][pr].mean() > 0.1


def test_curve_is_arc_length_sampled():
    c = Curve([(0, 0), (1, 0), (2, 0)])
    p, t = c.at(np.array([0.0, 0.5, 1.0]))
    assert np.allclose(p[:, 0], [0, 1, 2], atol=1e-3)
    assert np.allclose(t[:, 0], 1.0, atol=1e-3)


def test_bolt_keeps_its_endpoints():
    rng = np.random.default_rng(0)
    p = bolt_path([0, 0], [0, 1], rng)
    assert np.allclose(p[0], [0, 0]) and np.allclose(p[-1], [0, 1])
    assert len(p) == 2 ** 6 + 1


def test_strike_happens_and_renders():
    sc = Scene(small_cfg())
    run_to(sc, T_STRIKE + 0.1)
    assert sc._struck
    frame = sc.render()
    assert frame.shape == (480, 270, 3) and frame.mean() > 2


def test_replay_resets():
    sc = Scene(small_cfg())
    run_to(sc, 3.0)
    sc.replay()
    assert sc.t == 0.0 and not sc._struck


def test_head_matches_the_classic_silhouette():
    from trishulfx.head import HeadField, to_model
    hf = HeadField()
    rows, cols = np.nonzero(hf.mask)
    x, y = to_model(cols, rows)
    assert abs(x.min() + x.max()) < 0.01                 # symmetric
    assert y.max() > 1.9                                 # tall centre spear
    assert x.max() > 0.55                                # flame prongs flare outward
    assert not hf.mask[int((2.02 - 1.2) / 0.001), int((0.66 + 0.2) / 0.001)]   # open gap between prongs


def test_damaru_sits_on_the_middle_of_the_staff():
    from trishulfx.trishul import DAM_Y
    tri = Trishul(seed=1, density=0.3)
    d = tri.PART == PARTS.index("damaru")
    shaft = tri.PART == PARTS.index("shaft")
    y0, y1 = tri.Y[shaft].min(), tri.Y[shaft].max()
    assert y0 < DAM_Y < y1
    assert abs(tri.X[d].mean()) < 0.02                   # centred on the staff
