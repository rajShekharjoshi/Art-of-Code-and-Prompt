"""Samudra Manthan - the Churning of the Ocean, in coloured ASCII.

  python main.py                                            interactive window
  python main.py --export samudra_manthan.mp4               render the Reel (1080 x 1920, ~47 s)
  python main.py --export manthan_green.mp4 --theme phosphor
"""
import argparse

from manthan.config import Config
from manthan.glyphs import THEMES


def main():
    ap = argparse.ArgumentParser(description="Samudra Manthan in coloured ASCII characters")
    ap.add_argument("--size", default="1080x1920", help="WIDTHxHEIGHT (default 1080x1920 = 135 x 137 characters)")
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--theme", default="color", choices=list(THEMES), help="color, phosphor (green) or amber")
    ap.add_argument("--glow", type=float, default=0.55)
    ap.add_argument("--fullscreen", action="store_true")
    ap.add_argument("--export", metavar="FILE.mp4", help="render to video, no window")
    ap.add_argument("--seconds", type=float, default=None, help="export length (default: the whole film)")
    a = ap.parse_args()
    w, h = (int(v) for v in a.size.lower().split("x"))
    cfg = Config(width=w, height=h, theme=a.theme, glow=a.glow, fullscreen=a.fullscreen)
    cfg.fps = a.fps or (30 if a.export else 60)
    from manthan import app
    if a.export:
        app.export_video(cfg, a.export, a.seconds)
    else:
        app.run(cfg)


if __name__ == "__main__":
    main()
