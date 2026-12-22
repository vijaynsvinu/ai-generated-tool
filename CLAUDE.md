# Faceless Shorts Studio

Goal: automated, original, faceless educational YouTube Shorts (9:16; Claude decides how long each concept needs and records it as runtime {seconds, why}: never squeezed or padded to fit a target, the voice is never sped up or slowed, hard platform cap 3 min). Every idea list has two sections: trending ideas and unknown gems (obscure, verifiable, under-covered topics for a different taste). A Short is ready for review only when it passes the perfection gate: no blocker or major issue, score 85 or more, every judged score 80 or more for channel UCyZbC0A-XvK5r1UDBLuWfvw.

Rules (always):
- All visuals generated from code or our own skills. No third-party clips, characters, logos, or mascots.
- Every number comes from the topic's `facts.py` and has a source. No health, legal, finance or political advice.
- Upload PRIVATE only. Never publish or schedule publicly without explicit approval per video.
- STANDING: after every finished render, upload the candidate as PRIVATE to the Dreamloom channel (UCyZbC0A-XvK5r1UDBLuWfvw) through the user's Chrome (skill `shorts-publish`; no Google Cloud API). Do it without being asked, then report. Stop and ask if Chrome is not connected, the channel differs, or Google asks for any sign-in step. File size is NOT a reason to stop (YouTube takes large files; user decision 2026-12-22): see the large-file route in skill `shorts-publish`.
- Never claim a tool works until it has been run. Say what was and was not tested.
- Keep Claude usage low: Claude does research/script/scene spec/QA; scripts in `pipeline/` do rendering, mixing, upload.
- Read `docs/guardrails.md` (policy, licences, disclosure) before choosing assets.

Streamer incidents (category "Streamer incidents (animated)", skill `shorts-streamer-stories`): original animated dramatizations of documented public incidents of the streamers listed in `docs/streamers.json` (at most 12, chosen by the user); 2+ independent sources, no sensitive topics, no real footage/likeness/clips/licensed music, labelled "animated dramatization".

Every skill after shorts-visual-select starts by reading `topics/<id>/brief.json`; if it is not for that skill's `visual_type`, stop and say so.

Flow: shorts-brief (brief.json stage 1) -> shorts-research -> shorts-script -> shorts-visual-select (stage 2: Claude picks the visual type from the script, only from `python -m pipeline.state allowed-types`) -> (voice + timestamps) -> shorts-scenes (renderer skills `visual-*`) -> shorts-sound-design -> pipeline.make -> shorts-qa (contact sheet: LOOK at it) -> shorts-thumbnail -> shorts-publish (weekly: shorts-analytics).

Automation (user wants "pick the idea, get the video"):
- Claude is the only brain: ideas, research, script.json, scenes + sync specs (renderers data-motion / doodle-sketch / kinetic-cards via skills `visual-*`), sfx cues. Then ONE command does the rest:
  `. .venv/Scripts/activate && python -m pipeline.make topics/<topic> --fps 60` (voice+timestamps, timing, render, original music, captions, mix, QA).
- Music is synthesised in code (`pipeline/music.py`), original, no download; record provenance via the music.json beside it.
- Archived mythology style guides (prompts only, not skills) are in `docs/archive/style-library/`.
- Output goes to `video_out/final/` (gitignored). Upload stays private and only after explicit approval.
- Music order of preference: pipeline/music.py synthesised bed (varies per video) unless the user asks for a CC0 Openverse track. Log every track and effect in `licenses.json`. `pipeline.final --music FILE` mixes a chosen track.
- SOUND IS ALWAYS PART OF A SHORT (standing user request): run skill `shorts-sound-design` after scenes.json. SFX default is the approved earshot bank (`pipeline.sfx`); real CC0 Openverse recordings (`pipeline.sfxlib`, `pipeline.sfx --real`) only when the user asks. Deep surreal music bed (never a named reference track), `sfx_cues.json` tied to marks, `pipeline.final --music`, `licenses.json`. `pipeline.make` refuses to run without `sfx_cues.json`.
- Generated files are disposable: after approval keep only the final video (`python -m pipeline.clean topics/<topic> --keep <final>.mp4 --yes`).
- Every finished video ships with a title, description with sources (`metadata.json`) and a thumbnail; generate them without being asked.
- Titles/descriptions: formatted with emojis (style in skill `shorts-publish`); deliver them as `metadata.txt` via `python -m pipeline.metadata`.
- Captions: skill `shorts-captions` (animated, centre y=1345, clear of the Shorts UI; visuals must end above y=1270).
