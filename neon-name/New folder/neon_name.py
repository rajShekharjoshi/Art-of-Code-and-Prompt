"""Neon Garden Name: type your name and Python draws it as a glowing neon sign in a garden of light.

Only two libraries: turtle draws, colorsys mixes the colours.
Palette: teal and aqua for the name, lavender for the frame, blush rose and lilac for the flowers,
sea-green leaves and a touch of gold.

What gets drawn, in order:
  a night sky and a crescent moon, a double neon frame with curled corners,
  vines that grow along the top and bottom with little leaves and blossoms,
  two roses and two tulips that bloom on the corners, the name stroke by stroke,
  an underline swash with a small heart, a power-on flash, then fireflies drift and stars twinkle.

    python neon_name.py              # asks for your name
    python neon_name.py Rahul        # or pass it in
    python neon_name.py Rahul --reel # 1080x1840 window, for a Reel
"""
import colorsys
import math
import random
import sys
import time
import turtle

# ------------------------------------------------------------------ a single-stroke alphabet on a 4 x 6 grid


def arc(cx, cy, rx, ry, a0, a1, n=24):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


FONT = {
    "A": [[(0, 0), (2, 6), (4, 0)], [(0.8, 2.4), (3.2, 2.4)]],
    "B": [[(0, 0), (0, 6)], [(0, 6), (2.4, 6)] + arc(2.4, 4.5, 1.5, 1.5, 90, -90) + [(0, 3)],
          [(0, 3), (2.5, 3)] + arc(2.5, 1.5, 1.6, 1.5, 90, -90) + [(0, 0)]],
    "C": [arc(2.2, 3, 2.2, 3, 50, 310, 32)],
    "D": [[(0, 0), (0, 6), (1.8, 6)] + arc(1.8, 3, 2.2, 3, 90, -90, 28) + [(0, 0)]],
    "E": [[(4, 6), (0, 6), (0, 0), (4, 0)], [(0, 3), (3, 3)]],
    "F": [[(4, 6), (0, 6), (0, 0)], [(0, 3), (3, 3)]],
    "G": [arc(2.2, 3, 2.2, 3, 50, 330, 32) + [(4.1, 2.6), (2.4, 2.6)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(2, 0), (2, 6)], [(0.8, 6), (3.2, 6)], [(0.8, 0), (3.2, 0)]],
    "J": [[(3.5, 6), (3.5, 1.6)] + arc(1.9, 1.6, 1.6, 1.6, 0, -180)],
    "K": [[(0, 0), (0, 6)], [(4, 6), (0, 2.4)], [(1.3, 3.6), (4, 0)]],
    "L": [[(0, 6), (0, 0), (3.8, 0)]],
    "M": [[(0, 0), (0, 6), (2, 2.5), (4, 6), (4, 0)]],
    "N": [[(0, 0), (0, 6), (4, 0), (4, 6)]],
    "O": [arc(2, 3, 2, 3, 90, 450, 40)],
    "P": [[(0, 0), (0, 6), (2.4, 6)] + arc(2.4, 4.4, 1.6, 1.6, 90, -90) + [(0, 2.8)]],
    "Q": [arc(2, 3, 2, 3, 90, 450, 40), [(2.4, 1.2), (4.2, -0.4)]],
    "R": [[(0, 0), (0, 6), (2.4, 6)] + arc(2.4, 4.4, 1.6, 1.6, 90, -90) + [(0, 2.8)], [(1.8, 2.8), (4, 0)]],
    "S": [arc(2, 4.5, 1.8, 1.5, 20, 270, 20) + arc(2, 1.5, 1.9, 1.5, 90, -160, 22)],
    "T": [[(0, 6), (4, 6)], [(2, 6), (2, 0)]],
    "U": [[(0, 6), (0, 2)] + arc(2, 2, 2, 2, 180, 360) + [(4, 6)]],
    "V": [[(0, 6), (2, 0), (4, 6)]],
    "W": [[(0, 6), (1, 0), (2, 4), (3, 0), (4, 6)]],
    "X": [[(0, 0), (4, 6)], [(0, 6), (4, 0)]],
    "Y": [[(0, 6), (2, 3), (4, 6)], [(2, 3), (2, 0)]],
    "Z": [[(0, 6), (4, 6), (0, 0), (4, 0)]],
}
ADVANCE = 5.6

