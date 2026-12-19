# 🪐 ASCII Solar System

The whole solar system, **ray-traced into coloured ASCII characters**. Every character cell
fires one ray from a moving camera. Its brightness picks a character from a 69-step density ramp
(` .'`^",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$`) and its colour comes from
a procedural surface. A cinematic camera tours the system, and a fact panel types out real data.

Part of **Art of Code & Prompt**, a sibling of the ASCII Garden.

---

## ✨ What's in it

| Body | Details |
|---|---|
| **Sun** | Boiling granulation, dark sunspots, limb darkening, a flickering corona with streamers. |
| **Mercury** | Grey cratered rock. |
| **Venus** | Swirling sulphur-yellow clouds, an atmosphere rim. |
| **Earth** | Oceans, green and desert continents, polar ice, drifting clouds, a blue atmosphere rim, **city lights on the night side**, axial tilt, and **the Moon** with dark maria. |
| **Mars** | Rust and dark regions, polar caps. |
| **Asteroid belt** | 3,200 rocks between Mars and Jupiter, each orbiting at its own speed. |
| **Jupiter** | Turbulent bands, the **Great Red Spot**, and **Io, Europa, Ganymede and Callisto**. |
| **Saturn** | Soft gold bands, **rings with the Cassini division**, the planet's **shadow on the rings**, and **Titan**. |
| **Uranus** | Pale cyan, **tipped on its side (98°)** with its faint ring. |
| **Neptune** | Deep blue bands and a dark storm spot. |
| **Comet** | A bright head and a tail that always points away from the Sun. |
| **Sky** | 2,600 twinkling stars in three colours and a faint Milky Way band. |
| **Orbits** | Dotted orbit lines on the ecliptic, coloured per planet. |

Distances and sizes are squeezed to fit one screen, but the **order, colours, relative speeds
(inner planets faster, Kepler-like), tilts and features** follow the real system, and the
**fact panels use real figures** (distance in AU, length of the year, diameter).

## 🎬 The tour (36 s)

| # | Shot | Following |
|---|---|---|
| 1 | The whole system, title typed in, Sun facts | Sun |
| 2 | The inner planets | Sun |
| 3 | Earth and the Moon | Earth |
| 4 | Mars | Mars |
| 5 | Jupiter and its moons | Jupiter |
| 6 | Saturn and its rings | Saturn |
| 7 | The ice giants | Uranus |
| 8 | Our cosmic neighbourhood (pull-back) | Sun |

The camera follows each planet as it orbits, and always films it from the lit side (offsets are
measured towards the Sun). Every cut has a short green terminal glitch.

---

## 🚀 Run it

```bash
pip install numpy opencv-python pillow pygame-ce imageio-ffmpeg
python main.py                                                  # interactive window
python main.py --export solar_reel.mp4 --size 1080x1920         # Instagram Reel (one full tour)
python main.py --export solar_green.mp4 --size 1080x1920 --theme phosphor
```

### Options

| Flag | Default | Meaning |
|---|---|---|
| `--size` | `540x960` | Output size. `1080x1920` gives 120 × 120 characters. |
| `--theme` | `color` | `color`, `phosphor` (green terminal), `amber` (amber CRT) |
| `--glow` | `0.55` | Soft glow round bright characters (`0` = pure text) |
| `--orbit-speed` | `1.0` | How fast the planets go round |
| `--time-scale` | `1.0` | `2` = the tour twice as fast |
| `--no-hud` | off | Hide the title, labels and fact panels |
| `--seed` | `7` | Different stars, asteroids and comet tail |
| `--export FILE` | – | Render to MP4 with no window |
| `--seconds` | one tour | Export length |

### Window controls

| Key | Action |
|---|---|
| `SPACE` | Pause |
| `ENTER` | Restart the tour |
| `←` `→` | Skip back / forward 3 s |
| `T` | Theme: colour → phosphor → amber |
| `H` | HUD on/off |
| `R` | Start/stop recording MP4 |
| `S` | Screenshot |
| `F` / `ESC` | Fullscreen / quit |

## 🗂 Structure

```
ascii-solar/
├── main.py              CLI (window or export)
├── fonts/               DejaVu Sans Mono (+ licence)
├── solar/
│   ├── config.py        settings
│   ├── bodies.py        the Sun, planets, moons: orbits, sizes, surfaces, real facts
│   ├── noise.py         vectorised 3D value noise and fBm
│   ├── camera.py        the shot list; follows bodies, films the lit side
│   ├── scene.py         per-character ray tracer: spheres, rings, corona, orbits, belt, comet, stars, HUD
│   ├── glyphs.py        glyph atlas, density ramp, grid → image, themes
│   ├── recorder.py      ffmpeg pipe → H.264 MP4
│   └── app.py           pygame window + headless export
└── tests/test_core.py
```

## 🧠 How it works

1. **One ray per character**: 14,400 rays a frame at 1080×1920, all intersected with every sphere at once
   (a single NumPy matrix of ray × sphere distances).
2. **Surfaces**: the hit normal is turned into the body's own spinning, tilted frame and fed to its
   surface function (bands, continents, clouds, spots, craters), built from 3D fBm noise.
3. **Lighting**: the Sun is at the origin, so each point is lit by `max(n · L, 0)`; atmospheres add a rim.
4. **Rings**: a ray–plane hit inside the ring radii, with density bands, the Cassini gap and a shadow test
   back towards the Sun.
5. **Characters**: brightness → a character from the ramp; colour → the glyph's tint. Stars, asteroids, the
   comet, labels and the fact panel are written straight into the character grid.
6. **Image**: each glyph is pre-rendered once into an atlas; the grid is assembled with array indexing,
   plus a soft glow at quarter size.
