"""Mayura: a peacock made of tens of thousands of characters.

  python main.py --export mayura.mp4          render the Reel (1080 x 1920, 20 s)
  python main.py --still 10                    save one frame (the fan open) as a PNG
"""
import argparse
import time

from mayura.config import Config
from mayura.film import Film


def main():
    ap = argparse.ArgumentParser(description="Mayura: a peacock made of characters")
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--export", metavar="FILE.mp4")
    ap.add_argument("--still", type=float, metavar="SECONDS", help="save the frame at this time as mayura_still.png")
    a = ap.parse_args()
    w, h = (int(v) for v in a.size.lower().split("x"))
    film = Film(Config(width=w, height=h, fps=a.fps))
    if a.still is not None:
        from PIL import Image
        Image.fromarray(film.render(a.still)).save("mayura_still.png"); print("saved mayura_still.png")
    if a.export:
        from mayura.recorder import Recorder
        rec, t0 = Recorder(a.export, w, h, a.fps), time.time()
        try:
            for f in range(int(film.duration * a.fps)):
                rec.write(film.render(f / a.fps))
                if f % a.fps == 0:
                    print(f"\r  rendering {f / a.fps:4.1f}s / {film.duration:.0f}s", end="", flush=True)
        finally:
            rec.close()
        print(f"\r  done in {time.time() - t0:.0f}s -> {a.export}          ")


if __name__ == "__main__":
    main()
