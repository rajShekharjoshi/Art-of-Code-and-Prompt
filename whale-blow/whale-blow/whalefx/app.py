"""Interactive window + offline video export."""
import os
import time
from datetime import datetime

import numpy as np

from .palette import THEME_ORDER
from .recorder import Recorder
from .scene import Scene


def export_video(cfg, path, seconds):
    """Headless, deterministic render -> MP4 (no window needed)."""
    scene = Scene(cfg)
    rec = Recorder(path, cfg.width, cfg.height, cfg.fps)
    dt, frames, t0 = 1.0 / cfg.fps, int(seconds * cfg.fps), time.time()
    try:
        for f in range(frames):
            scene.step(dt)
            rec.write(scene.render())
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
    pygame.display.set_caption("Whale - pointillism ocean")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 20)
    scene = Scene(cfg)
    theme_i = THEME_ORDER.index(cfg.theme)
    recorder, paused = None, False
    os.makedirs("recordings", exist_ok=True)
    os.makedirs("screenshots", exist_ok=True)
    stamp = lambda: datetime.now().strftime("%Y%m%d_%H%M%S")

    running = True
    while running:
        clock.tick(cfg.fps)
        dt = 1.0 / cfg.fps
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                scene.splash()
            elif e.type == pygame.KEYDOWN:
                k = e.key
                if k in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif k == pygame.K_SPACE:
                    scene.replay()
                elif k == pygame.K_l:
                    cfg.loop = not cfg.loop
                elif k == pygame.K_p:
                    paused = not paused
                elif k in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    cfg.speed = min(4.0, cfg.speed * 1.25)
                elif k in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    cfg.speed = max(0.25, cfg.speed * 0.8)
                elif k == pygame.K_t:
                    theme_i = (theme_i + 1) % len(THEME_ORDER)
                    cfg.theme = THEME_ORDER[theme_i]
                    scene.R.set_theme(cfg.theme)
                    scene.back.__init__(scene.R, cfg, scene.rng)
                elif k == pygame.K_b:
                    cfg.bloom = not cfg.bloom
                elif k == pygame.K_h:
                    cfg.hud = not cfg.hud
                elif k == pygame.K_f:
                    pygame.display.toggle_fullscreen()
                elif k == pygame.K_s and scene.R.last is not None:
                    shot = pygame.surfarray.make_surface(np.ascontiguousarray(scene.R.last).swapaxes(0, 1))
                    path = f"screenshots/whale_{stamp()}.png"
                    pygame.image.save(shot, path)
                    print("saved", path)
                elif k == pygame.K_r:
                    if recorder:
                        recorder.close()
                        print("saved", recorder.path)
                        recorder = None
                    else:
                        try:
                            recorder = Recorder(f"recordings/whale_{stamp()}.mp4", cfg.width, cfg.height, cfg.fps)
                        except Exception as ex:
                            print("recording unavailable:", ex)
        if not paused:
            scene.step(dt)
        frame = scene.render()
        pygame.surfarray.blit_array(screen, np.ascontiguousarray(frame).swapaxes(0, 1))
        if recorder:
            recorder.write(frame)
        if cfg.hud:
            tag = "  [REC]" if recorder else ""
            lines = [f"WHALE{tag}   t {scene.clock:5.1f}s   {scene.dots:,} dots   {cfg.theme}   "
                     f"x{cfg.speed:.2f}   {clock.get_fps():3.0f} fps" + ("   loop" if cfg.loop else ""),
                     "CLICK splash   SPACE replay   L loop   +/- speed   T theme   B glow   P pause   S shot   R rec   H hud   Q quit"]
            for i, line in enumerate(lines):
                screen.blit(font.render(line, True, (140, 200, 255)), (10, 8 + 18 * i))
        pygame.display.flip()

    if recorder:
        recorder.close()
    pygame.quit()
