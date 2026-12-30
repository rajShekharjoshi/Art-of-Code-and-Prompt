import numpy as np
import pytest

from multiverse.film import DURS, ORDER, START, TOTAL, Film

W, H = 216, 384


@pytest.fixture(scope="module")
def film():
    return Film(W, H)


def test_timeline_is_continuous():
    t = 0.0
    for k in ORDER:
        assert START[k] == pytest.approx(t)
        t += DURS[k]
    assert TOTAL == pytest.approx(t)
    assert 40 < TOTAL < 60


def test_locate_each_scene():
    for k in ORDER:
        name, lt = Film.locate(START[k] + 0.5)
        assert name == k and lt == pytest.approx(0.5)


@pytest.mark.parametrize("t", [6.0, 12.0, 21.0, 32.0, 44.0])
def test_frames_render(film, t):
    img = film.frame(t)
    assert img.shape == (H, W, 3) and img.dtype == np.uint8
    assert img.mean() > 8


def test_frames_are_deterministic(film):
    assert np.array_equal(film.frame(21.3), film.frame(21.3))


def test_transitions(film):
    # the CRT shrinks to a dot before the worlds scene; the impact and the portal exit white out
    dot = film.frame(START["worlds"] - 0.12)
    assert dot.mean() < 20
    assert film.frame(START["clock"] - 0.05).mean() > 200
    assert film.frame(START["city"] + 0.02).mean() > 200
    assert film.frame(TOTAL - 0.02).mean() < 25


def test_clock_counts_down_to_midnight(film):
    clock = film.scenes["clock"]
    h, m, s = clock.time_of_day(clock.MIDNIGHT + 0.5)
    assert m == pytest.approx(0, abs=1e-6) and s == pytest.approx(0, abs=1e-6)
    h0, m0, s0 = clock.time_of_day(0.5)
    assert m0 > 6.2 and s0 > 5.5          # 11:59:55, hands just before twelve


def test_worlds_collide(film):
    w = film.scenes["worlds"]
    gap0 = np.linalg.norm(w.c1(0) - w.c0) - (w.R0 + w.R1)
    gap1 = np.linalg.norm(w.c1(w.T_IMP) - w.c0) - (w.R0 + w.R1)
    assert gap0 > 1.0 and gap1 < 0.0


def test_sky_breaks_open(film):
    c = film.scenes["city"]
    assert c.alien_open(0.5) == 0.0
    assert c.alien_open(c.DUR) > 0.6
    assert len(c.shards) > 30


def test_score():
    import os
    import tempfile
    from multiverse.audio import score
    with tempfile.TemporaryDirectory() as td:
        out = score(os.path.join(td, "s.wav"))
    assert out.shape[1] == 2 and abs(out.shape[0] / 44100 - TOTAL) < 1.5
    assert np.abs(out).max() <= 0.9
