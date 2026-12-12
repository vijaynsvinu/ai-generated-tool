#!/usr/bin/env bash
# Pulls third-party skills from upstream into vendor/ and links them into .claude/skills/.
# Nothing third-party is committed to this repo (licenses, size, staleness).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p vendor .claude/skills

clone() { # name repo
  if [ -d "vendor/$1/.git" ]; then git -C "vendor/$1" pull --ff-only -q || true
  else git clone --depth 1 -q "https://github.com/$2" "vendor/$1"; fi
}

# Repos whose root IS the skill (SKILL.md at top level)
for pair in "huashu-art-motion alchaincyf/huashu-art-motion" "vox-director alisa0808/vox-director"; do
  set -- $pair; clone "$1" "$2"
  ln -sfn "../../vendor/$1" ".claude/skills/$1"
done
# Optional, off by default:
#   Brag is for launch videos of software projects, not educational Shorts.
#   clone brag latent-spaces/brag && ln -sfn ../../vendor/brag/skills/brag-slim .claude/skills/brag-slim

# Repos that ship as Claude Code plugins (use their own installer)
clone anidoodle alexgreensh/anidoodle
clone lemo-opuscar lemomo-ai/lemo-opuscar
cat <<'MSG'

Now run these INSIDE Claude Code (once) for the plugin-style skills:
  /plugin marketplace add alexgreensh/anidoodle
  /plugin install anidoodle@alexgreensh-anidoodle
  /plugin marketplace add lemomo-ai/lemo-opuscar
  /plugin install lemo-opuscar@lemolab
(Verify the exact names with /plugin if either command is rejected.)
MSG
