"""The Sun, planets and moons: where they are, how big, and what their surfaces look like.

Distances and sizes are artistic (squeezed so everything fits on one screen), but the order,
colours, relative speeds, tilts and features follow the real solar system. The fact panel
uses real figures.
"""
import numpy as np

from .noise import fbm, vnoise

TAU = 2 * np.pi


def _rot_y(v, a):
    c, s = np.cos(a), np.sin(a)
    return np.stack([v[:, 0] * c + v[:, 2] * s, v[:, 1], -v[:, 0] * s + v[:, 2] * c], 1)


def _mix(a, b, k):
    k = np.clip(k, 0, 1)[:, None]
    return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k


# ---------------------------------------------------------------- surfaces: (unit normal in body frame, time) -> RGB 0..255
def sun(q, t):
    g = fbm(q * 7.0 + np.array([0, t * 0.25, 0]), 3)
    spots = fbm(q * 2.2 + 40, 2) > 0.74
    c = _mix((255, 150, 40), (255, 236, 170), g * 1.3 - 0.15)
    c[spots] *= 0.55
    return c


def mercury(q, t):
    n = fbm(q * 5.0, 4)
    crater = vnoise(q * 14.0) > 0.78
    c = _mix((95, 90, 88), (190, 182, 172), n)
    c[crater] *= 0.7
    return c


def venus(q, t):
    sw = fbm(q * np.array([2.0, 5.0, 2.0]) + fbm(q * 3.0, 2)[:, None] * 1.5, 3)
    return _mix((200, 150, 80), (250, 228, 170), sw)


def earth(q, t):
    land = fbm(q * 2.1 + 3.0, 5)
    dry = fbm(q * 4.0 + 9.0, 3)
    c = np.zeros((len(q), 3))
    ocean = land < 0.52
    c[:] = _mix((10, 40, 130), (30, 90, 190), (land / 0.52) ** 2)
    lc = _mix((40, 120, 45), (170, 140, 80), (dry - 0.45) * 3)
    c[~ocean] = lc[~ocean]
    ice = np.abs(q[:, 1]) > 0.86 - 0.05 * land
    c[ice] = (235, 240, 250)
    cl = fbm(_rot_y(q, t * 0.04) * 3.2 + 50.0, 4)                       # clouds drift a little faster
    c = _mix(c, (245, 248, 255), (cl - 0.56) * 3.5)
    return c


def earth_night(q, t):
    """City lights on the dark side of the continents."""
    land = fbm(q * 2.1 + 3.0, 5) >= 0.53
    lights = (vnoise(q * 40.0) > 0.72) & land & (np.abs(q[:, 1]) < 0.8)
    return lights


def moon(q, t):
    n = fbm(q * 4.0 + 7, 4)
    mare = fbm(q * 1.6 + 2, 3) > 0.58
    c = _mix((110, 110, 112), (200, 200, 205), n)
    c[mare] *= 0.62
    return c


def mars(q, t):
    n = fbm(q * 3.0 + 5, 5)
    c = _mix((120, 45, 25), (215, 120, 70), n * 1.2 - 0.1)
    cap = np.abs(q[:, 1]) > 0.9 - 0.04 * n
    c[cap] = (240, 235, 230)
    return c


def jupiter(q, t):
    lat = q[:, 1]
    w = fbm(q * np.array([3.0, 1.0, 3.0]) * 2.0, 3) * 0.9
    band = np.sin(lat * 15 + w * 2.2)
    c = _mix((150, 100, 70), (235, 215, 180), band * 0.5 + 0.5)
    c = _mix(c, (205, 160, 110), np.abs(np.sin(lat * 6.5)) * 0.35)
    lon = np.arctan2(q[:, 2], q[:, 0])                                     # the Great Red Spot
    d = ((lon - 0.6 + np.pi) % TAU - np.pi) / 0.34
    e = (lat + 0.37) / 0.11
    spot = d * d + e * e
    c = _mix(c, (200, 85, 55), (1.0 - spot) * 2.2)
    c = _mix(c, (240, 200, 170), np.exp(-((spot - 1.2) ** 2) * 6) * 0.6)
    return c


def saturn(q, t):
    lat = q[:, 1]
    w = fbm(q * 2.5, 2) * 0.5
    return _mix((180, 145, 90), (240, 220, 165), np.sin(lat * 11 + w) * 0.5 + 0.5)


def uranus(q, t):
    return _mix((120, 190, 205), (175, 230, 235), q[:, 1] * 0.5 + 0.5 + 0.08 * np.sin(q[:, 1] * 9))


def neptune(q, t):
    lat = q[:, 1]
    c = _mix((30, 60, 170), (80, 130, 235), np.sin(lat * 7 + fbm(q * 3, 2)) * 0.5 + 0.5)
    lon = np.arctan2(q[:, 2], q[:, 0])
    d = ((lon + 1.0 + np.pi) % TAU - np.pi) / 0.3
    spot = d * d + ((lat + 0.3) / 0.12) ** 2
    c = _mix(c, (15, 25, 90), (1 - spot) * 2)
    return c


