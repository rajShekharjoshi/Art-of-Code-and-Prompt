# ✨ Particle-Assemble Reel

Turns any image into a **vertical Instagram Reel (1080×1920)** in four acts:

1. **Assemble** (0–5.5 s): ~230,000 glowing particles swirl in from off-screen along curved paths
   and lock into the picture, building outward from a focus point (the lit temple in the example).
   Particles glow pink while flying and leave short streaks.
2. **Resolve** (5.5–6.6 s): the particle mosaic melts into the crisp image while a soft band of light sweeps across.
3. **Journey** (6.6–12.4 s): the camera glides across the image (temple → sunset). Sakura petals drift,
   the sun pulses gently and its reflection twinkles.
4. **Dissolve** (12.6–16.5 s): the picture breaks into dust that blows away towards the light,
   fading to the same dark frame the Reel opens with, so it **loops seamlessly** on Instagram.

---

## 🚀 Install

Requires Python 3.9+.

```bash
python -m pip install numpy opencv-python pillow imageio-ffmpeg
```

## ▶️ Render

```bash
python main.py examples/cliff_temple.jpg --export reel.mp4
```

Takes about 3 minutes at 1080×1920 (your machine may differ). Use `--step 4` for a faster render.

**Full-screen landscape (1920×1080, whole image visible, slow push-in):**

```bash
python main.py examples/cliff_temple.jpg --export fullscreen.mp4 --size 1920x1080 --start 0.5 --end 0.5 --zoom 1.12 --focus 0.24,0.29
```

Check a single moment first (saves a PNG):

```bash
python main.py examples/cliff_temple.jpg --preview 6.2
```

## 🎛️ Options

```
--size 1080x1920        output size (even numbers)
--fps 30                frames per second
--step 3                pixels per particle (2 = denser and slower, 4 = faster)
--start 0.066           camera position when the image assembles (0 = left edge, 1 = right edge)
--end 1.0               camera position at the end of the pan
--zoom 1.0              slow zoom during the journey (1.12 = 12% closer)
--focus 0.59,0.28       where the assembly begins (x,y as fractions of the frame)
--sun 0.735,0.165       light source in image fractions (glow + twinkles), or 'none'
--petals 90             drifting petals (0 = none)
--quote "Line one|line two"   optional text on the centre-right during the journey
--font path.ttf         font for the quote
--seed 3                different particle paths
```

### Using your own image

- **Wide (landscape) images** pan from left to right. Set `--start` / `--end` to choose the
  part where it assembles and the part where it ends.
- **Tall images** pan from top to bottom with the same two values.
- Set `--focus` to the most interesting spot (a face, a lit window): particles arrive there first.
- Set `--sun none` if the image has no light source.

---

## 🧠 How it works

- **Particles:** one particle per 3×3 pixel cell of the frame, taking that pixel's colour.
- **Flight:** each particle follows a quadratic Bézier from a random point outside the frame to its
  target. The control point is pushed sideways, which creates the swirl.
- **Order:** a particle's start delay depends on its distance from the focus point plus a little
  randomness; brighter pixels arrive slightly earlier.
- **Easing:** cubic ease-out, so particles rush in and settle softly.
- **Drawing:** particles are splatted (bilinear) into weight and colour buffers with NumPy `bincount`,
  then composited over the dark background. A quarter-resolution bloom adds glow.
- **Dissolve:** each cell gets a release time from a left→right sweep plus blurred noise, giving a
  ragged organic edge. Released cells are cut out of the crisp image and fly off with wind and curl;
  a blurred ghost of the image fades to dark behind them.

## 📁 Structure

```
particle-reel/
├── main.py                 CLI (export / preview)
├── README.md
├── examples/cliff_temple.jpg
├── reel/
│   ├── engine.py           all four acts, particles, petals, bloom, quote
│   └── recorder.py         ffmpeg pipe (H.264 MP4)
└── tests/test_engine.py
```

## ✅ Tests

```bash
python -m pip install pytest
python -m pytest tests
```
