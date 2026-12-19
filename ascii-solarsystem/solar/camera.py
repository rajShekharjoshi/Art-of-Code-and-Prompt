"""The camera tour: a list of shots, each following one body.

A shot moves the camera from one offset to another relative to the body it follows (so the
camera stays with a planet as it orbits), with a field of view and an ease. For planets the
offset is (sideways, up, towards the Sun), so they are always seen lit, three-quarters from the front.
"""
import numpy as np

V = lambda *a: np.array(a, float)

SHOTS = [
    dict(title="the whole system", follow="SUN", dur=6.5, cam=(V(0.2, 44, 7), V(0.2, 38, 12)), look=(V(0, 0, 0.6), V(0, 0, 0.8)), fov=(48, 48), panel="SUN"),
    dict(title="the inner planets", follow="SUN", dur=4.5, cam=(V(0.5, 13.0, 6.5), V(2.5, 10.0, 8.0)), look=(V(0, 0, 0.4), V(0, 0, 0.6)), fov=(50, 50), panel=None),
    dict(title="earth and the moon", follow="EARTH", dur=4.5, cam=(V(0.95, 0.35, 0.95), V(0.62, 0.22, 0.78)), look=(V(0, 0, 0), V(0, 0, 0)), fov=(42, 40), panel="EARTH"),
    dict(title="mars", follow="MARS", dur=3.0, cam=(V(0.55, 0.22, 0.6), V(0.45, 0.16, 0.5)), look=(V(0, 0, 0), V(0, 0, 0)), fov=(40, 40), panel="MARS"),
    dict(title="jupiter and its moons", follow="JUPITER", dur=4.5, cam=(V(3.4, 0.9, 3.8), V(2.7, 0.65, 3.1)), look=(V(0, 0, 0), V(0, 0, 0)), fov=(44, 42), panel="JUPITER"),
    dict(title="saturn and its rings", follow="SATURN", dur=4.5, cam=(V(2.6, 3.4, 3.4), V(2.2, 2.4, 3.2)), look=(V(0, 0, 0), V(0, 0, 0)), fov=(44, 42), panel="SATURN"),
    dict(title="the ice giants", follow="URANUS", dur=3.5, cam=(V(1.4, 0.45, 1.5), V(1.15, 0.35, 1.25)), look=(V(0, 0, 0), V(0, 0, 0)), fov=(42, 42), panel="URANUS"),
    dict(title="our cosmic neighbourhood", follow="SUN", dur=5.0, cam=(V(0, 8, 16), V(0.2, 46, 11)), look=(V(0, 0, 0), V(0, 0, 0.6)), fov=(48, 48), panel=None),
]
DURATION = sum(s["dur"] for s in SHOTS)


def ease(k):
    return k * k * (3 - 2 * k)


def shot_at(t):
    """(shot index, shot, 0..1 progress, seconds into the shot)."""
    t = t % DURATION
    start = 0.0
    for i, s in enumerate(SHOTS):
        if t < start + s["dur"] or i == len(SHOTS) - 1:
            return i, s, min(1.0, (t - start) / s["dur"]), t - start
        start += s["dur"]


def camera(t, centres):
    i, s, k, local = shot_at(t)
    e = ease(k)
    c = centres[s["follow"]]
    off = s["cam"][0] * (1 - e) + s["cam"][1] * e
    lk = s["look"][0] * (1 - e) + s["look"][1] * e
    if s["follow"] != "SUN":
        # close-ups: offsets are (sideways, up, towards the Sun), so the planet is always lit from the front
        sun_dir = -c / (np.linalg.norm(c) + 1e-9)
        side = np.cross([0.0, 1.0, 0.0], sun_dir)
        off = side * off[0] + np.array([0.0, 1.0, 0.0]) * off[1] + sun_dir * off[2]
        lk = side * lk[0] + np.array([0.0, 1.0, 0.0]) * lk[1] + sun_dir * lk[2]
    pos = c + off
    look = c + lk
    fov = s["fov"][0] + (s["fov"][1] - s["fov"][0]) * e
    return pos, look, fov, i, s, local
