"""Shadow & Blade - entry point.

  python main.py                                            interactive window
  python main.py --export reel.mp4 --seconds 20 --size 1080x1920 --fps 30
"""
import argparse

from inkblade.config import Config


def parse():
    ap = argparse.ArgumentParser(description="Shadow & Blade - ink stipple swordsman")
    ap.add_argument("--size", default="540x960", help="WIDTHxHEIGHT, even numbers (default 540x960)")
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--seed", type=int, default=11, help="different seed = different leaves and mist")
    ap.add_argument("--quote", default=None, help="text of the quote, '|' for line breaks ('' = no quote)")
    ap.add_argument("--font", default="", help="path to a .ttf font for the quote")
    ap.add_argument("--leaves", type=int, default=70)
    ap.add_argument("--fog", type=float, default=1.0, help="fog strength (0 = none)")
    ap.add_argument("--loop", action="store_true", help="replay the performance forever")
    ap.add_argument("--fullscreen", action="store_true")
    ap.add_argument("--export", metavar="FILE.mp4", help="render to video, no window")
    ap.add_argument("--seconds", type=float, default=20.0, help="export length")
    return ap.parse_args()


def main():
    a = parse()
    w, h = (int(v) for v in a.size.lower().split("x"))
    cfg = Config(width=w, height=h, seed=a.seed, leaves=a.leaves, fog=a.fog, loop=a.loop,
                 fullscreen=a.fullscreen, font=a.font)
    if a.quote is not None:
        cfg.quote = a.quote
    cfg.fps = a.fps or 30
    from inkblade import app
    if a.export:
        app.export_video(cfg, a.export, a.seconds)
    else:
        app.run(cfg)


if __name__ == "__main__":
    main()
