"""ameetcaps: animated caption styles for vertical reels, by ameetbuilds (ameetpandey.com)."""
from .core import render, probe, BRAND
from .styles import REGISTRY
from . import styles2, styles3  # noqa: F401  (register batches 2 and 3)
from . import words as W


def captioner(style, words, opts=None, keys=None):
    """Build a per-frame draw(img, t, ctx) that puts `style` captions for `words` on the video."""
    st = REGISTRY[style]; opts = dict(opts or {})
    ws = W.mark_keys([dict(w) for w in words], keys)
    lines = W.chunk(ws, max_words=int(opts.get("words", st.max_words)), max_chars=st.max_chars,
                    hold=float(st.defaults.get("hold", 0.6)))
    shift = float(opts.get("offset", 0) or 0)  # nudge timing (seconds, + = later)
    if shift:
        for ln in lines:
            ln["s"] += shift; ln["e"] += shift
            for w in ln["words"]: w["s"] += shift; w["e"] += shift

    def draw(img, t, ctx):
        for ln in lines:
            if ln["s"] <= t < ln["e"]:
                return st.fn(img, t, ln, ctx, opts)
        return img
    draw.lines = lines
    return draw
