"""Build the claude.ai skill zip: python build_zip.py -> dist/ameetcaps-skill.zip (ameetcaps/ at the root).
Upload it in Claude > Settings > Capabilities > Skills, or attach it to a GitHub release."""
import os, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); SK = os.path.join(HERE, "skills", "ameetcaps")
os.makedirs(os.path.join(HERE, "dist"), exist_ok=True); z = os.path.join(HERE, "dist", "ameetcaps-skill.zip")
with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(SK):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", "out", "work")]
        for f in files:
            full = os.path.join(root, f); zf.write(full, os.path.join("ameetcaps", os.path.relpath(full, SK)))
print("zip", z, os.path.getsize(z) // 1024, "KB")
