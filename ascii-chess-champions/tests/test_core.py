import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chessart.config import Config
from chessart.film import Film
from chessart.champions import CHAMPIONS


def test_nineteen_champions_in_order():
    assert [c[0] for c in CHAMPIONS] == list(range(1, 20))
    starts = [c[4][0][0] for c in CHAMPIONS]
    assert starts == sorted(starts) and starts[0] == 1886
    assert CHAMPIONS[-1][2] == "Javokhir Sindarov" and CHAMPIONS[-1][4][-1][1] is None


def test_film_is_only_the_champions_and_renders():
    f = Film(Config(width=540, height=960))
    assert f.part == "champions" and 55 < f.duration < 59
    for t in (1.0, 4.0, 30.0, f.duration - 1.0):
        img = f.render(t)
        assert img.shape == (960, 540, 3) and img.mean() > 0.5
