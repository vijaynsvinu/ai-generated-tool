---
name: shorts-scenes
description: Turn a script into scenes.json mapping each beat to a renderer (manim, anidoodle, huashu) with timings. Use after the voiceover and word timestamps exist.
---
# Scene spec

Input: `script.json`, `voice.wav`, `words.json` (word timestamps). Output `scenes.json`:
`[{"id","renderer":"manim|anidoodle|huashu","start","end","params":{...}}]`

Renderer choice:
- **manim**: numbers, growth, graphs, geometry, algorithms. See `shorts-render-manim`.
- **anidoodle**: hook and payoff scenes, objects, metaphors, hand-drawn feel (skill `shorts-render-art`). Default for the first and last scene: they carry the look.
- **huashu**: data charts / kinetic type with frequent events (skill `shorts-render-art`).
- **vox-director / lemo-opuscar**: only on explicit request; they cost tokens or money.

Rules: scene `start/end` come from `words.json`, never guessed. No scene over 8 s without a visual change. Rotate the style mix so consecutive videos do not look identical. Keep all content original: no known characters, logos, or third-party footage.

After scenes.json: run `shorts-sound-design` (sfx_cues.json), then `python -m pipeline.make pilots/<topic> --look enhanced`.
