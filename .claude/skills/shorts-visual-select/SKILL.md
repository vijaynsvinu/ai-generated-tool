---
name: shorts-visual-select
description: Step 4 of every Short - after the script exists, choose the visual type (and an optional accent type and look) from what the script's beats need, only from the types the rotation rule allows, and write the audit trail into brief.json. Use after shorts-script and before voice and shorts-scenes, or when the user names a visual type.
---
# shorts-visual-select (step 4)

Needs: `topics/<id>/brief.json` stage 1 (from `shorts-brief`) and `script.json` where EVERY beat has a `visual_need`. Voice and `shorts-scenes` may not start before stage 2 exists.

## Procedure
1. `python -m pipeline.state allowed-types` -> the only types you may choose (status `ready` in `docs/visual-types.md`, and not used in the last 3 videos; it also lists looks used in the last 2). Never pick outside it. Experimental types need the user's explicit "allow experimental". (three-scene is experimental again since 2026-12-22; the DEFAULT rule below applies only while it is ready.) DEFAULT (user decision 2026-12-21): choose `three-scene` (cinematic 3D, exempt from the rotation) whenever the beats can be shown as lit objects, light, waves, scale or structure; pick another type only when the topic is mainly people, animals, landscapes, a character story, a text list or a plain chart, and name the beats that force it. For three-scene the `look` is the mood: deep, ember or clean.
2. Read the beats' `visual_need` values. Score each allowed type 0-3 for how well it shows each beat; the highest total wins. Starting mapping (tune after real results):
   `quantity-growth` -> data-motion, three-scene, reveal-countdown, math-geometry; `true-scale-comparison` -> 3d-comparison, three-scene, split-compare, skeleton-3d; `inner-structure` -> 3d-cutaway; `process-over-time` -> whiteboard, simulation, timelapse-build; `emergent-behaviour` -> simulation, physics-race, audio-reactive; `ranking-or-geography` -> ranking-race, map-timeline; `hypothetical-with-characters` -> stickman-25d, skeleton-3d, flat-character-skit; `concept-metaphor` -> doodle-sketch, whiteboard; `history-place-time` -> depth-parallax, map-timeline; `code-or-network` -> code-terminal, data-motion; `text-led` -> kinetic-type, kinetic-cards, text-story. Only the ready ones can be chosen today.
   The category table in `docs/visual-types.md` is a tie-breaker only.
3. If the best fit is blocked by rotation, take the next best. Do not override the rule. If no allowed type scores above about 60% of the maximum, do not force it: rewrite the weakest beats' `visual_need`, or go back to research and pick a more visual topic.
4. One primary type (about 70% or more of the runtime) plus at most one accent type for the hook or payoff. Pick a `look` not used in the last 2 videos.
5. If the user named a type, use it (`--chosen-by user`) after the same rotation check.
6. Run `python -m pipeline.brief select topics/<id> --visual-type V --look L --runner-up R --rationale "..." [--accent-type A] [--chosen-by claude|user]`. It refuses anything not allowed. The rationale (8+ words) must cite the beats' needs.
7. Show the user two lines: the choice + rationale, and the runner-up + what rotation blocked.

## Honest limits
Only the types marked ready can be chosen. With three ready types and a 3-video rotation window, the allowed set is small or empty after three videos: more ready types (Phases 5-8 of RESTRUCTURE.md) are needed for real variety. The scoring is judgement; `pipeline.brief` enforces the rules, not the quality of the choice.
