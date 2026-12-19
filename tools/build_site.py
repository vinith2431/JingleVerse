"""Build the Amplify archive from this checkout without contacting AWS."""

from pathlib import Path
import subprocess
import zipfile

root = Path(__file__).resolve().parents[1]
frontend = root / "frontend"
for args in (["ci"], ["run", "build"]):
    subprocess.run(["npm", *args], cwd=frontend, check=True)
dist = frontend / "dist"
if not (dist / "index.html").is_file():
    raise SystemExit("Missing frontend build")
target = root / "site.zip"
with zipfile.ZipFile(target.with_suffix(".partial"), "w", zipfile.ZIP_DEFLATED) as out:
    for path in sorted(dist.rglob("*")):
        if path.is_file():
            out.write(path, path.relative_to(dist))
target.with_suffix(".partial").replace(target)
