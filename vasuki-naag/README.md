# 🐍 Vasuki Naag: King of the Serpents (Particle Formation Reel)

A **1080×1920 Instagram Reel** in which golden dust swirls through a dark temple and **gathers, grain by grain,
into Vasuki**: a pearl-white serpent king with **seven crowned cobra hoods**, gold inlay along every coil,
jewelled collars and amber eyes. When the last crown is set, the eyes open, **all seven hoods flare at once**,
sparks fly, the aureole behind him blazes, and he comes alive. His heads sway, forked tongues flick, and light
sweeps across the gold. The reel closes on the title **वासुकि · Vasuki, King of the Nagas**.

The serpent is a full **3D model made of ~2 million surface particles**, lit and rendered by a small C engine.
The whole film and its soundtrack are generated from code. No images, 3D assets or samples are used.

---

## ✨ What's inside

| Feature | Details |
|---|---|
| **Formation** | Particles fly from a swirling dust cloud along spiral paths, land glowing hot, then cool into scale and gold. Order: tail → coils → trunk → central hood → six side hoods → collars → crowns → eyes. |
| **Seven hoods** | Each neck is a swept tube whose cross-section widens into a curved cobra hood. Hoods start half-closed and flare open at the awakening. |
| **Realistic skin** | Overlapping diamond dorsal scales, ventral belly plates (the hood front), big head shields, lip scales, nostrils and brow ridges, all baked into each particle's normal and colour. |
| **Gold & jewels** | Gold filigree vines and spirals along the coils, gold hood borders, plate seams on the royal hood, jewelled collars with pendants, and leaf-spiked crowns set with rubies, emeralds and pearls. |
| **Lighting** | Warm key and cool rim light, wrap diffuse plus pearl sheen for the skin, a metal environment for the gold, ambient occlusion, soft self-shadows, and a light sweep across the body. |
| **Temple** | A ray-cast stone floor and wall with pillars, a niche, flickering lamps, a glowing aureole wheel, floor shadows and a **mirror reflection** of the serpent in the polished floor. |
| **Life** | Necks sway and nod, heads rear up when they wake, forked tongues flick out of each mouth, and the eyes glow. |
| **Soundtrack** | Synthesised tanpura drone, sparkle grains as particles land, a quickening heartbeat, boom + conch + serpent hiss at the awakening, a temple pad, bells, and soft hisses on the tongue flicks. |
| **Tests** | `pytest`: seven heads, unit normals, gold crowns, hood flare, even sampling, formation order, dust → serpent, tongues hidden between flicks, deterministic frames, audio level. |

---

## 🚀 Install

Needs **Python 3.9+**, **ffmpeg** and **gcc** (the renderer is a C file compiled on first run).

```bash
python -m pip install -r requirements.txt
```

* Linux / macOS: `gcc` from your package manager or Xcode tools.
* Windows: install **MinGW-w64** (or use WSL) so `gcc` is on your PATH.

## ▶️ Run

```bash
python main.py                              # full reel with sound -> out/vasuki_naag_reel.mp4
python main.py --still 14.7 20 24           # save stills at those seconds
python main.py --scale 0.5 --preview 10 16  # quick half-size preview of 10 s to 16 s
python main.py --silent                     # video only
python -m pytest -q tests                   # tests
```

A full render takes about 1 second per frame (2 CPU cores), so the 32-second reel takes about 17 minutes.

## 🎬 Timeline (32 s)

| Time | What happens |
|---|---|
| 0–2 s | Dark temple; glittering dust drifts in the lamp light. |
| 2–6 s | A golden stream lays down the tail and the coils on the floor. |
| 6–11 s | The trunk rises; the central hood forms, then the six side hoods in pairs. |
| 11–13.9 s | Collars and crowns are set, jewel by jewel; the eyes open. |
| 14.3 s | **Awakening**: all hoods flare, the heads rear up, sparks burst, conch and boom. |
| 15–26 s | Alive: swaying heads, tongue flicks, two light sweeps across the gold; the camera moves in. |
| 26.6–32 s | Pull back; title **वासुकि · Vasuki, King of the Nagas**. |

## 🧠 How it works

1. **`geometry.py`** builds every part as a parametric surface sampled evenly by arc length (spacing 1.5 units),
   so wide hoods and flat head tops have no gaps. Each particle stores position, normal, colour, material, landing
   time, flight time, neck group and bend weight.
2. **`patterns.py`** bakes scales, plates, shields and the gold inlay into normals and colours.
3. **`bake.py`** computes ambient occlusion (voxel density) and a soft key-light shadow map once.
4. **`surfel.c`** animates and lights every particle each frame, runs a depth pass, then blends Gaussian splats on
   the visible surface (smooth, anti-aliased skin), adds flying dust as light, and tone-maps over the background.
5. **`scene.py`** drives the camera, lights, hood flare, sway and tongues, ray-casts the temple, renders the floor
   reflection, and adds sparks, motes, bloom and the title.
6. **`audio.py`** writes the score timed to the same timeline.

```
vasuki-naag/
├── main.py
├── requirements.txt
├── vasuki/
│   ├── geometry.py   # body, hoods, heads, eyes, tongues, collars, crowns
│   ├── patterns.py   # scales, plates, shields, gold inlay
│   ├── bake.py       # ambient occlusion + shadows
│   ├── surfel.c      # C renderer (OpenMP)
│   ├── kernel.py     # compiles + calls surfel.c
│   ├── scene.py      # timeline, camera, temple, reflection, effects, title
│   ├── audio.py      # score
│   └── sfx.py        # synthesised instruments
├── fonts/            # Poppins (OFL) and DejaVu (free licence) + licences
└── tests/
```

## 🙏 Credits

* Fonts: **Poppins** © The Poppins Project Authors (SIL Open Font License), **DejaVu Serif** (DejaVu fonts licence).
  Licences are in `fonts/`.
* Vasuki's design is original: a procedural model in the spirit of traditional depictions of the many-hooded
  serpent king.

Part of **Art of Code & Prompt**.