# ------------------------------------------------------------------ palette (hue, saturation)
TEAL = (0.48, 0.80)
AQUA = (0.52, 0.65)
LAVENDER = (0.74, 0.45)
LILAC = (0.80, 0.50)
ROSE = (0.96, 0.55)
LEAF = (0.42, 0.60)
GOLD = (0.12, 0.45)
SKY = "#07060f"

# ------------------------------------------------------------------ setup
args = [a for a in sys.argv[1:] if not a.startswith("--")]
REEL = "--reel" in sys.argv
name = " ".join(args) if args else input("Enter your name: ")
text = "".join(c for c in name.upper() if c in FONT or c == " ").strip() or "HELLO"

W, H = (1080, 1840) if REEL else (1100, 800)
random.seed(sum(map(ord, text)))
screen = turtle.Screen()
screen.setup(W, H, 0, 80 if REEL else 0)
screen.title(f"Neon Garden · {text}")
screen.bgcolor(SKY)
screen.colormode(1.0)
screen.tracer(0, 0)
screen.getcanvas().create_rectangle(-W, -H, W, H, fill=SKY, outline="")

pen = turtle.Turtle(visible=False)
pen.speed(0)
tip = turtle.Turtle(shape="circle", visible=False)
tip.shapesize(0.4)
tip.color((0.9, 1.0, 1.0))
tip.penup()

span = len(text) * ADVANCE - (ADVANCE - 4)
unit = min(W * 0.66 / span, H * 0.22 / 6)
x0, y0 = -span * unit / 2, -3 * unit
FW = span * unit / 2 + unit * 1.9            # frame half width
FH = 3 * unit + unit * 2.0                   # frame half height
FLOWER = max(50.0, min(FH * 0.70, W * 0.125))


def hsv(h, s, v):
    return colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))


def line(a, b, width, colour):
    pen.penup()
    pen.goto(a)
    pen.pendown()
    pen.pensize(width)
    pen.pencolor(colour)
    pen.goto(b)


def subdivide(points, step):
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        n = max(1, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return out


def catmull(P, n=10, closed=False):
    P = list(P)
    if closed:
        P = [P[-1]] + P + [P[0], P[1]]
    else:
        P = [P[0]] + P + [P[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            s = k / n
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * s + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * s * s
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * s ** 3) for j in range(2)))
    out.append(P[-2])
    return out


def passes(w, h, s):
    """A neon tube: three halos that tighten, then a hot, nearly white core."""
    return [(w * 7.0, hsv(h, s, 0.11)), (w * 4.2, hsv(h, s, 0.26)), (w * 2.4, hsv(h, s, 0.62)),
            (w * 1.0, hsv(h, s * 0.40, 1.0))]


LAGS = [0, 2, 4, 7]


class Tube:
    """One path to be drawn as a neon tube; its colour can drift along its length."""

    def __init__(self, points, col0, col1=None, w=2.0, step=5):
        self.pts = subdivide(points, step)
        self.c0, self.c1 = col0, col1 or col0
        self.w = w

    def colour_at(self, j):
        f = j / max(len(self.pts) - 1, 1)
        h = self.c0[0] + (self.c1[0] - self.c0[0]) * f
        s = self.c0[1] + (self.c1[1] - self.c0[1]) * f
        return h, s

    def draw_upto(self, front):
        for k, lag in enumerate(LAGS):
            j = front - lag
            if 1 <= j < len(self.pts):
                h, s = self.colour_at(j)
                width, col = passes(self.w, h, s)[k]
                line(self.pts[j - 1], self.pts[j], width, col)

    def relight(self):
        for k in (2, 3):                     # every glow segment first, then every core segment
            for j in range(1, len(self.pts)):
                h, s = self.colour_at(j)
                width, col = passes(self.w, h, s)[k]
                line(self.pts[j - 1], self.pts[j], width, col)


