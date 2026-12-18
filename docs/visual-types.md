# Visual types (catalogue)

Status: PLAN ONLY. Nothing here is built or tested except `data-motion`, `doodle-sketch` and `kinetic-cards`, which exist today as the `manim`, `anidoodle` and `huashu` renderers. A type may only be chosen by `shorts-visual-select` when its status is `ready` (proof still + clip exist). Full design: `RESTRUCTURE.md` sections 2, 3 and 7.

| id | Engine | Best for | Status |
|---|---|---|---|
| data-motion | Manim CE (2D) | numbers, growth, graphs, geometry | ready (as renderer `manim`) |
| doodle-sketch | Anidoodle | hooks, metaphors, hand-drawn objects | ready (as renderer `anidoodle`) |
| kinetic-cards | huashu-art-motion | milestone cards, kinetic type; accents only (sits still between cues) | ready (as renderer `huashu`) |
| three-scene | Three.js + Playwright (Blender optional) | scale ladders, towers, orbit reveals, fly-throughs | experimental, untested |
| depth-parallax | layered 2.5D (Three.js) | diorama, history | experimental, untested |

Extended and trending types (simulation, kinetic-type, whiteboard, code-terminal, map-timeline, cutout-collage, pixel-retro, stickman-25d, 3d-cutaway, 3d-comparison, satisfying-loop, ranking-race, isometric-lowpoly) are listed in `RESTRUCTURE.md` section 3; none is built.

Rotation rule, enforced by `python -m pipeline.state allowed-types` (records come from `python -m pipeline.state brief <topic> visual_type=... look=...`): no `visual_type` used in the last 3 videos, no `look` used in the last 2. Only types whose status above starts with "ready" are ever offered. Nothing calls `brief` automatically yet; that arrives with the `shorts-brief` / `shorts-visual-select` skills in Phase 4.

Category priors (tie-breakers only; the script's `visual_need` decides):
| Category | First | Second | Accent |
|---|---|---|---|
| Visual science / numbers | three-scene | data-motion | doodle-sketch |
| Mental models / psychology | doodle-sketch | kinetic-cards | none |
| Economics concepts (no advice) | data-motion | kinetic-cards | doodle-sketch |
| Tech / computing | data-motion | three-scene | kinetic-cards |
| History micro-stories | depth-parallax | doodle-sketch | kinetic-cards |
