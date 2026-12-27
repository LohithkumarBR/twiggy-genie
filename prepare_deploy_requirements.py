"""Regenerate requirements from the working venv for Linux deployment."""
import subprocess
import sys
from pathlib import Path

if sys.prefix == sys.base_prefix:
    raise SystemExit("Activate your project's venv first.")
lines = subprocess.check_output([sys.executable,"-m","pip","freeze"],text=True).splitlines()
packages = []
for line in lines:
    # Platform-specific and local editable requirements need manual review.
    if line.lower().startswith(("pywin32==","pypiwin32==","pywinpty==")):
        continue
    if line.startswith("-e ") or " @ file:" in line.lower():
        raise SystemExit("Local/editable dependency found; replace it with a deployable version: " + line)
    packages.append(line)
Path("requirements.txt").write_text("\n".join(packages)+"\n",encoding="utf-8")
print(f"Wrote {len(packages)} dependencies to requirements.txt; review before committing.")
