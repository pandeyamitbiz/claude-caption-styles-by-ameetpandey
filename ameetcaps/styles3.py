"""ameetcaps caption styles, batch 3: glass, depth and wall styles (several sit behind the speaker).
Original designs and code for ameetbuilds (ameetpandey.com, instagram.com/ameetbuilds).
"""
from __future__ import annotations
import math

import cv2
import numpy as np

from .core import (BRAND, blank, clamp, draw_on, ease_in_out, ease_out_back, ease_out_cubic, font, hex_rgb,
                   lerp, over, over_center, soften, text_rgba, text_w, transform, with_shadow)
from .person import head, matte, restore
from .styles import REGISTRY, cached, entry, glyph_box, is_up, layout, opt, rrect, style
from .styles2 import _blur
from .words import active, shown

WHITE = (255, 255, 255)
WARM = (255, 206, 140)


def _key_index(line):
    for i, w in enumerate(line["words"]):
        if w.get("key"): return i
    return len(line["words"]) - 1


def _ease_bounce(x):
    x = clamp(x); n, d = 7.5625, 2.75
    if x < 1 / d: return n * x * x
    if x < 2 / d: x -= 1.5 / d; return n * x * x + 0.75
    if x < 2.5 / d: x -= 2.25 / d; return n * x * x + 0.9375
    x -= 2.625 / d; return n * x * x + 0.984375


def _chars_on_path(dst, pts, text_plates, start, spacing, alpha=1.0, scale_fn=None):
    """Lay glyph plates along a polyline `pts` (Nx2), starting `start` px along it."""
    seg = np.diff(pts, axis=0); L = np.hypot(seg[:, 0], seg[:, 1]); cum = np.concatenate([[0], np.cumsum(L)])
    s = start
    for p in text_plates:
        w = p.shape[1] * 0.78
        mid = s + w / 2
        if mid > cum[-1]: break
        if mid >= 0:
            j = int(np.clip(np.searchsorted(cum, mid) - 1, 0, len(L) - 1))
            f = (mid - cum[j]) / max(L[j], 1e-6); x, y = pts[j] + seg[j] * f
            ang = -math.degrees(math.atan2(seg[j][1], seg[j][0]))
            k = scale_fn(x, y) if scale_fn else 1.0
            over_center(dst, transform(p, k, ang), x, y, alpha)
        s += w + spacing
    return s


