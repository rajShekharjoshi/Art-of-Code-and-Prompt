# 🌊 Samudra Manthan: The Churning of the Ocean

The story of **Samudra Manthan** from the Puranas, told entirely in **coloured ASCII characters**
(a 135 × 137 character grid at 1080 × 1920). It's an Instagram Reel of about 47 seconds.

| Time | Chapter |
|---|---|
| 0–4.6 s | Night sky over a calm ocean, **SAMUDRA MANTHAN** in big ASCII letters |
| 4.2–9 s | **Mount Mandara** rises from the sea to become the churning rod |
| 8.6–12 s | **Kurma**, the great tortoise, glows beneath it as its base |
| 11.6–16 s | **Vasuki**, the serpent, coils round the mountain; the **Devas** (gold) and **Asuras** (red) take each end |
| 15.4–21 s | **The churning**: the mountain twists back and forth, a whirlpool forms, the ocean turns to **milk** |
| 21–27 s | **Halahala**: a poison cloud rises and is drawn into a blue light (Shiva) |
| 27–38 s | The treasures rise and take their places in the sky: **Chandra** (the moon, with its reflection), **Kaustubha** (the gem), **Kalpavriksha** (the wish-fulfilling tree), **Lakshmi** on a lotus |
| 38.6–47 s | The **Amrit kalash** rises in golden rays, then the **AMRIT** title |

Part of **Art of Code & Prompt**.

---

## ✨ How it's drawn

* **Fields, not sprites.** Each element is a mathematical shape worked out per character cell: the mountain's
  craggy profile, the wave phase on the sea, the whirlpool's spiral arms, the crescent moon, the gem, the petals
  of the lotus and the shape of the kalash. Each cell then picks a character and a colour.
* **Depth.** Every layer writes with a depth value, so Vasuki's coils pass in front of the mountain and
  disappear behind it.
* **Rotation.** The mountain's ridges are laid out by angle round its axis. Shifting that angle makes the
  mountain look as if it's twisting, and Vasuki's coils turn with it.
* **The sea.** Horizontal swells whose wavelength grows with distance from the horizon, so nearer waves are
  bigger. The water slowly blends from deep blue to milk white as the churning goes on.
* **Characters chosen by direction.** Whirlpool strokes are `~ ( ) / \`, picked from the direction of the
  current in each cell.

---

## 🚀 Run it

```bash
pip install numpy opencv-python pillow pygame-ce imageio-ffmpeg
python main.py                                          # interactive window
python main.py --export samudra_manthan.mp4             # the Reel (1080 x 1920, ~47 s, ~1.5 min to render)
python main.py --export manthan_green.mp4 --theme phosphor
```

| Flag | Default | Meaning |
|---|---|---|
| `--size` | `1080x1920` | Output size |
| `--theme` | `color` | `color`, `phosphor` (green terminal), `amber` |
| `--glow` | `0.55` | Soft glow round bright characters |
| `--fps` | 30 export / 60 window | Frame rate |
| `--export FILE` | – | Render to MP4 with no window |
| `--seconds` | whole film | Export length |

**Window controls:** `SPACE` pause · `ENTER` restart · `←` `→` skip 3 s · `T` theme · `R` record · `S` screenshot · `F` fullscreen · `ESC` quit

## 🗂 Structure

```
samudra-manthan/
├── main.py              CLI (window or export)
├── manthan/
│   ├── scene.py         the whole film: sky, sea, whirlpool, Mandara, Kurma, Vasuki, Devas & Asuras,
│   │                    Halahala, the treasures, the Amrit kalash, captions and titles
│   ├── bigtext.py       big lettering made of characters
│   ├── glyphs.py        glyph atlas, character grid → image, themes
│   ├── recorder.py      ffmpeg pipe → H.264 MP4
│   ├── config.py        settings
│   └── app.py           pygame window + headless export
├── fonts/               DejaVu fonts (+ licence)
└── tests/test_scene.py  every chapter renders, treasures in order, slots clear of the mountain, ASCII only
```
