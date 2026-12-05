"""Refresh skills/ameetcaps/STYLES.md and build the claude.ai skill zip.

  python build_zip.py   ->  dist/ameetcaps-skill.zip  (ameetcaps/ at the zip root)

Upload the zip in Claude > Settings > Capabilities > Skills, or attach it to a GitHub release.
"""
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "skills", "ameetcaps")
sys.path.insert(0, SK)
BEHIND = {"behind-glow", "wall-print", "orbit-ring", "neon-tube", "titan-word", "contour-run"}


def styles_md():
    from ameetcaps import REGISTRY
    out = [f"# ameetcaps caption styles ({len(REGISTRY)})\n",
           "Use as `/captions STYLE` or `caps.py --style STYLE` (see SKILL.md). * = text sits behind the speaker "
           "(uses the bundled cut-out model). By ameetbuilds: ameetpandey.com.\n",
           "Every style also takes `pos`, `size`, `color`, `upper`, `words` and `offset` (`--opt key=value`).\n",
           "| Style | What it does | Words per line | Options |", "|---|---|---|---|"]
    for s in REGISTRY.values():
        out.append(f"| `{s.name}`{' *' if s.name in BEHIND else ''} | {s.summary} | {s.max_words} | {s.options or '-'} |")
    return "\n".join(out) + "\n"


def main():
    with open(os.path.join(SK, "STYLES.md"), "w", encoding="utf-8") as fh: fh.write(styles_md())
    os.makedirs(os.path.join(HERE, "dist"), exist_ok=True)
    z = os.path.join(HERE, "dist", "ameetcaps-skill.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(SK):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", "out", "work")]
            for f in files:
                full = os.path.join(root, f)
                zf.write(full, os.path.join("ameetcaps", os.path.relpath(full, SK)))
    print("STYLES.md refreshed | zip", z, os.path.getsize(z) // 1024, "KB")


if __name__ == "__main__":
    main()
