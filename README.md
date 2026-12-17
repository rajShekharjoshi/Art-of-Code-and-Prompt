# Art of Code & Prompt

A collection of **generative coding** and **creative coding** artworks built with Python.

## Projects

| Project | Art Form & Description | Tools | Status |
| :--- | :--- | :--- | :--- |
| [**`sudarshan-chakra/`**](./sudarshan-chakra) | **Pointillism (Stipple) Animation.** A fire-only colour palette (`saffron`, `gold`, `ember`, `solar`) Sudarshan Chakra rendered from ~30,000 dots per frame. Floating dust spirals in along a polar path to form a 10-part wheel (core, hub, inner rings, lotus petals, spokes + jewels, beaded ring, rim, 32 extruded saw-tooth blades, flame aura, and a counter-rotating halo), followed by spin physics, rising embers, tangential grinder sparks, bloom glow, and a climax flare. | Python 3.9+, NumPy, pygame-ce, imageio-ffmpeg (H.264 MP4) | Live |

## Repository Structure

```text
Art-of-Code-and-Prompt/
├── sudarshan-chakra/     # Pointillism Sudarshan Chakra engine (Chitrakatha FX)
└── README.md             # Repository overview & usage guide
```

## How to Use Projects in This Repository

### 1. Clone the Repository
```bash
git clone https://github.com/rajShekharjoshi/Art-of-Code-and-Prompt.git
cd Art-of-Code-and-Prompt
```

### 2. Run `sudarshan-chakra`

Navigate into the project folder:
```bash
cd sudarshan-chakra
```

#### Required Packages
Requires **Python 3.9+**. Install the dependencies with:
```bash
python -m pip install numpy pygame-ce imageio-ffmpeg
```
*(Optional, for running tests: `python -m pip install pytest` and `python -m pytest tests`.)*

#### Commands
* **Interactive Window:**
  ```bash
  python main.py
  ```
* **Export MP4 Video (no window):**
  ```bash
  python main.py --export reel.mp4 --seconds 20 --size 1080x1920 --fps 30
  ```
* **Loop Reel with Custom Theme:**
  ```bash
  python main.py --export reel_loop.mp4 --seconds 35 --size 1080x1920 --fps 30 --loop --theme gold
  ```

#### Common CLI Options
`--size 1080x1920` (even width/height) · `--fps 30` · `--seconds 20` · `--seed 7` · `--theme saffron|gold|ember|solar` · `--time-scale 1.5` · `--density 1.0` · `--spokes 16` · `--teeth 32` · `--max-spin 2.4` · `--loop` · `--no-bloom` · `--fullscreen`

#### Interactive Controls
* **Left Click:** Flare + spark burst
* **Right-Drag:** Tilt the chakra in 3D
* **SPACE:** Reform from the start · **N:** New chakra (next seed) · **L:** Toggle loop mode
* **← / →:** Scrub timeline ±2 s · **+ / -:** Adjust formation speed
* **T:** Change theme · **A:** Auto orbit · **B:** Toggle glow · **P:** Pause · **H:** Toggle HUD
* **S:** Screenshot → `screenshots/` · **R:** Start/stop recording → `recordings/` · **F:** Fullscreen · **ESC / Q:** Quit

## Connect

Follow **Art of Code & Prompt** on Instagram for renders and generative coding drops.