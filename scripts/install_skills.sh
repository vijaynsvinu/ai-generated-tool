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
for pair in "huashu-art-motion alchaincyf/huashu-art-motion"; do
  set -- $pair; clone "$1" "$2"
  ln -sfn "../../vendor/$1" ".claude/skills/$1"
done

# Repos that ship as Claude Code plugins (use their own installer)
clone anidoodle alexgreensh/anidoodle
cat <<'MSG'

Now run these INSIDE Claude Code (once) for the plugin-style skill:
  /plugin marketplace add alexgreensh/anidoodle
  /plugin install anidoodle@alexgreensh-anidoodle
(Verify the exact names with /plugin if a command is rejected.)
MSG
