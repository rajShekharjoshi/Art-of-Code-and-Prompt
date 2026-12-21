# 🔱 Shiva Line Art: Mahadev appears from his third eye

Turns a picture into a **detailed ink line drawing** and animates it as hundreds of pen strokes that **bloom outward
from the third eye**. At the end, the painting's colours glow in beneath the gold lines, with the title
**HAR HAR MAHADEV**. Instagram Reel, 1080 × 1920, about 18 seconds, loops cleanly.

## How it works
1. **Upscale and enhance** the image (Lanczos, CLAHE contrast, bilateral smoothing).
2. **XDoG** (eXtended Difference of Gaussians), the classic "ink drawing" filter, turns edges into soft ink lines.
   Specks are removed.
3. **Strokes:** every line is thinned to its centre and walked into pen strokes (941 for this image).
4. **Animation:** each stroke starts when the "bloom" from the third eye reaches it, and is drawn from its end
   nearest the eye. The pen reveals the real ink line underneath, so every detail and line weight is kept.
5. **Finale:** the original colours fade in under the lines, the title appears, then a fade for the loop.

## Run it
```bash
pip install numpy opencv-python pillow scikit-image cairocffi imageio-ffmpeg
python main.py --export shiva_line_art.mp4          # the Reel
python main.py --stills                             # line_art_paper.png (black on white), _gold.png, _colour.png
python main.py --image your_picture.png --export my_reel.mp4    # any image of your own
```
Works best on images with a clear subject; higher-resolution sources give finer lines.

## Structure
```
lineart/extract.py   upscale, XDoG, skeleton tracing into strokes
lineart/ink.py       detailed ink drawing + its strokes
lineart/film.py      third-eye bloom animation, glow, colour reveal, titles
main.py              export / stills
tests/               ink and strokes found, drawing starts at the third eye, loop ends dark
```
