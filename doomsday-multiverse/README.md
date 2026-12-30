# 🌍💥 DOOMSDAY: The Multiverse Is Breaking

A **48-second, 1080×1920 Instagram Reel** in five scenes. Each scene uses a **different rendering
technique**, and all of them are written from scratch in C and Python. No 3D software, game engine, stock
footage, images or samples are used: every frame and every sound is computed.

An observatory terminal detects two Earths converging. They collide in space. A doomsday clock strikes
midnight and opens like an iris onto a portal between realities. On the other side, the sky over a city
cracks like glass and falls away, showing the burning sky of the other world. **DOOMSDAY.**

All characters, designs and names are original. Nothing is taken from any film or franchise.

---

## 🎬 The five scenes

| # | Scene | Technique | What you see |
|---|---|---|---|
| 1 | **The Terminal** (0–8.6 s) | **ASCII glyph grid + physical CRT model** | A green phosphor terminal boots, scans realities and ray-casts two planets in characters. "INCURSION DETECTED" flashes, and **DOOMSDAY** decodes in block letters. Barrel-distorted glass, aperture-grille RGB stripes, scanlines, a rolling refresh bar, glare and a glitch. The screen collapses to a line, then a dot. |
| 2 | **Two Worlds Collide** (8.6–19 s) | **Per-pixel ray tracing in C** | Our Earth and its mirrored twin from another reality, both procedural: noise continents with bump-mapped relief, ocean sun-glint, clouds, night-side city lights and atmospheric limb scattering. Lightning arcs between the atmospheres. On impact, **3D cellular-noise lava cracks** spread across both crusts, 220,000 ejecta particles spray out (depth-tested against the ray-traced planets), and a shockwave ring expands. |
| 3 | **The Doomsday Clock** (19–29.6 s) | **SDF sphere tracing in C** | A gold sunburst clock: beaded and fluted bezel, 36 rays, an obsidian guilloché dial, **raised numerals and an engraved Latin ring** (font → 2D signed-distance texture → true 3D relief), brass and steel skeleton gears, ornate hands and a ruby cap. Soft shadows, ambient occlusion and studio reflections. It ticks from **11:59:55 to midnight**; three bell strikes crack the dial red, then **12 wedges open like an iris** onto the portal. |
| 4 | **The Portal** (29.6–36.2 s) | **Procedural fragment shader in C** | A flight down an endless tube: domain-warped plasma walls with fiery filaments, energy rings and speed streaks. Windows on the walls show **four other worlds**, each painted procedurally: a twin-sun desert, an ocean under a ringed giant, an ice world under the aurora, and a burning city. Zoom blur, chromatic aberration, then the white exit. |
| 5 | **The Shattered Sky** (36.2–48 s) | **DDA voxel ray casting in C + screen-space glass fracture** | A city avenue at night: towers in three facade styles with per-window lights, wet asphalt that **reflects the city with a traced bounce**, street lamps, traffic and its reflections, aircraft-warning lights. The sky **cracks like glass** (Voronoi shards around the impact, cracks racing outward white-hot), and the shards tumble down behind the skyline. Through the holes: a crimson sky and the cracked twin Earth. The city blacks out and sirens rise. Then **DOOMSDAY · THE MULTIVERSE IS BREAKING**. |

**Transitions**, built into the scenes:
* CRT dot → star flare
* impact white-out → clock out of the light
* iris opening → flight into the portal
* portal exit glare → street

## 🔊 Soundtrack (synthesised)

* **Terminal:** CRT hum and power-on thunk, key clicks, status beeps, a two-tone alarm, glitch bursts and the power-off zap.
* **Collision:** a space drone and riser, lightning crackle, the planetary impact with a cinematic low brass hit, and fire.
* **Clock:** heavy clock ticks, three church bells with cracking stone, the iris grinding open.
* **Portal:** wind roar, passing whooshes, a sub pulse.
* **City:** city ambience, glass cracking across the sky, falling shards, the power dying, distant sirens, thunder, and the title hit.

---

## 🚀 Install

Needs **Python 3.9+**, **gcc** (the four C renderers compile automatically on first run) and **ffmpeg**.

```bash
python -m pip install -r requirements.txt
```

* Linux / macOS: `gcc` and `ffmpeg` from your package manager (or Xcode command-line tools).
* Windows: **MinGW-w64** for `gcc` and **ffmpeg** on PATH, or use **WSL**.

## ▶️ Run

```bash
python main.py                              # the full reel with sound -> out/doomsday_multiverse.mp4
python main.py --scene clock                # one scene: terminal | worlds | clock | portal | city
python main.py --still 6 15.2 24.2 33 46    # stills (times in seconds of the whole reel)
python main.py --scale 0.5                  # half-size quick preview
python -m pytest -q tests                   # tests
```

The full render takes about 50 minutes on 2 CPU cores at 1080×1920. The clock's iris and the collision
are the heaviest parts.

## 🧠 Structure

```
doomsday-multiverse/
├── main.py                 # render reel / scene / stills, encode, add the score
├── multiverse/
│   ├── film.py             # scene order, timing, joins
│   ├── terminal.py         # scene 1: glyph grid, ASCII sphere ray cast, CRT model
│   ├── worlds.py           # scene 2: camera, ejecta particles, shockwave, lightning, flare
│   ├── clock.py            # scene 3: SDF textures from fonts, countdown, bells, iris
│   ├── portal.py           # scene 4: the other worlds, zoom blur
│   ├── city.py             # scene 5: light sprites, glass fracture, falling shards, title
│   ├── audio.py, sfx.py    # synthesised score
│   ├── common.py           # kernel loader, ACES tone map, bloom, grain, vignette, chroma
│   └── c/
│       ├── noise.h         # gradient noise, fBm, ridged, cellular noise, vectors
│       ├── planets.c       # ray tracer for the two worlds
│       ├── clock.c         # SDF sphere tracer for the clock
│       ├── portal.c        # tunnel shader
│       └── city.c          # DDA city ray caster + skies
├── fonts/                  # DejaVu (free licence), Poppins (OFL) + licences
└── tests/
```

## 🙏 Credits

Fonts: **DejaVu** (DejaVu fonts licence) and **Poppins** (SIL Open Font License); licences in `fonts/`.
Everything else is original. Part of **Art of Code & Prompt**.
