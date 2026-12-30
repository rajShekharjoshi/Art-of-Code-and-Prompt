import numpy as np
import pytest

from hello.earth import local_xyz, rot
from hello.film import DUR, INDIA, T_END, T_WAVE, Film
from hello.greetings import L, languages_used


@pytest.fixture(scope="module")
def film():
    return Film(scale=0.25)


def test_language_table():
    assert len(L) >= 140
    assert len(languages_used()) == len(L)
    assert L["hi"][1] == "नमस्ते" and L["ta"][1] == "வணக்கம்"


def test_every_script_renders(film):
    a = film.atlas
    for k in L:
        i = a.index[k]
        x, y, w, h = a.rect[i, 0].astype(int)
        assert a.atlas[y:y + h, x:x + w].max() > 0.5, k


def test_24000_hellos_on_land(film):
    assert film.n == 24000
    assert film.n_lang >= 140
    assert np.allclose(np.linalg.norm(film.P, axis=1), 1)


def test_rotation_faces_the_point():
    R = rot(*INDIA)
    p = R @ local_xyz(*INDIA)
    assert np.allclose(p, [0, 0, 1], atol=1e-9)


def test_wave_starts_in_india(film):
    near = film.ang < 0.2
    far = film.ang > 2.3
    assert film.tb[near].mean() < film.tb[far].mean() - 5
    assert film.tb.max() <= T_WAVE[1] + 0.05


def test_frames(film):
    for t in (0.5, 6.0, 14.0, 20.0, 27.0, T_END + 2.5, DUR - 0.05):
        im = film.frame(t)
        assert im.shape == (film.H, film.W, 3) and im.dtype == np.uint8
    assert film.frame(6.0).mean() > 8