# ---------------------------------------------------------------- 15. glass-chip
def _icon(kind, size, col):
    ic = blank(size, size); im, d = draw_on(ic); s = size; lw = max(2, s // 12)
    if kind == 0:  # toggle switch
        rrect(d, [s * .05, s * .28, s * .95, s * .72], s * .22, fill=col + (255,))
        d.ellipse([s * .52, s * .32, s * .88, s * .68], fill=(255, 255, 255, 255))
    elif kind == 1:  # play button
        d.ellipse([0, 0, s - 1, s - 1], fill=col + (255,))
        d.polygon([(s * .40, s * .28), (s * .40, s * .72), (s * .74, s * .50)], fill=(255, 255, 255, 255))
    elif kind == 2:  # check
        d.ellipse([0, 0, s - 1, s - 1], fill=col + (255,))
        d.line([(s * .28, s * .52), (s * .44, s * .68), (s * .74, s * .34)], fill=(255, 255, 255, 255), width=lw * 2)
    else:  # spark
        c = s / 2
        d.polygon([(c, 0), (c + s * .12, c - s * .12), (s, c), (c + s * .12, c + s * .12), (c, s),
                   (c - s * .12, c + s * .12), (0, c), (c - s * .12, c - s * .12)], fill=col + (255,))
    return np.array(im)


@style("glass-chip", "Frosted-glass pill with a little UI icon (toggle, play, check, spark); words fill in as spoken, key word in serif",
       "color (icon hex), pos, size", max_words=4, max_chars=22, upper=False)
def glass_chip(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(52 * u * opt(o, "size", 1.0))
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["glass-chip"])

    def make():
        ws = []
        for w in line["words"]:
            s = shown(w["w"], up)
            ws.append(text_rgba(s, "serif", int(sz * 1.25), BRAND["ink"], 0, pad=int(4 * u)) if w.get("key")
                      else text_rgba(s, "bold", sz, BRAND["ink"], 0, pad=int(4 * u)))
        hmax = max(p.shape[0] for p in ws)
        isz = int(sz * 1.05); gap = int(14 * u); px = int(26 * u)
        tw = sum(p.shape[1] for p in ws) + gap * (len(ws) - 1)
        cw, ch = px * 2 + isz + gap * 2 + tw, int(hmax + 30 * u)
        pos, x = [], px + isz + gap * 2
        for p in ws: pos.append((x, (ch - p.shape[0]) / 2)); x += p.shape[1] + gap
        return ws, pos, (min(cw, int(0.92 * W)), ch), _icon(line["i"] % 4, isz, acc), px

    ws, pos, (cw, ch), icon, px = cached(ctx, ("gc", line["i"]), make)
    ein, eout = entry(t, line, 0.22, 0.12)
    cx, cy = W / 2, opt(o, "pos", 0.70) * H - (1 - ease_out_cubic(ein)) * 30 * u
    x0, y0 = int(cx - cw / 2), int(cy - ch / 2)
    # frosted background: blurred, brightened crop of the frame under the chip
    pad = int(30 * u); X0, Y0 = max(0, x0 - pad), max(0, y0 - pad); X1, Y1 = min(W, x0 + cw + pad), min(H, y0 + ch + pad)
    crop = cv2.GaussianBlur(img[Y0:Y1, X0:X1], (0, 0), 16 * u).astype(np.float32)
    crop = crop * 0.62 + 255 * 0.38
    glass = blank(cw, ch); gx, gy = x0 - X0, y0 - Y0
    sub = crop[max(0, gy):gy + ch, max(0, gx):gx + cw]
    glass[:sub.shape[0], :sub.shape[1], :3] = sub.astype(np.uint8)
    mask = blank(cw, ch); im, d = draw_on(mask); rrect(d, [0, 0, cw - 1, ch - 1], ch / 2, fill=(255, 255, 255, 255))
    glass[..., 3] = np.array(im)[..., 3]
    im, d = draw_on(glass)
    rrect(d, [1, 1, cw - 2, ch - 2], ch / 2, outline=(255, 255, 255, 170), width=max(1, int(2 * u)))
    glass = np.array(im)
    hl = glass[: ch // 2].astype(np.float32); hl[..., :3] = hl[..., :3] * 0.85 + 255 * 0.15; glass[: ch // 2] = hl.astype(np.uint8)
    over(glass, icon, px, (ch - icon.shape[0]) / 2)
    k = active(line, t)
    for i, p in enumerate(ws):
        if i > k: break
        dt = t - line["words"][i]["s"]
        over(glass, p, pos[i][0], pos[i][1] + (1 - ease_out_cubic(dt / 0.15)) * 10 * u, clamp(dt / 0.1))
    shadow = soften(glass, 14 * u, (0, 0, 0), 0.35)
    q = transform(glass, lerp(0.7, 1.0, ease_out_back(ein)))
    a = min(1, ein * 2) * eout
    over_center(img, shadow, cx, cy + 10 * u, a)
    return over_center(img, q, cx, cy, a)


# ---------------------------------------------------------------- 16. behind-glow
@style("behind-glow", "Words float behind your head; the key word arrives as a big glowing italic serif you stand in front of",
       "color (glow hex), size", max_words=4, max_chars=22, upper=False)
def behind_glow(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(60 * u * opt(o, "size", 1.0))
    glow = hex_rgb(o.get("color"), WARM); up = is_up(o, REGISTRY["behind-glow"])
    orig = img.copy(); m = matte(orig, t, ctx); hx, htop, hw = head(orig, t, ctx)

    def make():
        ki = _key_index(line); small, big = [], None
        for i, w in enumerate(line["words"]):
            s = shown(w["w"], up)
            if i == ki:
                bs = int(min(190 * u, 190 * u * 0.86 * W / max(1, text_w(s, "serif", int(190 * u)))))
                big = text_rgba(s, "serif", bs, glow, 0, pad=int(10 * u))
            else:
                small.append((i, text_rgba(s, "bold", sz, WHITE, 0, pad=int(6 * u))))
        return ki, small, big, soften(big, 18 * u, glow, 1.0)

    ki, small, big, bglow = cached(ctx, ("bg", line["i"]), make)
    ein, eout = entry(t, line, 0.15, 0.15)
    out = img.copy(); k = active(line, t)
    y = max(htop - 0.02 * H, 0.10 * H)  # small words sit just above the head line, big word crosses it
    if small:
        ws = [p for _, p in small]; tw = sum(p.shape[1] for p in ws) + 14 * u * (len(ws) - 1); x = W / 2 - tw / 2
        for i, p in small:
            if i <= k:
                dt = t - line["words"][i]["s"]
                over(out, p, x, y - p.shape[0] + (1 - ease_out_cubic(dt / 0.2)) * 20 * u, clamp(dt / 0.12) * eout)
            x += p.shape[1] + 14 * u
    if k >= ki:
        dt = t - line["words"][ki]["s"]; e = ease_out_cubic(dt / 0.3)
        by = y + big.shape[0] * 0.45 + (1 - e) * 40 * u
        over_center(out, bglow, W / 2, by, 0.8 * e * eout)
        over_center(out, transform(big, lerp(1.12, 1.0, e)), W / 2, by, e * eout)
    return restore(out, orig, m)


# ---------------------------------------------------------------- 17. wall-print
@style("wall-print", "Your words are printed on the wall behind you in perspective, lit by the room, with you in front",
       "color (paint hex), side (left|right), size", max_words=3, max_chars=18)
def wall_print(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(120 * u * opt(o, "size", 1.0))
    paint = hex_rgb(o.get("color"), BRAND["red"]); up = is_up(o, REGISTRY["wall-print"])
    left = o.get("side", "left") != "right"
    orig = img.copy(); m = matte(orig, t, ctx)

    def make():
        txt = [shown(w["w"], up) for w in line["words"]]
        plates = [text_rgba(s, "display", sz, WHITE, 0, pad=int(6 * u)) for s in txt]
        pos, cw, ch = layout(plates, 1.1 * W, int(26 * u), int(sz * 1.0))
        return plates, pos, cw, ch

    plates, pos, cw, ch = cached(ctx, ("wp", line["i"]), make)
    flat = blank(cw, ch); k = active(line, t)
    for i, p in enumerate(plates):
        if i <= k: over(flat, p, pos[i][0], pos[i][1], clamp((t - line["words"][i]["s"]) / 0.08))
    # perspective: near edge tall, far edge short, like a side wall
    sw, sh = cw, ch
    tw = 0.82 * W; near, far = 1.0, 0.62; th = tw * sh / sw
    x0 = W * 0.08; y0 = H * 0.15
    if left:
        dst = np.float32([[x0, y0], [x0 + tw, y0 + th * (1 - far) / 2], [x0 + tw, y0 + th * (1 + far) / 2], [x0, y0 + th]])
    else:
        dst = np.float32([[x0, y0 + th * (1 - far) / 2], [x0 + tw, y0], [x0 + tw, y0 + th], [x0, y0 + th * (1 + far) / 2]])
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [sw, 0], [sw, sh], [0, sh]]), dst)
    a = cv2.warpPerspective(flat[..., 3], M, (W, H), flags=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    a = cv2.GaussianBlur(a, (0, 0), 0.8 * u + 0.3)
    _, eout = entry(t, line, 0.01, 0.15)
    lum = orig.astype(np.float32).mean(2, keepdims=True) / 255.0
    lit = np.array(paint, np.float32) * np.clip(lum * 1.35, 0, 1.15)  # paint takes the wall's light
    a3 = (a * 0.92 * eout)[..., None]
    out = (orig.astype(np.float32) * (1 - a3) + lit * a3)
    return restore(np.clip(out, 0, 255).astype(np.uint8), orig, m)


# ---------------------------------------------------------------- 18. orbit-ring
@style("orbit-ring", "Your words circle around you on a tilted ring, passing behind you and in front of you",
       "color (active hex), speed (deg/s, default 50), size", max_words=4, max_chars=24)
def orbit_ring(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(58 * u * opt(o, "size", 1.0))
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["orbit-ring"])
    orig = img.copy(); m = matte(orig, t, ctx); hx, htop, hw = head(orig, t, ctx)
    k = active(line, t)

    def glyphs(col):
        out = []
        for i, w in enumerate(line["words"]):
            for c in shown(w["w"], up) + "  ":
                out.append((i, text_rgba(c, "display", sz, col, max(1, int(3 * u)), BRAND["ink"], pad=int(4 * u))))
        return out

    g_n = cached(ctx, ("or", line["i"], 0), lambda: glyphs(WHITE))
    g_a = cached(ctx, ("or", line["i"], 1), lambda: glyphs(acc))
    cx, cy = hx, htop + hw * 1.55; rx, ry = 0.40 * W, 0.055 * H
    ein, eout = entry(t, line, 0.25, 0.15)
    rot = math.radians(opt(o, "speed", 50.0) * (t - line["s"])) + math.pi * 0.35
    n = len(g_n); step = 2 * math.pi / max(n, 26)
    back, front = [], []
    for j, (wi, p) in enumerate(g_n):
        if wi > k: continue
        th = rot - j * step
        x, y = cx + rx * math.cos(th), cy + ry * math.sin(th)
        depth = (math.sin(th) + 1) / 2  # 0 back, 1 front
        q = transform(g_a[j][1] if wi == k else p, lerp(0.62, 1.1, depth),
                      -math.degrees(math.atan2(ry * math.cos(th), -rx * math.sin(th))) + 180)
        (front if depth > 0.5 else back).append((q, x, y, lerp(0.55, 1.0, depth)))
    out = img.copy()
    for q, x, y, a in back: over_center(out, q, x, y, a * ein * eout)
    out = restore(out, orig, m)
    for q, x, y, a in front: over_center(out, q, x, y, a * ein * eout)
    return out


# ---------------------------------------------------------------- 19. neon-tube
def _outline(text, role, size, lw, pad):
    f = text_rgba(text, role, size, WHITE, lw, WHITE, pad)
    inner = text_rgba(text, role, size, WHITE, 0, WHITE, pad + lw)
    o = f.copy(); h, w = inner.shape[:2]
    o[..., 3] = np.clip(f[..., 3].astype(int) - inner[:h, :w, 3].astype(int) * 0.85, 0, 255).astype(np.uint8)
    return o


@style("neon-tube", "Neon-tube outline letters glowing on the wall behind you; each word flickers on as you say it",
       "color (neon hex, default pink), behind (1/0), pos, size", max_words=3, max_chars=16, upper=False)
def neon_tube(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(110 * u * opt(o, "size", 1.0))
    col = hex_rgb(o.get("color"), (255, 70, 180)); up = is_up(o, REGISTRY["neon-tube"])
    behind = str(o.get("behind", "1")) != "0"
    orig = img.copy(); m = matte(orig, t, ctx) if behind else None

    def make():
        lw = max(2, int(5 * u)); ws = []
        for w in line["words"]:
            s = shown(w["w"], up); core = _outline(s, "bold", sz, lw, int(30 * u))
            tube = core.copy(); tube[..., :3] = col
            hot = core.copy(); hot[..., :3] = (255, 235, 250)
            ws.append((tube, hot, soften(tube, 10 * u, col, 1.6), soften(tube, 34 * u, col, 1.2)))
        pos, cw, ch = layout([x[0] for x in ws], 0.9 * W, int(-30 * u), int(sz * 1.05))
        return ws, pos, cw, ch

    ws, pos, cw, ch = cached(ctx, ("nt", line["i"]), make)
    k = active(line, t); out = img.copy()
    if behind:  # darken the room a little so the neon reads
        out = (out.astype(np.float32) * 0.82).astype(np.uint8)
    _, eout = entry(t, line, 0.01, 0.12)
    ox, oy = W / 2 - cw / 2, opt(o, "pos", 0.22) * H - ch / 2
    for i, (tube, hot, g1, g2) in enumerate(ws):
        if i > k: continue
        dt = t - line["words"][i]["s"]
        fl = 1.0 if dt > 0.3 else (1.0, 0.1, 0.9, 0.2, 1.0, 0.5)[min(5, int(dt / 0.05))]
        x, y = ox + pos[i][0], oy + pos[i][1]; a = fl * eout
        for g in (g2, g1):
            p = (g.shape[1] - tube.shape[1]) // 2; over(out, g, x - p, y - p, a)
        over(out, tube, x, y, a); over(out, hot, x, y, a * 0.7)
    return restore(out, orig, m) if behind else out


# ---------------------------------------------------------------- 20. titan-word
@style("titan-word", "The key word rises as a giant word behind you, filling the frame; the rest of the line sits small above it",
       "color (giant word hex), size", max_words=4, max_chars=22)
def titan_word(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(54 * u * opt(o, "size", 1.0))
    col = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["titan-word"])
    orig = img.copy(); m = matte(orig, t, ctx); hx, htop, hw = head(orig, t, ctx)

    def make():
        ki = _key_index(line); s = shown(line["words"][ki]["w"], True)
        ref = int(300 * u); gs = int(min(420 * u, ref * 0.94 * W / max(1, text_w(s, "display", ref))))
        giant = text_rgba(s, "display", gs, col, 0, pad=0)
        gt, gb = glyph_box(s, "display", gs, 0); giant = giant[max(0, gt - 4):gb + 4]
        small = [(i, text_rgba(shown(w["w"], up), "bold", sz, WHITE, 0, pad=int(6 * u)))
                 for i, w in enumerate(line["words"]) if i != ki]
        return ki, giant, small

    ki, giant, small = cached(ctx, ("tw", line["i"]), make)
    out = img.copy(); k = active(line, t); _, eout = entry(t, line, 0.01, 0.15)
    gy = htop + hw * 0.55  # centre of the giant word, at the head
    if k >= ki:
        dt = t - line["words"][ki]["s"]; e = ease_out_cubic(dt / 0.35)
        q = transform(giant, lerp(0.85, 1.0, e))
        over_center(out, q, W / 2, gy + (1 - e) * 120 * u, clamp(dt / 0.12) * eout)
    if small:
        y = gy - giant.shape[0] / 2 - 10 * u; ws = [p for _, p in small]
        tw = sum(p.shape[1] for p in ws) + 12 * u * (len(ws) - 1); x = W / 2 - tw / 2
        for i, p in small:
            if i <= k:
                dt = t - line["words"][i]["s"]
                over(out, with_shadow(p, u, 0.5, 6, 3), x, y - p.shape[0], clamp(dt / 0.12) * eout)
            x += p.shape[1] + 12 * u
    return restore(out, orig, m)


# ---------------------------------------------------------------- 21. contour-run
@style("contour-run", "A glowing line traces your outline and your words run along it, over your shoulders and head",
       "color (line hex), size", max_words=6, max_chars=34)
def contour_run(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(44 * u * opt(o, "size", 1.0))
    col = hex_rgb(o.get("color"), WHITE); up = is_up(o, REGISTRY["contour-run"])
    orig = img.copy(); m = matte(orig, t, ctx)
    if m is None: return img
    st = ctx["state"]
    small = cv2.resize(m, (W // 4, H // 4)); small = cv2.GaussianBlur(small, (0, 0), 3)
    grow = cv2.dilate((small > 0.5).astype(np.uint8), np.ones((max(3, int(9 * u)),) * 2, np.uint8))
    cs, _ = cv2.findContours(grow, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs: return img
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float32) * 4
    # keep the upper outline (shoulder, over the head, shoulder), left to right
    ylim = np.percentile(c[:, 1], 55); idx = np.where(c[:, 1] < ylim)[0]
    if len(idx) < 10: return img
    seg = c[idx]; i0 = int(np.argmin(seg[:, 0])); seg = np.roll(seg, -i0, axis=0)
    if seg[len(seg) // 4][1] > seg[0][1] + 5: seg = seg[::-1]
    i1 = int(np.argmax(seg[:, 0])); seg = seg[: i1 + 1]
    k_ = max(3, len(seg) // 60); seg = cv2.blur(seg.reshape(-1, 1, 2), (1, k_ * 2 + 1)).reshape(-1, 2)[::k_]
    prev = st.get("_cr")
    if prev is not None and len(prev) == len(seg): seg = prev * 0.7 + seg * 0.3
    st["_cr"] = seg
    ein, eout = entry(t, line, 0.25, 0.15)
    lay = blank(W, H); im, d = draw_on(lay)
    n = max(2, int(len(seg) * ease_in_out(ein)))
    d.line([tuple(p) for p in seg[:n]], fill=col + (255,), width=max(2, int(4 * u)), joint="curve")
    lay = np.array(im); out = img.copy()
    over(out, soften(lay, 8 * u, col, 1.4), -int(8 * u) * 2, -int(8 * u) * 2, 0.8 * eout)
    over(out, lay, 0, 0, eout)
    k = active(line, t)
    gl = cached(ctx, ("cr", line["i"]), lambda: [
        (i, text_rgba(ch, "bold", sz, WHITE, max(1, int(3 * u)), BRAND["ink"], pad=int(3 * u)))
        for i, w in enumerate(line["words"]) for ch in shown(w["w"], up) + " "])
    path = seg - np.array([0, 34 * u], np.float32)  # just outside the line
    vis = [p for i, p in gl if i <= k]
    total = sum(p.shape[1] * 0.78 for p in gl)
    seg_len = float(np.hypot(*np.diff(path, axis=0).T).sum())
    _chars_on_path(out, path, vis, (seg_len - total) / 2, 0, eout)
    return out


# ---------------------------------------------------------------- 22. serif-duo
@style("serif-duo", "Two-tier type: small spaced sans words, then the key word big in a warm italic serif that wipes in",
       "color (serif hex), pos, size", max_words=4, max_chars=24, upper=False)
def serif_duo(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(44 * u * opt(o, "size", 1.0))
    col = hex_rgb(o.get("color"), WARM)

    def make():
        ki = _key_index(line); small = []
        for i, w in enumerate(line["words"]):
            if i == ki: continue
            s = " ".join(shown(w["w"], True))  # letter-spaced caps
            small.append((i, with_shadow(text_rgba(s, "bold", sz, WHITE, 0, pad=int(6 * u)), u, 0.5, 6, 3)))
        s = shown(line["words"][ki]["w"], False)
        bs = int(min(170 * u, 170 * u * 0.86 * W / max(1, text_w(s, "serif", int(170 * u)))))
        big = with_shadow(text_rgba(s, "serif", bs, col, 0, pad=int(10 * u)), u, 0.55, 10, 6)
        return ki, small, big

    ki, small, big = cached(ctx, ("sd", line["i"]), make)
    k = active(line, t); _, eout = entry(t, line, 0.01, 0.15)
    cy = opt(o, "pos", 0.70) * H
    if small:
        ws = [p for _, p in small]; tw = sum(p.shape[1] for p in ws) + 4 * u * (len(ws) - 1); x = W / 2 - tw / 2
        for i, p in small:
            if i <= k:
                dt = t - line["words"][i]["s"]
                over(img, p, x, cy - p.shape[0] + 14 * u + (1 - ease_out_cubic(dt / 0.2)) * 16 * u, clamp(dt / 0.12) * eout)
            x += p.shape[1] + 4 * u
    if k >= ki:
        dt = t - line["words"][ki]["s"]; e = ease_out_cubic(dt / 0.35)
        q = big.copy(); q[:, int(q.shape[1] * e):, 3] = 0
        over(img, q, W / 2 - q.shape[1] / 2, cy - 6 * u, eout)
    return img


# ---------------------------------------------------------------- 23. drop-bounce
@style("drop-bounce", "Words drop in from above and bounce to rest with a squash; the spoken word in volt",
       "color (active hex), pos, size", max_words=3, max_chars=18)
def drop_bounce(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(96 * u * opt(o, "size", 1.0))
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["drop-bounce"])
    stroke = max(2, int(5 * u))

    def make():
        txt = [shown(w["w"], up) for w in line["words"]]
        n = [with_shadow(text_rgba(s, "display", sz, WHITE, stroke, BRAND["ink"], int(6 * u)), u, 0.5, 8, 6) for s in txt]
        a = [with_shadow(text_rgba(s, "display", sz, acc, stroke, BRAND["ink"], int(6 * u)), u, 0.5, 8, 6) for s in txt]
        pos, cw, ch = layout(n, 0.86 * W, int(-8 * u), int(sz * 1.12))
        return n, a, pos, cw, ch

    n, a, pos, cw, ch = cached(ctx, ("db", line["i"]), make)
    k = active(line, t); _, eout = entry(t, line, 0.01, 0.12)
    ox, oy = W / 2 - cw / 2, opt(o, "pos", 0.70) * H - ch / 2
    for i, p in enumerate(n):
        if i > k: continue
        dt = t - line["words"][i]["s"]; f = clamp(dt / 0.42)
        y = -(1 - _ease_bounce(f)) * 220 * u
        sq = 0.0
        for hit in (0.36, 0.73, 0.91):  # squash at each landing
            sq = max(sq, (1 - abs(f - hit) / 0.07) * (0.22 if hit < 0.5 else 0.1))
        q = a[i] if i == k else p
        h, w = q.shape[:2]; nw, nh = int(w * (1 + sq)), int(h * (1 - sq))
        q = cv2.resize(q, (max(1, nw), max(1, nh)))
        over(img, q, ox + pos[i][0] - (nw - w) / 2, oy + pos[i][1] + y + (h - nh), clamp(dt / 0.06) * eout)
    return img
