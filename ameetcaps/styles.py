"""ameetcaps caption styles (batch 1). Original designs and code for ameetbuilds
(ameetpandey.com, instagram.com/ameetbuilds).

Every style is fn(img, t, line, ctx, o) -> img, called on each frame while `line` is on screen.
`line` comes from words.chunk(): {"words": [{"w","s","e","key"}...], "s", "e", "i"}.
Common options: pos (0-1 caption centre height), size (scale), color (accent hex), upper (1/0).
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field

import cv2
import numpy as np

from .core import (BRAND, blank, clamp, draw_on, ease_out_back, ease_out_cubic, fade, font, hex_rgb,
                   lerp, over, over_center, soften, text_rgba, text_w, tint, transform, with_shadow)
from .words import WEAK, _clean, active, shown


@dataclass
class Style:
    name: str
    fn: callable
    summary: str
    options: str = ""
    max_words: int = 3
    max_chars: int = 18
    upper: bool = True
    defaults: dict = field(default_factory=dict)


REGISTRY: dict[str, Style] = {}


def style(name, summary, options="", max_words=3, max_chars=18, upper=True, **defaults):
    def deco(fn):
        REGISTRY[name] = Style(name, fn, summary, options, max_words, max_chars, upper, defaults)
        return fn
    return deco


# ---------------------------------------------------------------- shared helpers
def cached(ctx, key, make):
    st = ctx["state"]
    if key not in st: st[key] = make()
    return st[key]


def opt(o, k, d):
    v = o.get(k, d)
    try: return type(d)(v)
    except (TypeError, ValueError): return d


def is_up(o, st):
    v = o.get("upper")
    return st.upper if v in (None, "") else str(v).lower() in ("1", "true", "yes")


def flow(widths, max_w, space):
    """Wrap word widths into rows. Returns list of rows, each a list of word indices."""
    rows, cur, cw = [], [], 0
    for i, w in enumerate(widths):
        add = w if not cur else space + w
        if cur and cw + add > max_w:
            rows.append(cur); cur, cw = [], 0; add = w
        cur.append(i); cw += add
    if cur: rows.append(cur)
    return rows


def layout(plates, max_w, space, lead):
    """Place word plates in centred rows. Returns (positions [(x, y)], canvas_w, canvas_h)."""
    ws = [p.shape[1] for p in plates]; h = max(p.shape[0] for p in plates)
    rows = flow(ws, max_w, space)
    cw = max(sum(ws[i] for i in r) + space * (len(r) - 1) for r in rows)
    pos = [None] * len(plates)
    for ri, r in enumerate(rows):
        rw = sum(ws[i] for i in r) + space * (len(r) - 1); x = (cw - rw) / 2
        for i in r:
            pos[i] = (x, ri * lead); x += ws[i] + space
    return pos, cw, (len(rows) - 1) * lead + h


def glyph_box(text, role, size, pad, stroke=0):
    """(top, bottom) of the inked glyphs inside a text_rgba plate."""
    _, t, _, b = font(role, size).getbbox(text or " ", stroke_width=stroke)
    return pad + stroke + t, pad + stroke + b


def entry(t, line, fin=0.14, fout=0.10):
    """(entry progress 0..1, exit alpha 0..1) for a line at time t."""
    return clamp((t - line["s"]) / fin), clamp((line["e"] - t) / fout)


def rrect(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle([int(v) for v in box], radius=int(r), fill=fill, outline=outline, width=int(width))


# ---------------------------------------------------------------- 1. volt-box
@style("volt-box", "Bold caps, a volt yellow box slides from word to word as you say it",
       "color (box hex), pos, size", max_words=3, max_chars=18)
def volt_box(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(92 * u * opt(o, "size", 1.0))
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["volt-box"])
    pad, stroke = int(6 * u), max(2, int(5 * u))

    def make():
        txt = [shown(w["w"], up) for w in line["words"]]
        norm = [text_rgba(s, "display", sz, (255, 255, 255), stroke, BRAND["ink"], pad) for s in txt]
        act = [text_rgba(s, "display", sz, BRAND["ink"], stroke, acc, pad) for s in txt]
        pos, cw, ch = layout(norm, 0.80 * W, int(18 * u), int(sz * 1.12))
        mx, my = int(24 * u), int(20 * u)
        boxes = []
        for i, s in enumerate(txt):
            gt, gb = glyph_box(s, "display", sz, pad, stroke)
            x, y = pos[i]
            boxes.append((mx + x + pad - 12 * u, my + y + gt - 12 * u,
                          mx + x + norm[i].shape[1] - pad + 12 * u, my + y + gb + 12 * u))
        return norm, act, pos, (cw + 2 * mx, ch + 2 * my), boxes, (mx, my)

    norm, act, pos, (cw, ch), boxes, (mx, my) = cached(ctx, ("vb", line["i"]), make)
    k = active(line, t)
    plate = blank(cw, ch)
    if k >= 0:
        b1 = boxes[k]; b0 = boxes[k - 1] if k > 0 else b1
        m = ease_out_cubic((t - line["words"][k]["s"]) / 0.09)
        box = [lerp(a, b, m) for a, b in zip(b0, b1)]
        im, d = draw_on(plate); rrect(d, box, 14 * u, fill=acc + (255,)); plate = np.array(im)
    for i, p in enumerate(norm):
        over(plate, act[i] if i == k else p, mx + pos[i][0], my + pos[i][1])
    ein, eout = entry(t, line)
    plate = transform(plate, lerp(0.82, 1.0, ease_out_back(ein)))
    return over_center(img, plate, W / 2, opt(o, "pos", 0.70) * H, min(ein * 1.5, 1) * eout)


# ---------------------------------------------------------------- 2. terminal-log
@style("terminal-log", "Dark terminal card, your words type out in mono as you say them, volt cursor",
       "color (prompt/key hex), pos, size", max_words=5, max_chars=26, upper=False)
def terminal_log(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(58 * u * opt(o, "size", 1.0))
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["terminal-log"])
    pad = 0; cwid = text_w("M", "mono", sz)

    def make():
        txt = ["> "] + [shown(w["w"], up) for w in line["words"]]
        ws = [len(s) * cwid for s in txt]
        rows = flow(ws, 0.78 * W, cwid)
        lead = int(sz * 1.35)
        pos, x = {}, 0
        for ri, r in enumerate(rows):
            x = 0
            for i in r:
                pos[i] = (x, ri * lead); x += ws[i] + cwid
        tw = max(sum(ws[i] for i in r) + cwid * (len(r) - 1) for r in rows)
        px, py, hb = int(34 * u), int(26 * u), int(46 * u)
        pw, ph = tw + 2 * px + cwid, hb + py * 2 + len(rows) * lead - (lead - sz * 1.2)
        bg = blank(pw, ph); im, d = draw_on(bg)
        rrect(d, [0, 0, pw - 1, ph - 1], 18 * u, fill=BRAND["ink"] + (228,), outline=(70, 70, 76, 255), width=max(1, 2 * u))
        for j, c in enumerate([(240, 64, 52), (255, 189, 46), (40, 200, 64)]):
            cx, cy, r = px + j * 26 * u, hb / 2 + 4 * u, 7 * u
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c + (255,))
        bg = np.array(im)
        over(bg, text_rgba("~/ameetbuilds", "mono", int(22 * u), (130, 130, 138), 0, pad=0), px + 90 * u, hb / 2 - 8 * u)
        return txt, pos, bg, (px, hb + py), lead

    txt, pos, bg, (ox, oy), lead = cached(ctx, ("tl", line["i"]), make)
    plate = bg.copy(); k = active(line, t); last = None
    over(plate, text_rgba("> ", "mono", sz, acc, 0, pad=pad), ox + pos[0][0], oy + pos[0][1])
    last = (ox + pos[0][0] + 2 * cwid, oy + pos[0][1])
    for i, w in enumerate(line["words"]):
        if i > k: break
        s = txt[i + 1]; dt = t - w["s"]; typ = clamp(w["e"] - w["s"], 0.06, 0.30)
        n = len(s) if dt >= typ else max(1, math.ceil(len(s) * dt / typ))
        col = acc if w.get("key") else BRAND["paper"]
        x, y = ox + pos[i + 1][0], oy + pos[i + 1][1]
        over(plate, text_rgba(s[:n], "mono", sz, col, 0, pad=pad), x, y)
        last = (x + n * cwid + (cwid * 0.15), y)
    typing = k >= 0 and t - line["words"][k]["s"] < clamp(line["words"][k]["e"] - line["words"][k]["s"], 0.06, 0.3)
    if typing or (t * 2.6) % 1 < 0.6:
        im, d = draw_on(plate); asc, desc = font("mono", sz).getmetrics()
        d.rectangle([last[0], last[1] + asc * 0.12, last[0] + cwid * 0.85, last[1] + asc + desc * 0.4], fill=acc + (255,))
        plate = np.array(im)
    ein, eout = entry(t, line, 0.12)
    y = opt(o, "pos", 0.70) * H + (1 - ease_out_cubic(ein)) * 30 * u
    return over_center(img, plate, W / 2, y, ein * eout)


# ---------------------------------------------------------------- 3. blueprint-tag
@style("blueprint-tag", "Blueprint grid tag in mono caps; the spoken word gets corner marks and a measured dimension line",
       "color (label hex), pos, size", max_words=4, max_chars=22)
def blueprint_tag(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(64 * u * opt(o, "size", 1.0))
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["blueprint-tag"])
    pad = int(4 * u); white = (255, 255, 255)

    def make():
        txt = [shown(w["w"], up) for w in line["words"]]
        plates = [text_rgba(s, "mono", sz, white, 0, pad=pad) for s in txt]
        pos, cw, ch = layout(plates, 0.74 * W, int(22 * u), int(sz * 1.75))
        px, pt, pb = int(40 * u), int(28 * u), int(sz * 0.75 + 26 * u)
        pw, ph = cw + 2 * px, ch + pt + pb
        bg = blank(pw, ph); bg[..., :3] = BRAND["blue"]; bg[..., 3] = 240
        g = max(10, int(24 * u)); line_c = np.array([92, 140, 255], np.uint8)
        bg[::g, :, :3] = line_c; bg[:, ::g, :3] = line_c
        im, d = draw_on(bg); bw = max(1, int(2.5 * u))
        d.rectangle([bw, bw, pw - 1 - bw, ph - 1 - bw], outline=white + (255,), width=bw)
        bg = np.array(im)
        boxes = []
        for i, s in enumerate(txt):
            gt, gb = glyph_box(s, "mono", sz, pad); x, y = pos[i]
            boxes.append((px + x + pad, pt + y + gt, px + x + plates[i].shape[1] - pad, pt + y + gb))
        dims = [text_rgba(f"{max(0.01, w['e'] - w['s']):.2f}s", "mono", int(26 * u), BRAND["ink"], 0, pad=int(4 * u))
                for w in line["words"]]
        return plates, pos, bg, (px, pt), boxes, dims

    plates, pos, bg, (ox, oy), boxes, dims = cached(ctx, ("bp", line["i"]), make)
    ein, eout = entry(t, line, 0.18)
    plate = bg.copy(); k = active(line, t)
    for i, p in enumerate(plates):
        over(plate, p, ox + pos[i][0], oy + pos[i][1], 1.0 if i <= k else 0.32)
    if k >= 0:
        im, d = draw_on(plate); x0, y0, x1, y1 = boxes[k]; m = 10 * u; L = 16 * u; lw = max(1, int(3 * u))
        x0, y0, x1, y1 = x0 - m, y0 - m, x1 + m, y1 + m
        for cx, cy, sx, sy in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
            d.line([cx, cy, cx + sx * L, cy], fill=(255, 255, 255, 255), width=lw)
            d.line([cx, cy, cx, cy + sy * L], fill=(255, 255, 255, 255), width=lw)
        grow = ease_out_cubic((t - line["words"][k]["s"]) / 0.18)
        dy = y1 + 16 * u; mid = (x0 + x1) / 2; half = (x1 - x0) / 2 * grow
        d.line([mid - half, dy, mid + half, dy], fill=acc + (255,), width=lw)
        for xx in (mid - half, mid + half):
            d.line([xx, dy - 9 * u, xx, dy + 9 * u], fill=acc + (255,), width=lw)
        plate = np.array(im)
        if grow > 0.6:
            lab = dims[k]; lab_bg = tint(lab, acc); lab_bg[..., 3] = 255
            over(plate, lab_bg, mid - lab.shape[1] / 2, dy - lab.shape[0] / 2)
            over(plate, lab, mid - lab.shape[1] / 2, dy - lab.shape[0] / 2)
    # wipe in from the left
    wv = int(plate.shape[1] * ease_out_cubic(ein))
    if wv < plate.shape[1]: plate = plate.copy(); plate[:, wv:, 3] = 0
    return over_center(img, plate, W / 2, opt(o, "pos", 0.70) * H, eout)


# ---------------------------------------------------------------- 4. hazard-strip
def _hazard_band(w, h, u):
    band = blank(w, h); band[..., :3] = BRAND["volt"]; band[..., 3] = 255
    yy, xx = np.mgrid[0:h, 0:w]; s = max(8, int(22 * u))
    band[(((xx + yy) // s) % 2) == 1, :3] = BRAND["ink"]
    return band


@style("hazard-strip", "Words land on a tilted yellow-and-black caution strip as you say them; key words in red",
       "color (key word hex), angle (default -3), pos, size", max_words=3, max_chars=18)
def hazard_strip(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(86 * u * opt(o, "size", 1.0))
    keyc = hex_rgb(o.get("color"), BRAND["red"]); up = is_up(o, REGISTRY["hazard-strip"])
    pad = int(4 * u)

    def make():
        txt = [shown(w["w"], up) for w in line["words"]]
        plates = [text_rgba(s, "display", sz, keyc if w.get("key") else BRAND["ink"], 0, pad=pad)
                  for s, w in zip(txt, line["words"])]
        pos, cw, ch = layout(plates, 0.78 * W, int(20 * u), int(sz * 1.08))
        gt = min(glyph_box(s, "display", sz, pad)[0] for s in txt)
        gb = max(glyph_box(s, "display", sz, pad)[1] for s in txt) + (ch - plates[0].shape[0])
        bh, px, py = int(16 * u), int(44 * u), int(16 * u)
        pw = cw + 2 * px; inner = gb - gt + 2 * py; ph = inner + 2 * bh
        bg = blank(pw, ph); bg[..., :3] = BRAND["volt"]; bg[..., 3] = 255
        over(bg, _hazard_band(pw, bh, u), 0, 0); over(bg, _hazard_band(pw, bh, u), 0, ph - bh)
        return plates, pos, bg, (px, bh + py - gt)

    plates, pos, bg, (ox, oy) = cached(ctx, ("hz", line["i"]), make)
    plate = bg.copy(); k = active(line, t)
    for i, p in enumerate(plates):
        if i > k: break
        dt = t - line["words"][i]["s"]; m = ease_out_back(dt / 0.12)
        q = transform(p, lerp(0.6, 1.0, m))
        over(plate, q, ox + pos[i][0] + (p.shape[1] - q.shape[1]) / 2, oy + pos[i][1] + (p.shape[0] - q.shape[0]) / 2,
             clamp(dt / 0.05))
    ein, eout = entry(t, line, 0.20, 0.12)
    plate = with_shadow(plate, u, 0.45, 8, 8)
    plate = transform(plate, 1.0, opt(o, "angle", -3.0))
    x = W / 2 - (1 - ease_out_cubic(ein)) * W * 1.1 + (1 - eout) * W * 0.4
    return over_center(img, plate, x, opt(o, "pos", 0.70) * H, 1.0 if eout > 0 else 0)


# ---------------------------------------------------------------- 5. stamp-word
def _grain(h, w, seed):
    rng = np.random.default_rng(seed)
    n = rng.random((max(1, h // 3), max(1, w // 3))).astype(np.float32)
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_NEAREST)
    return np.where(n < 0.16, 0.25, 1.0).astype(np.float32)


@style("stamp-word", "One word at a time, slammed down like a rubber stamp; key words become a red ink stamp",
       "color (stamp hex), pos, size", max_words=1, max_chars=14, hold=0.25)
def stamp_word(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; base = 150 * u * opt(o, "size", 1.0)
    stc = hex_rgb(o.get("color"), BRAND["red"]); up = is_up(o, REGISTRY["stamp-word"])
    w = line["words"][0]; key = bool(w.get("key"))

    def make():
        s = shown(w["w"], up)
        sz = int(min(base, base * 0.78 * W / max(1, text_w(s, "display", int(base)))))
        if not key:
            p = text_rgba(s, "display", sz, (255, 255, 255), max(2, int(6 * u)), BRAND["ink"], int(6 * u))
            return with_shadow(p, u, 0.5, 10, 8)
        p = text_rgba(s, "display", sz, stc, 0, pad=0)
        bx, by, lw = int(30 * u), int(18 * u), max(2, int(7 * u))
        pw, ph = p.shape[1] + 2 * bx, p.shape[0] + 2 * by
        st = blank(pw, ph); im, d = draw_on(st)
        rrect(d, [lw / 2, lw / 2, pw - lw / 2, ph - lw / 2], 10 * u, outline=stc + (255,), width=lw)
        rrect(d, [lw * 2.2, lw * 2.2, pw - lw * 2.2, ph - lw * 2.2], 6 * u, outline=stc + (255,), width=max(1, lw // 2))
        st = np.array(im); over(st, p, bx, by)
        st[..., 3] = (st[..., 3] * _grain(ph, pw, line["i"])).astype(np.uint8)
        return st

    plate = cached(ctx, ("st", line["i"]), make)
    dt = t - w["s"]
    m = ease_out_cubic(dt / 0.10)
    scale = lerp(1.7, 1.0, m)
    ang = (-6, 5, -4, 6)[line["i"] % 4] if key else (-2, 2)[line["i"] % 2]
    q = transform(plate, scale, ang)
    sx = sy = 0
    if key and 0.08 < dt < 0.30:
        a = (1 - (dt - 0.08) / 0.22) * 10 * u
        sx, sy = a * math.sin(dt * 90), a * math.cos(dt * 70)
    _, eout = entry(t, line, 0.01, 0.06)
    return over_center(img, q, W / 2 + sx, opt(o, "pos", 0.68) * H + sy, clamp(dt / 0.05) * eout)


# ---------------------------------------------------------------- 6. glow-read
@style("glow-read", "Clean sentence on screen, each word lights up as you say it with a volt glow and underline",
       "color (glow hex), pos, size", max_words=6, max_chars=30, upper=False)
def glow_read(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; sz = int(68 * u * opt(o, "size", 1.0))
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["glow-read"])
    pad = int(16 * u)

    def make():
        txt = [shown(w["w"], up) for w in line["words"]]
        base = [text_rgba(s, "bold", sz, BRAND["paper"], 0, pad=pad) for s in txt]
        hot = [text_rgba(s, "bold", sz, acc, 0, pad=pad) for s in txt]
        glow = [soften(p, 12 * u, acc, 0.9) for p in hot]
        pos, cw, ch = layout(base, 0.80 * W, int(-2 * u), int(sz * 1.28))
        m = int(40 * u); full = blank(cw + 2 * m, ch + 2 * m)
        for i, p in enumerate(base): over(full, p, m + pos[i][0], m + pos[i][1])
        shade = soften(full, 22 * u, (0, 0, 0), 0.75)
        lines_y = [glyph_box(s, "bold", sz, pad)[1] for s in txt]
        return base, hot, glow, pos, shade, m, lines_y

    base, hot, glow, pos, shade, m, under = cached(ctx, ("gr", line["i"]), make)
    plate = shade.copy()
    off = max(1, int(22 * u)) * 2  # soften() pads by 2 x radius
    k = active(line, t)
    for i, p in enumerate(base):
        x, y = off + m + pos[i][0], off + m + pos[i][1]
        if i == k:
            g = glow[k]; gp = (g.shape[1] - p.shape[1]) // 2
            over(plate, g, x - gp, y - gp, 0.85)
            over(plate, hot[k], x, y)
            w = line["words"][k]; prog = clamp((t - w["s"]) / max(0.12, w["e"] - w["s"]))
            im, d = draw_on(plate); uy = y + under[k] + 10 * u; x0 = x + pad
            ww = (p.shape[1] - 2 * pad) * ease_out_cubic(prog)
            rrect(d, [x0, uy, x0 + max(ww, 6 * u), uy + 7 * u], 3.5 * u, fill=acc + (255,))
            plate = np.array(im)
        else:
            over(plate, p, x, y, 1.0 if i < k else 0.42)
    ein, eout = entry(t, line, 0.12)
    return over_center(img, plate, W / 2, opt(o, "pos", 0.70) * H, ein * eout)


# ---------------------------------------------------------------- 7. scale-stack
@style("scale-stack", "Each word gets its own row, sized to one block width, stacking up as you speak; key word in volt",
       "color (key hex), pos (bottom of the block, default 0.82), size", max_words=3, max_chars=20)
def scale_stack(img, t, line, ctx, o):
    u, W, H = ctx["u"], ctx["W"], ctx["H"]; bw = 0.62 * W * opt(o, "size", 1.0)
    acc = hex_rgb(o.get("color"), BRAND["volt"]); up = is_up(o, REGISTRY["scale-stack"])

    def make():
        rows = []
        for w in line["words"]:
            s = shown(w["w"], up); ref = int(100 * u)
            tw = bw * (0.5 if _clean(w["w"]).lower() in WEAK and not w.get("key") else 1.0)
            sz = int(min(ref * tw / max(1, text_w(s, "display", ref)), 240 * u))
            p = text_rgba(s, "display", sz, acc if w.get("key") else (255, 255, 255), 0, pad=0)
            gt, gb = glyph_box(s, "display", sz, 0)
            p = p[max(0, gt - 2):gb + 2]
            rows.append(with_shadow(p, u, 0.55, 9, 7))
        return rows

    rows = cached(ctx, ("ss", line["i"]), make)
    gap = int(2 * u); k = active(line, t)
    vis = rows[:k + 1] if k >= 0 else []
    if not vis: return img
    total = sum(r.shape[0] for r in rows) + gap * (len(rows) - 1)
    y = opt(o, "pos", 0.82) * H - total
    _, eout = entry(t, line, 0.01, 0.10)
    for i, r in enumerate(vis):
        dt = t - line["words"][i]["s"]; m = ease_out_cubic(dt / 0.14)
        dx = (1 - m) * 60 * u * (-1 if i % 2 == 0 else 1)
        over(img, r, W / 2 - r.shape[1] / 2 + dx, y, m * eout)
        y += r.shape[0] + gap
    return img
