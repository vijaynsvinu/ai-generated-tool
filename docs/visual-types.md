# Visual types (catalogue)

Status: `data-motion`, `doodle-sketch` and `kinetic-cards` are ready (the `manim`, `anidoodle` and `huashu` renderers). `three-scene`, `depth-parallax` and `3d-comparison` are built but `experimental`: a type becomes `ready` only after a real video was made with it and the user approved it. A type may only be chosen by `shorts-visual-select` when its status is `ready` (proof still + clip exist). Full design: `RESTRUCTURE.md` sections 2, 3 and 7.

| id | Engine | Best for | Status |
|---|---|---|---|
| data-motion | Manim CE (2D) | numbers, growth, graphs, geometry | ready (as renderer `manim`) |
| doodle-sketch | Anidoodle | hooks, metaphors, hand-drawn objects | ready (as renderer `anidoodle`) |
| kinetic-cards | huashu-art-motion | milestone cards, kinetic type; accents only (sits still between cues) | ready (as renderer `huashu`) |
| three-scene | Three.js + Playwright (Blender optional) | scale ladders, towers, orbit reveals, fly-throughs | experimental: proof still + 3 s clip rendered 2026-12-19 (0.5 s per frame, no GPU); not used in a real video yet |
| depth-parallax | layered 2.5D (Three.js), art drawn in code | diorama, history, mood | experimental: proof still + 3 s clip rendered 2026-12-19 (1.2-1.4 s per frame, no GPU); generic landscape only, not used in a real video |
| 3d-comparison | three-scene engine, kind scale_compare, look daylight-lab | true-scale comparisons (planets, sizes) | experimental: proof still + 3 s clip rendered 2026-12-19 (0.42-0.48 s per frame, no GPU); Earth / Jupiter / Sun only, not used in a real video |

Extended and trending types (simulation, kinetic-type, whiteboard, code-terminal, map-timeline, cutout-collage, pixel-retro, stickman-25d, 3d-cutaway, 3d-comparison, satisfying-loop, ranking-race, isometric-lowpoly) are listed in `RESTRUCTURE.md` section 3; none is built.

## `visual_need` (written per beat by `shorts-script`, read by `shorts-visual-select`)
`quantity-growth, true-scale-comparison, inner-structure, process-over-time, emergent-behaviour, ranking-or-geography, hypothetical-with-characters, concept-metaphor, history-place-time, code-or-network, text-led` (also in `pipeline/brief.py` `VISUAL_NEEDS`).

| Dominant need | Candidate types (only `ready` ones can be chosen) |
|---|---|
| quantity-growth | data-motion, three-scene, reveal-countdown, math-geometry |
| true-scale-comparison | 3d-comparison, three-scene, split-compare, skeleton-3d |
| inner-structure | 3d-cutaway |
| process-over-time | whiteboard, simulation, timelapse-build |
| emergent-behaviour | simulation, physics-race, audio-reactive |
| ranking-or-geography | ranking-race, map-timeline |
| hypothetical-with-characters | stickman-25d, skeleton-3d, flat-character-skit |
| concept-metaphor | doodle-sketch, whiteboard |
| history-place-time | depth-parallax, map-timeline |
| code-or-network | code-terminal, data-motion |
| text-led | kinetic-type, kinetic-cards, text-story |

Rotation rule, enforced by `python -m pipeline.state allowed-types` (records come from `python -m pipeline.state brief <topic> visual_type=... look=...`): no `visual_type` used in the last 3 videos, no `look` used in the last 2. Only types whose status above starts with "ready" are ever offered. `python -m pipeline.brief init|select|check topics/<id>` (skills `shorts-brief`, `shorts-visual-select`) writes `brief.json` and records the choice; the one-command studio does this in its `visual_select` stage.

Category priors (tie-breakers only; the script's `visual_need` decides):
| Category | First | Second | Accent |
|---|---|---|---|
| Visual science / numbers | three-scene | data-motion | doodle-sketch |
| Mental models / psychology | doodle-sketch | kinetic-cards | none |
| Economics concepts (no advice) | data-motion | kinetic-cards | doodle-sketch |
| Tech / computing | data-motion | three-scene | kinetic-cards |
| History micro-stories | depth-parallax | doodle-sketch | kinetic-cards |
