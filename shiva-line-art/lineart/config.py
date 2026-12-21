from dataclasses import dataclass


@dataclass
class Config:
    width: int = 1080
    height: int = 1920
    fps: int = 30
