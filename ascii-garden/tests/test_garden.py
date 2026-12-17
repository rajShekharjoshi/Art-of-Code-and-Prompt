import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore", category=RuntimeWarning)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from garden import world
from garden.config import Config
from garden.render import Scene

SCENE = Scene(Config(width=540, height=960, cell_w=10, cell_h=18))


def test_eight_kinds_of_flowers():
    kinds = set(SCENE.counts) - {"grass"}
    assert kinds == {"tulip", "rose", "sunflower", "daisy", "lavender", "marigold", "jasmine", "lily"}


def test_every_point_is_printable_ascii():
    assert SCENE.char.min() >= 32 and SCENE.char.max() <= 126


def test_petals_spell_their_flower_names():
    letters = set(bytes(SCENE.char[SCENE.bloom]).decode())
    for word in ("rose", "tulip", "sunflower", "lavender", "marigold"):
        assert set(word) <= letters


def test_frame_shape_and_content():
    f = SCENE.frame(11.0)
    assert f.shape == (960, 540, 3) and f.dtype == np.uint8
    assert f.mean() > 5                                   # garden is visible


def test_camera_moves_smoothly():
    prev = None
    for t in np.arange(0, 26, 1 / 30):
        p, yaw, pitch = world.camera(t)
        if prev is not None:
            assert np.linalg.norm(p - prev) < 0.25          # no jumps between frames
        prev = p


def test_deterministic():
    a = Scene(Config(width=270, height=480, cell_w=10, cell_h=18)).frame(9.0)
    b = Scene(Config(width=270, height=480, cell_w=10, cell_h=18)).frame(9.0)
    assert np.array_equal(a, b)
