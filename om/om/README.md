# ॐ Om: Pointillism Sun Medallion (Chitrakatha FX)

Part 3 of the *Divine* series, after the **Sudarshan Chakra** and the **Trishul**. A sacred **ॐ**
inside a ring of **24 curling flame tongues**, drawn entirely in glowing dots (~165,000 a frame).
Ash swirls in the dark and **spirals in to forge the sun ring**, sweeping round the circle. The
**flames ignite and grow outward** like molten fire, and the **Om is written in light**, left
to right, with the **chandrabindu** (crescent and dot) forming last. The Om starts to **resonate**:
everything trembles and sound rings ripple out. Then comes the **awakening**: the bindu blazes white,
a shockwave rolls out, god rays burst, and the medallion turns one full circle. Afterwards it stays
**alive**, with the sun wheel slowly turning, the flames flickering and embers rising, and the Om
pulsing with every chant.

It uses the same engine as the chakra and trishul: **numpy** dot splatting, bloom, a material ×
intensity colour table, **OpenCV** distance fields for the embossed plates, **pygame-ce** for the
window, and **ffmpeg** for MP4.

---

## ✨ Features

| Feature | Details |
|---|---|
| **True ॐ letterform** | Set in **Noto Sans Devanagari Black** (bundled, SIL Open Font License) and drawn into a fine mask. |
| **Embossed metal plates** | Each mask's distance field gives the bright rim, two engraved filigree contours, the raised spine of every stroke and flame, and bevelled normals. |
| **Sun ring** | A solid ring, a row of 60 domed beads, and two engraved circles inside it. |
| **24 flame tongues** | Swirling teardrops, gold at the base and fiery at the tips; they flicker and stretch every frame. |
| **Lighting** | Key light + rim light on every dot, so the gold shades correctly as the medallion sways and turns. |
| **Formation** | Gather (ash spirals into place) for the ring and the Om; grow (white-hot front) for the flames. |
| **Resonance & chant** | Radial ripples through the plate, sound rings from the centre, and an Om pulse every 1.6 s. |
| **Awakening** | Flash, camera punch and shake, double shockwave, spark bursts, god rays, the bindu blazing, a 360° turn. |
| **Background** | A faint lotus mandala turning the other way, stars, drifting ash, 36 god-ray beams. |
| **4 themes** | `surya` (gold + saffron fire, default), `chandra` (silver + blue), `neel` (indigo), `agni` (red fire). |
| **Export** | 1080×1920 MP4 for Reels, deterministic (same seed = same video). |
| **Tests** | `pytest`: themes, glyph drawn and centred, ring and flames, determinism, Om gathering, flame growth, awakening, replay. |

## 📅 The story (22 s at `--time-scale 1`)

| Time | What happens |
|---|---|
| 0 – 1.5 s | Ash drifts in the dark |
| 1 – 4.6 s | The sun ring gathers from a vortex of ash, sweeping round the circle |
| 4.2 – 7.6 s | Flames ignite and grow outward like molten fire |
| 6.4 – 10 s | The Om gathers from the ash, left to right, as if written in light |
| 9.8 – 11 s | The chandrabindu forms last |
| 11 – 12.2 s | Resonance: the Om hums, rings ripple out, everything trembles |
| **12.2 s** | **AWAKENING**: the bindu blazes, shockwave, god rays, one full turn |
| 14 s → | Alive: the sun wheel turns, flames flicker, an Om pulse every chant |

---

## 🚀 Run it

```bash
pip install numpy opencv-python pillow pygame-ce imageio-ffmpeg
python main.py                                                      # interactive window
python main.py --export om_reel.mp4 --size 1080x1920 --seconds 22   # Instagram Reel
```

### Options

| Flag | Default | Meaning |
|---|---|---|
| `--size` | `540x960` | Output size (even numbers). Use `1080x1920` for Reels. |
| `--theme` | `surya` | `surya`, `chandra`, `neel`, `agni` |
| `--seed` | `11` | Different ash and sparks |
| `--time-scale` | `1.0` | `2` = everything twice as fast (use `--seconds 11`) |
| `--density` | `1.0` | Dot count multiplier (`0.6` = faster on slow PCs) |
| `--chant` | `1.6` | Seconds between Om pulses once awake |
| `--no-bloom` | off | Disable the glow pass |
| `--export FILE` | – | Render to MP4 with no window |
| `--seconds` | `20` | Export length |

### Window controls

| Key | Action |
|---|---|
| `SPACE` | Pause |
| `ENTER` | Replay from the ash |
| `A` | Awaken again (once formed) |
| `T` | Next theme |
| `N` | New seed |
| `←` `→` | Turn the medallion (`Shift+→` skips 2 s) |
| `R` | Start/stop recording MP4 |
| `S` | Screenshot |
| `H` / `F` / `ESC` | HUD / fullscreen / quit |

## 🗂 Structure

```
om/
├── main.py                 CLI (window or export)
├── fonts/                  Noto Sans Devanagari Black + OFL licence
├── omfx/
│   ├── config.py           settings + story timings
│   ├── palette.py          4 themes, material × intensity colour table
│   ├── plate.py            ॐ and sun masks → distance fields, engraving, ridges, bevel
│   ├── medallion.py        the dot cloud: formation, flicker, lighting, chant, awakening
│   ├── scene.py            timeline, camera, god rays, mandala, rings, embers
│   ├── geometry.py         easing, curves, rotation, projection
│   ├── effects.py          rings, sparks, sky
│   ├── renderer.py         numpy dot splatting, trails, bloom, tone map
│   ├── recorder.py         ffmpeg pipe → H.264 MP4
│   └── app.py              pygame window + headless export
└── tests/test_core.py
```

## 🧠 How it works

1. **Artwork → masks**: the ॐ is typeset with Pillow; the ring and flame tongues are drawn with OpenCV
   (each flame is a swirling teardrop made of two curved edges in polar coordinates).
2. **Masks → plates**: `cv2.distanceTransform` gives the distance to the edge for every pixel. The rim is
   the contour, engravings are the pixels at fixed distances, the ridge is the distance maximum, and the bevel
   normals come from the gradient of a smoothed height.
3. **Formation**: each dot has a time window and an order. *Gather* dots spiral in from a vortex in the plane
   of the medallion; *grow* dots appear behind a hot front.
4. **Motion**: flame dots get a per-frame angle and length wobble that grows towards the tip; the sun plate rotates
   while the Om stays upright; resonance adds a radial sine ripple.
5. **Render**: dots are splatted with `np.bincount`, then trails, `1 − e^(−x)` tone map, bloom, and a lookup table
   turns (material, brightness) into colour.

Font: Noto Sans Devanagari © Google, SIL Open Font License 1.1 (see `fonts/OFL.txt`).
