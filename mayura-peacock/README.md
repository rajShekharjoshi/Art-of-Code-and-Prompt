# 🦚 Mayura: a peacock made of characters

An original glyph-particle Reel: **43,366 text characters** gather out of drifting gold dust into a peacock, its
tail **springs open into a fan** of about 100 feathers with real eyespots, a shimmer rolls across the eyes, the
feathers rattle, then everything **dissolves into a vortex** and **reforms as a lotus** on still water. The art fills
the whole frame, with a long reflection in the water below.

1080 × 1920, 20 s, loops. Part of **Art of Code & Prompt**.

## How it works

* **Forms as clouds of characters** (`mayura/forms.py`). Each form (the peacock, the lotus) returns the same
  number of particles, and each particle has a home position, a character, a colour and a size.
  * **Feathers:** a shaft (`|`), barbs drawn with direction strokes (`- \ | /`, picked by the barb's angle) that
    widen toward the tip, and an **eyespot** of rings: navy `@`, teal `O`, green `o`, gold `*`, copper `+`.
  * **Body:** dense characters (`.:-=+*o%#@`) chosen by shading, in an iridescent cobalt-to-teal gradient.
    Also barred wing coverts, a crest of seven stalks, white eye patches, and legs.
  * **Lotus:** four rings of petals (white at the base, pink at the tips), a gold seed pod and a leaf pad.
* **The fan** is animated per feather: every point stores (feather, distance along the shaft, offset across it).
  Each frame the feather's angle and length spring from the folded train to the open fan, so the barbs and eyes
  ride along with it. Middle feathers rise first; a gentle 3D yaw and a short rattle follow.
* **Morphs:** particles arrive from dust (body first, then outward), swirl in a vortex, and land on lotus points
  matched by angle, so the flow stays coherent.
* **Rendering:** every particle is a real glyph from a font atlas, splatted additively with `np.bincount`
  (no Python loop per particle), then a filmic roll-off, a quarter-size glow, a rippled reflection and the title.

## Run it

```bash
pip install numpy opencv-python pillow imageio-ffmpeg
python main.py --export mayura.mp4        # the Reel (about 1.5 min to render)
python main.py --still 10.5               # mayura_still.png, the fan fully open
```

## Structure

```
mayura/forms.py     the peacock and the lotus as particle clouds
mayura/film.py      timeline, fan springs, morphs, glyph splatting, glow, reflection, title
main.py             export / still
tests/              same particle count for both forms, one-to-one mapping, the fan opens, frames render
```