def grow(tubes, seconds, show_tip=True, fps=30):
    """Draw several tubes at once, all finishing together, in about `seconds`."""
    tubes = [t for t in tubes if len(t.pts) > 1]
    if not tubes:
        return
    longest = max(len(t.pts) for t in tubes) + LAGS[-1]
    frames = max(1, int(seconds * fps))
    done = [1] * len(tubes)
    for f in range(1, frames + 1):
        t0 = time.time()
        for i, tb in enumerate(tubes):
            target = int((len(tb.pts) + LAGS[-1]) * f / frames)
            while done[i] < target:
                done[i] += 1
                tb.draw_upto(done[i])
        if show_tip:
            tb = tubes[0]
            tip.goto(tb.pts[min(done[0], len(tb.pts) - 1)])
        screen.update()
        time.sleep(max(0.0, 1 / fps - (time.time() - t0)))
    _ = longest


# ------------------------------------------------------------------ the pieces
def rounded_rect(fw, fh, r, n=10):
    return (arc(fw - r, fh - r, r, r, 0, 90, n) + arc(-fw + r, fh - r, r, r, 90, 180, n)
            + arc(-fw + r, -fh + r, r, r, 180, 270, n) + arc(fw - r, -fh + r, r, r, 270, 360, n))


def frame_tubes():
    outer = rounded_rect(FW, FH, unit * 1.3)
    inner = rounded_rect(FW - unit * 0.42, FH - unit * 0.42, unit * 1.0)
    outer.append(outer[0])
    inner.append(inner[0])
    tubes = [Tube(outer, LAVENDER, (0.70, 0.40), 1.6, 8), Tube(inner, (0.70, 0.40), LAVENDER, 0.9, 8)]
    # little curls tucked inside each corner
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        cx, cy = sx * (FW - unit * 1.35), sy * (FH - unit * 1.35)
        curl = [(cx + sx * unit * 0.5 * (1 - a / 540) * math.cos(math.radians(a + (45 if sx * sy > 0 else 135))),
                 cy + sy * unit * 0.5 * (1 - a / 540) * math.sin(math.radians(a + 45))) for a in range(0, 540, 18)]
        tubes.append(Tube(curl, LAVENDER, LILAC, 0.8, 4))
    return tubes


