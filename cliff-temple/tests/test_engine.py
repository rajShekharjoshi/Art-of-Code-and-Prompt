import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from reel.engine import Config, Reel

IMG = str(ROOT / "examples" / "cliff_temple.jpg")


def small():
    return Reel(IMG, Config(width=270, height=480, step=3))


def test_starts_and_ends_dark_so_it_loops():
    r = small()
    first, last = r.frame(0.0).astype(int), r.frame(r.cfg.duration - 0.02).astype(int)
    assert first.mean() < 45 and last.mean() < 45
    assert np.abs(first.mean() - last.mean()) < 15


def test_assembled_frame_matches_the_image():
    r = small()
    f = r.frame(r.cfg.t_pan).astype(float)                    # crisp, the moment before the pan starts
    target = np.clip(r.view_a, 0, 255)
    assert np.abs(f - target).mean() < 12


def test_particles_end_on_their_targets():
    r = small()
    e = np.ones(len(r.a_p0), np.float32)
    pos = r._bezier(e, r.a_p0, r.a_p1, r.a_p2)
    assert np.allclose(pos, r.a_p2)


def test_frames_are_deterministic():
    a, b = small().frame(3.0), small().frame(3.0)
    assert np.array_equal(a, b)


def test_camera_pans_between_views():
    r = small()
    assert not np.array_equal(r.frame(r.cfg.t_pan), r.frame(r.cfg.t_pan_end))
