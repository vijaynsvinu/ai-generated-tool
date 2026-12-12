#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v ffmpeg >/dev/null || { echo "Install ffmpeg first (Lemo needs ffmpeg 7+)."; exit 1; }
python3 -m venv .venv
. .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
bash scripts/install_skills.sh
echo "Done. Activate with: source .venv/bin/activate   then run: claude"
