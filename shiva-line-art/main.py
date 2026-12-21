"""Shiva line art: detailed line drawing of an image, animated as pen strokes blooming from the third eye.

  python main.py --export shiva_line_art.mp4             render the Reel (1080 x 1920)
  python main.py --image other.png --export out.mp4      use another image of your own
  python main.py --stills                                save the line art as PNG images (white paper + gold on dark)
"""
import argparse
import time

import numpy as np

from lineart.config import Config


def main():
    ap = argparse.ArgumentParser(description="Detailed animated line art from an image")
    ap.add_argument("--image", default="shiva.png")
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--export", metavar="FILE.mp4")
    ap.add_argument("--stills", action="store_true")
    a = ap.parse_args()
    w, h = (int(v) for v in a.size.lower().split("x"))
    cfg = Config(width=w, height=h, fps=a.fps)
    from lineart.film import Film
    film = Film(cfg, a.image)
    if a.stills:
        from PIL import Image
        paper = (255 - film.ink * 255).astype(np.uint8)
        Image.fromarray(paper).save("line_art_paper.png")
        Image.fromarray(film.render(film.t_done + 0.4)).save("line_art_gold.png")
        Image.fromarray(film.render(film.duration - 1.5)).save("line_art_colour.png")
        print("saved line_art_paper.png, line_art_gold.png, line_art_colour.png")
    if a.export:
        from lineart.recorder import Recorder
        rec, t0 = Recorder(a.export, w, h, a.fps), time.time()
        try:
            for f in range(int(film.duration * a.fps)):
                rec.write(film.render(f / a.fps))
                if f % a.fps == 0:
                    print(f"\r  rendering {f / a.fps:4.1f}s / {film.duration:.1f}s", end="", flush=True)
        finally:
            rec.close()
        print(f"\r  done in {time.time() - t0:.1f}s -> {a.export}          ")


if __name__ == "__main__":
    main()
