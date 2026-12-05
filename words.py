"""Make a words file (word-level timings) for a video, then check it before captioning.

  python words.py IN.mp4 [-o IN.words.json] [--model small|medium] [--lang en]
Prints the transcript with times. Fix any misheard word by editing "w" in the JSON (keep s/e).
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ameetcaps import W  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("input"); ap.add_argument("-o", "--out"); ap.add_argument("--model", default="small")
ap.add_argument("--lang")
a = ap.parse_args()
out = a.out or os.path.splitext(a.input)[0] + ".words.json"
ws = W.transcribe(a.input, a.model, a.lang)
W.save(ws, out)
for w in ws: print(f"{w['s']:6.2f}-{w['e']:6.2f}  {w['w']}")
print("saved", out, f"({len(ws)} words)")
