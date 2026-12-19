from dataclasses import dataclass


@dataclass
class Config:
    width: int = 540
    height: int = 960
    fps: int = 60
    fullscreen: bool = False
    theme: str = "aurora"      # aurora | ocean | lotus | emerald
    glow: float = 0.6          # soft glow round the lines (0 = none)
    time_scale: float = 1.0
    title: bool = True         # श्री यन्त्र / SHRI YANTRA at the top once it is complete
