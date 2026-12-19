from dataclasses import dataclass


@dataclass
class Config:
    width: int = 540
    height: int = 960
    cell_w: int = 9               # one character cell, in pixels (at 1080 wide: 120 columns)
    cell_h: int = 16
    fps: int = 60
    fullscreen: bool = False
    theme: str = "color"          # color | phosphor | amber
    glow: float = 0.55            # soft glow added round bright characters (0 = none)
    seed: int = 7
    time_scale: float = 1.0
    orbit_speed: float = 1.0      # how fast the planets go round
    hud: bool = True              # the title, labels and fact panel drawn in characters
