---
name: shorts-scenes
description: Turn a script into scenes.json mapping each beat to the renderer of the chosen visual type, with timings. Use after the voiceover and word timestamps exist and brief.json stage 2 (shorts-visual-select) is written.
---
# Scene spec

**First:** read `topics/<id>/brief.json`. If stage 2 (`visual_type`) is missing, stop: run `shorts-visual-select` first. Use ONLY the grammar of `visual_type` (about 70% of the runtime) plus at most one scene kind of `accent_type` (hook or payoff). Then read that type's skill.

Input: `script.json`, `voice.wav`, `words.json` (word timestamps). Output `scenes.json`:
`[{"id","renderer":"<visual type id>","start","end","params":{...}}]`

Renderers (registry `renderers/`; old names still work): `data-motion` (`visual-data-motion`, alias `manim`), `doodle-sketch` (`visual-doodle-sketch`, alias `anidoodle`), `kinetic-cards` (`visual-kinetic-cards`, alias `huashu`). Other types in `docs/visual-types.md` are not built yet and cannot be chosen. `vox-director` only on explicit request (paid).

Design (read `shorts-visual-design`): a different composition every beat; at least one 3D hero scene where the type allows it (hook or payoff; `renderers/anidoodle_films/sizeLadder3d.ts` is the template for size/distance topics); camera moves vary; the key number is big. Check the beat table (composition, renderer, camera) before rendering.

Rules: scene `start/end` come from `words.json`, never guessed. No scene over 8 s without a visual change. Variety across videos is enforced by code (`python -m pipeline.state allowed-types`), not by remembering. Keep all content original: no known characters, logos, or third-party footage.

After scenes.json: run `shorts-sound-design` (sfx_cues.json), then `python -m pipeline.make topics/<topic>`.
