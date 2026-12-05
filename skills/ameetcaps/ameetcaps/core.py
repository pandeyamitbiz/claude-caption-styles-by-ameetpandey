"""ameetcaps core: frame I/O through ffmpeg, easing, fonts, text plates and compositing.
Original code for ameetbuilds (ameetpandey.com, instagram.com/ameetbuilds).
Needs: ffmpeg on PATH, numpy, opencv-python, pillow.
"""
from __future__ import annotations
import json
import math
import os
import subprocess
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- tools
def _find_ffmpeg():
    """ffmpeg on PATH, else the static build from the imageio-ffmpeg pip package (cloud sandboxes)."""
    import shutil
    exe = shutil.which("ffmpeg")
    if exe: return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("ffmpeg not found. Install it, or: pip install imageio-ffmpeg")


FFMPEG = _find_ffmpeg()

# ---------------------------------------------------------------- brand
BRAND = {
    "ink": (14, 14, 16),
    "paper": (246, 243, 236),
    "volt": (255, 212, 0),       # signature yellow
    "blue": (47, 107, 255),      # blueprint blue
    "red": (240, 64, 52),
    "handle": "@ameetbuilds",
    "site": "ameetpandey.com",
}


def hex_rgb(s, default):
    if not s: return default
    s = s.lstrip("#")
    if len(s) != 6: return default
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease_out_cubic(x):
    x = clamp(x); return 1 - (1 - x) ** 3


def ease_in_out(x):
    x = clamp(x); return x * x * (3 - 2 * x)


def ease_out_back(x, s=1.7):
    x = clamp(x) - 1; return 1 + x * x * ((s + 1) * x + s)


def lerp(a, b, k):
    return a + (b - a) * k


# ---------------------------------------------------------------- fonts
FONT_DIRS = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts"), os.path.expandvars(r"%WINDIR%\Fonts"),
             "/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/truetype/liberation", "/usr/share/fonts/TTF",
             "/usr/share/fonts", "/Library/Fonts", "/System/Library/Fonts/Supplemental"]
FONT_ROLES = {  # role -> candidates (first found wins). Drop OFL fonts in caption-styles/fonts to override.
    "display": ["Anton-Regular.ttf", "seguibl.ttf", "impact.ttf", "DejaVuSans-Bold.ttf"],
    "bold": ["Inter-Variable.ttf@Bold", "segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"],
    "body": ["Inter-Variable.ttf@Regular", "segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"],
    "mono": ["JetBrainsMono-Variable.ttf@Bold", "consolab.ttf", "cour.ttf", "DejaVuSansMono-Bold.ttf"],
    "serif": ["PlayfairDisplay-Italic-Variable.ttf@Bold Italic", "georgiaz.ttf", "georgiai.ttf", "DejaVuSerif-BoldItalic.ttf"],
}  # "file@Instance" picks a named instance of a variable font. Bundled fonts are OFL (see fonts/).


@lru_cache(maxsize=64)
def font(role: str, size: int) -> ImageFont.FreeTypeFont:
    for entry in FONT_ROLES.get(role, [role]):
        name, _, inst = entry.partition("@")
        for d in FONT_DIRS:
            p = os.path.join(d, name)
            if os.path.exists(p):
                f = ImageFont.truetype(p, max(6, size))
                if inst:
                    try: f.set_variation_by_name(inst)
                    except (OSError, ValueError): pass
                return f
    return ImageFont.load_default()


@lru_cache(maxsize=1024)
def text_rgba(text: str, role: str, size: int, color=(255, 255, 255), stroke=0,
              stroke_color=(0, 0, 0), pad=6) -> np.ndarray:
    """Text on a transparent RGBA plate. Height is the font's full line box, so words in a row
    share one baseline."""
    f = font(role, size)
    asc, desc = f.getmetrics()
    l, _, r, _ = f.getbbox(text or " ", stroke_width=stroke)
    w, h = r - l + pad * 2, asc + desc + pad * 2 + stroke * 2
    im = Image.new("RGBA", (max(1, w), max(1, h)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - l, pad + stroke), text, font=f, fill=tuple(color) + (255,),
                            stroke_width=stroke, stroke_fill=tuple(stroke_color) + (255,))
    return np.array(im)


def text_w(text, role, size, stroke=0):
    l, _, r, _ = font(role, size).getbbox(text or " ", stroke_width=stroke)
    return r - l


def ink_box(text, role, size):
    """(top, bottom) of the inked glyphs inside a text_rgba plate with pad=0, stroke=0."""
    _, t, _, b = font(role, size).getbbox(text or " ")
    return t, b


# ---------------------------------------------------------------- plates and compositing
def blank(w, h):
    return np.zeros((max(1, int(h)), max(1, int(w)), 4), np.uint8)


def draw_on(rgba: np.ndarray):
    im = Image.fromarray(rgba, "RGBA"); return im, ImageDraw.Draw(im)


