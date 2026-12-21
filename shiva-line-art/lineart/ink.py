"""Detailed ink drawing from a picture, plus the pen strokes that will reveal it."""
import cv2
import numpy as np
from skimage.measure import label, regionprops
from skimage.morphology import skeletonize

from .extract import load, merge, trace


def ink_drawing(rgb, sigma=1.8, p=36, phi=14, k=1.6, min_area=60):
    """Soft ink (0 = paper, 1 = full ink) with specks removed."""
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    L = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8)).apply(lab[..., 0])
    g = cv2.bilateralFilter(L.astype(np.float32) / 255, 7, 0.06, 5)
    a, b = cv2.GaussianBlur(g, (0, 0), sigma), cv2.GaussianBlur(g, (0, 0), sigma * k)
    d = (1 + p) * a - p * b
    paper = np.where(d >= 0, 1.0, 1 + np.tanh(phi * d))
    ink = np.clip(1 - paper, 0, 1)
    solid = ink > 0.5
    lab_ = label(solid, connectivity=2)
    keep = np.zeros_like(solid)
    for r in regionprops(lab_):
        if r.area >= min_area:
            keep[lab_ == r.label] = True
    keep = cv2.dilate(keep.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    return (ink * keep).astype(np.float32), keep


def strokes_for(keep):
    """Pen strokes along the middle of every kept line."""
    return merge(trace(keep, min_len=6))


def make(path, height=1500):
    rgb = load(path, height)
    ink, keep = ink_drawing(rgb)
    return rgb, ink, strokes_for(keep)
