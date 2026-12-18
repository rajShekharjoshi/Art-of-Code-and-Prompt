import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from whalefx import whale
from whalefx.config import Config
from whalefx.palette import THEMES, lut_rgb
from whalefx.scene import BLOW, Scene


def small(**kw):
    return Config(width=270, height=480, fps=30, density=0.5, **kw)


def run_to(sc, t):
    while sc.clock < t:
        sc.step(1 / 30)
        sc.render()


def test_themes_stay_in_the_blue_family():
    for name in THEMES:
        rgb = lut_rgb(name).astype(int)
        assert (rgb[..., 2] >= rgb[..., 0]).all(), name


def test_spine_keeps_its_length():
    w = whale.Whale(np.random.default_rng(1), 0.3)
    for t in np.arange(0, 20, 0.5):
        _, P, _, _ = w.spine(t)
        assert abs(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() - whale.L) < 1e-6


def test_story_beats():
    surf = Config().surface
    deep = whale.pose(2.0)[0][1]
    up = whale.pose(10.4)[0][1]
    gone = whale.pose(19.0)[0][1]
    assert deep < surf - 1.0 and abs(up - surf) < 0.1 and gone < surf - 2.0       # deep -> surface -> deep
    _, P, _, _ = whale.Whale(np.random.default_rng(1), 0.3).spine(13.8)
    assert P[-1, 1] > surf + 0.2                                                   # tail held above the water


def test_the_blow_sprays_above_the_surface():
    sc = Scene(small())
    run_to(sc, (BLOW[0] + BLOW[1]) / 2)
    high = sc.parts.pos[:, 1] > sc.cfg.surface + 0.3
    assert high.sum() > 50


def test_frames_are_deterministic_and_lit():
    def frame():
        sc = Scene(small())
        run_to(sc, 10.0)
        return sc.R.last
    a, b = frame(), frame()
    assert np.array_equal(a, b) and a.max() > 150


def test_replay_resets():
    sc = Scene(small())
    run_to(sc, 1.0)
    sc.replay()
    assert sc.clock == 0.0 and len(sc.parts.age) == 0