def leaf(cx, cy, length, ang, col=LEAF, w=1.0):
    """A lens-shaped leaf with a midrib."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux
    pts = []
    for k in range(13):
        s = k / 12
        wd = math.sin(math.pi * s) * length * 0.28
        pts.append((cx + ux * length * s + vx * wd, cy + uy * length * s + vy * wd))
    for k in range(12, -1, -1):
        s = k / 12
        wd = math.sin(math.pi * s) * length * 0.28
        pts.append((cx + ux * length * s - vx * wd, cy + uy * length * s - vy * wd))
    rib = [(cx + ux * length * s, cy + uy * length * s) for s in (0.05, 0.85)]
    return [Tube(pts, col, (col[0] + 0.03, col[1]), w, 3), Tube(rib, col, col, w * 0.6, 3)]


def blossom(cx, cy, r, col, w=0.8):
    """A tiny five-petal blossom drawn as one looping line, with a gold heart."""
    pts = []
    for k in range(101):
        th = 2 * math.pi * k / 100
        rr = r * (0.35 + 0.65 * abs(math.sin(2.5 * th)))
        pts.append((cx + rr * math.cos(th + 0.3), cy + rr * math.sin(th + 0.3)))
    return [Tube(pts, col, (col[0] + 0.04, col[1]), w, 2), Tube([(cx, cy), (cx + 0.5, cy + 0.5)], GOLD, GOLD, w * 1.6, 1)]


def rose(cx, cy, size, rot=0.0, out=135.0):
    """A rose in line art: a spiral heart wrapped by a scalloped ring of outer petals, with two leaves."""
    spiral = []
    turns = 3.2 * math.pi
    for k in range(161):
        th = turns * k / 160
        r = size * 0.62 * (th / turns) * (1 + 0.06 * math.sin(5 * th))
        spiral.append((cx + r * math.cos(th + rot), cy + r * math.sin(th + rot)))
    ring = []
    for k in range(181):
        th = 2 * math.pi * k / 180
        r = size * (0.80 + 0.17 * abs(math.sin(2.5 * (th - rot))))
        ring.append((cx + r * math.cos(th), cy + r * math.sin(th)))
    tubes = [Tube(spiral, (0.95, 0.65), ROSE, 1.3, 3), Tube(ring, ROSE, (0.93, 0.45), 1.4, 4)]
    for d in (-1, 1):
        ang = out + d * 48
        a = math.radians(ang)
        tubes += leaf(cx + size * 0.88 * math.cos(a), cy + size * 0.88 * math.sin(a), size * 0.85, ang, LEAF, 1.0)
    return tubes


def tulip(cx, cy, size, ang=0.0, col=LILAC):
    """A tulip: a cup of three pointed petals on a curved stem with one long blade leaf."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    T = lambda x, y: (cx + (x * ca - y * sa) * size, cy + (x * sa + y * ca) * size)
    cup = catmull([(0.0, -0.06), (-0.40, 0.12), (-0.52, 0.55), (-0.42, 1.0), (-0.20, 0.80), (0.0, 1.12),
                   (0.20, 0.80), (0.42, 1.0), (0.52, 0.55), (0.40, 0.12)], 8, closed=True)
    mid = catmull([(-0.20, 0.80), (-0.12, 0.45), (0.0, 0.28)], 8) + catmull([(0.0, 0.28), (0.12, 0.45), (0.20, 0.80)], 8)
    stem = catmull([(0.0, -0.12), (0.06, -0.6), (-0.04, -1.1), (0.08, -1.5)], 8)
    blade = catmull([(0.03, -0.95), (0.35, -0.65), (0.55, -0.15)], 8) + catmull([(0.55, -0.15), (0.25, -0.62), (0.02, -0.82)], 8)
    return [Tube([T(*p) for p in cup], col, (col[0] - 0.04, col[1]), 1.4, 3),
            Tube([T(*p) for p in mid], col, col, 0.9, 3),
            Tube([T(*p) for p in stem], LEAF, LEAF, 1.1, 4),
            Tube([T(*p) for p in blade], LEAF, (0.45, 0.6), 1.0, 3)]


def vine(y, sign, x_from, x_to):
    """A wavy vine that grows from the middle outward, with leaves and blossoms along it."""
    pts = []
    n = 80
    for k in range(n + 1):
        s = k / n
        x = x_from + (x_to - x_from) * s
        pts.append((x, y + sign * unit * (0.55 + 0.35 * math.sin(s * math.pi * 5))))
    tubes = [Tube(pts, LEAF, (0.45, 0.55), 1.0, 5)]
    extras = []
    for k in range(1, 6):
        s = k / 6
        i = int(s * n)
        px, py = pts[i]
        out = 90 * sign + (35 if k % 2 else -35) * (1 if x_to > x_from else -1)
        extras += leaf(px, py, unit * 0.9, out, LEAF, 0.7)
        if k % 2 == 0:
            bx, by = px + unit * 0.15, py + sign * unit * 0.95
            extras += blossom(bx, by, unit * 0.42, LAVENDER if k % 4 else ROSE, 0.7)
    return tubes, extras


def moon(cx, cy, r):
    pts = arc(cx, cy, r, r, 60, 300, 40)
    inner = arc(cx + r * 0.45, cy, r * 0.82, r * 0.82, 245, 115, 40)
    return [Tube(pts + inner, GOLD, (0.13, 0.30), 1.3, 4)]


