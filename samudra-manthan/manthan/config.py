from dataclasses import dataclass


@dataclass
class Config:
    width: int = 1080
    height: int = 1920
    fps: int = 30
    fullscreen: bool = False
    theme: str = "color"          # color | phosphor | amber
    glow: float = 0.55
    seed: int = 7
