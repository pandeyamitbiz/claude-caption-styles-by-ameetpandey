"""Word timings: transcribe a clip, load/save a words file, split words into caption lines and
pick the key word of each phrase. Original code for ameetbuilds (ameetpandey.com).

Words file (JSON): {"words": [{"w": "This", "s": 12.34, "e": 12.46}, ...]}  (seconds)
"""
from __future__ import annotations
import json
import re
import subprocess
import sys
import types

STOP = set("""a an the and or but so if then than to of in on at by for with from as is am are was were be been
being it its it's this that these those i me my we our you your he she they them their his her him us do does did
done have has had just not no yes can could will would should really very also too all any some more most much
many what when where who why how which there here about into over out up down off only own same such get got
let's lets i'm you're we're they're don't can't won't that's it's""".split())


WEAK = set("a an the to of in on at by for with and or but my your our their his her its this that is".split())


def _clean(w):
    return re.sub(r"[^\w'%₹$€£#@+.-]", "", w).strip(".-")


# ---------------------------------------------------------------- transcribe
def _audio(path, sr=16000):
    import numpy as np
    from .core import FFMPEG
    pcm = subprocess.run([FFMPEG, "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0


def transcribe(path, model="small", lang=None, log=print):
    """Word-level transcript. Uses faster-whisper when installed, else openai-whisper.
    Audio is decoded with ffmpeg, so neither needs its own audio backend."""
    audio = _audio(path)
    words = []
    try:
        try:
            import faster_whisper  # noqa: F401
        except ImportError as e:  # its PyAV import is only for decoding, which ffmpeg does here
            if "av" not in str(e): raise
            sys.modules.setdefault("av", types.ModuleType("av"))
        from faster_whisper import WhisperModel
        log and log(f"transcribing with faster-whisper ({model})")
        m = WhisperModel(model, device="cpu", compute_type="int8")
        segs, _ = m.transcribe(audio, word_timestamps=True, language=lang, vad_filter=False)
        for s in segs:
            for w in s.words or []:
                words.append({"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)})
    except ImportError:
        import whisper
        log and log(f"transcribing with openai-whisper ({model})")
        m = whisper.load_model(model)
        r = m.transcribe(audio, word_timestamps=True, language=lang)
        for s in r["segments"]:
            for w in s.get("words", []):
                words.append({"w": w["word"].strip(), "s": round(w["start"], 3), "e": round(w["end"], 3)})
    return [w for w in words if w["w"]]


def align_text(path, text, sr=16000):
    """No speech model? Spread a known script over the voiced parts of the audio.
    Each word gets time in proportion to its length; pauses in the audio stay pauses."""
    import numpy as np
    a = _audio(path, sr); hop = sr // 50  # 20 ms frames
    n = len(a) // hop
    if n == 0: return []
    rms = np.sqrt((a[: n * hop].reshape(n, hop) ** 2).mean(1))
    thr = max(np.percentile(rms, 15) * 3, np.percentile(rms, 90) * 0.12, 1e-3)
    on = rms > thr
    segs, i = [], 0
    while i < n:
        if on[i]:
            j = i
            while j < n and (on[j] or (j + 8 < n and on[j:j + 8].any())): j += 1  # bridge gaps < 160 ms
            if j - i >= 4: segs.append((i * 0.02, j * 0.02))
            i = j
        i += 1
    toks = [t for t in text.split() if t.strip()]
    if not segs or not toks: return []
    total = sum(e - s for s, e in segs); wts = [len(_clean(t)) + 1.5 for t in toks]; W = sum(wts)

    def at(v):  # voiced-time offset -> clip time
        for s, e in segs:
            if v <= e - s: return s + v
            v -= e - s
        return segs[-1][1]
    out, acc = [], 0.0
    for t, w in zip(toks, wts):
        d = total * w / W
        out.append({"w": t, "s": round(at(acc + 0.001), 3), "e": round(at(acc + d * 0.92), 3)}); acc += d
    return out


def load(path):
    with open(path, encoding="utf-8") as fh:
        j = json.load(fh)
    return j["words"] if isinstance(j, dict) else j


def save(words, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"words": words}, fh, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- key words
def mark_keys(words, keys=None):
    """Sets w["key"]. With `keys` (list of words) only those; otherwise one per phrase:
    a number, or the longest word that is not a filler word (5+ letters)."""
    if keys:
        want = {k.lower() for k in keys}
        for w in words: w["key"] = _clean(w["w"]).lower() in want
        return words
    phrase = []

    def close():
        if not phrase: return
        nums = [w for w in phrase if re.search(r"\d", w["w"])]
        cands = nums or [w for w in phrase if _clean(w["w"]).lower() not in STOP and len(_clean(w["w"])) >= 5]
        if cands: max(cands, key=lambda w: (bool(re.search(r"\d", w["w"])), len(_clean(w["w"]))))["key"] = True
        phrase.clear()

    for i, w in enumerate(words):
        w["key"] = False
        if phrase and w["s"] - phrase[-1]["e"] > 0.6: close()
        phrase.append(w)
        if re.search(r"[.!?]$", w["w"]): close()
    close()
    return words


# ---------------------------------------------------------------- lines
def chunk(words, max_words=3, max_chars=18, gap=0.45, hold=0.6):
    """Group words into caption lines. A line breaks on max words/characters, a pause longer than
    `gap`, or the end of a sentence/clause. Each line: {"words": [...], "s", "e"}."""
    lines, cur = [], []

    def push():
        if cur: lines.append({"words": list(cur)}); cur.clear()

    for w in words:
        if cur:
            n = sum(len(x["w"]) + 1 for x in cur) + len(w["w"])
            if len(cur) >= max_words or n > max_chars or w["s"] - cur[-1]["e"] > gap:
                carry = []
                if len(cur) > 1 and _clean(cur[-1]["w"]).lower() in WEAK and w["s"] - cur[-1]["e"] <= gap:
                    carry = [cur.pop()]  # never end a line on "the", "a", "to"...
                push(); cur.extend(carry)
        cur.append(w)
        if re.search(r"[.!?,;:]$", w["w"]): push()
    push()
    for i, ln in enumerate(lines):
        ln["s"] = ln["words"][0]["s"] - 0.06
        nxt = lines[i + 1]["words"][0]["s"] - 0.06 if i + 1 < len(lines) else 1e9
        ln["e"] = min(nxt, ln["words"][-1]["e"] + hold)
        ln["i"] = i
    return lines


def active(line, t):
    """Index of the word being spoken at t (the last one that has started), -1 before the first."""
    k = -1
    for i, w in enumerate(line["words"]):
        if t >= w["s"]: k = i
    return k


def shown(text, upper):
    text = re.sub(r"[.,;:]+$", "", text)  # captions drop trailing full stops and commas
    return text.upper() if upper else text
