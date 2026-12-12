---
name: shorts-render-art
description: Render the hand-drawn (Anidoodle) and animated-chart / kinetic-type (huashu-art-motion) scenes of a Short and plug them into the one-command pipeline. Use when a scene should look more crafted than plain Manim (hook, payoff, metaphor scenes), when the user asks to improve the video's appearance, or when a scene's renderer is anidoodle or huashu.
---
# Art renderers (wired into pipeline.make)

Run: `python -m pipeline.make pilots/<topic> --look enhanced`. A scene in `scenes.json` may carry
`"enhanced": {"renderer": "anidoodle", "film": "name"}` (classic look keeps the Manim version). Every renderer ends in
`video_out/clips/<id>.mp4` with exactly round(duration*fps) frames (`pipeline/clips.py`). Test one scene:
`python -m pipeline.render_scene pilots/<topic> <id> --fps 60 --look enhanced`, then LOOK at frames before shipping.

## Anidoodle (hooks, metaphors, payoffs)  -  read the `anidoodle:anidoodle` skill for craft rules
- Sources: `renderers/anidoodle_films/<film>.ts` (committed) export a `Film` with the same name; `paperKit.ts` has the
  shared backdrop, sketch (boiling crayon line), hatch and moon. Timing comes from the generated `paperData.ts`
  (`DATA.fps/frames/marks` = the scene's voice-synced marks). Engine project `renderers/anidoodle/` is scaffolded
  automatically from `vendor/` (gitignored; needs Node, downloads Chromium once).
- Pure function of frame: rng(seed) only, no clock. Something must visibly change every second.
- No Anidoodle score / sound pack / narration: sound is `shorts-sound-design`.

## huashu-art-motion (charts, numbers, kinetic type)  -  read the `huashu-art-motion` skill
- Scene override: `{"renderer": "huashu", "spec": "huashu/<id>.json"}`; `pipeline/render_huashu.py` fills
  `"value": "fact:<key>"` from facts.py and maps cue `"at"` mark names to seconds. Grammars: `t3_finance_chart`,
  `y5_kinetic_type`, others in the skill. Set width 1080, height 1920, a theme matching `#0b0f1a`.
- Known limits (paper42 test): t3 shows one highlight only, and the chart sat still ~6 s between cues; prefer it
  only for scenes with data events every 1-3 s. Never ship Huashu demo art or the Clawd mascot (not MIT).

## Other skills
`dataviz` for chart form/colour decisions. `vox-director` needs the paid Atlas Cloud API - ask before any use.
`mythology-*` only for mythology reels. Lemo-Opuscar NC assets are not allowed on a monetised channel.
