---
name: ameetcaps
description: ameetbuilds animated caption styles for vertical talking-head reels, timed to every spoken word - volt-box (yellow box jumps word to word), terminal-log (words type out in a terminal card), blueprint-tag (blueprint grid tag with measured words), hazard-strip (caution-tape strip), stamp-word (one word at a time, rubber-stamp slam), glow-read (sentence lights up word by word), scale-stack (stacked block of words), and high-motion wave-pop (letters spring up), mask-rise (words rise from behind a line), focus-pull (blur to sharp), slice-swap (halves slide in), gradient-flow (moving gradient on the spoken word), depth-zoom (fly in, rush past), glitch-in (RGB glitch), and depth/wall looks glass-chip (frosted glass pill), behind-glow (glowing serif behind the head), wall-print (text on the wall), orbit-ring (words circle the speaker), neon-tube (neon sign on the wall), titan-word (giant word behind), contour-run (words run along the outline), serif-duo (sans + italic serif) and drop-bounce. Use when the user wants captions, subtitles or animated text on a reel or short, or says "ameetcaps", "add captions", "caption style".
---

# ameetcaps (by ameetbuilds)

Original caption styles by Ameet Pandey: ameetpandey.com, instagram.com/ameetbuilds.
Engine: Python (numpy, opencv-python, pillow) + ffmpeg. Code lives next to this file.

## 1. Check the setup (once per machine)
- `ffmpeg -version` works, and `python -c "import numpy, cv2, PIL"` works. If not: `pip install -r requirements.txt`.
- Word timings need faster-whisper (preferred, models cached in `~/.cache/huggingface`) or openai-whisper.
  Do not install or repair Python environments without asking the user.

- Behind-the-speaker styles use `models/modnet.onnx` (bundled; or `AMEETCAPS_MATTE`). If it is missing they draw in front: say so.

## 2. Get the words
1. `python words.py IN.mp4` writes `IN.words.json` and prints every word with its time.
2. Read the printout. Fix misheard words (brand names, Hindi words) by editing `"w"` in the JSON; keep the times.
3. Ask which words matter if the user has a point to land; pass them as `--keys`. Without it one key word per sentence is picked (numbers first, then the longest real word).

## 3. Pick a style, draft, check, render
- See all styles: `python caps.py --list`. To show the user, `python preview.py IN.mp4` renders every style on the same lines plus `out/previews/_montage.mp4` and `_sheet.jpg`.
- Draft: `python caps.py IN.mp4 out/draft.mp4 --style volt-box --width 540 --from 0 --to 6`
- Options: `--keys "editor,effects"`, `--opt pos=0.72` (caption height 0-1), `--opt size=1.1`, `--opt color=#2F6BFF`, `--opt upper=0`, `--opt words=2` (max words per line), `--opt offset=-0.05` (timing nudge, seconds).
- Check frames at known word times: `ffmpeg -ss <t> -i out/draft.mp4 -frames:v 1 out/check.jpg`, then look. The spoken word must be the highlighted one; text must not cover the face or sit under the Instagram UI (bottom 15%, right 12%).
- Final: same command without `--width`/`--from`/`--to`. Audio is copied from the input.

## Rules
- One caption style per video. Put captions on last, after ameetfx effects, so nothing covers them.
- Keep the face clear: raise `pos` only if the face is low in frame.
- Credits stay: @ameetbuilds / ameetpandey.com in this file and the README.
