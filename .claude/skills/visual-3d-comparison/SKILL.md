---
name: visual-3d-comparison
description: Visual type 3d-comparison (EXPERIMENTAL) - objects at true relative size with a camera that pulls back from the smallest to the biggest, in the three-scene engine. Use only when brief.json says 3d-comparison (needs the user's explicit "allow experimental" until the status is ready), or to extend renderers/three_comparison.
---
# visual-3d-comparison (status: experimental, proof done 2026-12-19, not yet used in a real video)

**First:** read `topics/<id>/brief.json`. If neither `visual_type` nor `accent_type` is `3d-comparison`, stop and say so. `shorts-visual-select` may not choose it until `docs/visual-types.md` lists it as `ready`.

## When to use / not
- Use: `true-scale-comparison` (planets and stars, animals, buildings, anything where "how big really" is the point).
- Not: many-step processes, text-led pieces, ratios above about 1:500 between the smallest and biggest object unless the point is exactly that the small one vanishes (it becomes a dot: that is honest, and the label carries it).

## Engine
`renderers/three_comparison/` registers `3d-comparison` and calls the three-scene engine with kind `scale_compare` (`renderers/three_scene/page/grammar_scale_compare.js`) and look `daylight-lab` (a light palette, so it does not look like the dark `scale_ladder`). All objects sit in ONE plane at the same distance from the camera: perspective never distorts the comparison. The view height grows exponentially (a steady pull-back). Pure function of the frame; seeded rng only.
Scene (only `objects` is required; layout, labels like "11.0× Earth" and the camera range are COMPUTED from the radii by `renderers/three_comparison`, explicit values win): `{"renderer":"3d-comparison","params":{"objects":[{"name":"Earth","kind":"earth","radius":"fact:earth_radius_km"},{"name":"Jupiter","kind":"jupiter","radius":"fact:jupiter_radius_km"},{"name":"Sun","kind":"sun","radius":"fact:sun_radius_km"}]}}`. Full form with explicit values: `{"renderer":"3d-comparison","params":{"seed":5,"objects":[{"name","kind":"earth|jupiter|sun","radius":<in the SAME unit for all>,"x","y","label":["Name","11.0x Earth"],"label_side":"right"|"label_inside":true,"spin"}],"view_start":46,"view_end":..,"center_start_y":..,"center_end_y":..}}` plus `start/end/duration`. Radii and ratio labels come from `facts.py`, never typed: the proof used `topics/how_many_earths_fit_across_t/facts.py` (Earth 1, Jupiter 10.97, Sun 109.2 Earth radii, volumetric mean radii).
Rule: at 9:16 the frame WIDTH is 0.5625 x the view height, so `view_end` must be at least `2 x biggest radius / 0.5625` (x 1.1) or the biggest object is cropped (the first proof cropped the Sun).

## Objects today
Procedural textures only (no images): `earth`, `jupiter`, `sun` (+ a glow sprite). Adding a kind = a texture function in the grammar.

## Look, safe zone
`daylight-lab` only (add more before using the type twice). Full frame is rendered, subject lifted by `subject_lift` 0.10; objects at the bottom bleed behind the captions: keep the small object's label clear of y=1270 or use `label_side`.

## Render and check
`from renderers import three_comparison; three_comparison.render(scene, topic_dir, 30, frames=1, stills={0: "x.png"})` then LOOK at stills at start, middle and end (cropping, overlapping labels), then the full scene.

## Speed (measured, 8-core CPU, no GPU, 1080x1920, five proof runs of 90 frames / 3 s)
About 0.42-0.48 s per frame (42-50 s for 3 s at 30 fps); first frame about 1.3 s.

Routing: `python -m pipeline.render_scene topics/<id> <scene id> --fps 60` and `pipeline.make` render this type like any other (registry -> `clips.normalize` -> exact frame count; tested on tiny scenes and one real 3 s scene on 2026-12-19). Numbers in `scenes.json` params may be `"fact:<key>"` strings: they are replaced by `facts()[key]` from the topic's `facts.py`; never type a number. Browser-based types render one at a time (not in the manim worker pool). Not yet run inside a full `pipeline.make` with voice and mix.

## Licence
three.js MIT (vendored in `renderers/three_scene/vendor/`). Everything is generated in code: no downloaded textures or models.

## Known weak spots (proof)
- Planets are simple procedural spheres (stripes, blobs), not realistic.
- A faint rectangular edge of the Sun's glow sprite is visible in the middle of the pull-back (the sprite is larger than its gradient).
- At the start the small object's side label is out of frame; the first frames show only Earth and a cropped Jupiter (intended, but only Earth is labelled late).
- Only one true-scale set was proven (Earth / Jupiter / Sun); other sets need their own framing check.
- Labels grow with the view, so at the end they are large relative to the small objects.
