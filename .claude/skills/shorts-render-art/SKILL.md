---
name: shorts-render-art
description: Render the hand-drawn (Anidoodle) and animated-chart / kinetic-type (huashu-art-motion) scenes of a Short and plug them into the one-command pipeline. Use when a scene should look more crafted than plain Manim (hook, payoff, metaphor scenes), when the user asks to improve the video's appearance, or when a scene's renderer is anidoodle or huashu.
---
# Art renderers (wired into pipeline.make)

Run: `python -m pipeline.make topics/<topic> --look enhanced`. A scene in `scenes.json` may carry
`"enhanced": {"renderer": "anidoodle", "film": "name"}` (classic look keeps the Manim version). Every renderer ends in
`video_out/clips/<id>.mp4` with exactly round(duration*fps) frames (`pipeline/clips.py`). Test one scene:
`python -m pipeline.render_scene topics/<topic> <id> --fps 60 --look enhanced`, then LOOK at frames before shipping.

## Anidoodle (hooks, metaphors, payoffs)  -  read the `anidoodle:anidoodle` skill for craft rules
- Sources: `renderers/anidoodle_films/<film>.ts` (committed) export a `Film` with the same name; `paperKit.ts` has the
  shared backdrop, sketch (boiling crayon line), hatch and moon. Timing comes from the generated `paperData.ts`
  (`DATA.fps/frames/marks` = the scene's voice-synced marks). Engine project `renderers/anidoodle/` is scaffolded
  automatically from `vendor/` (gitignored; needs Node, downloads Chromium once).
- Pure function of frame: rng(seed) only, no clock. Something must visibly change every second.
- No Anidoodle score / sound pack / narration: sound is `shorts-sound-design`.

## 3D scenes (anidoodle three.js)  -  read `references/workflows/three-d.md` in the anidoodle skill
- Same path as the 2D films: a `Film` in `renderers/anidoodle_films/<film>.ts` using `draw3d`/`memo`/`rand` from `../three-core/stage`, `import * as THREE from "three"`, timing from `DATA`. `scenes.json`: `"enhanced": {"renderer": "anidoodle", "film": "<name>"}`.
- Tested here: `sizeLadder3d.ts` (lit Earth, camera pull-back to a tiny Earth beside the Sun) rendered through `pipeline.render_anidoodle` at 1080x1920, 15 fps, 45 frames in 38 s; frames showed real lighting, a terminator and depth. Now textured (granulated Sun with sunspots, continents and clouds on the Earth, smooth glow). NOT tested: full length at 60 fps, or inside `pipeline.make` with the other scenes.
- Textures: `renderers/anidoodle_films/planetKit.ts` (procedural, seeded, no images): `sunTexture` (granulation + sunspots), `earthTexture` (oceans, continents, ice), `cloudTexture`, `glowSprite` (smooth corona/atmosphere; a back-face shell reads as a hard ring). Add earthshine (blue ambient light) or the night side is black.
- Speed (measured, 8-core CPU, no GPU, 1080x1920): 60 frames at 60 fps took 67 s with ss=2 and 4 workers, 85 s with 8 workers (worse: software WebGL is CPU-bound), 42 s with ss=1 and 8 workers. Templates therefore use `ss: 1`; do not add workers. Expect about 0.5 s per frame, so a 10 s 3D scene at 60 fps takes about 5 min; plan 3D scenes to be short (hook or payoff, 4-10 s).
- Pure in the frame: set every moving value from `f`, build once with `memo`, `rand(seed)` only, no clock.
- Known environment trap: the scaffolded project can carry a `vendor/three/three.module.js` whose sha256 does not match the pinned 0.170.0 and the render fails with "not the pinned 0.170.0 build". `renderers/anidoodle/` is generated and gitignored: move that file aside (the npm copy in node_modules is the correct one).
- Judge by LOOKING at frames (contact sheet) at the start, middle and end: check framing (the first render had the camera inside the Sun's halo).

## huashu-art-motion (charts, numbers, kinetic type)  -  read the `huashu-art-motion` skill
- Scene override: `{"renderer": "huashu", "spec": "huashu/<id>.json"}`; `pipeline/render_huashu.py` fills
  `"value": "fact:<key>"` from facts.py and maps cue `"at"` mark names to seconds. Grammars: `t3_finance_chart`,
  `y5_kinetic_type`, others in the skill. Set width 1080, height 1920, a theme matching `#0b0f1a`.
- Known limits (paper42 test): t3 shows one highlight only, and the chart sat still ~6 s between cues; prefer it
  only for scenes with data events every 1-3 s. Never ship Huashu demo art or the Clawd mascot (not MIT).

## Other skills
`dataviz` for chart form/colour decisions. `vox-director` needs the paid Atlas Cloud API - ask before any use.
Mythology style notes are archived in `docs/archive/style-library/` (prompts only). Non-commercial assets are not allowed on a monetised channel (see `docs/guardrails.md`).
