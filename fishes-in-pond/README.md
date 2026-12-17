# 🐟 Koi Pond: koi swimming in a sunlit pond (seamless loop)

Five koi glide through a clear pond seen from above: a **kohaku** (red and white), a
**showa** (black, red, white), an **ogon** (metallic gold), a **tancho** (white with a red crown)
and an **asagi** (blue-grey with orange flanks), swimming deeper, more hazily. Sunlight makes a
moving net of caustics on the pebbles, each fish casts a soft shadow on the floor, the water
gently bends everything beneath it, ripple rings spread now and then, and lily pads, a pink
water lily and cherry petals float on top.

It's 20 seconds that **loop perfectly**: every motion repeats a whole number of times in 20 s,
so the last frame flows straight into the first, which is ideal for an Instagram Reel.

All of it is code: **numpy** and **OpenCV** (textures, warping, light, compositing),
**ffmpeg** (MP4). There are no images, no 3D software and no footage.

---

## 🚀 Install & render

Requires Python 3.9+.

```bash
python -m pip install numpy opencv-python pillow imageio-ffmpeg
python main.py --export koi.mp4
```

About 4 minutes for the 20-second 1080×1920 loop (your machine may differ).

```
--preview 9         save the frame at 9 s as a PNG (quick look)
--loops 3           a 60 s video (the loop three times, rendered once)
--size 1920x1080    landscape
--fish 3            fewer koi
--no-pads           just water and fish
--seed 7            different pebbles, koi patterns and petals
```

---

## 🧠 How it works

**Swimming.** Each koi follows its own closed loop (a smooth curve through a few points; one is a
figure-8). The loop is smoothed until no turn is tighter than ~0.4 body lengths, so a fish never has
to fold. The **body follows the head along the path** by arc length, like a train on a track, so it
bends naturally through turns. On top of that, a **travelling wave** grows towards the tail: the
S-shaped swimming motion. Tail beats, fin paddles and the path itself all complete whole cycles in
20 s, which is what makes the loop seamless.

**Skin.** Each koi has a straight texture: its variety's pattern plus a faint diamond net of scales.
To bend it onto the swimming body, every pixel near the fish finds its nearest point on the spine.
That gives *u* (how far along the body) and *v* (how far across it), and the texture is sampled there
with `cv2.remap`. The body is shaded as a rounded shape, with a wet highlight running along the back.

**Fins.** The pectoral fins paddle, and the tail is a broad translucent fan that swings slightly behind
the body's wave. They are thin membranes, more opaque at the root, with faint rays.

**Light and water.**
- *Caustics:* zero-lines of a few warped, moving wave patterns give the net of focused sunlight on the floor.
- *Light on the fish:* the same pattern dapples across the koi's backs.
- *Shadows:* every koi's silhouette is offset away from the light, blurred, and darkens the floor.
  Fish higher in the water cast softer, further shadows.
- *Depth:* deeper fish are tinted by the water and slightly blurred.
- *Refraction:* the whole underwater picture is gently displaced by moving waves and expanding ripple rings.
- *Surface:* lily pads (with a waxy red rim and veins) and a water lily are pre-painted sprites that bob
  and turn slightly. Petals drift on small loops. A soft reflection of the sky slides across, with glints.

## 📁 Structure

```
koi-pond/
├── main.py              CLI (export / preview / loops)
├── koipond/
│   ├── scene.py         the pond: compositing order, the five koi and their loops
│   ├── fish.py          path smoothing, swimming spine, skin warping, shading, fins, shadow
│   ├── textures.py      pebble floor, koi patterns + scales
│   ├── water.py         caustics, refraction, ripples, lily pads, flower, petals, reflections
│   └── recorder.py      ffmpeg pipe (H.264 MP4)
└── tests/test_pond.py
```

## ✅ Tests

```bash
python -m pip install pytest
python -m pytest tests
```

These check that the loop is seamless (frame 0 equals frame 20 s exactly), that the five varieties
are present, that body length is kept while swimming, that there are no tight turns, that the fish
stay inside the pond, and the body profile.
