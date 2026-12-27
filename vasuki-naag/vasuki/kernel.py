"""Builds surfel.c with gcc on first use and calls it through ctypes."""
import ctypes as C
import hashlib
import os
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SRC = HERE / "surfel.c"
F = C.c_float


class Params(C.Structure):
    _fields_ = [("W", C.c_int), ("H", C.c_int), ("n", C.c_int), ("ng", C.c_int), ("stride", C.c_int), ("mirror", C.c_int),
                ("cam", F * 12), ("f", F), ("cx", F), ("cy", F), ("t", F),
                ("L1", F * 3), ("C1", F * 3), ("L2", F * 3), ("C2", F * 3), ("A_top", F * 3), ("A_bot", F * 3),
                ("sweep_x", F), ("sweep_w", F), ("sweep_amp", F),
                ("hot_tau", F), ("dust_frac", F), ("dust_swirl", F), ("dust_gain", F), ("fly_gain", F),
                ("rad_scale", F), ("exposure", F), ("depth_eps", F), ("gather", F)]


_lib = None


def lib():
    global _lib
    if _lib is not None:
        return _lib
    code = SRC.read_bytes()
    tag = hashlib.sha1(code).hexdigest()[:10]
    cache = Path(os.environ.get("VASUKI_CACHE", Path.home() / ".cache" / "vasuki"))
    cache.mkdir(parents=True, exist_ok=True)
    so = cache / f"surfel_{tag}{'.dll' if os.name == 'nt' else '.so'}"
    if not so.exists():
        cmd = ["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", str(SRC), "-o", str(so), "-lm"]
        try:
            subprocess.run(cmd, check=True, capture_output=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            cmd.remove("-fopenmp")
            cmd.remove("-march=native")
            subprocess.run(cmd, check=True)
    L = C.CDLL(str(so))
    vp = C.c_void_p
    L.animate.argtypes = [C.POINTER(Params)] + [vp] * 15
    L.splat.argtypes = [C.POINTER(Params)] + [vp] * 7
    _lib = L
    return L


def ptr(a):
    return a.ctypes.data_as(C.c_void_p) if a is not None else None


def vec(v):
    return (F * len(v))(*[float(x) for x in v])