def over(dst: np.ndarray, src: np.ndarray, x: int, y: int, alpha: float = 1.0):
    """Alpha-composite RGBA `src` onto RGB or RGBA `dst` at top-left (x, y), in place."""
    x, y = int(round(x)), int(round(y))
    H, W = dst.shape[:2]; h, w = src.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1 or alpha <= 0: return dst
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:4].astype(np.float32) / 255.0 * alpha
    roi = dst[y0:y1, x0:x1, :3].astype(np.float32)
    sc = s[..., :3].astype(np.float32)
    if dst.shape[2] == 4:  # proper "over" onto a transparent plate (no dark fringes)
        da = dst[y0:y1, x0:x1, 3:4].astype(np.float32) / 255.0
        oa = a + da * (1 - a)
        dst[y0:y1, x0:x1, :3] = np.clip((sc * a + roi * da * (1 - a)) / np.maximum(oa, 1e-6), 0, 255).astype(np.uint8)
        dst[y0:y1, x0:x1, 3:4] = (oa * 255).astype(np.uint8)
    else:
        dst[y0:y1, x0:x1, :3] = (roi * (1 - a) + sc * a).astype(np.uint8)
    return dst


def over_center(dst, src, cx, cy, alpha=1.0):
    h, w = src.shape[:2]
    return over(dst, src, cx - w / 2, cy - h / 2, alpha)


def transform(src: np.ndarray, scale=1.0, angle=0.0) -> np.ndarray:
    """Scale and rotate an RGBA plate around its centre (canvas grows to fit)."""
    if scale <= 0.01: return blank(1, 1)
    h, w = src.shape[:2]
    if abs(scale - 1.0) > 1e-3:
        src = cv2.resize(src, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_LINEAR)
    if angle:
        h, w = src.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        c, s = abs(M[0, 0]), abs(M[0, 1])
        nw, nh = int(h * s + w * c) + 2, int(h * c + w * s) + 2
        M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
        src = cv2.warpAffine(src, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    return src


def tint(src: np.ndarray, color) -> np.ndarray:
    out = src.copy(); out[..., :3] = color; return out


def fade(src: np.ndarray, k: float) -> np.ndarray:
    out = src.copy(); out[..., 3] = (out[..., 3].astype(np.float32) * clamp(k)).astype(np.uint8); return out


def soften(src: np.ndarray, radius: int, color=None, strength=1.0) -> np.ndarray:
    """Blurred copy of a plate (for glows and shadows), padded so the blur is not clipped."""
    r = max(1, int(radius)); p = r * 2
    out = cv2.copyMakeBorder(src, p, p, p, p, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
    if color is not None: out[..., :3] = color
    a = cv2.GaussianBlur(out[..., 3].astype(np.float32), (0, 0), r) * strength
    out[..., 3] = np.clip(a, 0, 255).astype(np.uint8)
    return out


def with_shadow(src: np.ndarray, u: float, opacity=0.55, blur=10, dy=6) -> np.ndarray:
    """Plate plus a soft drop shadow under it (returned plate is larger)."""
    sh = soften(src, blur * u, (0, 0, 0), opacity)
    p = (sh.shape[0] - src.shape[0]) // 2
    oy = int(dy * u)
    out = blank(sh.shape[1], sh.shape[0] + oy)
    over(out, sh, 0, oy)
    over(out, src, p, p)
    return out


# ---------------------------------------------------------------- video
def probe(path):
    """(width, height, fps, duration). ffprobe when present (handles phone rotation), else OpenCV."""
    import shutil
    if not shutil.which("ffprobe"):
        cap = cv2.VideoCapture(path)
        W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0; n = cap.get(cv2.CAP_PROP_FRAME_COUNT); cap.release()
        if not W: raise SystemExit(f"cannot read video: {path}")
        return W, H, fps, (n / fps if n > 0 else 0.0)
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:stream_side_data=rotation:format=duration",
                          "-of", "json", path], capture_output=True, text=True, check=True).stdout
    j = json.loads(out); s = j["streams"][0]; n, d = s["r_frame_rate"].split("/")
    w, h = int(s["width"]), int(s["height"])
    rot = 0
    for sd in s.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    if abs(rot) in (90, 270): w, h = h, w
    return w, h, float(n) / float(d), float(j["format"]["duration"])


def render(src, dst, draw, width=None, t0=0.0, t1=None, fps=None, crf=18, log=print, extra=None):
    """Decode src, call draw(img, t, ctx) on every frame, encode dst with the source audio.
    `extra(img, t, ctx)` runs after the captions (preview labels)."""
    W0, H0, fps0, dur = probe(src)
    fps = fps or fps0
    W = width or W0; W -= W % 2; H = int(round(H0 * W / W0)); H -= H % 2
    t1 = dur if t1 is None else min(t1, dur)
    n = int((t1 - t0) * fps)
    dec = subprocess.Popen([FFMPEG, "-v", "error", "-ss", f"{t0}", "-t", f"{t1 - t0}", "-i", src,
                            "-vf", f"scale={W}:{H},fps={fps}", "-frames:v", str(n), "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", f"{fps}", "-i", "-", "-ss", f"{t0}", "-t", f"{t1 - t0}",
                            "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "medium",
                            "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-shortest", "-movflags", "+faststart", dst], stdin=subprocess.PIPE)
    ctx = {"W": W, "H": H, "u": W / 1080, "fps": fps, "state": {}}
    for i in range(n):
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        img = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
        t = t0 + i / fps
        img = draw(img, t, ctx)
        if extra: img = extra(img, t, ctx)
        enc.stdin.write(np.ascontiguousarray(img, np.uint8).tobytes())
        if log and i % int(fps * 2) == 0: log(f"  {t:5.1f}s / {t1:.1f}s")
    enc.stdin.close(); enc.wait(); dec.stdout.close(); dec.wait()
    return dst
