# Jasmine 🌼

**22,000 words for jasmine, in 74 languages, grow a jasmine bush from the ground and open its flowers.**

A 33-second 1080×1920 reel made entirely from code: no 3D software, no stock footage, no AI images.

| time | what happens |
|---|---|
| 0–1.5 s | words fall through a moonlit night and settle into a mound of soil |
| 1.5–9 s | stems rise from the ground, branch, and grow leaves in opposite pairs; long pink-tinged buds form at every tip |
| 9–14 s | about two thirds of the buds open into white star flowers, each with a small flash of light and a golden centre |
| 14–19.6 s | the camera dives into one flower, where every petal is readable: चमेली, மல்லிகை, മുല്ല, 茉莉花, Gelsomino, Yasemin, ياسمين… |
| 19.6–26.5 s | the bush sways in the breeze while fragrance rises as glowing motes |
| 26.5–33 s | *"Every language gives it a different name. Its fragrance needs no translation."* |

## How it works

- **The plant** (`jasmine/plant.py`) is a procedural 3D model: Bezier stems that grow from the soil and branch, ovate leaves in decussate pairs that unfold and droop, and flowers in clusters of two or three. Each flower is a corolla tube with five to seven petals that open from a twisted bud to a star shape and curl back slightly at the tips.
- **Every word has an anchor** on a stem, leaf, petal, tube, flower centre or the soil, plus a build time. Words fly in from the night sky and land on their anchors as the plant grows. Their text runs along the surface (along stems, along leaf veins, along each petal), is projected through the camera's Jacobian so it foreshortens like real lettering, and is turned so it is never mirrored or upside down.
- **Rendering**: an OpenMP C drawer for affine word sprites (`jasmine/c/sprites.c`) with a mip-mapped atlas in 21 scripts, plus a dense soft "body" of 110,000 untexted points under the leaves and petals, bloom, a filmic tone curve, moonlight and stars.
- **Glow-ups**: landing flashes, a burst of light as each flower opens, a focus plane and thinning inside the flower so the words read clearly, rising fragrance motes, and wind sway.
- **Sound** (`jasmine/audio.py`) is all synthesised: a night pad with crickets, climbing plucks while the plant grows, a chime for every flower that opens, whooshes for the dive, a breeze, and a closing chord.

## Run it

```bash
pip install -r requirements.txt     # also needs ffmpeg and gcc on your PATH
python main.py                      # -> out/jasmine_bloom_reel.mp4
python main.py --scale 0.5          # half-size preview
python main.py --still 6 16 28      # stills at those seconds
python main.py --silent             # no soundtrack
python -m pytest -q tests           # 7 tests
```

## Credits

Fonts: Noto (SIL Open Font License), Poppins (OFL), DejaVu (free licence). The licence files are in `fonts/`.
