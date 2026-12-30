"""Joins the five scenes into one 1080x1920 reel.

Transitions are built into the scenes themselves:
  terminal -> worlds : the CRT collapses to a dot, the dot becomes a star that flares in space
  worlds   -> clock  : the impact whites out; the clock appears out of the white light
  clock    -> portal : the dial opens like an iris and the camera flies through into the portal
  portal   -> city   : the far end of the portal swallows the screen in white; the street fades in
"""
import numpy as np

from .city import City
from .clock import Clock
from .common import H, W, seg
from .portal import Portal
from .terminal import Terminal
from .worlds import Worlds

ORDER = ("terminal", "worlds", "clock", "portal", "city")
DURS = {"terminal": Terminal.DUR, "worlds": Worlds.DUR, "clock": Clock.DUR, "portal": Portal.DUR, "city": City.DUR}
START = {}
_t = 0.0
for _k in ORDER:
    START[_k] = _t
    _t += DURS[_k]
TOTAL = _t


class Film:
    def __init__(self, w=W, h=H, only=None):
        self.w, self.h = w, h
        self.scenes = {}
        need = set(ORDER) if only is None else set(only)
        if "clock" in need:
            need.add("portal")
        if "portal" in need:
            self.scenes["portal"] = Portal(w, h)
        if "terminal" in need:
            self.scenes["terminal"] = Terminal(w, h)
        if "worlds" in need:
            self.scenes["worlds"] = Worlds(w, h)
        if "clock" in need:
            self.scenes["clock"] = Clock(w, h, portal=self.scenes["portal"].frame8)
        if "city" in need:
            self.scenes["city"] = City(w, h)

    @staticmethod
    def locate(t):
        for k in ORDER:
            if t < START[k] + DURS[k] or k == ORDER[-1]:
                return k, t - START[k]
        return ORDER[-1], t - START[ORDER[-1]]

    def frame(self, t):
        name, lt = self.locate(t)
        img = self.scenes[name].frame(lt)
        # clock -> portal: blend the last moments so the flight through the iris is seamless
        if name == "clock" and lt > Clock.DUR - 0.45:
            a = seg(lt, Clock.DUR - 0.45, Clock.DUR)
            p = self.scenes["portal"].frame(lt - Clock.DUR)
            img = (img.astype(np.float32) * (1 - a) + p.astype(np.float32) * a).astype(np.uint8)
        return img
