---
name: shorts-studio
description: The one-command "pick the idea, get the video" flow - categories, 10 researched ideas, iteration choice, then research, script, visual type, voice, scenes, sound, render, review loop and publish kit, driven by Claude either headless (own terminal) or from inside a Claude Code session. Use when the user wants to make a new Short from scratch or resume one that stopped.
---
# Shorts studio

`python -m pipeline.studio` (venv active). Claude is the only brain. The path is chosen automatically (`--mode cli|claude-code` forces one):

| | cli (user's own terminal) | claude-code (inside a Claude Code session, env `CLAUDECODE`) |
|---|---|---|
| choosing | arrow-key menus (up/down + Enter, colours, details under the list; `r` new list, `q` quit) | the session asks the user (AskUserQuestion: max 4 options, so list 10 ideas as text and take a number) |
| thinking steps | `claude -p` headless, own login, no API key | Python NEVER starts a second Claude: it writes `topics/<id>/handoff/<stage>.md`, exits with **code 10**; the session does the task, then runs `--resume <id> --mode claude-code` |
| checks | same validators in code, error sent back | same validators; a failed check rewrites the task file with the error |

The permanent category **Streamer incidents (animated)** (skill `shorts-streamer-stories`, list in `docs/streamers.json`) is added to every category menu; it uses its own idea brief and guardrails.

Claude-code steps: `--history` (what exists + cached categories) -> propose categories with your own WebSearch (check the catalog; save with `--save-categories`) -> user picks -> write 10 ideas JSON -> `--save-ideas F.json --category NAME` (drops repeats, numbers them) -> user picks number + 1/5/10/15 -> `--pick N --iterations K` -> every exit code 10: read the named task file, do it, `--resume`. Render and review steps run long: use `run_in_background`. Judge frames yourself (Read the sheets) when the task file is `review_round_N.md`.
Token honesty: the session path avoids repeated ~8k-token headless start-ups but every turn re-sends this conversation; start it in a fresh session. Real savings: categories cached 7 days, `STUDIO_LIGHT_MODEL` (default sonnet) for categories/ideas/metadata, short stage prompts, fewer passes.

1. **Categories**: Claude searches the web for trends and reads `pipeline.catalog` (everything already made), proposes 6-8 categories.
2. **10 ideas** for the chosen category in TWO sections: 5 trending + 5 unknown gems (obscure, verifiable, under-covered; labelled GEM / TREND in the menu). Each has title, hook, key number, why it could go viral, trend evidence, novelty evidence (gems), visual plan, difficulty, and the runtime the concept needs with the reason. Ideas too close to a finished video are dropped. `--brief` prints the exact instructions for a Claude Code session.
3. **Iterations** 1 / 5 / 10 / 15 = improvement passes of the review loop (`--max-rounds = passes + 1`). It stops earlier when the video passes the PERFECTION GATE: no blocker or major issue, score 85 or more, and EVERY judged score (clarity, readability, motion, hierarchy, consistency, safe zones, explanation, ending, hook, variety, depth) at 80 or more. If the rounds run out first it says "stopped with open issues" and names the lowest score: it never calls a video ready that is not.
4. **Generation** (each stage logged live; each Claude stage is checked by code and gets one retry with the error):
   research (`facts.py`, sources) -> script (runtime chosen by Claude for the concept, per-beat emotion, hook, skill `shorts-visual-design`; narrator and music chosen per video with a stated reason) -> visual_select (skill `shorts-visual-select`: the type comes only from `python -m pipeline.state allowed-types`; Claude writes `visual_choice.json`, code writes and checks `brief.json`; skipped for older topics without one) -> voice (Piper+Whisper, even pace, closing silence) -> scenes (only the renderer of `visual_type` from brief.json, plus at most one `accent_type`) -> sound cues -> render+mix (`pipeline.make`: scenes render in parallel, `--jobs`; up to 2 Claude repairs) -> review loop (Claude scores frames, see shorts-review) -> metadata + thumbnail.
5. **Ends at "ready for human review"**, never "approved". The studio script itself never uploads, but the session then runs skill `shorts-publish` (standing instruction): upload the candidate to the Dreamloom channel as PRIVATE through Chrome, every time, and report it. Output: `topics/<id>/video_out/final/<id>_CANDIDATE.mp4`, every round in `video_out/review/`.

Resume after a stop: `python -m pipeline.studio --resume <id>` (finished stages are skipped). Menu-free: `--category N --idea N --iterations N`. Menus only: `--plan-only`.

Claude calls cost usage (research/ideas each ~1-3 min; generation is dozens of calls). Say so before a long run. Claude cannot watch or hear: the human gate questions stay with the user. After every render the kit writes `listening.md` (exact times; headphones then phone speaker): hand it over with the candidate.
