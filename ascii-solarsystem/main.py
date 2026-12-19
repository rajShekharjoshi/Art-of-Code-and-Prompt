"""ASCII Solar System - entry point.

  python main.py                                                     interactive window
  python main.py --export solar_reel.mp4 --size 1080x1920            render the Reel (one full tour)
"""
import argparse

from solar.camera import DURATION
from solar.config import Config
from solar.glyphs import THEMES


def main():
    ap = argparse.ArgumentParser(description="ASCII Solar System - ray-traced into coloured characters")
    ap.add_argument("--size", default="540x960", help="WIDTHxHEIGHT (default 540x960; 1080x1920 for Reels)")
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--theme", default="color", choices=list(THEMES), help="color, phosphor (green) or amber")
    ap.add_argument("--glow", type=float, default=0.55, help="soft glow round bright characters (0 = none)")
    ap.add_argument("--orbit-speed", type=float, default=1.0, help="how fast the planets go round")
    ap.add_argument("--time-scale", type=float, default=1.0, help="2 = the tour twice as fast")
    ap.add_argument("--no-hud", action="store_true", help="hide the title, labels and fact panels")
    ap.add_argument("--seed", type=int, default=7, help="different stars, asteroids and comet tail")
    ap.add_argument("--fullscreen", action="store_true")
    ap.add_argument("--export", metavar="FILE.mp4", help="render to video, no window")
    ap.add_argument("--seconds", type=float, default=None, help=f"export length (default: one tour, {DURATION:.1f} s)")
    a = ap.parse_args()
    w, h = (int(v) for v in a.size.lower().split("x"))
    cfg = Config(width=w, height=h, theme=a.theme, glow=a.glow, orbit_speed=a.orbit_speed,
                 time_scale=a.time_scale, hud=not a.no_hud, seed=a.seed, fullscreen=a.fullscreen)
    cfg.fps = a.fps or (30 if a.export else 60)
    from solar import app
    if a.export:
        app.export_video(cfg, a.export, a.seconds or DURATION / a.time_scale)
    else:
        app.run(cfg)


if __name__ == "__main__":
    main()
