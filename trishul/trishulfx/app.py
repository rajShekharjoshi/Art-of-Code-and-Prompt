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


HELP = ["SPACE pause   ENTER replay   L lightning strike",
        "T theme   N new seed   arrows turn / skip",
        "R record   S screenshot   H hud   F fullscreen   ESC quit"]


def run(cfg):
    import pygame

    pygame.init()
    flags = pygame.SCALED | pygame.RESIZABLE | (pygame.FULLSCREEN if cfg.fullscreen else 0)
    screen = pygame.display.set_mode((cfg.width, cfg.height), flags)
    pygame.display.set_caption("Trishul - Chitrakatha FX")
    font = pygame.font.SysFont("consolas,dejavusansmono,monospace", 14)
    clock = pygame.time.Clock()
    scene = Scene(cfg)
    theme_i = THEME_ORDER.index(cfg.theme)
    recorder, paused, fps_s = None, False, float(cfg.fps)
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
                    scene.replay()
                elif k == pygame.K_n:
                    scene.new_seed()
                elif k == pygame.K_l:
                    scene.strike()
                elif k == pygame.K_t:
                    theme_i = (theme_i + 1) % len(THEME_ORDER)
                    cfg.theme = THEME_ORDER[theme_i]
                    scene.renderer.set_theme(cfg.theme)
                elif k == pygame.K_RIGHT and pygame.key.get_mods() & pygame.KMOD_SHIFT:
                    scene.seek(2.0)
                elif k == pygame.K_h:
                    cfg.hud = not cfg.hud
                elif k == pygame.K_f:
                    pygame.display.toggle_fullscreen()
                elif k == pygame.K_s and scene.renderer.last is not None:
                    shot = pygame.surfarray.make_surface(np.ascontiguousarray(scene.renderer.last).swapaxes(0, 1))
                    path = f"screenshots/trishul_{stamp()}.png"
                    pygame.image.save(shot, path)
                    print("saved", path)
                elif k == pygame.K_r:
                    if recorder:
                        recorder.close()
                        print("saved", recorder.path)
                        recorder = None
                    else:
                        try:
                            recorder = Recorder(f"recordings/trishul_{stamp()}.mp4", cfg.width, cfg.height, cfg.fps)
                        except Exception as ex:
                            print("recording unavailable:", ex)

        keys = pygame.key.get_pressed()
        turn = (keys[pygame.K_RIGHT] and not pygame.key.get_mods() & pygame.KMOD_SHIFT) - keys[pygame.K_LEFT]
        scene.look += turn * 1.5 * dt
        if not paused:
            scene.step(dt)

        frame = scene.render()
        pygame.surfarray.blit_array(screen, np.ascontiguousarray(frame).swapaxes(0, 1))
        if recorder:
            recorder.write(frame)
        fps_s += (clock.get_fps() - fps_s) * 0.1
        if cfg.hud:
            lines = [f"t {scene.t:5.1f}s   fps {fps_s:4.0f}   dots {scene.dots:,}   theme {cfg.theme}"
                     + ("   REC" if recorder else "") + ("   PAUSED" if paused else "")] + HELP
            for i, s in enumerate(lines):
                screen.blit(font.render(s, True, (170, 190, 230)), (10, 8 + 17 * i))
        pygame.display.flip()

    if recorder:
        recorder.close()
    pygame.quit()
