"""ameetcaps command line.

  python caps.py --list
  python caps.py IN.mp4 OUT.mp4 --style volt-box
  python caps.py IN.mp4 OUT.mp4 --style glow-read --words IN.words.json --keys "editor,effects" --opt color=#2F6BFF

Without --words it looks for IN.words.json next to the video, else transcribes once and saves it
there. --width renders a smaller draft (e.g. 540); --from/--to render a slice.
Options (--opt key=value, repeatable): pos (0-1), size (scale), color (hex), upper (1/0),
words (max words per line), offset (seconds, nudges timing).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ameetcaps import REGISTRY, captioner, render, W  # noqa: E402


def words_for(video, path=None, model="small", lang=None):
    path = path or os.path.splitext(video)[0] + ".words.json"
    if os.path.exists(path): return W.load(path)
    ws = W.transcribe(video, model, lang)
    try:
        W.save(ws, path); print("saved", path)
    except OSError:
        pass
    return ws


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", nargs="?"); ap.add_argument("output", nargs="?")
    ap.add_argument("--style", default="volt-box"); ap.add_argument("--list", action="store_true")
    ap.add_argument("--words"); ap.add_argument("--keys", help="comma list of words to emphasise")
    ap.add_argument("--opt", action="append", default=[], help="key=value")
    ap.add_argument("--model", default="small"); ap.add_argument("--lang")
    ap.add_argument("--width", type=int); ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float)
    a = ap.parse_args()
    if a.list or not a.input:
        for s in REGISTRY.values():
            print(f"{s.name:14} {s.max_words} words/line  {s.summary}\n{'':16}options: {s.options}")
        return
    if a.style not in REGISTRY: sys.exit(f"unknown style '{a.style}'. Run: python caps.py --list")
    opts = dict(o.partition("=")[::2] for o in a.opt)
    keys = [k.strip() for k in a.keys.split(",")] if a.keys else None
    draw = captioner(a.style, words_for(a.input, a.words, a.model, a.lang), opts, keys)
    render(a.input, a.output, draw, width=a.width, t0=a.t0, t1=a.t1)
    print("wrote", a.output)


if __name__ == "__main__":
    main()
