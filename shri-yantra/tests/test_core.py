import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from yantra import art
from yantra import geometry as G
from yantra.config import Config
from yantra.palette import THEMES
from yantra.scene import Scene


def test_four_up_five_down():
    T = G.triangles()
    assert len(T) == 9
    assert sum(t["up"] for t in T) == 4 and sum(not t["up"] for t in T) == 5


def test_two_largest_touch_the_circle_with_all_corners():
    for t in G.triangles()[:2]:
        assert np.allclose(np.hypot(*t["verts"].T), G.R, atol=1e-6)


def test_innermost_points_down_and_holds_the_bindu():
    inner = G.triangles()[-1]
    assert not inner["up"]
    b = G.bindu()
    assert art.inside_poly(b[None], inner["verts"])[0]


def test_lines_meet_in_many_triple_points():
    assert len(G.marma_points(0.06)) >= 25


def test_dots_never_overlap():
    D, _, _ = art.build(THEMES["aurora"])
    P = D["p"][D["kind"] == 1]                        # fill dots
    L = D["p"][D["kind"] == 0]                        # line beads
    from scipy.spatial import cKDTree
    d, _ = cKDTree(L).query(P)
    assert d.min() > art.MARGIN * 0.9                 # fills keep clear of every line
    d2, _ = cKDTree(P).query(P, k=2)
    assert d2[:, 1].min() > art.STEP_FILL * 0.8       # fills keep their lattice spacing


def test_everything_is_drawn_by_the_end():
    D, _, _ = art.build(THEMES["ocean"])
    assert D["t"].max() < 17.5


def test_frame_renders():
    sc = Scene(Config(width=270, height=480))
    sc.t = 18.0
    img = sc.render()
    assert img.shape == (480, 270, 3) and img.mean() > 3


def test_bhupura_is_symmetric():
    key = lambda a: set(map(tuple, np.round(a, 6)))
    for k, s in enumerate(G.BHUPURA):
        p = G.bhupura_path(s, k)
        assert key(p * [-1, 1]) == key(p) and key(p * [1, -1]) == key(p)
        assert key(p @ np.array([[0, -1], [1, 0]])) == key(p)


def test_frame_stays_square_on_screen_at_all_times():
    sc = Scene(Config(width=540, height=960))
    corners = np.array([[-49.5, 49.5], [49.5, 49.5], [49.5, -49.5], [-49.5, -49.5]])
    for t in (5.0, 16.0, 19.0, 22.5, 25.0):
        q = sc.project(corners, t)
        assert np.allclose(q[0, 1], q[1, 1]) and np.allclose(q[2, 1], q[3, 1])     # top and bottom level
        assert np.allclose(q[0, 0], q[3, 0]) and np.allclose(q[1, 0], q[2, 0])     # sides upright
        assert np.isclose(q[1, 0] - q[0, 0], q[3, 1] - q[0, 1])                      # a true square
