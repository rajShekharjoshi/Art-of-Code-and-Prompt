"""Vasuki, King of the Nagas: a particle formation reel (1080x1920).

    python main.py                      # render the reel -> out/vasuki_naag_reel.mp4
    python main.py --still 20 24        # save stills
    python main.py --scale 0.5 --preview 10 16   # quick low-res preview clip
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

from vasuki.scene import Reel, Timeline


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=float, nargs="*")
    ap.add_argument("--preview", type=float, nargs=2)
    ap.add_argument("--scale", type=float, default=1.0, help="resolution factor (1.0 = 1080x1920)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--out", default="out/vasuki_naag_reel.mp4")
    ap.add_argument("--silent", action="store_true")
    ap.add_argument("--crf", type=int, default=16)
    a = ap.parse_args()
    W, H = int(round(1080 * a.scale / 2) * 2), int(round(1920 * a.scale / 2) * 2)
    t0 = time.time()
    reel = Reel(W=W, H=H, spacing=1.5 / min(a.scale, 1.0), fps=a.fps)
    print(f"setup {time.time() - t0:.1f}s")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.still is not None:
        for t in a.still:
            t1 = time.time()
            img = reel.frame(t)
            p = out.parent / f"still_{t:05.2f}.png"
            Image.fromarray(img).save(p)
            print(f"{p}  {time.time() - t1:.2f}s")
        return
    a0, a1 = a.preview if a.preview else (0.0, Timeline.DUR)
    n = int(round((a1 - a0) * a.fps))
    video = out.with_suffix(".video.mp4") if not a.silent else out
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(a.fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf),
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t1 = time.time()
    for i in range(n):
        t = a0 + i / a.fps
        ff.stdin.write(reel.frame(t).tobytes())
        if i % 30 == 0:
            el = time.time() - t1
            print(f"frame {i}/{n}  t={t:.1f}s  {el / (i + 1):.2f}s/frame", flush=True)
    ff.stdin.close()
    ff.wait()
    if not a.silent:
        from vasuki.audio import score
        wav = out.with_suffix(".wav")
        score(wav, a0, a1, flicks=reel.flicks)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(wav), "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
        video.unlink()
        wav.unlink()
    print(f"done {out}  {time.time() - t0:.0f}s")


if __name__ == "__main__":
    sys.exit(main())
