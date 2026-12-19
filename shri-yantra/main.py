"""Shri Yantra - entry point.

  python main.py                                                     interactive window
  python main.py --export shri_yantra.mp4 --size 1080x1920           render the Reel (26 s)
"""
import argparse

from yantra.config import Config
from yantra.palette import THEMES


def main():
    ap = argparse.ArgumentParser(description="Shri Yantra - drawn in evenly spaced dots of light")
    ap.add_argument("--size", default="540x960", help="WIDTHxHEIGHT (default 540x960; 1080x1920 for Reels)")
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--theme", default="aurora", choices=list(THEMES))
    ap.add_argument("--glow", type=float, default=0.6, help="soft glow round the lines (0 = none)")
    ap.add_argument("--time-scale", type=float, default=1.0, help="2 = everything twice as fast")
    ap.add_argument("--no-title", action="store_true", help="hide श्री यन्त्र / SHRI YANTRA")
    ap.add_argument("--fullscreen", action="store_true")
    ap.add_argument("--export", metavar="FILE.mp4", help="render to video, no window")
    ap.add_argument("--seconds", type=float, default=26.0, help="export length")
    a = ap.parse_args()
    w, h = (int(v) for v in a.size.lower().split("x"))
    cfg = Config(width=w, height=h, theme=a.theme, glow=a.glow, time_scale=a.time_scale,
                 title=not a.no_title, fullscreen=a.fullscreen)
    cfg.fps = a.fps or (30 if a.export else 60)
    from yantra import app
    if a.export:
        app.export_video(cfg, a.export, a.seconds)
    else:
        app.run(cfg)


if __name__ == "__main__":
    main()
