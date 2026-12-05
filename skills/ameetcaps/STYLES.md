# ameetcaps caption styles (23)

Use as `/captions STYLE` or `caps.py --style STYLE` (see SKILL.md). * = text sits behind the speaker (uses the bundled cut-out model). By ameetbuilds: ameetpandey.com.

Every style also takes `pos`, `size`, `color`, `upper`, `words` and `offset` (`--opt key=value`).

| Style | What it does | Words per line | Options |
|---|---|---|---|
| `volt-box` | Bold caps, a volt yellow box slides from word to word as you say it | 3 | color (box hex), pos, size |
| `terminal-log` | Dark terminal card, your words type out in mono as you say them, volt cursor | 5 | color (prompt/key hex), pos, size |
| `blueprint-tag` | Blueprint grid tag in mono caps; the spoken word gets corner marks and a measured dimension line | 4 | color (label hex), pos, size |
| `hazard-strip` | Words land on a tilted yellow-and-black caution strip as you say them; key words in red | 3 | color (key word hex), angle (default -3), pos, size |
| `stamp-word` | One word at a time, slammed down like a rubber stamp; key words become a red ink stamp | 1 | color (stamp hex), pos, size |
| `glow-read` | Clean sentence on screen, each word lights up as you say it with a volt glow and underline | 6 | color (glow hex), pos, size |
| `scale-stack` | Each word gets its own row, sized to one block width, stacking up as you speak; key word in volt | 3 | color (key hex), pos (bottom of the block, default 0.82), size |
| `wave-pop` | Letters spring up one after another in a wave as each word is said; the spoken word glows volt | 3 | color (active hex), pos, size |
| `mask-rise` | Clean bold words rise up from behind an invisible line as you say them, then lift away together | 4 | color (key hex), pos, size |
| `focus-pull` | The whole line waits soft and blurred; each word snaps into sharp focus as you say it | 4 | color (key hex), pos, size |
| `slice-swap` | Each line arrives cut in two, top and bottom halves sliding in from opposite sides; the spoken word goes volt | 3 | color (active hex), pos, size |
| `gradient-flow` | Words punch in one by one; the spoken word fills with a moving volt-orange-pink gradient | 3 | pos, size |
| `depth-zoom` | Each line flies in from deep in the frame and leaves by rushing past the camera; spoken word in volt | 3 | color (active hex), pos, size |
| `glitch-in` | Each word glitches in with an RGB split and slice jitter, then locks clean; key words in volt | 3 | color (key hex), pos, size |
| `glass-chip` | Frosted-glass pill with a little UI icon (toggle, play, check, spark); words fill in as spoken, key word in serif | 4 | color (icon hex), pos, size |
| `behind-glow` * | Words float behind your head; the key word arrives as a big glowing italic serif you stand in front of | 4 | color (glow hex), size |
| `wall-print` * | Your words are printed on the wall behind you in perspective, lit by the room, with you in front | 3 | color (paint hex), side (left|right), size |
| `orbit-ring` * | Your words circle around you on a tilted ring, passing behind you and in front of you | 4 | color (active hex), speed (deg/s, default 50), size |
| `neon-tube` * | Neon-tube outline letters glowing on the wall behind you; each word flickers on as you say it | 3 | color (neon hex, default pink), behind (1/0), pos, size |
| `titan-word` * | The key word rises as a giant word behind you, filling the frame; the rest of the line sits small above it | 4 | color (giant word hex), size |
| `contour-run` * | A glowing line traces your outline and your words run along it, over your shoulders and head | 6 | color (line hex), size |
| `serif-duo` | Two-tier type: small spaced sans words, then the key word big in a warm italic serif that wipes in | 4 | color (serif hex), pos, size |
| `drop-bounce` | Words drop in from above and bounce to rest with a squash; the spoken word in volt | 3 | color (active hex), pos, size |
