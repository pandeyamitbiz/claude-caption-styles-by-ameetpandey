# ameetcaps

Animated caption styles for vertical talking-head reels, made by **ameetbuilds**.
[ameetpandey.com](https://ameetpandey.com) · [Instagram @ameetbuilds](https://www.instagram.com/ameetbuilds)

Every style is timed to each spoken word from a local transcript.

## Quick start
```
pip install -r requirements.txt            # plus ffmpeg on PATH, and faster-whisper or openai-whisper
python words.py in.mp4                     # -> in.words.json (fix any misheard word in it)
python caps.py --list
python caps.py in.mp4 out.mp4 --style volt-box --keys "editor"
python preview.py in.mp4                   # every style on the same lines -> out/previews/
```
Use it from Claude Code with the skill in `SKILL.md` (install: `powershell -File install-skill.ps1`).

## Styles (batch 1)
| Style | What it does | Words per line |
|---|---|---|
| `volt-box` | Bold caps with an ink outline; a volt yellow box slides to each word as you say it | 3 |
| `terminal-log` | Dark terminal card; words type out in mono with a blinking volt cursor, key words in volt | 5 |
| `blueprint-tag` | Blueprint-grid tag in mono caps; the spoken word gets corner marks and a dimension line with its length in seconds | 4 |
| `hazard-strip` | Tilted yellow-and-black caution strip slides in; words land on it as spoken, key words in red | 3 |
| `stamp-word` | One word at a time, slammed down; key words turn into a red ink stamp with a shake | 1 |
| `glow-read` | Whole sentence in clean sentence case; each word lights up with a volt glow and an underline that fills | 6 |
| `scale-stack` | One word per row, each scaled to the same block width so the line stacks into a poster; key word in volt | 3 |

## Styles (batch 2: high motion)
| Style | What it does | Words per line |
|---|---|---|
| `wave-pop` | Letters spring up one after another in a wave as each word is said; spoken word in volt | 3 |
| `mask-rise` | Clean bold words rise from behind an invisible line as spoken, then lift away; an accent rule draws in | 4 |
| `focus-pull` | The line waits soft and blurred; each word snaps into sharp focus as you say it | 4 |
| `slice-swap` | Each line arrives cut in two, halves sliding in from opposite sides; spoken word in volt | 3 |
| `gradient-flow` | Words punch in one by one; the spoken word fills with a moving volt-orange-pink gradient | 3 |
| `depth-zoom` | Each line flies in from deep in the frame and leaves by rushing past the camera | 3 |
| `glitch-in` | Each word glitches in with an RGB split and slice jitter, then locks clean | 3 |

Common options (`--opt key=value`): `pos` (0-1 height), `size`, `color` (accent hex), `upper` (1/0), `words` (max per line), `offset` (timing nudge in seconds).

## Words file
`{"words": [{"w": "This", "s": 1.00, "e": 1.40}, ...]}`, times in seconds. Lines break on sentence ends, pauses over 0.45s and the style's word limit, and never end on "the", "a", "to" and similar.

## Layout
- `ameetcaps/core.py` frame I/O, fonts, text plates, compositing
- `ameetcaps/words.py` transcription, key words, line splitting
- `ameetcaps/styles.py` batch 1 styles, `ameetcaps/styles2.py` batch 2
- `caps.py` CLI, `words.py` transcript CLI, `preview.py` previews
