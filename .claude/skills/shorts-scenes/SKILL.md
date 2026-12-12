---
name: shorts-scenes
description: Turn a script into scenes.json mapping each beat to a renderer (manim, anidoodle, huashu) with timings. Use after the voiceover and word timestamps exist.
---
# Scene spec

Input: `script.json`, `voice.wav`, `words.json` (word timestamps). Output `scenes.json`:
`[{"id","renderer":"manim|anidoodle|huashu","start","end","params":{...}}]`

Renderer choice:
- **manim**: numbers, growth, graphs, geometry, algorithms. See `shorts-render-manim`.
- **anidoodle**: objects, people, metaphors, hand-drawn feel (use the anidoodle skill, 9:16).
- **huashu**: milestone cards, title cards, transitions (use the huashu-art-motion skill, portrait).
- **vox-director / lemo-opuscar**: only on explicit request; they cost tokens or money.

Rules: scene `start/end` come from `words.json`, never guessed. No scene over 8 s without a visual change. Rotate the style mix so consecutive videos do not look identical. Keep all content original: no known characters, logos, or third-party footage.
