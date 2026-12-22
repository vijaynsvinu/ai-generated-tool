---
name: visual-3d-cutaway
description: Visual type 3d-cutaway (EXPERIMENTAL) - cinematic 3D that opens an object up to show how it works inside - a cutting plane with solid cut faces, an exploded view, see-through outer shells and part labels with leader lines - built on the three-scene engine. Use when brief.json says 3d-cutaway (needs the user's recorded allow_experimental until the status is ready), for beats whose visual_need is inner-structure, or to extend renderers/three_scene/page/cutaway.js.
---
# visual-3d-cutaway (status: experimental since 2026-12-22)

**First:** read `topics/<id>/brief.json`. If neither `visual_type` nor `accent_type` is `3d-cutaway`, stop and say so. Then read skill **visual-three-scene** in full: settings, props, camera, text, the meaning check and every rule there apply here too. This skill only adds the cutaway tools.

## When it fits
The narration explains what is INSIDE something and how the parts work together: an engine, a lock, a battery, the heart, the ear, a volcano's plumbing, a skyscraper's core, the Earth's layers. If the beats are about outside behaviour, scale or places, use three-scene instead.

## The method
1. **List the parts the narration names, in the order it names them.** That order is the order they get revealed and labelled.
2. **Build the object as named parts** in `topics/<id>/props3d.js`: one prop, a `THREE.Group` whose DIRECT children are the parts, each with `part.name = "piston"` etc. Mark the outer casing `userData.shell = true`. Give each part real shape (lathe, extrude, displaced geometry) and its own material colour, so a part is recognisable when it is cut or pulled out.
3. **Open it on the words**: cut when the narration goes inside, explode when it lists the parts, ghost when the inside works while the outside stays in view. One technique per beat is plenty.
4. **Label each part as it is spoken**, at most 3 labels on screen at once, and move the camera to the part being named.

## The tools (scene data only; the director does the rest)
On the world entry of the object:
| key | value | animation (0..1) | what happens |
|---|---|---|---|
| `cut` | `{normal: [x,y,z], cap: "#hex"}` | `"<id>.cut"` | a plane sweeps in from the side `normal` points to; at 1 the object is cut through its middle; cut faces show as solid `cap` colour. `normal` toward the camera (e.g. `[0,0,1]`) shows the inside face-on. |
| `explode` | distance in scene units | `"<id>.explode"` | every direct child slides away from the object's centre (a part may set `userData.explode = [x,y,z]` for its own direction, or `0` to stay) |
| `ghost` | `true` | `"<id>.ghost"` | the `userData.shell` parts (or the whole object if none) turn see-through |

Scene-level:
```
"labels": [ {"at": "piston", "out": "spark+0.5", "id": "engine", "part": "piston", "text": "PISTON", "side": "left"}, ... ]
```
`part` is the child's `.name` (or give `"point": [x,y,z]` in world units); the label sits at the left or right screen edge (or at `py`) with a thin line to the part. Labels count for the caption gate: keep the parts above y=1270.

## Craft
- One object per scene, filling 40-60% of the frame; the camera moves in to the part being named and back out when the narration widens.
- Cut faces in a warm accent colour (`cap`) against cool part colours read instantly; keep the setting calm (an interior with `ground: "none"`, or the place the object lives in).
- Explode slowly (about 0.8-1.2 s) and stop; then let one part do its job (turn, pump, glow) while the label is up.
- Honest proportions: a part's size and position follow the real object. Simplify, never invent parts. Numbers from facts.py.

## Checks you will hit
- Stage `scenes`: `check_three_scene` (as for three-scene) plus `check_cutaway`: at least one object with cut, explode or ghost; cut has a 3-number normal; explode is a number; every label has at, text and a real object id (or a point); side is left or right.
- Stage `stills`: the sheet at every key word and the meaning check: the named part must be visible and recognisable in that frame.

## Extending
The tools live in `renderers/three_scene/page/cutaway.js` and are switched on only when a scene uses them, so three-scene scenes are unaffected. Keep it that way: a new tool is a new key, read only by cutaway.js.
