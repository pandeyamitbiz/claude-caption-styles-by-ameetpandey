"""ameetcaps caption styles, batch 2: modern high-motion styles. Original designs and code for
ameetbuilds (ameetpandey.com, instagram.com/ameetbuilds). Same contract as styles.py.
"""
from __future__ import annotations
import math

import cv2
import numpy as np

from .core import (BRAND, blank, clamp, ease_out_back, ease_out_cubic, ease_in_out, font, hex_rgb, lerp,
                   over, over_center, soften, text_rgba, transform, with_shadow)
from .styles import REGISTRY, cached, entry, glyph_box, is_up, layout, opt, style
from .words import active, shown

WHITE = (255, 255, 255)


def _word_plates(line, up, role, sz, u, key_col, stroke=0, act_col=None):
    """Normal and highlighted plates per word (key words take key_col)."""
    pad = int(8 * u); out, hot = [], []
    for w in line["words"]:
        s = shown(w["w"], up)
        c = key_col if w.get("key") else WHITE
        out.append(text_rgba(s, role, sz, c, stroke, BRAND["ink"], pad))
        hot.append(text_rgba(s, role, sz, act_col or key_col, stroke, BRAND["ink"], pad))
    return out, hot, pad


def _blur(p, r):
    """Blur an RGBA plate keeping colours clean (premultiplied), padded so nothing clips."""
    if r < 0.5: return p
    q = int(r * 2.5) + 1
    p = cv2.copyMakeBorder(p, q, q, q, q, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0)).astype(np.float32)
    a = p[..., 3:4] / 255.0; rgb = p[..., :3] * a
    rgb = cv2.GaussianBlur(rgb, (0, 0), r); a = cv2.GaussianBlur(a[..., 0], (0, 0), r)[..., None]
    out = np.concatenate([rgb / np.maximum(a, 1e-4), a * 255], axis=2)
    return np.clip(out, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- 8. wave-pop
@style("wave-pop", "Letters spring up one after another in a wave as each word is said; the spoken word glows volt",
       "color (active hex), pos, size", max_words=3, max_chars=18)
def wave_pop(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(96 * u * opt(o, "size", 1.0))
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["wave-pop"])
    stroke = max(2, int(5 * u)); pad = int(8 * u)

    def make():
        txt = [shown(w["w"], up) for w in line["words"]]
        whole = [text_rgba(s, "display", sz, WHITE, stroke, BRAND["ink"], pad) for s in txt]
        pos, cw, ch = layout(whole, 0.82 * W, int(20 * u), int(sz * 1.12))
        f = font("display", sz); letters = []
        for s in txt:
            l0 = f.getbbox(s, stroke_width=stroke)[0]; row = []
            for j, c in enumerate(s):
                x = f.getlength(s[:j]) - l0
                row.append((x, c))
            letters.append(row)
        m = int(60 * u)
        return txt, pos, (cw + 2 * m, ch + 2 * m), letters, m

    txt, pos, (cw, ch), letters, m = cached(ctx, ("wp", line["i"]), make)
    plate = blank(cw, ch); k = active(line, t)
    for i, w in enumerate(line["words"]):
        dt = t - w["s"]
        if dt < 0: continue
        col = acc if (i == k or w.get("key")) else WHITE
        for j, (x, c) in enumerate(letters[i]):
            if c == " ": continue
            lt = dt - j * 0.028; e = ease_out_back(lt / 0.22, 2.4)
            if lt <= 0: continue
            g = text_rgba(c, "display", sz, col, stroke, BRAND["ink"], pad)
            over(plate, g, m + pos[i][0] + x, m + pos[i][1] + (1 - e) * 46 * u, clamp(lt / 0.08))
    ein, eout = entry(t, line, 0.05, 0.10)
    return over_center(img, plate, W / 2, opt(o, "pos", 0.70) * H, eout)


# ---------------------------------------------------------------- 9. mask-rise
@style("mask-rise", "Clean bold words rise up from behind an invisible line as you say them, then lift away together",
       "color (key hex), pos, size", max_words=4, max_chars=22, upper=False)
def mask_rise(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(84 * u * opt(o, "size", 1.0))
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["mask-rise"])

    def make():
        plates, _, pad = _word_plates(line, up, "bold", sz, u, acc)
        pos, cw, ch = layout(plates, 0.82 * W, int(14 * u), int(sz * 1.25))
        sp = [with_shadow(p, u, 0.45, 8, 4) for p in plates]
        return sp, pos, cw, ch, (sp[0].shape[1] - plates[0].shape[1]) // 2

    plates, pos, cw, ch, sp = cached(ctx, ("mr", line["i"]), make)
    m = int(40 * u); plate = blank(cw + 2 * m, ch + 2 * m)
    out_k = 1 - clamp((line["e"] - t) / 0.16)  # 0 -> 1 while leaving
    for i, w in enumerate(line["words"]):
        dt = t - w["s"]
        if dt < 0: continue
        p = plates[i]; h = p.shape[0]
        off = (1 - ease_out_cubic(dt / 0.2)) * h - ease_in_out(out_k) * h
        win = blank(p.shape[1], h); over(win, p, 0, off)  # the window is the mask
        over(plate, win, m + pos[i][0] - sp, m + pos[i][1] - sp)
    # thin accent rule draws in under the line
    ein, _ = entry(t, line, 0.25)
    rw = int((cw * 0.5) * ease_out_cubic(ein) * (1 - out_k)); ry = plate.shape[0] - m + int(6 * u)
    if rw > 2:
        plate[ry:ry + max(2, int(5 * u)), plate.shape[1] // 2 - rw // 2: plate.shape[1] // 2 + rw // 2] = acc + (255,)
    return over_center(img, plate, W / 2, opt(o, "pos", 0.70) * H)


# ---------------------------------------------------------------- 10. focus-pull
@style("focus-pull", "The whole line waits soft and blurred; each word snaps into sharp focus as you say it",
       "color (key hex), pos, size", max_words=4, max_chars=22)
def focus_pull(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(88 * u * opt(o, "size", 1.0))
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["focus-pull"])
    LV = 5

    def make():
        plates, _, pad = _word_plates(line, up, "display", sz, u, acc)
        plates = [with_shadow(p, u, 0.5, 8, 5) for p in plates]
        pos, cw, ch = layout(plates, 0.82 * W, int(4 * u), int(sz * 1.15))
        levels = [[_blur(p, 14 * u * (lv / (LV - 1)) ** 1.3) for lv in range(LV)] for p in plates]
        return plates, levels, pos, cw, ch

    plates, levels, pos, cw, ch = cached(ctx, ("fp", line["i"]), make)
    m = int(80 * u); plate = blank(cw + 2 * m, ch + 2 * m)
    for i, w in enumerate(line["words"]):
        k = ease_out_cubic((t - w["s"]) / 0.22) if t >= w["s"] else 0.0
        lv = int(round((1 - k) * (LV - 1))); q = levels[i][lv]
        q = transform(q, lerp(1.18, 1.0, k))
        cx = m + pos[i][0] + plates[i].shape[1] / 2; cy = m + pos[i][1] + plates[i].shape[0] / 2
        over_center(plate, q, cx, cy, lerp(0.38, 1.0, k))
    ein, eout = entry(t, line, 0.14)
    return over_center(img, plate, W / 2, opt(o, "pos", 0.70) * H, ein * eout)


# ---------------------------------------------------------------- 11. slice-swap
@style("slice-swap", "Each line arrives cut in two, top and bottom halves sliding in from opposite sides; the spoken word goes volt",
       "color (active hex), pos, size", max_words=3, max_chars=18)
def slice_swap(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(98 * u * opt(o, "size", 1.0))
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["slice-swap"])
    stroke = max(2, int(5 * u))

    def make():
        norm, hot, pad = _word_plates(line, up, "display", sz, u, WHITE, stroke, acc)
        pos, cw, ch = layout(norm, 0.84 * W, int(18 * u), int(sz * 1.1))
        txt = [shown(w["w"], up) for w in line["words"]]
        gt = min(glyph_box(s, "display", sz, pad, stroke)[0] for s in txt)
        gb = max(glyph_box(s, "display", sz, pad, stroke)[1] for s in txt)
        return norm, hot, pos, cw, ch, (gt + gb) // 2

    norm, hot, pos, cw, ch, mid = cached(ctx, ("sw", line["i"]), make)
    plate = blank(cw, ch); k = active(line, t)
    for i, p in enumerate(norm):
        over(plate, hot[i] if i == k else p, pos[i][0], pos[i][1])
    ein, eout = entry(t, line, 0.22, 0.16)
    a = 1 - ease_out_cubic(ein); b = 1 - eout
    shift = (a + ease_in_out(b)) * W * 0.6
    cut = mid if len(set(y for _, y in pos)) == 1 else ch // 2
    top, bot = plate[:cut], plate[cut:]
    cx, cy = W / 2, opt(o, "pos", 0.70) * H
    x0 = cx - cw / 2; y0 = cy - ch / 2
    al = 1 - max(a, b) * 0.6
    over(img, top, x0 + shift, y0, al)
    over(img, bot, x0 - shift, y0 + cut, al)
    return img


# ---------------------------------------------------------------- 12. gradient-flow
def _gradient(w, h, t, cols):
    x = (np.arange(w, dtype=np.float32) / max(1, w) * 1.2 - t * 0.9) % 1.0
    seg = x * len(cols); i0 = seg.astype(int) % len(cols); i1 = (i0 + 1) % len(cols); f = (seg - seg.astype(int))[:, None]
    c = np.array(cols, np.float32)
    row = c[i0] * (1 - f) + c[i1] * f
    return np.broadcast_to(row[None], (h, w, 3))


@style("gradient-flow", "Words punch in one by one; the spoken word fills with a moving volt-orange-pink gradient",
       "pos, size", max_words=3, max_chars=18)
def gradient_flow(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(100 * u * opt(o, "size", 1.0))
    up = is_up(o, REGISTRY["gradient-flow"]); cols = [BRAND["volt"], (255, 120, 40), (255, 60, 150)]

    def make():
        norm, hot, pad = _word_plates(line, up, "display", sz, u, WHITE, 0, WHITE)
        norm = [with_shadow(p, u, 0.55, 9, 6) for p in norm]
        sh = int((norm[0].shape[0] - hot[0].shape[0]) // 2)
        pos, cw, ch = layout(norm, 0.84 * W, int(-6 * u), int(sz * 1.05))
        return norm, hot, pos, cw, ch, sh

    norm, hot, pos, cw, ch, sh = cached(ctx, ("gf", line["i"]), make)
    m = int(50 * u); plate = blank(cw + 2 * m, ch + 2 * m); k = active(line, t)
    for i, w in enumerate(line["words"]):
        dt = t - w["s"]
        if dt < 0: continue
        p = norm[i]
        if i == k:
            g = hot[i].copy(); g[..., :3] = _gradient(g.shape[1], g.shape[0], t, cols).astype(np.uint8)
            p = p.copy(); over(p, g, sh, sh)
        s = lerp(1.35, 1.0, ease_out_back(dt / 0.16, 2.0)) if dt < 0.3 else 1.0
        q = transform(p, s)
        over_center(plate, q, m + pos[i][0] + p.shape[1] / 2, m + pos[i][1] + p.shape[0] / 2, clamp(dt / 0.06))
    _, eout = entry(t, line, 0.01, 0.10)
    return over_center(img, plate, W / 2, opt(o, "pos", 0.70) * H, eout)


# ---------------------------------------------------------------- 13. depth-zoom
@style("depth-zoom", "Each line flies in from deep in the frame and leaves by rushing past the camera; spoken word in volt",
       "color (active hex), pos, size", max_words=3, max_chars=18)
def depth_zoom(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(94 * u * opt(o, "size", 1.0))
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["depth-zoom"])
    stroke = max(2, int(5 * u))

    def make():
        norm, hot, pad = _word_plates(line, up, "display", sz, u, WHITE, stroke, acc)
        pos, cw, ch = layout(norm, 0.84 * W, int(18 * u), int(sz * 1.1))
        return norm, hot, pos, cw, ch

    norm, hot, pos, cw, ch = cached(ctx, ("dz", line["i"]), make)
    m = int(20 * u); plate = blank(cw + 2 * m, ch + 2 * m); k = active(line, t)
    for i, p in enumerate(norm):
        over(plate, hot[i] if i == k else p, m + pos[i][0], m + pos[i][1])
    ein, eout = entry(t, line, 0.24, 0.16)
    a = ease_out_cubic(ein); b = 1 - eout
    s = lerp(0.25, 1.0, a) * lerp(1.0, 2.4, b * b)
    blur = (1 - a) * 6 * u + b * 10 * u
    q = transform(_blur(plate, blur) if blur > 0.6 else plate, s)
    return over_center(img, q, W / 2, opt(o, "pos", 0.70) * H - (1 - a) * 60 * u, min(a * 1.4, 1) * eout)


# ---------------------------------------------------------------- 14. glitch-in
@style("glitch-in", "Each word glitches in with an RGB split and slice jitter, then locks clean; key words in volt",
       "color (key hex), pos, size", max_words=3, max_chars=18)
def glitch_in(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(96 * u * opt(o, "size", 1.0))
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["glitch-in"])

    def make():
        norm, _, pad = _word_plates(line, up, "display", sz, u, acc, max(2, int(4 * u)))
        pos, cw, ch = layout(norm, 0.84 * W, int(18 * u), int(sz * 1.1))
        return norm, pos, cw, ch

    norm, pos, cw, ch = cached(ctx, ("gl", line["i"]), make)
    m = int(40 * u); plate = blank(cw + 2 * m, ch + 2 * m)
    rng = np.random.default_rng(int(t * 1000) + line["i"])
    for i, w in enumerate(line["words"]):
        dt = t - w["s"]
        if dt < 0: continue
        p = norm[i]; x, y = m + pos[i][0], m + pos[i][1]
        g = 1 - clamp(dt / 0.22)
        if g <= 0:
            over(plate, p, x, y); continue
        d = int(14 * u * g) + 1
        r = p.copy(); r[..., :3] = (255, 40, 80); c = p.copy(); c[..., :3] = (40, 220, 255)
        over(plate, r, x - d, y, 0.8 * g); over(plate, c, x + d, y, 0.8 * g)
        q = p.copy()
        for _ in range(3):
            y0 = int(rng.integers(0, q.shape[0] - 4)); hh = int(rng.integers(3, max(4, q.shape[0] // 4)))
            q[y0:y0 + hh] = np.roll(q[y0:y0 + hh], int(rng.integers(-1, 2) * 24 * u * g), axis=1)
        over(plate, q, x + rng.normal() * 4 * u * g, y, clamp(dt / 0.04))
    _, eout = entry(t, line, 0.01, 0.10)
    return over_center(img, plate, W / 2, opt(o, "pos", 0.70) * H, eout)
