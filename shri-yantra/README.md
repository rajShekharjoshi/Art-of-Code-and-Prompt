# 🔯 Shri Yantra: Drawn in Dots of Light

The **Shri Yantra** (Sri Chakra), built from its exact geometry and drawn on screen in evenly spaced
dots of cool light. A pen of light draws the **nine interlocking triangles** from the bindu
outward. The chambers fill with colour in a wave, the **8-petal and 16-petal lotuses** unfold, the
**three circles** sweep round, and the **bhupura** is drawn out from its four gates. Then the yantra
breathes: waves of light ripple from the bindu, the **marma points** (where three lines meet)
twinkle, the two lotus rings turn slowly in opposite directions, and the title श्री यन्त्र appears.

Part of **Art of Code & Prompt** (Divine series, part 4).

---

## 📐 Accurate geometry

* **Nine triangles: four upward (Shiva), five downward (Shakti).** They're built with the exact five-parameter
  construction published in *Zpravodaj CSTUG* 19 (2009), pp. 211–220 (A = 0.63295, B = 0.22896,
  C = 0.13113, D = 0.44115, E = 0.68517, unit circle). Every point is an exact intersection or midpoint
  of earlier lines, mirrored about the vertical axis.
* **The two largest triangles touch the circle with all three corners.** Every other apex rests on the base of
  another triangle, and the lines meet in triple points (the marma sthanas).
* **The innermost triangle points down and holds the bindu.**
* **Around it** (in order, outward): a circle, the **8-petal lotus**, a circle with 64 beads, the **16-petal
  lotus**, a circle with 96 beads, the **trivritta** (three circles), and the **bhupura**: three square lines,
  each with a T-shaped gate on all four sides.

## ✨ Clean, spaced dots (no clutter)

* **Lines** are chains of beads at an exact spacing.
* **Fills** (the chambers and petals) sit on a **hexagonal lattice** that keeps a clear margin from every line,
  so no dot ever touches or overlaps another. The tests check this.
* **Rendering**: each dot is a small soft disc (sub-pixel exact), with a gentle tone curve and a quarter-size glow.
* **Always square-on**: the yantra faces the viewer flat and centred (only a slow zoom), so the bhupura stays a true square.

## 🎨 Themes (cool, calm colours)

| Theme | Look |
|---|---|
| `aurora` (default) | Rose at the bindu → violet → periwinkle → cyan; mint and sky-blue lotuses on deep navy |
| `ocean` | Aqua, teal and deep blue |
| `lotus` | Blush, lilac and pearl |
| `emerald` | Jade and mint with a soft gold centre |

## 📅 The film (26 s)

| Time | What happens |
|---|---|
| 0 – 2 s | The bindu appears and pulses |
| 2 – 7 s | The nine triangles are drawn by a pen of light, innermost first |
| 7 – 9.6 s | The chambers fill with colour in a wave from the bindu |
| 9.4 – 14 s | The circle, the 8-petal lotus, beads, the 16-petal lotus, its circle |
| 13.6 – 15.2 s | The trivritta sweeps round |
| 14.6 – 17 s | The bhupura is drawn from its four gates outward |
| 17 s → | Alive: waves of light, twinkling marma points, the lotus rings turning, the title appears |

---

## 🚀 Run it

```bash
pip install numpy opencv-python pillow pygame-ce imageio-ffmpeg
python main.py                                                      # interactive window
python main.py --export shri_yantra.mp4 --size 1080x1920            # Instagram Reel (26 s)
python main.py --export shri_yantra_lotus.mp4 --size 1080x1920 --theme lotus
```

### Options

| Flag | Default | Meaning |
|---|---|---|
| `--size` | `540x960` | Output size. Use `1080x1920` for Reels. |
| `--theme` | `aurora` | `aurora`, `ocean`, `lotus`, `emerald` |
| `--glow` | `0.6` | Soft glow round the lines (`0` = none) |
| `--time-scale` | `1.0` | `2` = everything twice as fast (use `--seconds 13`) |
| `--no-title` | off | Hide श्री यन्त्र / SHRI YANTRA |
| `--export FILE` | – | Render to MP4 with no window |
| `--seconds` | `26` | Export length |

### Window controls

| Key | Action |
|---|---|
| `SPACE` | Pause |
| `ENTER` | Replay from the bindu |
| `←` `→` | Skip back / forward 2 s |
| `T` | Next theme |
| `H` | Title on/off |
| `R` | Start/stop recording MP4 |
| `S` | Screenshot |
| `F` / `ESC` | Fullscreen / quit |

## 🗂 Structure

```
shri-yantra/
├── main.py              CLI (window or export)
├── fonts/               Noto Sans Devanagari (OFL), DejaVu Sans (+ licences)
├── yantra/
│   ├── geometry.py      the exact construction, lotuses, circles, bhupura, marma points
│   ├── art.py           evenly spaced beads and lattice fills, each with its time to appear
│   ├── palette.py       the four cool themes
│   ├── render.py        clean dot renderer: soft discs, tone curve, glow
│   ├── scene.py         the film: drawing order, waves, twinkles, turning lotuses, title, camera
│   ├── recorder.py      ffmpeg pipe → H.264 MP4
│   ├── config.py        settings
│   └── app.py           pygame window + headless export
└── tests/test_core.py   4 up / 5 down, corners on the circle, bindu inside, triple points, no overlap,
                         a symmetric bhupura that stays square on screen
```
