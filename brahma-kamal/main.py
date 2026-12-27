"""Brahma Kamal: the midnight bloom, drawn with tens of thousands of characters in 3D.

  python main.py --export brahma_kamal.mp4     render the Reel (1080 x 1920, 22 s)
  python main.py --still 12.5                   save the frame at full bloom as brahma_kamal_still.png
"""
import argparse
import time

from kamal.config import Config
from kamal.film import Film


def main():
    ap = argparse.ArgumentParser(description="Brahma Kamal in glowing characters")
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--export", metavar="FILE.mp4")
    ap.add_argument("--still", type=float, metavar="SECONDS")
    a = ap.parse_args()
    w, h = (int(v) for v in a.size.lower().split("x"))
    film = Film(Config(width=w, height=h, fps=a.fps))
    if a.still is not None:
        from PIL import Image
        Image.fromarray(film.render(a.still)).save("brahma_kamal_still.png"); print("saved brahma_kamal_still.png")
    if a.export:
        from pathlib import Path
        Path(a.export).parent.mkdir(parents=True, exist_ok=True)
        from kamal.recorder import Recorder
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
