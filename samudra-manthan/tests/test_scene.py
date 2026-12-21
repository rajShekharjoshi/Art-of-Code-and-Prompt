import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from manthan.config import Config
from manthan.scene import COLS, DURATION, ROWS, T_AMRIT, TREASURES, Film


def film():
    return Film(Config(width=540, height=960))


def test_every_chapter_renders():
    f = film()
    for t in (1.0, 6.0, 10.0, 14.0, 18.0, 23.0, 26.0, 28.5, 31.0, 34.0, 37.0, 40.0, 45.0):
        img = f.render(t)
        assert img.shape == (960, 540, 3) and img.mean() > 1.0


def test_treasures_rise_in_order_before_the_amrit():
    starts = [tr[2] for tr in TREASURES]
    assert starts == sorted(starts) and starts[-1] + 2 < T_AMRIT < DURATION - 6


def test_treasure_slots_stay_clear_of_the_mountain():
    for name, _, _, (x, y), _ in TREASURES:
        assert x < 300 or x > 780 or y < 330, name


def test_grid_is_ascii_only():
    f = film()
    f.render(36.0)
    assert f.code.shape == (ROWS, COLS)
    assert ((f.code >= 32) & (f.code < 127)).all()
