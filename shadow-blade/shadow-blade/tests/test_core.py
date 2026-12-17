import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from inkblade import choreo
from inkblade.config import Config
from inkblade.figure import BLADE, solve
from inkblade.scene import Scene


def small_cfg(**kw):
    return Config(width=270, height=480, fps=30, **kw)


def test_poses_are_finite_and_limbs_keep_their_length():
    for t in np.arange(0, 20, 0.25):
        j = solve(choreo.pose(t))
        for k, v in j.items():
            assert np.isfinite(np.asarray(v, float)).all(), (t, k)
        assert abs(np.hypot(*(j["tip"] - j["guard"])) - BLADE) < 1e-6
        assert abs(np.hypot(*(j["el_r"] - j["sh_r"])) - 0.25) < 1e-3


def test_sword_is_sheathed_then_drawn():
    assert choreo.pose(1.0)["attach"] == 0 and choreo.pose(8.0)["attach"] == 1


def test_the_cut_is_fast():
    a = solve(choreo.pose(choreo.CUT_START + 0.15))["tip"]
    b = solve(choreo.pose(choreo.CUT_START + 0.25))["tip"]
    assert np.hypot(*(b - a)) / 0.1 > 3.0                     # tip moves > 3 screen-halves per second


def test_slash_cuts_leaves_and_leaves_ink():
    sc = Scene(small_cfg())
    while sc.t < choreo.CUT_END + 0.2:
        sc.step(1 / 30)
    assert (sc.leaves.gone[sc.leaves.hero] > 0).sum() >= 2     # most of the hero leaves were cut
    assert len(sc.parts.age) > 500                            # ink stroke + debris exist


def test_frames_render_and_are_deterministic():
    def run():
        sc = Scene(small_cfg())
        for _ in range(30 * 10):
            sc.step(1 / 30)
        return sc.render()
    a, b = run(), run()
    assert a.shape == (480, 270, 3) and a.dtype == np.uint8
    assert np.array_equal(a, b)
    assert a.min() < 80 and a.max() > 200                     # dark ink on light paper


def test_quote_appears_at_the_end():
    sc = Scene(small_cfg())
    sc.t = sc.cfg.quote_at + 4.0
    f = sc.render().astype(int)
    sc2 = Scene(small_cfg(quote=""))
    sc2.t = sc2.cfg.quote_at + 4.0
    g = sc2.render().astype(int)
    assert np.abs(f - g).sum() > 0


def test_replay_resets():
    sc = Scene(small_cfg())
    for _ in range(30):
        sc.step(1 / 30)
    sc.replay()
    assert sc.t == 0.0 and len(sc.parts.age) == 0
