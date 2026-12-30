import numpy as np
import pytest

from jasmine.film import DUR, T_DIVE, Film
from jasmine.plant import Plant
from jasmine.words import WORDS


@pytest.fixture(scope="module")
def film():
    return Film(scale=0.25)


def test_word_list():
    assert len(WORDS) == 74
    langs = [w[0] for w in WORDS]
    assert len(set(langs)) == len(langs)


def test_every_script_renders(film):
    a = film.atlas
    for i, (lang, _, _) in enumerate(WORDS):
        x, y, w, h = a.rect[i, 0].astype(int)
        assert a.atlas[y:y + h, x:x + w].max() > 0.5, lang


def test_exact_count_and_every_part():
    p = Plant()
    assert p.n == 22000
    assert set(np.unique(p.kind)) == {0, 1, 2, 3, 4, 5}
    assert len(p.flowers) > 20 and len(p.leaves) > 80


def test_plant_grows_from_the_ground(film):
    p = film.plant
    tb = film.tb
    soil, stem = tb[p.kind == 0], tb[p.kind == 1]
    assert soil.min() < stem.min()
    P, _, _, _ = p.eval(20.0)
    low = P[p.kind == 1][:, 1].min()
    assert low < 0.02 and P[:, 1].max() > 0.9


def test_buds_open(film):
    p = film.plant
    i = int(np.argmax(p.fbloom))
    g0, k0 = p.flower_bloom(p.ftb[i] - 0.5)
    g1, k1 = p.flower_bloom(p.ftb[i] + 3.0)
    assert k0[i] == 0 and k1[i] == 1
    assert (~p.fbloom).any()                    # some stay as buds


def test_all_words_land_and_languages_count(film):
    assert (film.tb < T_DIVE[0]).all()
    assert (film.lang_t < T_DIVE[0]).all()
    assert len(np.unique(film.word)) == 74


def test_frames(film):
    for t in (0.5, 4.0, 11.0, 16.5, 24.0, DUR - 0.05):
        im = film.frame(t)
        assert im.shape == (film.H, film.W, 3) and im.dtype == np.uint8
    assert film.frame(16.5).mean() > 10
