import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chessart.config import Config
from chessart.film import Film
import chess
from chessart.film import IMMORTAL
from chessart.pieces import SPRITES


def test_immortal_game_is_legal_and_ends_in_mate():
    b = chess.Board()
    for san in IMMORTAL:
        b.push_san(san)
    assert b.is_checkmate() and b.result() == "1-0" and len(IMMORTAL) == 45


def test_sprites_are_9x5():
    for s in SPRITES.values():
        assert len(s) == 5 and all(len(line) == 9 for line in s)


def test_film_is_only_the_game_and_renders():
    f = Film(Config(width=540, height=960))
    assert f.part == "game" and 34 < f.duration < 36
    for t in (1.0, 12.0, f.G1 + 1.5, f.duration - 0.1):
        img = f.render(t)
        assert img.shape == (960, 540, 3) and img.mean() > 0.5