def swash():
    """An underline flourish with a little heart at its centre."""
    y = y0 - unit * 0.9
    L = span * unit * 0.42
    left = catmull([(-L, y + unit * 0.3), (-L * 0.6, y - unit * 0.25), (-L * 0.2, y + unit * 0.05), (-unit * 0.45, y)], 10)
    right = [(-x, yy) for x, yy in left]
    hs = unit * 0.32
    heart = [(hs * 16 * math.sin(t) ** 3 / 16, y + hs * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t)
                                                       - math.cos(4 * t)) / 16) for t in [2 * math.pi * k / 60 for k in range(61)]]
    return [Tube(left, TEAL, LAVENDER, 1.0, 4), Tube(right, TEAL, LAVENDER, 1.0, 4), Tube(heart, ROSE, (0.93, 0.5), 1.1, 2)]


# ------------------------------------------------------------------ 1. the night sky
stars = []
for _ in range(240):
    x, y = random.uniform(-W / 2, W / 2), random.uniform(-H / 2, H / 2)
    pen.penup()
    pen.goto(x, y)
    pen.dot(random.choice([1, 1, 2, 2, 3]), hsv(random.choice([0.5, 0.74, 0.12]), 0.25, random.uniform(0.2, 0.55)))
    if random.random() < 0.12:
        stars.append((x, y))
screen.update()
tip.showturtle()
grow(moon(-FW * 0.62, FH + unit * 5.2, unit * 1.35), 1.0)

# ------------------------------------------------------------------ 2. the frame
grow(frame_tubes(), 2.0)

# ------------------------------------------------------------------ 3. vines grow out from the middle, top and bottom
vt = []
ve = []
for y, sgn in ((FH + unit * 0.2, 1), (-FH - unit * 0.2, -1)):
    for xa, xb in ((0, FW * 0.92), (0, -FW * 0.92)):
        t_, e_ = vine(y, sgn, xa, xb)
        vt += t_
        ve += e_
grow(vt, 1.6)
grow(ve, 1.2, show_tip=False)

# ------------------------------------------------------------------ 4. roses and tulips bloom on the corners
fl = []
fl += rose(-FW, FH, FLOWER, rot=0.3, out=135)
fl += rose(FW, -FH, FLOWER * 0.95, rot=2.1, out=-45)
fl += tulip(FW + FLOWER * 0.05, FH + FLOWER * 0.15, FLOWER * 0.95, ang=-18, col=LILAC)
fl += tulip(-FW - FLOWER * 0.05, -FH + FLOWER * 0.25, FLOWER * 0.9, ang=16, col=(0.70, 0.45))
grow(fl, 3.2, show_tip=False)

# ------------------------------------------------------------------ 5. the name, letter by letter: teal drifting to lavender
letters = []
for k, ch in enumerate(text):
    if ch == " ":
        continue
    f0 = k / max(len(text) - 1, 1)
    c0 = (TEAL[0] + (LAVENDER[0] - TEAL[0]) * f0, TEAL[1] + (LAVENDER[1] - TEAL[1]) * f0)
    f1 = (k + 0.8) / max(len(text) - 1, 1)
    f1 = min(f1, 1.0)
    c1 = (TEAL[0] + (LAVENDER[0] - TEAL[0]) * f1, TEAL[1] + (LAVENDER[1] - TEAL[1]) * f1)
    tubes = [Tube([(x0 + (k * ADVANCE + x) * unit, y0 + y * unit) for x, y in stroke], c0, c1, max(1.8, unit * 0.085), 5)
             for stroke in FONT[ch]]
    for tb in tubes:
        tip.goto(tb.pts[0])
        grow([tb], 0.18 + 0.004 * len(tb.pts))
    for tb in tubes:
        tb.relight()
    letters += tubes
    screen.update()
tip.hideturtle()
grow(swash(), 1.0, show_tip=False)

