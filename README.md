# Faceless Shorts Studio

Claude Code project for an automated, faceless, educational YouTube Shorts channel.
Rules and licences: `CLAUDE.md` and `docs/guardrails.md`. Old strategy notes: `docs/archive/strategy.md`. Restructure plan (in progress): `RESTRUCTURE.md`.

## Setup (once, on your machine)

```bash
git clone <this repo> && cd faceless-shorts-studio
bash scripts/setup.sh          # venv, Manim, and pulls the third-party skills into vendor/
claude                         # start Claude Code in this folder
```
Inside Claude Code run the `/plugin ...` lines that `install_skills.sh` prints (Anidoodle).
You need `ffmpeg`, Python 3.11+, Node 20+.

## Skills (`.claude/skills/`, committed, ours)
| Skill | Use it to |
|---|---|
| `shorts-studio` | the one-command flow: category -> idea -> finished video |
| `shorts-research` | find and score topics, build the sourced fact table |
| `shorts-script` | write the beat script (length follows the content) |
| `shorts-scenes` | map beats to renderers and timings |
| `shorts-brief` | step 1: category, hook type, duration (`brief.json` stage 1) |
| `shorts-visual-select` | step 4: Claude picks the visual type from the script (`brief.json` stage 2) |
| `visual-data-motion` | Manim 2D scenes (numbers, growth, geometry) |
| `visual-doodle-sketch` | hand-drawn Anidoodle and 3D films |
| `visual-kinetic-cards` | huashu charts / kinetic type (accents) |
| `shorts-visual-design` | hook, scene variety, 3D hero scenes, camera, emotion per beat |
| `shorts-sound-design` | music bed, sound effects, levels, licence log |
| `shorts-music` | planned score that follows the voice (optional, `--score arc`) |
| `shorts-captions` | animated word-synced captions |
| `shorts-review`, `shorts-review-audio`, `shorts-review-story` | the improve-and-retry review loop |
| `shorts-qa` | fact, policy, copyright, audio/video gate |
| `shorts-thumbnail` | the thumbnail in the video's own look |
| `shorts-publish` | private upload through Chrome + logging |
| `shorts-analytics` | weekly read-only Studio numbers -> `docs/learnings.md` (untested) |
| `shorts-streamer-stories` | animated streamer-incident category |

Third-party, not committed: `huashu-art-motion` (linked from `vendor/` by `scripts/install_skills.sh`) and the `anidoodle` plugin. Licence notes: `docs/guardrails.md`.

## Run commands (`package.json`)

No need to activate the virtualenv. Put `--` before anything you pass to the command.

| Command | What it does |
|---|---|
| `npm run studio` | the guided flow: category, idea, finished video |
| `npm run studio -- --resume <topic>` | continue one that stopped |
| `npm run make -- topics/<topic> --fps 60` | render a topic that already has script, scenes and sound cues |
| `npm run make -- topics/<topic> --skip-voice` | render again and keep the existing voice |
| `npm run scene -- topics/<topic> s3 --fps 60` | re-render one scene only |
| `npm run listen -- topics/<topic>` | write the listening checklist |
| `npm run history` / `npm run allowed-types` | past videos / visual types you may use next |
| `npm test` | all tests (slow) |

## How to work with it

Easiest: `python -m pipeline.studio` (see "One command" below). Step by step, each step maps to a skill:

0. **Brief**: `shorts-brief` writes `brief.json` (category, hook type, duration). After the script, `shorts-visual-select` picks the visual type (`python -m pipeline.state allowed-types` lists what is allowed).
1. **Research**: "Use shorts-research to find 10 topics and rank them", then build the fact table (`topics/<topic>/research.json`, `facts.py`).
2. **Script**: "Use shorts-script." You approve or edit `script.json`.
3. **Scenes**: "Use shorts-scenes" (renderer skills `visual-*`) writes `scenes.json`; `shorts-sound-design` writes `sfx_cues.json`.
4. **Build**: `. .venv/Scripts/activate && python -m pipeline.make topics/<topic> --fps 60` does voice + word timestamps (Piper or Kokoro + Whisper), timing, render, music, captions, mix and QA. The video lands in `video_out/final/`.
5. **QA / review**: `shorts-qa`, and the review loop below.
6. **Publish (private)**: `shorts-publish` uploads as Private to the Dreamloom channel; making it public is your decision per video.

Review the first ~30 videos by hand. The point is original insight and visible variety, not volume (see `docs/guardrails.md`, inauthentic-content section).

## Pilots

`topics/paper42/` is the "fold paper 42 times" Short; `topics/the_date_computers_break_19/` is a later one. `python -m pytest -q tests` checks the facts, compose/QA/voice logic and the studio flow (57 tests at the last run; they do not render video or call YouTube).

## Status (honest)

Run end to end on real topics: voice, render, mix, QA, Chrome upload (Date Computers, private). Not yet heard or proven: the one-steady-speed voice fix and word emphasis (unit-tested only), the QA-only recheck after a repair, `pipeline.upload` (API route, unused). The visual-type restructure is a plan, see `RESTRUCTURE.md`.

## Music (shorts-music)
`python -m pipeline.music_plan topics/<topic>` -> approve the cue table -> `python -m pipeline.music_arc topics/<topic>` -> `python -m pipeline.music_check topics/<topic>` -> listen to the final mix. `pipeline.make` keeps the approved surreal bed by default; `--score arc` runs this planned score instead. Measured, not heard: a person must listen.

## Review loop (shorts-review)
`python -m pipeline.loop topics/<topic> --video <rendered mp4>` measures the video and writes contact sheets; Claude reads them, scores them in `judged.json`, and each further `python -m pipeline.loop topics/<topic>` applies at most 3 fixes and re-reviews. It ends at "ready for human review", never "approved". Locks: `topics/<topic>/approved.json` and `"approved": true` on a scene. Details: skill `shorts-review`.

## One command (shorts-studio)
`python -m pipeline.studio` -> arrow-key menu: category -> 1 of 10 researched ideas -> improvement passes (1/5/10/15) -> the video is generated with live logs and ends at "ready for human review". Resume with `--resume <id>`.
Two paths, chosen automatically: **cli** (your terminal; headless `claude -p`, found on PATH, `CLAUDE_BIN` or the VS Code extension) and **claude-code** (run from inside a Claude Code session: no second Claude is started; thinking steps become task files in `topics/<id>/handoff/`, exit code 10, the session does them and runs `--resume`). `--mode cli|claude-code` forces one.
Length follows the content (no time target, hard cap 3 min), the voice keeps one natural pace and ends with a closing silence, scenes render in parallel (`--jobs`), the music style varies per video (`pipeline/music.py` STYLES), and the review checks pace, ending, effects density and repeated music (skills `shorts-review-audio`, `shorts-review-story`).
