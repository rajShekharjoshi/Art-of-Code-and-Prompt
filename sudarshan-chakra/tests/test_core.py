import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chakrafx.chakra import Chakra
from chakrafx.config import Config
from chakrafx.palette import THEMES, lut_rgb
from chakrafx.scene import Scene
from chakrafx.timeline import T_END, Timeline


def small_cfg(**kw):
    return Config(width=270, height=480, fps=30, density=0.5, **kw)


def test_every_theme_is_fire_only():
    for name in THEMES:
        rgb = lut_rgb(name).astype(int)
        assert (rgb[..., 0] >= rgb[..., 1]).all(), name
        assert (rgb[..., 1] >= rgb[..., 2]).all(), name


def test_points_are_finite_and_deterministic():
    a = Chakra(seed=4, density=0.5).points(5.0, 0.7, 1.0, 1.5, 0.2, 0.3)
    b = Chakra(seed=4, density=0.5).points(5.0, 0.7, 1.0, 1.5, 0.2, 0.3)
    for x, y in zip(a, b):
        assert np.isfinite(x).all()
        assert np.allclose(x, y)


def test_formation_gathers_dust_into_the_wheel():
    ch = Chakra(seed=2, density=0.5)
    n = len(ch.R)
    early = ch.points(1.0, 0.0, 0, 0, 0, 0.3)
    late = ch.points(9.0, 1.0, 0, 0, 0, 0.3)
    r_early = np.hypot(*early[0][:n].T)
    r_late = np.hypot(*late[0][:n].T)
    assert (late[1][:n] > 0.3).sum() > (early[1][:n] > 0.3).sum() * 5     # far more bright dots
    assert r_late.max() < 1.4 < r_early.max()                            # dust pulled in from the screen


def test_spin_ramps_up_and_throws_sparks():
    sc = Scene(small_cfg())
    for _ in range(30 * 20):
        sc.step(1 / 30)
        sc.render()
    assert sc.omega > 0.9 * sc.cfg.max_spin
    assert (sc.sparks.age < sc.sparks.life).sum() > 20


def test_timeline_grows_loops_and_scrubs():
    tl = Timeline(time_scale=1.5, loop=True, hold=1.0)
    gs = []
    for _ in range(40 * 30):
        tl.step(1 / 30)
        gs.append(tl.g)
    assert max(gs) > 0.99 and min(gs[500:]) < 0.05        # formed, then dissolved again
    tl.reset()
    tl.seek(100)
    assert tl.clock == T_END and tl.g > 0.99
    tl.seek(-100)
    assert tl.clock == 0.0


def test_rendered_frames_are_fire_only():
    sc = Scene(small_cfg())
    for _ in range(30 * 12):
        sc.step(1 / 30)
        frame = sc.render()
    f = np.asarray(frame).astype(int)
    assert f.shape == (480, 270, 3)
    assert (f[..., 0] >= f[..., 1]).all() and (f[..., 1] >= f[..., 2]).all()
    assert f.max() > 100


def test_replay_and_new_chakra_reset():
    sc = Scene(small_cfg())
    sc.step(1.0)
    sc.replay()
    assert sc.t == 0.0 and sc.timeline.clock == 0.0 and sc.psi == 0.0
    seed = sc.seed
    sc.new_chakra()
    assert sc.seed == seed + 1
