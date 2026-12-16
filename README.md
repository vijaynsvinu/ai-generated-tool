# Faceless Shorts Studio

Claude Code project for an automated, faceless, educational YouTube Shorts channel.
Strategy and policy notes: `docs/strategy.md`. Licence notes: `docs/licenses.md`.

## Setup (once, on your machine)

```bash
git clone <this repo> && cd faceless-shorts-studio
bash scripts/setup.sh          # venv, Manim, and pulls the third-party skills into vendor/
claude                         # start Claude Code in this folder
```
Inside Claude Code run the four `/plugin ...` lines that `install_skills.sh` prints (Anidoodle and Lemo-Opuscar).
You need `ffmpeg` (7+ if you will use Lemo), Python 3.11+, Node 20+.

## What is in the skills section

`.claude/skills/` (committed, ours):
| Skill | Use it to |
|---|---|
| `shorts-research` | find and score topics, build the sourced fact table |
| `shorts-script` | write the 45 s beat script |
| `shorts-scenes` | map beats to renderers and timings |
| `shorts-render-manim` | write/render 1080x1920 Manim scenes |
| `shorts-qa` | fact, policy, copyright, audio/video gate |
| `shorts-publish` | private upload + logging |
| `shorts-render-art` | hand-drawn (Anidoodle) and animated-chart (huashu) scenes |
| `shorts-sound-design` | music bed, sound effects, levels, licence log |

Third-party skills (linked from `vendor/`, not committed): `huashu-art-motion`, `vox-director` (paid API, off unless asked). Plugin installs: `anidoodle`, `lemo-opuscar` (heavy, use sparingly). `brag` is not used. Check `docs/licenses.md`: Lemo ships some non-commercial assets.

## How to work with it

Talk to Claude in plain language; each step maps to a skill.

1. **Fill the queue**: "Use shorts-research to find 10 topics for visual science Shorts and rank them."
2. **Pick one**: "Take topic 3. Build the fact table and try to refute it."
3. **Script**: "Use shorts-script. Show me the script before anything else." You approve or edit.
4. **Voice**: generate narration with your chosen TTS and save `voice.wav` and `words.json` (word timestamps). Not wired yet: pick a TTS and ask Claude to add `pipeline/voice.py`.
5. **Scenes + render**: "Use shorts-scenes, then render each scene." Claude runs Manim / Anidoodle / Huashu per scene into `out/<id>/clips/`.
6. **Compose**: `python -m pipeline.compose spec.json` (clips, voice, music, captions to `final.mp4`).
7. **QA**: "Run shorts-qa on out/<id>/final.mp4." Fix anything it flags.
8. **Publish (private)**: "Use shorts-publish." Review it in YouTube Studio, then make it public yourself.
9. **Weekly**: "Pull last week's analytics and update docs/learnings.md, then adjust the topic scoring."

Review every one of the first ~30 videos by hand. The point is original insight and visible variety, not volume (see strategy doc, inauthentic-content section).

## Pilot

`pilots/paper42/` holds the "fold paper 42 times" Short: facts, script, scene map, Manim scenes. `pytest -q tests` checks that the numbers in the script match `facts.py` and that compose/QA work on synthetic clips.

## Status (honest)

Tested: pilot facts, `pipeline/compose.py`, `pipeline/qa.py` (synthetic clips). NOT tested: Manim scenes, Anidoodle/Huashu renders, `upload.py`, plugin install commands, TTS (not chosen yet). YouTube API: unaudited projects may be locked private and have quota limits.


## Music (shorts-music)
`python -m pipeline.music_plan pilots/<topic>` -> approve the cue table -> `python -m pipeline.music_arc pilots/<topic>` -> `python -m pipeline.music_check pilots/<topic>` -> listen to the final mix. `pipeline.make` keeps the approved surreal bed by default; `--score arc` runs this planned score instead. Measured, not heard: a person must listen.

## Review loop (shorts-review)
`python -m pipeline.loop pilots/<topic> --video <rendered mp4>` measures the video and writes contact sheets; Claude reads them, scores them in `judged.json`, and each further `python -m pipeline.loop pilots/<topic>` applies at most 3 fixes and re-reviews. It ends at "ready for human review", never "approved". Locks: `pilots/<topic>/approved.json` and `"approved": true` on a scene. Details: skill `shorts-review`.

## One command (shorts-studio)
`python -m pipeline.studio` -> arrow-key menu: category -> 1 of 10 researched ideas -> improvement passes (1/5/10/15) -> the video is generated with live logs and ends at "ready for human review". Resume with `--resume <id>`.
Two paths, chosen automatically: **cli** (your terminal; headless `claude -p`, found on PATH, `CLAUDE_BIN` or the VS Code extension) and **claude-code** (run from inside a Claude Code session: no second Claude is started; thinking steps become task files in `pilots/<id>/handoff/`, exit code 10, the session does them and runs `--resume`). `--mode cli|claude-code` forces one.
Length follows the content (no time target, hard cap 3 min), the voice keeps one natural pace and ends with a closing silence, scenes render in parallel (`--jobs`), the music style varies per video (`pipeline/music.py` STYLES), and the review checks pace, ending, effects density and repeated music (skills `shorts-review-audio`, `shorts-review-story`).
