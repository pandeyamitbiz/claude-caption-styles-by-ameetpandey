# ameetcaps: caption styles skill for Claude

23 original animated caption styles for vertical talking-head reels, timed to every word you say. Made by **ameetbuilds**.
[ameetpandey.com](https://ameetpandey.com) · [Instagram @ameetbuilds](https://www.instagram.com/ameetbuilds)

## How it works
1. **Add the skill** (once, see below).
2. **Upload your raw video** in the chat (or give Claude Code its path).
3. **Ask for a style**:
   ```
   /captions volt-box
   /captions glow-read keys=money,launch
   /captions titan-word
   ```
   Claude transcribes your words, renders a quick draft, checks the timing and gives you the final video.
   Not sure which? Ask "suggest a caption style" and pick from three.

All styles and options: [skills/ameetcaps/STYLES.md](skills/ameetcaps/STYLES.md).

| Punchy | Calm / premium | Tech | Behind you (cut-out) |
|---|---|---|---|
| volt-box, wave-pop, drop-bounce, stamp-word, hazard-strip, gradient-flow, slice-swap, depth-zoom, scale-stack | glow-read, serif-duo, mask-rise, focus-pull, glass-chip | terminal-log, blueprint-tag, glitch-in | behind-glow, titan-word, wall-print, orbit-ring, neon-tube, contour-run |

## Add the skill
**Claude Code (CLI or desktop app)**
```
/plugin marketplace add pandeyamitbiz/claude-caption-styles-by-ameetpandey
/plugin install ameetcaps@ameetbuilds-captions
```
To get new styles automatically, turn on auto-update for this marketplace in `/plugin` > Marketplaces, or run `/plugin marketplace update ameetbuilds-captions` from time to time.
Needs Python 3.10+, ffmpeg (or `pip install imageio-ffmpeg`) and, for word timings, `pip install faster-whisper`.

**Claude chat, Projects and Cowork**
1. Download `ameetcaps-skill.zip` from this repo's latest release.
2. In Claude: Settings > Capabilities > Skills > Upload skill, and pick the zip. Code execution must be on.
3. Upload a video in any chat and type `/captions volt-box`. If the sandbox cannot run a speech model, Claude asks you for the words you say and times them to your audio.

## Notes
- Behind-you styles use the bundled MODNet cut-out model in `skills/ameetcaps/models/`.
- Pairs with the video effects skill: [claude-video-effects-by-ameetpandey](https://github.com/pandeyamitbiz/claude-video-effects-by-ameetpandey). Add captions last.

Made by Ameet Pandey (ameetbuilds). Free to use for your own videos, not for commercial use: see LICENSE. Bundled fonts (OFL 1.1) and the MODNet cut-out model (Apache 2.0) keep their own licenses.

## For developers
- Engine: `skills/ameetcaps/ameetcaps/` (one `@style` function per style). CLI: `python skills/ameetcaps/caps.py IN.mp4 OUT.mp4 --style volt-box`.
- Word timings: `python skills/ameetcaps/words.py IN.mp4` (or `--text "script"` without a speech model).
- Preview every style on a clip: `python skills/ameetcaps/preview.py my.mp4`.
- After adding styles: `python build_zip.py` refreshes `STYLES.md` and builds `dist/ameetcaps-skill.zip` for the release. Local Claude Code link on Windows: `install-skill.ps1`.
