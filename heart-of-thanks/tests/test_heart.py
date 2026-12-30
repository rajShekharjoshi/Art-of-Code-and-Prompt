import numpy as np
import pytest

from heart.film import DUR, T_BEAT, T_DIVE, Film
from heart.model import CORON, LV, PERIOD, beat_curves, build, deform, phase
from heart.words import WORDS


@pytest.fixture(scope="module")
def film():
    return Film(scale=0.25)


def test_word_list():
    assert len(WORDS) == 111
    assert len({w[0] for w in WORDS}) == 111


def test_every_script_renders(film):
    a = film.atlas
    for i, (lang, _, _) in enumerate(WORDS):
        x, y, w, h = a.rect[i, 0].astype(int)
        assert a.atlas[y:y + h, x:x + w].max() > 0.5, lang


def test_exact_count_and_all_parts():
    w, fill = build(20000, 30000)
    assert len(w["P"]) == 20000
    assert set(np.unique(w["part"])) == set(range(10))


def test_builds_from_the_apex_up(film):
    lv = film.part == LV
    low = film.w["P"][:, 1] < -0.3
    high = (film.w["P"][:, 1] > 0.05) & lv
    assert film.tb[lv & low].mean() < film.tb[high].mean()
    assert film.tb[film.part == CORON].min() > film.tb[lv].mean()
    assert (film.tb < T_BEAT).all()


def test_it_beats(film):
    assert phase(T_BEAT - 0.1, T_BEAT) < 0
    w = film.w
    P0 = deform(w["P"], w["part"], w["core"], 0.6)
    P1 = deform(w["P"], w["part"], w["core"], 0.28)
    lv = film.part == LV
    r0 = np.linalg.norm(P0[lv] - P0[lv].mean(0), axis=1).mean()
    r1 = np.linalg.norm(P1[lv] - P1[lv].mean(0), axis=1).mean()
    assert r1 < r0 * 0.97                     # the ventricle squeezes in systole
    assert abs(60 / PERIOD - 68) < 1


def test_frames(film):
    for t in (0.5, 5.0, T_BEAT + 0.1, 17.0, 23.0, DUR - 0.05):
        im = film.frame(t)
        assert im.shape == (film.H, film.W, 3) and im.dtype == np.uint8
    assert film.frame(12.0).mean() > 6
