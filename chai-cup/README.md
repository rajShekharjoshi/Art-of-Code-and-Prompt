# Chai ☕

**18,000 words for tea, in 92 languages, build a porcelain cup, pour the tea and let it steam.**

A 32-second 1080×1920 reel made entirely from code: no 3D software, no stock footage, no AI images.

| time | what happens |
|---|---|
| 0–1 s | चाय, Çay, 茶, Tea, Чай, Thé… drift through a warm dark room |
| 1–3 s | the saucer settles from the centre out, its gilded edge last |
| 3–7 s | the cup builds from the foot to the rim, then the handle |
| 7.2–11.4 s | tea pours in from above as a falling column of words; the level rises and swirls |
| 11–15 s | steam curls up in six wavering wisps |
| 15.4–20.4 s | the camera dips over the cup and looks down into the swirling tea |
| 20.9–26.4 s | every word splits into its family: **cha** (orange, 52 languages, came mostly over land) and **te** (blue, 39 languages, came mostly by sea) |
| 26.8–32 s | *"Two words for it. One cup for everyone."* |

## The cha / te fact

Almost every language's word for tea comes from one of two Chinese pronunciations of 茶. *Cha*, from Mandarin and Cantonese, mostly travelled over land along the Silk Road: chai, çay, chá, чай, shai. *Te*, from Min Chinese spoken around the port of Xiamen, was carried by sea by Dutch traders: tea, thé, té, Tee. Portuguese *chá* is the well-known exception: it arrived by sea through Macau but still says cha. Burmese *lahpet* comes from neither root. Each word's family is listed in `chai/words.py`.

## How it works

- **The cup** (`chai/model.py`) is a surface of revolution (a tulip-shaped bowl, a foot ring and a rounded lip), with a gilded rim, an ear-shaped handle swept as a tube, and a saucer with a shallow well and a raised edge. Words run around the cup like painted bands.
- **The tea** is animated. The pour is a falling column of words that loops while the tea flows and drains when it stops. The surface rises and swirls faster near the centre. The steam is six irregular wisps whose words flow upward and loop.
- **Rendering**: an OpenMP C affine word-sprite drawer (`chai/c/sprites.c`) with a mip-mapped atlas in 23 scripts, a soft body of untexted points with a rim light, a steam haze layer, bloom and a filmic tone curve.
- **Sound** (`chai/audio.py`) is all synthesised: soft rain at the window, a warm pad and a slow plucked melody, a porcelain clink, a pour whose gurgle rises in pitch as the cup fills, a steam hiss, and two chimes for cha and te.

## Run it

```bash
pip install -r requirements.txt     # also needs ffmpeg and gcc on your PATH
python main.py                      # -> out/chai_cup_reel.mp4
python main.py --scale 0.5          # half-size preview
python main.py --still 10 18 23     # stills at those seconds
python main.py --silent             # no soundtrack
python -m pytest -q tests           # 6 tests
```

## Credits

Fonts: Noto (SIL Open Font License), Poppins (OFL), DejaVu (free licence). The licence files are in `fonts/`.
