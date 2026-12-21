---
name: visual-three-scene
description: Visual type three-scene (EXPERIMENTAL) - real 3D scenes in Three.js rendered frame by frame in headless Chromium, for scale ladders, perspective dollies and depth. Use only when brief.json says three-scene (needs the user's explicit "allow experimental" until the status is ready), or to extend renderers/three_scene.
---
# visual-three-scene (status: experimental, proof done 2026-12-19, not yet used in a real video)

**First:** read `topics/<id>/brief.json`. If neither `visual_type` nor `accent_type` is `three-scene`, stop and say so. `shorts-visual-select` may not choose it until `docs/visual-types.md` lists it as `ready`.

## When to use / not
- Use: `quantity-growth` and `true-scale-comparison` where depth and a travelling camera show the idea (scale ladders, towers, fly-throughs).
- Not: dense text, hand-drawn metaphors (doodle-sketch), anything needing many scenes in a few minutes (see speed).

## Engine
`renderers/three_scene/` (registry id `three-scene`): a Three.js page (`page/`, vendored three 0.170.0 in `lib/`, sha256-checked, MIT) stepped by frame: `window.renderFrame(i)` sets everything from `t = i / fps`; Playwright Chromium with software WebGL (`--use-gl=angle --use-angle=swiftshader`) screenshots every frame; ffmpeg encodes. Pure function of the frame: seeded `rng` only, no clock. Scene: `{"renderer":"three-scene","params":{"kind":"scale_ladder","look":"blueprint-dark","min_value":..,"unit_per_decade":1.5,"spacing":5,"levels":[{"label":["Fold 10","10 cm"],"value":0.1024}],"landmark":{"label":[..],"value":8849}}}` plus the usual `start/end/duration`. Numbers come from `facts.py`, never typed. The pillar heights are LOG scale (decades above the smallest value): say so on screen or in the narration.

## Scene kinds today
`scale_ladder` only. Planned (not built): `orbit_reveal`, `fly_through`, `exploded_view`, `number_towers`. A new kind = one `page/grammar_<kind>.js` exporting `build(stage, scene) -> {update(t, dur)}` plus an entry in `index.html` GRAMMARS.

## Depth checklist (what makes it read as 3D on a phone)
Perspective camera (fov 52 here) that DOLLIES along the depth axis, never a plain zoom; a foreground occluder passing the lens (`occ`, first 0.9 s); fog (`FogExp2`) so far objects lose contrast; soft shadows (PCFSoft); rim light; layers moving at different speeds (dust particles); labels as sprites. Not done: depth of field.

## Safe zone
Renders the full 1080x1920 frame. `look.subject_lift` (0.12) shifts the view so the subject sits in the upper part (above y=1270); background and ground bleed behind the captions.

## Look presets
`blueprint-dark` only (`LOOKS` in `renderers/three_scene/__init__.py`). Add at least two more (a light one, a warm one) before using this type twice, since the rotation rule blocks a repeated look.

## Render and check
```
python - <<'PY'   # one still first: frames=1 with stills={0: "x.png"}
from renderers import three_scene; three_scene.render(scene, topic_dir, 30, frames=1, stills={0: "x.png"})
PY
```
Then LOOK at the still (start, middle, end), then the full scene.

## Speed (measured on this 8-core CPU, no GPU, 1080x1920, three runs of a 90-frame / 3 s clip)
About 0.5 s per frame (mean 0.49-0.54 s; the first frame about 2 s): 49-69 s for 3 s of video at 30 fps. A 10 s scene at 60 fps is about 5 min. This is render time, not a limit on the video's length. More workers did not help on the Anidoodle path (software WebGL is CPU-bound); not re-measured here.

Routing: `python -m pipeline.render_scene topics/<id> <scene id> --fps 60` and `pipeline.make` render this type like any other (registry -> `clips.normalize` -> exact frame count; tested on tiny scenes and one real 3 s scene on 2026-12-19). Numbers in `scenes.json` params may be `"fact:<key>"` strings: they are replaced by `facts()[key]` from the topic's `facts.py`; never type a number. Browser-based types render one at a time (not in the manim worker pool). Not yet run inside a full `pipeline.make` with voice and mix.

## Licence
three.js is MIT (`renderers/three_scene/lib/LICENSE-three`). No downloaded models or textures: everything is generated in code.

## Known weak spots (proof, 2026-12-19)
- Labels are small by the end of the climb; the landmark is a thin outline and reads weakly; the palette is muddy.
- The pillars are plain boxes: it reads as 3D but not as polished as the data-motion look.
- The first framing attempt cropped pillars and labels (camera too close); the path now pulls back as it climbs. Any new scene needs a still check at start, middle and end.
- Only the first frame is slow (about 2 s: shader compile).
- `pipeline.make` has not rendered a three-scene scene end to end with voice and mix.

## Kind `cosmos` (cinematic, word-driven; added 2026-12-21)
`page/grammar_cosmos.js`, look `cosmos`, GPU (software fallback; the renderer in use is printed). One true-scale world shared by all scenes, so a video has no 2D/3D seam: end each scene's camera where the next one starts, and set `t0` to the scene's start time so stars and rotation continue.
- `params.cam` `[[at, cx, cy, world_units_per_pixel]]`, `params.anim` `{track: [[at, value]]}`, `params.text`, `params.markers`. `at` = a mark name, `start`, `end`, seconds, or `mark+0.3`. The header of the grammar lists the tracks.
- **It only knows Sun, Earth, Jupiter, Arcturus, Betelgeuse and the volume dots.** A new subject needs its own objects in a new grammar; reuse its camera, mark, glow and gate code.
- Render fails if (a) a subject or label rests below y=1270 for more than 0.4 s (bodies wider than 1000 px are treated as background), or (b) a mark that starts an event leaves camera, tracks and text unchanged (state check: it cannot tell whether the change is visible).
- Speed measured on Intel UHD 620, 1080x1920: about 0.9-1.0 s per frame, about 39 min for a 37 s video at 60 fps. Iterate with half-size stills; re-render single scenes with `pipeline.render_scene`.
- Upload size: that 37 s render is 30 MB (grain and star field), over the 10 MB upload limit.
- Craft reference: skill `threejs-cinematic-scenes` (project rules override it, see its PROVENANCE.md).
- Still experimental: one private test video, not yet approved by the user.
