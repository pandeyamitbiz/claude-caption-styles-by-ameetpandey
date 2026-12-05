"""Person matte and head position, so captions can sit behind the speaker.
Original code for ameetbuilds (ameetpandey.com). Uses a MODNet ONNX model through OpenCV DNN:
AMEETCAPS_MATTE (path), caption-styles/models/modnet.onnx, the ameetfx models folder, or the
Edits AI copy in %APPDATA%/Edits AI/cutout/modnet.onnx. Without a model, styles fall back to
drawing in front of the speaker.
"""
from __future__ import annotations
import os

import cv2
import numpy as np

_HERE = os.path.dirname(os.path.realpath(__file__))
_net = None


def model_path():
    for p in [os.environ.get("AMEETCAPS_MATTE", ""), os.environ.get("AMEETFX_MATTE", ""),
              os.path.join(_HERE, "..", "models", "modnet.onnx"),
              os.path.join(_HERE, "..", "..", "video_effects", "models", "modnet.onnx"),
              os.path.expandvars(r"%APPDATA%\Edits AI\cutout\modnet.onnx")]:
        if p and os.path.exists(p): return p
    return None


def _raw(img):
    global _net
    if _net is None:
        p = model_path()
        if not p: return None
        _net = cv2.dnn.readNetFromONNX(p)
    H, W = img.shape[:2]
    iw, ih = (288, 512) if H >= W else (512, 288)
    blob = cv2.dnn.blobFromImage(img, 1 / 127.5, (iw, ih), (127.5, 127.5, 127.5), swapRB=False)
    _net.setInput(blob)
    m = cv2.resize(_net.forward()[0, 0], (W, H), interpolation=cv2.INTER_LINEAR)
    return np.clip(m, 0, 1).astype(np.float32)


def matte(img, t, ctx):
    """Smoothed matte (HxW float 0..1, 1 = person) of this frame, computed once per frame."""
    st = ctx["state"]
    if st.get("_mt") == t: return st["_m"]
    m = _raw(img)
    if m is not None:
        m = np.clip((m - 0.15) / 0.7, 0, 1)
        prev = st.get("_m")
        if prev is not None and prev.shape == m.shape and 0 < t - st.get("_mt", -9) < 0.1:
            m = m * 0.65 + prev * 0.35  # calm frame-to-frame flicker
    st["_mt"], st["_m"] = t, m
    return m


def head(img, t, ctx):
    """(cx, top, width) of the head in pixels, from the matte; centre-top guess without one."""
    st = ctx["state"]; H, W = img.shape[:2]
    m = matte(img, t, ctx)
    guess = (W / 2, H * 0.22, W * 0.22)
    if m is None: return st.get("_head", guess)
    rows = np.where(m.max(1) > 0.5)[0]
    if len(rows) == 0: return st.get("_head", guess)
    top = rows[0]; band = m[top:top + int(H * 0.10)] > 0.5
    xs = np.where(band.any(0))[0]
    new = (float(xs.mean()), float(top), float(xs[-1] - xs[0])) if len(xs) else guess
    old = st.get("_head")
    st["_head"] = new if old is None else tuple(o * 0.8 + n * 0.2 for o, n in zip(old, new))
    return st["_head"]


def restore(drawn, orig, m):
    """Put the speaker back over whatever was drawn behind them."""
    if m is None: return drawn
    a = m[..., None]
    return (drawn.astype(np.float32) * (1 - a) + orig.astype(np.float32) * a).astype(np.uint8)
