import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from solar import bodies as B
from solar.camera import DURATION, SHOTS, camera
from solar.config import Config
from solar.glyphs import RAMP, Atlas, Grid, ramp_codes
from solar.noise import fbm
from solar.scene import Scene


def test_ramp_goes_from_space_to_dense():
    c = ramp_codes(np.array([0.0, 1.0]))
    assert chr(c[0]) == " " and chr(c[1]) == RAMP[-1]


def test_planets_in_order_and_kepler_like():
    a = [p["a"] for p in B.PLANETS]
    assert a == sorted(a)
    w = [B.angular_speed(p["period"]) for p in B.PLANETS]
    assert w == sorted(w, reverse=True)                     # inner planets go round faster


def test_noise_in_range():
    v = fbm(np.random.default_rng(0).normal(0, 3, (500, 3)))
    assert v.min() >= 0 and v.max() <= 1


def test_camera_follows_every_shot():
    centres, _ = B.positions(5.0)
    centres = dict(centres, SUN=np.zeros(3))
    t = 0.0
    for s in SHOTS:
        pos, look, fov, i, shot, _ = camera(t + s["dur"] / 2, centres)
        assert np.isfinite(pos).all() and 20 < fov < 70
        t += s["dur"]
    assert abs(t - DURATION) < 1e-9


def test_close_ups_see_the_lit_side():
    centres, _ = B.positions(9.0)
    centres = dict(centres, SUN=np.zeros(3))
    for s in SHOTS:
        if s["follow"] == "SUN":
            continue
        start = sum(x["dur"] for x in SHOTS[:SHOTS.index(s)])
        pos, *_ = camera(start + 0.5 * s["dur"], centres)
        c = centres[s["follow"]]
        assert np.dot(pos - c, -c) > 0                     # camera on the Sun's side of the planet


def test_grid_text_and_image():
    g = Grid(4, 20)
    g.write(1, 0, "EARTH", (255, 255, 255), "center")
    assert "".join(chr(c) for c in g.code[1]).strip() == "EARTH"
    img = g.to_image(Atlas(6, 10), "amber", 0.3)
    assert img.shape == (40, 120, 3) and img.max() > 0


def test_frame_renders_with_sun_and_planets():
    sc = Scene(Config(width=270, height=480))
    sc.t = 3.0
    img = sc.render()
    assert img.shape[2] == 3 and img.mean() > 1
