# 🌸 Brahma Kamal: the midnight bloom

A night-blooming flower drawn with **43,449 glowing text characters in real 3D**. At midnight, fireflies drift
over a still pond under the moon. An amber bud hangs from its long curved stem and leaf, lifts its head, and
**blooms**: the thin amber sepals fold back, three layers of white petals spring open one after another, the
stamens fan out, and the star-shaped stigma opens. The camera turns slowly around it, moonlight shades every
petal, a pulse of light passes through the full bloom, fragrance glints rise toward the moon, and then the
flower slowly closes and fades, so the Reel loops.

1080 × 1920, 22 s, full screen. Part of **Art of Code & Prompt**.

## How it works

* **A 3D flower made of particles** (`kamal/flower.py`). Every character remembers how it is attached:
  petal layer, which petal, how far along it and how far across it. Each frame the 3D shape is rebuilt from
  the opening angle of its layer, so the petals truly unfold in 3D rather than sliding in 2D.
  * **Petals** are boat-shaped surfaces whose tips curl back as they open: 18 amber sepals, then 14, 12 and 10
    white petals in three layers.
  * **Stamens** are 70 thin filaments with golden tips; the **style** ends in a 9-ray star.
  * The **floral tube** curves back up to a broad **leaf**.
* **Spring physics:** each layer opens with a damped spring (overshoot, then settle), one layer after another.
* **Perspective camera:** a slow yaw and pitch around the flower, with nearer characters drawn larger.
* **Moonlight:** each character's surface normal is lit by the moon. Its brightness picks the character
  (`.:-=+*o%#@`), petal edges are drawn as stroke characters, and petals still inside the bud are hidden until
  their layer opens.
* **Rendering:** additive glyph splatting with `np.bincount`, filmic roll-off and glow, a moon made of
  characters, blinking fireflies, rising fragrance glints, and a rippled reflection in the pond.

## Run it

```bash
pip install numpy opencv-python pillow imageio-ffmpeg
python main.py --export brahma_kamal.mp4      # the Reel (about 2.5 min to render)
python main.py --still 12.5                   # brahma_kamal_still.png at full bloom
```

## Structure

```
kamal/flower.py    the flower as 3D particles: petals, sepals, stamens, stigma, tube, leaf; the bloom pose
kamal/film.py      timeline, camera, lighting, glyph splatting, moon, fireflies, fragrance, reflection, title
main.py            export / still
tests/             the bloom opens and closes, the open flower is wider than the bud, frames render, loop ends dark
```
