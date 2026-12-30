import numpy as np
import pytest

from chai.film import DUR, T_SPLIT, Film
from chai.model import LIQUID, STEAM, STREAM, T_POUR, build, level, steam, stream
from chai.words import WORDS


@pytest.fixture(scope="module")
def film():
    return Film(scale=0.25)


def test_word_list_and_families():
    assert len(WORDS) == 92
    assert len({w[0] for w in WORDS}) == 92
    fam = [w[3] for w in WORDS]
    assert set(fam) == {"cha", "te", "other"}
    assert fam.count("cha") + fam.count("te") >= 90


def test_every_script_renders(film):
    a = film.atlas
    for i, w in enumerate(WORDS):
        x, y, ww, h = a.rect[i, 0].astype(int)
        assert a.atlas[y:y + h, x:x + ww].max() > 0.5, w[0]


def test_exact_count():
    w, _ = build(18000, 20000)
    assert len(w["P"]) == 18000


def test_the_cup_fills():
    assert level(T_POUR[0] - 1) < level(T_POUR[1] + 1)
    assert level(T_POUR[1] + 1) < 0.42                 # below the rim


def test_pour_and_steam_move(film):
    w = film.w
    m = film.part == STREAM
    P1, _, v1 = stream(w["ph"][m], w["th"][m], w["r"][m], 9.0)
    P2, _, v2 = stream(w["ph"][m], w["th"][m], w["r"][m], 9.1)
    assert v1.max() > 0.5 and np.abs(P1 - P2).max() > 0.01
    _, _, v3 = stream(w["ph"][m], w["th"][m], w["r"][m], T_POUR[1] + 1.0)
    assert v3.max() == 0
    m = film.part == STEAM
    P, _, vis, _ = steam(w["ph"][m], w["th"][m], w["r"][m], 20.0)
    assert vis.max() > 0.5 and P[:, 1].max() > level(20.0) + 0.5


def test_frames(film):
    for t in (0.5, 5.0, 9.0, 13.0, 18.0, 23.0, DUR - 0.05):
        im = film.frame(t)
        assert im.shape == (film.H, film.W, 3) and im.dtype == np.uint8
    assert film.frame(13.0).mean() > 8
