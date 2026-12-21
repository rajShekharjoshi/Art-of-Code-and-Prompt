import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lineart.config import Config
from lineart.film import Film
from lineart.ink import make


def test_ink_and_strokes_are_found():
    rgb, ink, strokes = make(str(ROOT / "shiva.png"), 750)
    assert ink.shape == rgb.shape[:2] and 0.02 < (ink > 0.5).mean() < 0.4
    assert len(strokes) > 100


def test_drawing_starts_at_the_third_eye_and_grows():
    f = Film(Config(width=540, height=960), str(ROOT / "shiva.png"))
    first = int(np.argmin(f.start))
    assert np.hypot(*(f.strokes[first][0] - f.eye)) < 60
    a, b = f.render(2.0), f.render(8.0)
    assert (b > 120).sum() > (a > 120).sum()


def test_loop_ends_dark():
    f = Film(Config(width=270, height=480), str(ROOT / "shiva.png"))
    assert f.render(f.duration - 0.01).mean() < 3
