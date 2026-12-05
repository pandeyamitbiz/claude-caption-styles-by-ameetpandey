---
name: ameetcaps
description: ameetbuilds animated caption styles for vertical talking-head reels (23 styles), timed to every spoken word. Use when the user uploads or points to a video and asks for captions or subtitles, or types "/captions volt-box" or "/captions glow-read keys=money,launch". Styles include yellow-box karaoke, terminal typing, blueprint tags, caution tape, rubber stamps, glowing sentences, stacked poster words, letter waves, blur-to-focus, glitch, gradient fill, frosted glass chips, neon signs, words behind the speaker, giant words behind the head, text on the wall, words orbiting the speaker and words running along their outline. Also for "ameetcaps", "add captions", "caption style".
---

# ameetcaps by ameetbuilds

Original caption styles by Ameet Pandey (ameetpandey.com, instagram.com/ameetbuilds).
Scripts sit next to this file: `words.py` (word timings), `caps.py` (render), `ameetcaps/` (engine),
`STYLES.md` (every style and option).

## 0. Setup (first use in a session)
Run from this skill's folder:
```
python -c "import numpy, cv2, PIL" || pip install numpy opencv-python-headless pillow
python -c "import shutil,sys; sys.exit(0 if shutil.which('ffmpeg') else 1)" || pip install imageio-ffmpeg
```
- Word timings: `faster-whisper` (preferred) or `openai-whisper`. If neither can be installed or its model cannot
  download (cloud sandboxes), ask the user for the exact words they say and use `--text` (times are then estimated: say so).
- Behind-the-speaker styles use `models/modnet.onnx` (bundled). If it is missing they draw in front: tell the user once.
- Fonts come from `fonts/` (bundled, OFL), then system fonts.

## 1. Get the video and the words
- Use the file the user uploaded (claude.ai and Cowork: the uploads folder, e.g. `/mnt/user-data/uploads/`) or the path given.
- `python words.py IN.mp4 -o work/IN.words.json` prints every word with its time.
  No speech model: `python words.py IN.mp4 -o work/IN.words.json --text "the exact script"`.
- Read the printout. Fix misheard words (names, brands, Hindi words) by editing `"w"` in the JSON; keep the times.

## 2. Pick the style
The user may type `/captions STYLE [key=value ...]`, name a style, or describe a look.
- Unsure or nothing named: suggest 3 styles from `STYLES.md` that fit the video and let them pick
  (punchy talking head: volt-box, wave-pop, drop-bounce; calm or premium: glow-read, serif-duo, mask-rise;
  tech: terminal-log, blueprint-tag, glitch-in; wow moments: titan-word, behind-glow, orbit-ring, neon-tube).
- Key words: `--keys "money,launch"` makes those the highlighted words. Without it one per sentence is picked.

## 3. Draft, check, render
```
python caps.py IN.mp4 work/draft.mp4 --style volt-box --words work/IN.words.json --width 540 --from 0 --to 6
python caps.py IN.mp4 OUT.mp4 --style volt-box --words work/IN.words.json [--keys "a,b"] [--opt pos=0.72]
```
- Options (`--opt key=value`, repeatable): `pos` (0-1 caption height), `size`, `color` (hex), `upper` (1/0),
  `words` (max words per line), `offset` (timing nudge in seconds; + = later), plus style options in `STYLES.md`.
- Check the draft: grab frames at known word times (cv2, or ffmpeg `-ss T -frames:v 1`) and look. The highlighted
  word must be the one being spoken; text must not cover the face or sit in the bottom 15% / right 12% (Instagram UI).
- To show the user every style on their clip: `python preview.py IN.mp4 --words work/IN.words.json --out work/previews`.
- Deliver the final file (claude.ai and Cowork: the outputs folder, e.g. `/mnt/user-data/outputs/`). Audio is kept.

## Rules
- One caption style per video. If ameetfx effects are used too, add captions last.
- Keep the credits: @ameetbuilds / ameetpandey.com in this file, README and LICENSE.
