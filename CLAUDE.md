# Faceless Shorts Studio

Goal: automated, original, faceless educational YouTube Shorts (9:16; Claude decides how long each concept needs and records it as runtime {seconds, why}: never squeezed or padded to fit a target, the voice is never sped up or slowed, hard platform cap 3 min). Every idea list has two sections: trending ideas and unknown gems (obscure, verifiable, under-covered topics for a different taste). A Short is ready for review only when it passes the perfection gate: no blocker or major issue, score 85 or more, every judged score 80 or more for channel UCyZbC0A-XvK5r1UDBLuWfvw.

Rules (always):
- All visuals generated from code or our own skills. No third-party clips, characters, logos, or mascots.
- Every number comes from the topic's `facts.py` and has a source. No health, legal, finance or political advice.
- Upload PRIVATE only. Never publish or schedule publicly without explicit approval per video.
- STANDING: after every finished render, upload the candidate as PRIVATE to the Dreamloom channel (UCyZbC0A-XvK5r1UDBLuWfvw) through the user's Chrome (skill `shorts-publish`; no Google Cloud API). Do it without being asked, then report. Stop and ask if Chrome is not connected, the channel differs, the file is over 10 MB, or Google asks for any sign-in step.
- Never claim a tool works until it has been run. Say what was and was not tested.
- Keep Claude usage low: Claude does research/script/scene spec/QA; scripts in `pipeline/` do rendering, mixing, upload.
- Read `docs/strategy.md` and `docs/licenses.md` before choosing assets.

Streamer incidents (category "Streamer incidents (animated)", skill `shorts-streamer-stories`): original animated dramatizations of documented public incidents of the streamers listed in `docs/streamers.json` (at most 12, chosen by the user); 2+ independent sources, no sensitive topics, no real footage/likeness/clips/licensed music, labelled "animated dramatization".

Flow: shorts-research -> shorts-script -> (voice + timestamps) -> shorts-scenes (art scenes: shorts-render-art) -> shorts-sound-design -> pipeline.make --look enhanced -> shorts-qa -> shorts-publish.

Automation (user wants "pick the idea, get the video"):
- Claude is the only brain: ideas, research, script.json, scenes + sync specs (manim, plus anidoodle/huashu art scenes via skill `shorts-render-art`), sfx cues. Then ONE command does the rest:
  `. .venv/Scripts/activate && python -m pipeline.make pilots/<topic> --fps 60 --look enhanced` (voice+timestamps, timing, render, original music, captions, mix, QA).
- Music is synthesised in code (`pipeline/music.py`), original, no download; record provenance via the music.json beside it.
- Imported Drive style guides live in `.claude/skills/mythology-*` (only for Indian mythology reels; prompts, no tools).
- Output goes to `video_out/final/` (gitignored). Upload stays private and only after explicit approval.
- Music/SFX skills (installed from skills.sh, reviewed): `.claude/skills/openverse-sfx` (Openverse CC0/CC-BY/PDM search+fetch; prefer CC0; credits.txt mandatory for CC-BY; budget ~200 searches/day) and `.claude/skills/earshot` (`earshot` CLI in .venv: make SFX/foley, no models). Music order of preference: CC0 from Openverse > pipeline/music.py synthesised. Log every track in `licenses.json`. `pipeline.final --music FILE` mixes a chosen track.
- SOUND IS ALWAYS PART OF A SHORT (standing user request): run skill `shorts-sound-design` after scenes.json: real CC0 recordings first (`pipeline.sfxlib` via openverse-sfx; earshot bank only as fallback), deep surreal music (Cornfield-Chase-like style, never the track itself), `sfx_cues.json` tied to marks, `pipeline.sfx`, `pipeline.final --music`, `licenses.json`. `pipeline.make` refuses to run without `sfx_cues.json`.
- Generated files are disposable: after approval keep only the final video (`python -m pipeline.clean pilots/<topic> --keep <final>.mp4 --yes`).
- Every finished video ships with a title, description with sources (`metadata.json`) and a thumbnail; generate them without being asked.
- Titles/descriptions: formatted with emojis (style in skill `shorts-publish`); deliver them as `metadata.txt` via `python -m pipeline.metadata`.
- Captions: skill `shorts-captions` (animated, centre y=1345, clear of the Shorts UI; visuals must end above y=1270).
