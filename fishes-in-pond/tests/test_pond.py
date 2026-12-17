import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from koipond.fish import halfwidth
from koipond.scene import Config, Pond

POND = Pond(Config(width=270, height=480, seed=4))


def test_seamless_loop():
    a, b = POND.frame(0.0), POND.frame(POND.cfg.period)
    assert np.array_equal(a, b)


def test_frames_change_over_time():
    assert np.abs(POND.frame(0.0).astype(int) - POND.frame(1.0).astype(int)).mean() > 1


def test_five_varieties():
    assert {q.kind for q in POND.koi} == {"kohaku", "showa", "ogon", "tancho", "asagi"}


def test_spine_keeps_body_length():
    for q in POND.koi:
        _, P, _, _ = q.spine(3.3)
        length = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
        assert 0.9 * q.L < length < 1.12 * q.L                     # the swimming wave stretches it only a little


def test_turns_are_gentle():
    for q in POND.koi:
        p = q.path[:-1]
        d1 = np.gradient(p, axis=0); d2 = np.gradient(d1, axis=0)
        curv = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(np.linalg.norm(d1, axis=1) ** 3, 1e-9)
        assert 1 / curv.max() > 0.35 * q.L, q.kind                 # no fish folds in half on a turn


def test_fish_stay_in_the_pond():
    for q in POND.koi:
        assert q.path[:, 0].min() > 0 and q.path[:, 0].max() < POND.cfg.width
        assert q.path[:, 1].min() > 0 and q.path[:, 1].max() < POND.cfg.height


def test_body_profile():
    assert halfwidth(0.0) == 0 and halfwidth(0.3) > halfwidth(0.8) > 0
