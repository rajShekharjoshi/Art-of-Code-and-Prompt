# 🌷 ASCII Garden: a walk through a garden written in letters

A generative-code film (1080×1920, 26 s, Instagram Reel) of a night garden where **everything is text**:

| What you see | What it's made of |
|---|---|
| Rose blooms | the letters **r o s e**, spiralling into a cup |
| Tulips | **t u l i p**, written up each petal |
| Sunflowers | rays spelling **sunflower**, seed discs of `@ # %` |
| Lavender | spikes of **lavender** letters |
| Marigold borders | balls of **marigold** letters lining the path |
| Daisies | **daisy** petals around a yellow `o` |
| Jasmine bushes | `%` leaves with little white **jasmine** stars |
| Water lilies | **lily** petals on `o` pads, floating on a `~ -` pond |
| Stems | a sentence climbing from the soil: *"grow toward the light and do not hurry"* |
| Leaves and grass | `/ \ ~` and `, ' ; :` |
| The path | a sentence written on the stones: *"walk slowly. every flower here was written in code…"* |
| The sky | a sentence wrapped round the horizon, plus an `@ O o` moon |
| Fireflies | blinking `*` and `+` |

## 🎬 The film

| Time | Shot |
|---|---|
| 0–4 s | Crane shot from above; the garden **grows** out of the soil, blooms opening last |
| 4–16 s | Walking along the path, looking around: tulips (left), lavender (right), roses (left), the lily pond (right), sunflowers (ahead, looking up) |
| 16–22 s | Stepping off the path and circling the tall sunflowers |
| 22–26 s | Turning back and rising over the whole garden |

No on-screen text by default. Add an opening terminal line with `--command "$ python garden.py"` and a typed closing quote with `--quote "line one|line two"`.

---

## 🚀 Install & render

Requires Python 3.9+.

```bash
python -m pip install numpy opencv-python pillow imageio-ffmpeg
python main.py --export garden.mp4
```

About 2–3 minutes for the 26-second Reel (your machine may differ).

Preview one moment as a PNG:

```bash
python main.py --preview 11.2
```

### Make it yours

```bash
python main.py --export garden.mp4 \
    --quote "tend your words|like a garden" \
    --path-text "the path you walk is the story you tell" \
    --command "$ python my_garden.py"
```

```
--size 1080x1920      video size (1920x1080 for landscape)
--cell 14x26          character cell in pixels (10x18 = finer detail, 18x32 = bolder letters)
--quote "a|b"         closing text ('' = none)
--path-text "..."     sentence written along the path
--command "..."       command typed in the opening terminal
--seed 21             a different garden layout
```

Deeper changes live in `garden/config.py` (stem and sky sentences, glow, duration),
`garden/world.py` (flower beds, pond, the camera path `KEYS`) and `garden/flowers.py`
(each flower's shape and the word it spells).

---

## 🧠 How it works

1. **Plants are point clouds.** Each flower generator places a few hundred 3D points on its
   petals, stem and leaves. Each point stores **one character**: petal points take letters of
   the flower's name in order along the petal, so the petal literally spells it.
2. **Camera.** A Catmull-Rom spline through keyframes `(time, x, y, z, yaw, pitch)` gives the walk.
3. **Projection into character cells.** Every point is projected with perspective into a grid of
   77×73 cells. Points close to the camera cover several cells. In each cell only the **nearest**
   point survives (a z-buffer done with one `lexsort`).
4. **Ground, path, pond and sky** are traced per cell: each cell's view ray hits the ground plane
   (path letters, soil speckle, rippling water) or goes into the sky (a sentence indexed by direction,
   so it rotates as you look around).
5. **Growth and wind.** A plant's points appear bottom-up as it grows, blooms open from their
   centres, and everything sways a bit more the higher it is.
6. **Drawing.** Every printable ASCII glyph is rendered once with DejaVu Sans Mono into a mask.
   A frame is just `masks[grid] × colours`, plus a soft glow.

## 📁 Structure

```
ascii-garden/
├── main.py              CLI (export / preview)
├── fonts/               DejaVu Sans Mono (free licence, see LICENSE-DejaVu.txt)
├── garden/
│   ├── config.py        sizes, sentences, quote, duration
│   ├── flowers.py       8 flowers made of letters + grass
│   ├── world.py         garden layout, camera path, ground / path / pond / sky per cell
│   ├── render.py        projection, z-buffer, glyph atlas, growth, wind, overlays
│   └── recorder.py      ffmpeg pipe (H.264 MP4)
└── tests/test_garden.py
```

## ✅ Tests

```bash
python -m pip install pytest
python -m pytest tests
```

These check that there are 8 flower kinds, that everything is printable ASCII, that the petals spell
their names, that frames render, that the camera never jumps, and that renders are deterministic.
