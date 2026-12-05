"""Make a words file (word-level timings) for a video, then check it before captioning.

  python words.py IN.mp4 [-o IN.words.json] [--model small|medium] [--lang en]
  python words.py IN.mp4 --text "the exact words spoken"   (no speech model: times are estimated from the audio)
Prints the transcript with times. Fix any misheard word by editing "w" in the JSON (keep s/e).
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ameetcaps import W  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("input"); ap.add_argument("-o", "--out"); ap.add_argument("--model", default="small")
ap.add_argument("--lang"); ap.add_argument("--text", help="script to time against the audio instead of transcribing")
a = ap.parse_args()
out = a.out or os.path.splitext(a.input)[0] + ".words.json"
if a.text:
    ws = W.align_text(a.input, a.text)
else:
    try:
        ws = W.transcribe(a.input, a.model, a.lang)
    except Exception as e:  # no whisper package or no model download in this sandbox
        sys.exit(f"transcription unavailable ({type(e).__name__}: {e}). Ask for the script and rerun with --text")
W.save(ws, out)
for w in ws: print(f"{w['s']:6.2f}-{w['e']:6.2f}  {w['w']}")
print("saved", out, f"({len(ws)} words)")
