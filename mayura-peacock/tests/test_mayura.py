import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mayura.config import Config
from mayura.film import Film
from mayura.forms import lotus_points, peacock_parts


def test_peacock_and_lotus_have_the_same_particles():
    rng = np.random.default_rng(1)
    P = peacock_parts(rng)
    L = lotus_points(rng, len(P["xy"]))
    assert len(L["xy"]) == len(P["xy"]) > 20000
    assert set(np.unique(P["part"])) >= {0, 1, 2, 3, 4}


def test_every_particle_maps_to_one_lotus_particle():
    f = Film(Config(width=270, height=480))
    assert sorted(f.to_lotus.tolist()) == list(range(f.N))


def test_fan_opens_wider_than_the_folded_tail():
    f = Film(Config(width=270, height=480))
    feather = f.P["fid"] >= 0
    folded = f.positions(5.5)[feather]; opened = f.positions(9.5)[feather]
    assert np.ptp(opened[:, 0]) > 2.5 * np.ptp(folded[:, 0])


def test_frames_render():
    f = Film(Config(width=270, height=480))
    for t in (1.0, 9.0, 13.5, 18.0):
        img = f.render(t)
        assert img.shape == (480, 270, 3) and img.mean() > 2
