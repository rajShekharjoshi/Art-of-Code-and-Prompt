"""Interactive window + offline video export."""
import os
import time
from datetime import datetime

import numpy as np

from .film import Film
from .glyphs import THEMES
from .recorder import Recorder


def export_video(cfg, path, seconds=None):
    film = Film(cfg)
    seconds = seconds or film.duration
    rec = Recorder(path, cfg.width, cfg.height, cfg.fps)
    frames, t0 = int(seconds * cfg.fps), time.time()
    try:
        for f in range(frames):
            rec.write(film.render(f / cfg.fps))
            if f % cfg.fps == 0:
                print(f"\r  rendering {f / cfg.fps:5.1f}s / {seconds:.1f}s", end="", flush=True)
    finally:
        rec.close()
    print(f"\r  done in {time.time() - t0:.1f}s -> {path}            ")


def run(cfg):
    import pygame

    pygame.init()
    flags = pygame.SCALED | pygame.RESIZABLE | (pygame.FULLSCREEN if cfg.fullscreen else 0)
    screen = pygame.display.set_mode((cfg.width, cfg.height), flags)
    pygame.display.set_caption("ASCII Chess - The Immortal Game (Anderssen vs Kieseritzky, 1851)")
    clock = pygame.time.Clock()
    film = Film(cfg)
    themes = list(THEMES)
    t, paused, recorder = 0.0, False, None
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
                    t = 0.0
                elif k == pygame.K_RIGHT:
                    t = min(film.duration, t + 3.0)
                elif k == pygame.K_LEFT:
                    t = max(0.0, t - 3.0)
                elif k == pygame.K_t:
                    cfg.theme = themes[(themes.index(cfg.theme) + 1) % len(themes)]
                elif k == pygame.K_f:
                    pygame.display.toggle_fullscreen()
                elif k == pygame.K_s:
                    path = f"screenshots/chess_{stamp()}.png"
                    pygame.image.save(screen, path); print("saved", path)
                elif k == pygame.K_r:
                    if recorder:
                        recorder.close(); print("saved", recorder.path); recorder = None
                    else:
                        try:
                            recorder = Recorder(f"recordings/chess_{stamp()}.mp4", cfg.width, cfg.height, cfg.fps)
                        except Exception as ex:
                            print("recording unavailable:", ex)
        if not paused:
            t = (t + dt) % film.duration
        frame = film.render(t)
        pygame.surfarray.blit_array(screen, np.ascontiguousarray(frame).swapaxes(0, 1))
        if recorder:
            recorder.write(frame)
        pygame.display.flip()
    if recorder:
        recorder.close()
    pygame.quit()
