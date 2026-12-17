"""The performance: pose keyframes over time.

A pose is a handful of numbers.  Hands are given relative to the pelvis, feet in world
units (the ground is y = -1.2).  `sw` is the sword angle in degrees (unwrapped, so a
value going 205 -> 395 is one full rising cut through 270 and 360).  `attach` says whether
the sword sits in the scabbard (0) or in the right hand (1).

    t     what happens
    0     he stands in the fog, head bowed, hand resting near the scabbard
    3-4.6 he lifts his head and looks ahead
    6     right hand takes the grip, knees bend
    6.9   the blade slides out ...
    7.25  ... and whips up over his shoulder
    8.1   guard stance
    9.15  wind-up: low crouch, blade swept back
    9.62  THE CUT: a lunge and a rising slash
    10.3  follow-through, blade high
    11.6  he settles, blade lowered, a flick to clear it
    13.2  final stance; the quote gathers on the right
"""
import numpy as np

KEYS = ("px", "py", "lean", "head", "rhx", "rhy", "lhx", "lhy", "flx", "fly", "frx", "fry", "sw", "attach")

_GRIP = (0.12 + 0.065 * np.cos(np.radians(20)), 0.04 + 0.065 * np.sin(np.radians(20)))   # sheathed grip, rel. pelvis

FRAMES = [
    # t      ease    pose
    (0.00, "io", dict(px=-0.45, py=-0.48, lean=3, head=-22, rhx=0.06, rhy=-0.03, lhx=0.13, lhy=0.05,
                      flx=-0.66, fly=-1.2, frx=-0.24, fry=-1.2, sw=200, attach=0)),
    (3.00, "io", dict()),
    (4.60, "io", dict(head=4, lean=1)),
    (6.00, "io", dict(py=-0.52, lean=8, head=0, rhx=_GRIP[0], rhy=_GRIP[1], lhx=0.10, lhy=0.02)),
    (6.35, "lin", dict(attach=1)),
    (6.90, "io", dict(rhx=_GRIP[0] + 0.24 * np.cos(np.radians(20)), rhy=_GRIP[1] + 0.24 * np.sin(np.radians(20)),
                      lean=6, lhx=0.0, lhy=0.0)),
    (7.25, "io", dict(rhx=0.40, rhy=0.30, sw=70)),
    (8.10, "io", dict(rhx=0.30, rhy=0.18, sw=35, lhx=-0.18, lhy=0.12, lean=10)),
    (9.15, "io", dict(px=-0.52, py=-0.62, lean=20, head=6, rhx=-0.15, rhy=0.12, sw=205,
                      flx=-0.78, frx=-0.22)),
    (9.62, "cut", dict(px=-0.12, py=-0.58, lean=26, head=8, rhx=0.52, rhy=0.40, sw=395,
                       flx=-0.60, frx=0.12, lhx=-0.30, lhy=0.18)),
    (10.30, "out", dict(px=-0.10, py=-0.56, lean=20, rhx=0.48, rhy=0.52, sw=440)),
    (11.60, "io", dict(px=-0.12, py=-0.52, lean=10, head=4, rhx=0.36, rhy=0.06, sw=310,
                       lhx=-0.05, lhy=0.10, flx=-0.55, frx=0.10)),
    (12.20, "io", dict(rhx=0.40, rhy=0.02, sw=330)),
    (13.20, "io", dict(rhx=0.33, rhy=0.00, sw=300, lean=6, head=-6)),
    (99.0, "io", dict()),
]

CUT_START, CUT_END = 9.15, 9.62          # the slash window (used for the ink stroke and leaf cuts)


def _ease(kind, x):
    x = min(max(x, 0.0), 1.0)
    if kind == "lin":
        return x
    if kind == "cut":                     # slow start, explosive middle, hard stop
        return x ** 3 * (10 - 15 * x + 6 * x * x) if x < 1 else 1.0
    if kind == "out":                     # decelerate
        return 1 - (1 - x) ** 3
    return x * x * (3 - 2 * x)


def _resolve():
    """Fill every keyframe with every value (missing values carry forward)."""
    full, cur = [], {}
    for t, ease, d in FRAMES:
        cur = {**cur, **d}
        full.append((t, ease, np.array([cur[k] for k in KEYS], float)))
    return full


_FULL = _resolve()
_T = np.array([f[0] for f in _FULL])


def pose(t):
    """Pose at time t as a dict (keys in KEYS)."""
    i = int(np.clip(np.searchsorted(_T, t, side="right") - 1, 0, len(_FULL) - 2))
    t0, _, a = _FULL[i]
    t1, ease, b = _FULL[i + 1]
    e = _ease(ease, (t - t0) / max(t1 - t0, 1e-9))
    v = a + (b - a) * e
    v[KEYS.index("attach")] = 1.0 if v[KEYS.index("attach")] > 0.5 else 0.0
    # breathing and a little sway, so he is never a statue
    v[KEYS.index("lean")] += 1.2 * np.sin(1.6 * t)
    v[KEYS.index("py")] += 0.004 * np.sin(1.6 * t)
    return dict(zip(KEYS, v))