# ------------------------------------------------------------------ 6. power on
for v in (1.0, 0.0, 1.0):
    for tb in letters:
        for j in range(1, len(tb.pts)):
            h, s = tb.colour_at(j)
            line(tb.pts[j - 1], tb.pts[j], tb.w * (1.6 if v else 1.0), hsv(h, s * (0.05 if v else 0.4), 1.0))
    screen.update()
    time.sleep(0.09)
pen.penup()
pen.goto(0, -FH - unit * 3.2)
pen.pencolor(hsv(LAVENDER[0], 0.25, 0.85))
pen.write("drawn with turtle + colorsys", align="center", font=("Courier", max(12, int(unit * 0.55)), "bold"))
screen.update()
print("drawn", flush=True)

# ------------------------------------------------------------------ 7. fireflies drift, stars twinkle
fx = turtle.Turtle(visible=False)
fx.penup()
flies = [dict(x=random.uniform(-W * 0.45, W * 0.45), y=random.uniform(-FH * 2.2, FH * 2.2), p=random.uniform(0, 6.28),
              s=random.uniform(0.4, 1.0), c=random.choice([GOLD, (0.5, 0.35), (0.74, 0.3)])) for _ in range(34)]


petals = [dict(x=random.uniform(-W * 0.5, W * 0.5), y=random.uniform(-H * 0.5, H * 0.5), p=random.uniform(0, 6.28),
               v=random.uniform(18, 40), c=random.choice([ROSE, LILAC, LAVENDER])) for _ in range(16)]


def petal_at(x, y, ang, size, col, b):
    a = math.radians(ang)
    pts = []
    for k in range(9):
        s = k / 8
        w = math.sin(math.pi * s) * size * 0.35
        pts.append((x + math.cos(a) * size * s - math.sin(a) * w, y + math.sin(a) * size * s + math.cos(a) * w))
    for k in range(8, -1, -1):
        s = k / 8
        w = math.sin(math.pi * s) * size * 0.35
        pts.append((x + math.cos(a) * size * s + math.sin(a) * w, y + math.sin(a) * size * s - math.cos(a) * w))
    for width, v in ((5, 0.18), (1.6, 0.85)):
        fx.pensize(width)
        fx.pencolor(hsv(col[0], col[1], v * b))
        fx.goto(pts[0])
        fx.pendown()
        for q in pts[1:]:
            fx.goto(q)
        fx.penup()


def idle_frame(t):
    fx.clear()
    for f in petals:
        y = (f["y"] - f["v"] * t) % H - H / 2
        x = f["x"] + 30 * math.sin(t * 0.8 + f["p"])
        petal_at(x, y, (t * 60 + f["p"] * 57) % 360, 16, f["c"], 0.8)
    for f in flies:
        x = f["x"] + 40 * math.sin(t * 0.35 * f["s"] + f["p"])
        y = f["y"] + 25 * math.sin(t * 0.5 * f["s"] + 2 * f["p"]) + 8 * t * f["s"]
        y = (y + H / 2) % H - H / 2
        b = 0.5 + 0.5 * math.sin(t * 2.2 * f["s"] + f["p"] * 3)
        fx.goto(x, y)
        fx.dot(14, hsv(f["c"][0], f["c"][1], 0.12 * b))
        fx.dot(7, hsv(f["c"][0], f["c"][1], 0.45 * b))
        fx.dot(3, hsv(f["c"][0], f["c"][1] * 0.3, 0.6 + 0.4 * b))
    for i, (x, y) in enumerate(stars):
        b = max(0.0, math.sin(t * 1.7 + i * 1.3)) ** 6
        if b > 0.05:
            fx.goto(x, y)
            fx.dot(6, hsv(0.12, 0.2, 0.5 * b))
            fx.dot(2, hsv(0.12, 0.1, b))
    screen.update()


if "--noclick" in sys.argv:
    end = time.time() + 9
    while time.time() < end:
        idle_frame(time.time())
        time.sleep(1 / 30)
else:
    def loop():
        idle_frame(time.time())
        screen.ontimer(loop, 33)
    loop()
    screen.exitonclick()
