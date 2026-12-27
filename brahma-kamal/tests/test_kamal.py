import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kamal.config import Config
from kamal.film import Film


def film():
    return Film(Config(width=270, height=480))


def test_bloom_opens_then_closes():
    f = film()
    shut, full, late = f.bloom(3.0), f.bloom(12.0), f.bloom(21.0)
    assert max(shut) < 0.05 and min(full) > 0.85 and max(late) < 0.4


def test_open_flower_is_wider_than_the_bud():
    f = film()
    from kamal.flower import pose
    bud, _ = pose(f.P, f.bloom(3.0) + [0, 0], 3.0, 0.0)
    opn, _ = pose(f.P, f.bloom(12.0) + [0, 0], 12.0, 1.0)
    petals = f.P["layer"] == 1
    assert np.ptp(opn[petals, 0]) > 3 * np.ptp(bud[petals, 0])


def test_frames_render_and_loop_ends_dark():
    f = film()
    for t in (1.0, 6.0, 12.0, 17.0):
        assert f.render(t).mean() > 3
    assert f.render(f.duration - 0.01).mean() < 2
