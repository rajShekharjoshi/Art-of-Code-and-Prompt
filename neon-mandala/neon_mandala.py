"""Neon Mandala: layered generative art drawn with Python's turtle and colorsys.

Every stroke is drawn in three passes (wide and dim, medium, thin and bright), which fakes a neon glow
on a plain Tk canvas. colorsys turns a hue that rotates around the circle into RGB, so every layer
sweeps the rainbow, and each layer starts its rainbow at a different point.

Layers, from the outside in: a starfield, a ring of pulsing dots, 36 outer petals, 24 inner petals,
a ring of beads, an 8-lobed hypotrochoid rosette, a twisted square spiral and a glowing core.

    python neon_mandala.py            # 900x900 window
    python neon_mandala.py --reel     # 1080x1920 window, for screen-recording a Reel
    python neon_mandala.py --fast     # draw instantly
Click the window to close it. The finished drawing is also saved as neon_mandala.eps.
"""
import colorsys
import math
import random
import sys
import time
import turtle

REEL = "--reel" in sys.argv
FAST = "--fast" in sys.argv
W, H = (1080, 1920) if REEL else (900, 900)
S = 1.0 if REEL else 0.86

random.seed(7)
screen = turtle.Screen()
screen.setup(W, H, 0, 0)
screen.title("Neon Mandala · turtle + colorsys")
screen.bgcolor("#05030a")
screen.colormode(1.0)
screen.tracer(0, 0)

t = turtle.Turtle(visible=False)
t.speed(0)
# a real background rectangle, so the saved .eps keeps the dark sky
screen.getcanvas().create_rectangle(-W, -H, W, H, fill="#05030a", outline="")


def hsv(h, s=0.9, v=1.0):
    return colorsys.hsv_to_rgb(h % 1.0, s, v)


def neon(draw, hue, core=1.3, sat=0.85):
    """Draw the same path three times: a wide dim halo, a mid glow and a thin hot core."""
    for width, s, v in ((core + 7, sat, 0.16), (core + 3, sat, 0.45), (core, sat * 0.45, 1.0)):
        t.pensize(width)
        t.pencolor(hsv(hue, s, v))
        draw()


def jump(x, y, heading=0.0):
    t.penup()
    t.goto(x, y)
    t.setheading(heading)
    t.pendown()


def polar(r, deg):
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a)


def show(pause=0.1):
    if not FAST:
        screen.update()
        time.sleep(pause)


def label(text, y, size, colour):
    jump(0, y)
    t.pencolor(colour)
    t.write(text, align="center", font=("Courier", size, "bold"))


# 1. starfield -----------------------------------------------------------------------------
for _ in range(300 if REEL else 170):
    jump(random.uniform(-W / 2, W / 2), random.uniform(-H / 2, H / 2))
    t.dot(random.choice([1, 1, 2, 2, 3]), hsv(random.random(), 0.3, random.uniform(0.2, 0.7)))
if REEL:
    label("NEON  MANDALA", 700, 42, hsv(0.83, 0.35, 1.0))
    label("drawn with turtle + colorsys", 655, 18, (0.72, 0.72, 0.82))
show()

# 2. a ring of pulsing dots ------------------------------------------------------------------
for i in range(180):
    x, y = polar(478 * S, i * 2)
    size = (4 + 6 * (0.5 + 0.5 * math.sin(i * math.pi / 7.5))) * S
    jump(x, y)
    t.dot(size + 9, hsv(i / 180, 0.9, 0.22))
    t.dot(size + 4, hsv(i / 180, 0.9, 0.55))
    t.dot(size, hsv(i / 180, 0.35, 1.0))
    if i % 6 == 5:
        show()


# 3. outer petals: each is two arcs, rooted on a circle and pointing outward ---------------------
def petals(n, r0, arc, hue0, core, offset=0.0, twist=0.0):
    for i in range(n):
        ang = offset + i * 360 / n
        x, y = polar(r0, ang)

        def petal():
            jump(x, y, ang - 30 + twist)
            t.circle(arc, 60)
            t.left(120)
            t.circle(arc, 60)
        neon(petal, hue0 + i / n, core)
        show()


petals(36, 205 * S, 255 * S, 0.0, 1.4)

# 4. inner petals, half a step round and the rainbow shifted by a third -----------------------------
petals(24, 92 * S, 128 * S, 0.33, 1.3, offset=7.5)

# 5. a ring of beads between the petal layers ------------------------------------------------------
for i in range(72):
    x, y = polar(205 * S, i * 5 + 2.5)
    jump(x, y)
    t.dot(11 * S, hsv(0.6 + i / 72, 0.9, 0.35))
    t.dot(5 * S, hsv(0.6 + i / 72, 0.3, 1.0))
    if i % 4 == 3:
        show()

# 6. an 8-lobed hypotrochoid rosette (the curve a spirograph draws), coloured along its length -----------
R, r, d = 8.0, 3.0, 6.5
scale = 84 * S / (R - r + d)
steps = 2400
prev = None
for k in range(steps + 1):
    q = k / steps * 2 * math.pi * r
    x = ((R - r) * math.cos(q) + d * math.cos((R - r) / r * q)) * scale
    y = ((R - r) * math.sin(q) - d * math.sin((R - r) / r * q)) * scale
    if prev is not None:
        hue = 0.75 + k / steps
        for width, s, v in ((6, 0.9, 0.2), (2.6, 0.9, 0.5), (1.1, 0.4, 1.0)):
            jump(*prev)
            t.pensize(width)
            t.pencolor(hsv(hue, s, v))
            t.goto(x, y)
    prev = (x, y)
    if k % 40 == 0:
        show()

# 7. a twisted square spiral at the heart --------------------------------------------------------
jump(0, 0, 0)
for i in range(70):
    hue = 0.1 + i / 70
    p, hd = t.pos(), t.heading()
    for width, s, v in ((4, 0.9, 0.35), (1.2, 0.4, 1.0)):
        t.penup()
        t.goto(p)
        t.setheading(hd)
        t.pendown()
        t.pensize(width)
        t.pencolor(hsv(hue, s, v))
        t.forward(i * 0.42 * S)
    t.left(92)
    if i % 5 == 4:
        show()

# 8. a glowing core --------------------------------------------------------------------------
for i in range(26, 0, -1):
    jump(0, 0)
    t.dot(i * 1.5 * S, hsv(0.12 + i / 90, 0.85 * i / 26, 0.3 + 0.7 * (1 - i / 26)))
    show()

if REEL:
    label("import turtle, colorsys", -660, 20, hsv(0.5, 0.45, 1.0))
    label("hue → rgb  ·  three passes per stroke = neon", -700, 14, (0.62, 0.62, 0.72))
screen.update()
screen.getcanvas().postscript(file="neon_mandala.eps", colormode="color")
if "--noclick" in sys.argv:
    time.sleep(4)
else:
    screen.exitonclick()