def flat(rgb):
    def f(q, t):
        n = fbm(q * 4.0 + 11, 3)
        return _mix(np.array(rgb) * 0.7, np.minimum(255, np.array(rgb) * 1.15), n)
    return f


# ---------------------------------------------------------------- the bodies
# a: orbit radius (scene units), r: radius, period: days (real), spin: rad/s on screen, phase: start angle
PLANETS = [
    dict(name="MERCURY", a=1.55, r=0.10, period=88.0, spin=0.3, phase=0.6, tex=mercury, color=(170, 165, 160),
         facts=["0.39 AU from the Sun", "year: 88 days", "diameter: 4,879 km", "the smallest planet"]),
    dict(name="VENUS", a=2.15, r=0.18, period=224.7, spin=-0.1, phase=2.4, tex=venus, color=(235, 200, 130),
         facts=["0.72 AU from the Sun", "year: 225 days", "diameter: 12,104 km", "the hottest planet"]),
    dict(name="EARTH", a=2.85, r=0.20, period=365.25, spin=0.5, phase=4.1, tex=earth, color=(80, 150, 235),
         facts=["1.00 AU from the Sun", "year: 365.25 days", "diameter: 12,742 km", "the only known life"]),
    dict(name="MARS", a=3.6, r=0.14, period=687.0, spin=0.5, phase=5.6, tex=mars, color=(225, 110, 60),
         facts=["1.52 AU from the Sun", "year: 687 days", "diameter: 6,779 km", "home of Olympus Mons"]),
    dict(name="JUPITER", a=6.0, r=0.52, period=4332.6, spin=0.9, phase=1.2, tex=jupiter, color=(225, 185, 140),
         facts=["5.20 AU from the Sun", "year: 11.86 years", "diameter: 139,820 km", "the Great Red Spot"]),
    dict(name="SATURN", a=7.4, r=0.44, period=10759.0, spin=0.8, phase=3.0, tex=saturn, color=(235, 210, 150),
         facts=["9.54 AU from the Sun", "year: 29.46 years", "diameter: 116,460 km", "rings of ice and rock"],
         ring=(1.24, 2.25, 0.47, (215, 195, 150))),
    dict(name="URANUS", a=8.7, r=0.30, period=30687.0, spin=0.6, phase=4.9, tex=uranus, color=(150, 215, 225),
         facts=["19.19 AU from the Sun", "year: 84 years", "diameter: 50,724 km", "spins on its side"],
         ring=(1.55, 1.75, 1.71, (150, 185, 195))),
    dict(name="NEPTUNE", a=9.9, r=0.29, period=60190.0, spin=0.7, phase=0.2, tex=neptune, color=(90, 130, 240),
         facts=["30.07 AU from the Sun", "year: 164.8 years", "diameter: 49,244 km", "the windiest planet"]),
]
SUN = dict(name="SUN", r=0.85, tex=sun, color=(255, 200, 90),
           facts=["a G-type star", "diameter: 1,392,700 km", "99.8% of all the mass", "light takes 8 min to Earth"])
MOONS = [  # parent, orbit radius, radius, speed (rad/s), phase, surface
    ("EARTH", 0.40, 0.055, 1.6, 0.0, moon),
    ("JUPITER", 0.80, 0.042, 2.0, 0.3, flat((225, 205, 90))),     # Io
    ("JUPITER", 0.98, 0.038, 1.4, 2.0, flat((205, 195, 175))),    # Europa
    ("JUPITER", 1.20, 0.052, 1.0, 4.0, flat((150, 140, 128))),    # Ganymede
    ("JUPITER", 1.48, 0.048, 0.7, 5.3, flat((110, 100, 90))),     # Callisto
    ("SATURN", 1.30, 0.060, 0.6, 1.0, flat((215, 165, 80))),      # Titan
]


def angular_speed(period_days, k=1.0):
    """Screen angular speed: real ratios, compressed so the outer planets still visibly move."""
    return 0.42 * k * (365.25 / period_days) ** 0.62


def positions(t, k=1.0):
    """World centres of every planet and moon at time t."""
    out = {}
    for p in PLANETS:
        a = p["phase"] + angular_speed(p["period"], k) * t
        out[p["name"]] = np.array([p["a"] * np.cos(a), 0.0, -p["a"] * np.sin(a)])
    moons = []
    for parent, a, r, w, ph, tex in MOONS:
        ang = ph + w * k * t
        c = out[parent] + np.array([a * np.cos(ang), 0.04 * np.sin(ang * 0.7), -a * np.sin(ang)])
        moons.append(c)
    return out, moons
