# Heart of Thanks ❤️

**20,000 thank-yous in 111 languages build an anatomical human heart, and then it starts beating.**

A 32-second 1080×1920 reel made entirely from code: no 3D software, no stock footage, no AI images.

| time | what happens |
|---|---|
| 0–1 s | thank-yous in every script drift through the dark |
| 1–4.5 s | the ventricles build from the apex up |
| 3.5–6.5 s | the atria and auricles form |
| 5–8 s | the aortic arch and its three branches, the pulmonary arteries, the venae cavae and the pulmonary veins grow out |
| 7.6–9 s | the coronary arteries trace themselves in gold, and the monitor shows a flat line |
| 9.3 s | **the first heartbeat**: a flash, and the trace jumps |
| 9.3–14.6 s | it beats at 68 bpm; an electrical wave runs from the atria down to the apex and back up the walls with every beat |
| 14.6–19.8 s | the camera dives to the left anterior descending artery, close enough to read the muscle |
| 19.8–32 s | the heart keeps beating: *"Gratitude is the one language every heart already speaks."* |

## How it works

- **Anatomy** (`heart/model.py`): the chambers are ellipsoids joined as one union surface (left and right ventricles, both atria and the auricles). The great vessels are tubes swept along spline centre lines with rotation-minimising frames. The coronary arteries are traced over the surface by marching outward from the heart's centre.
- **Words**: every surface sample can carry a word. On the ventricles the text runs in a spiral, like real muscle fibres. On the vessels it runs along the tube, and on the coronaries it follows the artery. Text is projected through the camera's Jacobian and is never mirrored or upside down.
- **The beat** is a deformation field. The atria squeeze first, then the ventricles contract toward their long axis and shorten toward the apex while the aorta and pulmonary trunk swell. The electrical wave is drawn from an activation map: it starts at the sinoatrial node, then runs from the apex to the base.
- **The monitor** draws a PQRST trace synchronised with the deformation.
- **Rendering**: an OpenMP C affine word-sprite drawer (`heart/c/sprites.c`) with a mip-mapped atlas in 24 scripts, a dense soft body of untexted points with a rim light, a focus plane for the close-up, bloom and a filmic tone curve.
- **Sound** (`heart/audio.py`) is all synthesised: a pad, a build shimmer, the monitor's flat tone, then a lub-dub and a monitor blip for every beat, plus whooshes and a closing chord.

## Run it

```bash
pip install -r requirements.txt     # also needs ffmpeg and gcc on your PATH
python main.py                      # -> out/heart_of_thanks_reel.mp4
python main.py --scale 0.5          # half-size preview
python main.py --still 9.4 17 27    # stills at those seconds
python main.py --silent             # no soundtrack
python -m pytest -q tests           # 6 tests
```

## Credits

Fonts: Noto (SIL Open Font License), Poppins (OFL), DejaVu (free licence). The licence files are in `fonts/`.
