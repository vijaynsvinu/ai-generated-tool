# Faceless Shorts Studio

Goal: automated, original, faceless educational YouTube Shorts (9:16, 40-48 s) for channel UChgURSd_KjhgdC8jtNZRaPA.

Rules (always):
- All visuals generated from code or our own skills. No third-party clips, characters, logos, or mascots.
- Every number comes from the topic's `facts.py` and has a source. No health, legal, finance or political advice.
- Upload PRIVATE only. Never publish or schedule publicly without explicit approval per video.
- Never claim a tool works until it has been run. Say what was and was not tested.
- Keep Claude usage low: Claude does research/script/scene spec/QA; scripts in `pipeline/` do rendering, mixing, upload.
- Read `docs/strategy.md` and `docs/licenses.md` before choosing assets.

Flow: shorts-research -> shorts-script -> (voice + timestamps) -> shorts-scenes -> render (shorts-render-manim, anidoodle, huashu-art-motion) -> pipeline.compose -> shorts-qa -> shorts-publish.

Automation (user wants "pick the idea, get the video"):
- Claude does research -> script.json -> scenes + sync specs (manim only; s1/s7-style intro/outro are also Manim). Then ONE command does the rest:
  `. .venv/Scripts/activate && python -m pipeline.make pilots/<topic> --fps 60` (voice+timestamps, timing, render, original music, captions, mix, QA).
- Music is synthesised in code (`pipeline/music.py`), original, no download; record provenance via the music.json beside it.
- Imported Drive style guides live in `.claude/skills/mythology-*` (only for Indian mythology reels; prompts, no tools).
- Output goes to `video_out/final/` (gitignored). Upload stays private and only after explicit approval.
- Music/SFX skills (installed from skills.sh, reviewed): `.claude/skills/openverse-sfx` (Openverse CC0/CC-BY/PDM search+fetch; prefer CC0; credits.txt mandatory for CC-BY; budget ~200 searches/day) and `.claude/skills/earshot` (`earshot` CLI in .venv: make SFX/foley, no models). Music order of preference: CC0 from Openverse > pipeline/music.py synthesised. Log every track in `licenses.json`. `pipeline.final --music FILE` mixes a chosen track.
- SOUND IS ALWAYS PART OF A SHORT (user standing request, do not wait to be asked): after scenes.json exists, run skill `shorts-sound-design`: deep/surreal curiosity-building music (Cornfield-Chase-like style, original/CC0 only) + `sfx_cues.json` tied to scene marks, built by `pipeline.sfx`, mixed by `pipeline.final --music`. `pipeline.make` refuses to run without `sfx_cues.json`. Write `licenses.json`.
