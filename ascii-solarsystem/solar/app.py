"""Interactive window + offline video export."""
import os
import time
from datetime import datetime

import numpy as np

from .camera import DURATION
from .glyphs import THEMES
from .recorder import Recorder
from .scene import Scene


def export_video(cfg, path, seconds):
    """Headless, deterministic render -> MP4 (no window needed)."""
    scene = Scene(cfg)
    rec = Recorder(path, scene.cols * scene.cw, scene.rows * scene.ch, cfg.fps)
    dt, frames, t0 = 1.0 / cfg.fps, int(seconds * cfg.fps), time.time()
    try:
        for f in range(frames):
            rec.write(scene.render())
            scene.step(dt)
            if f % cfg.fps == 0:
                print(f"\r  rendering {f / cfg.fps:5.1f}s / {seconds:.1f}s", end="", flush=True)
    finally:
        rec.close()
    print(f"\r  done in {time.time() - t0:.1f}s -> {path}            ")


def run(cfg):
    import pygame

    pygame.init()
    scene = Scene(cfg)
    W, H = scene.cols * scene.cw, scene.rows * scene.ch
    flags = pygame.SCALED | pygame.RESIZABLE | (pygame.FULLSCREEN if cfg.fullscreen else 0)
    screen = pygame.display.set_mode((W, H), flags)
    pygame.display.set_caption("ASCII Solar System")
    clock = pygame.time.Clock()
    themes = list(THEMES)
    paused, recorder = False, None
    os.makedirs("screenshots", exist_ok=True)
    os.makedirs("recordings", exist_ok=True)
    stamp = lambda: datetime.now().strftime("%Y%m%d_%H%M%S")
    running = True
    while running:
        dt = min(clock.tick(cfg.fps) / 1000.0, 1 / 20)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                k = ev.key
                if k == pygame.K_ESCAPE:
                    running = False
                elif k == pygame.K_SPACE:
                    paused = not paused
                elif k == pygame.K_RETURN:
                    scene.t = 0.0
                elif k == pygame.K_RIGHT:
                    scene.t = (scene.t + 3.0) % DURATION
                elif k == pygame.K_LEFT:
                    scene.t = (scene.t - 3.0) % DURATION
                elif k == pygame.K_t:
                    cfg.theme = themes[(themes.index(cfg.theme) + 1) % len(themes)]
                elif k == pygame.K_h:
                    cfg.hud = not cfg.hud
                elif k == pygame.K_f:
                    pygame.display.toggle_fullscreen()
                elif k == pygame.K_s:
                    path = f"screenshots/solar_{stamp()}.png"
                    pygame.image.save(screen, path)
                    print("saved", path)
                elif k == pygame.K_r:
                    if recorder:
                        recorder.close(); print("saved", recorder.path); recorder = None
                    else:
                        try:
                            recorder = Recorder(f"recordings/solar_{stamp()}.mp4", W, H, cfg.fps)
                        except Exception as ex:
                            print("recording unavailable:", ex)
        if not paused:
            scene.step(dt)
        frame = scene.render()
        pygame.surfarray.blit_array(screen, np.ascontiguousarray(frame).swapaxes(0, 1))
        if recorder:
            recorder.write(frame)
        pygame.display.flip()
    if recorder:
        recorder.close()
    pygame.quit()
