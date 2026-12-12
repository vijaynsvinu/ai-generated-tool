#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v ffmpeg >/dev/null || { echo "Install ffmpeg first (Lemo needs ffmpeg 7+)."; exit 1; }

# Find a working Python: python3, python, or the Windows launcher `py`.
# (Windows Store alias stubs exist but fail, so test by actually running them.)
PY=""
for cand in python3 python py; do
  if command -v "$cand" >/dev/null 2>&1 && "$cand" -c "import sys" >/dev/null 2>&1; then
    PY="$cand"; break
  fi
done
[ -n "$PY" ] || { echo "No working Python found (tried python3, python, py). Install Python 3."; exit 1; }
echo "Using Python: $PY"

"$PY" -m venv .venv
# venv layout: Scripts/ on Windows, bin/ on Linux/macOS
if [ -f .venv/Scripts/activate ]; then
  ACTIVATE=.venv/Scripts/activate
else
  ACTIVATE=.venv/bin/activate
fi
. "$ACTIVATE"
python -m pip install -U pip
python -m pip install -r requirements.txt
bash scripts/install_skills.sh
echo "Done. Activate with: source $ACTIVATE   then run: claude"
