"""Render a labelled preview of each caption style on the same spoken span, a montage and a sheet.

  python preview.py SOURCE.mp4 [--words SOURCE.words.json] [--only a,b] [--from 0.8 --to 6.9] [--width 540]
Writes out/previews/<style>.mp4, out/previews/_montage.mp4 and out/previews/_sheet.jpg
"""
import argparse, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from ameetcaps import REGISTRY, captioner, render, W
from ameetcaps.core import BRAND, FFMPEG, over, text_rgba


def label(name):
    def extra(img, t, ctx):
        u = ctx["u"]; tag = text_rgba(name, "mono", int(40 * u), BRAND["ink"], 0, pad=int(14 * u))
        bg = tag.copy(); bg[..., :3] = BRAND["volt"]; bg[..., 3] = 255
        over(img, bg, int(24 * u), int(24 * u)); return over(img, tag, int(24 * u), int(24 * u))
    return extra


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("--words")
    ap.add_argument("--only", default=""); ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--from", dest="t0", type=float, default=0.8); ap.add_argument("--to", dest="t1", type=float, default=6.9)
    ap.add_argument("--sheet-at", type=float, default=5.35); ap.add_argument("--out", default="out/previews")
    ap.add_argument("--keep", action="store_true", help="reuse previews already rendered")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    ws = W.load(a.words or os.path.splitext(a.src)[0] + ".words.json")
    names = [n for n in REGISTRY if not a.only or n in a.only.split(",")]
    clips, thumbs = [], []
    for n in names:
        dst = os.path.join(a.out, f"{n}.mp4"); print("render", n)
        if not (a.keep and os.path.exists(dst)): render(a.src, dst, captioner(n, ws), width=a.width, t0=a.t0, t1=a.t1, fps=30, crf=22, log=None, extra=label(n))
        clips.append(dst)
        cap = cv2.VideoCapture(dst); cap.set(cv2.CAP_PROP_POS_MSEC, (a.sheet_at - a.t0) * 1000)
        ok, fr = cap.read(); cap.release()
        if ok: thumbs.append(cv2.resize(fr, (270, int(270 * fr.shape[0] / fr.shape[1]))))
    lst = os.path.join(a.out, "_list.txt")
    with open(lst, "w") as fh: fh.writelines(f"file '{os.path.abspath(c)}'\n" for c in clips)
    subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264",
                    "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", os.path.join(a.out, "_montage.mp4")], check=True)
    cols = min(4, len(thumbs)); rows = [thumbs[i:i + cols] for i in range(0, len(thumbs), cols)]
    rows[-1] += [np.zeros_like(thumbs[0])] * (cols - len(rows[-1]))
    cv2.imwrite(os.path.join(a.out, "_sheet.jpg"), np.vstack([np.hstack(r) for r in rows]), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print("done:", len(clips), "previews")


if __name__ == "__main__": main()
