---
name: visual-data-motion
description: Visual type data-motion - Manim Community 2D scenes for numbers, growth, graphs, geometry and algorithms in 1080x1920 Shorts, timed from scenes.json. Use when brief.json says visual_type data-motion (or accent_type data-motion), or a scene's renderer is data-motion / manim.
---
# visual-data-motion (status: ready)

**First:** read `topics/<id>/brief.json`. If `visual_type` and `accent_type` are not `data-motion`, stop and say so.

## When to use / not
- Use: `quantity-growth`, numbers, graphs, geometry, algorithms, counters, bars, log rulers.
- Not: hand-drawn metaphors (doodle-sketch), real 3D depth (three-scene, not built yet), text-led pieces (kinetic-cards).

## Scene grammar (today)
Scene classes live in the topic's `manim_scenes.py`; `scenes.json` params pick one: `{"renderer":"data-motion","params":{"scene":"<Class>","sync":[...]}}` (the old name `manim` still works). The classes read the resolved scene through `scene_value()` from the file named in `SCENE_JSON` (`duration`, `fps`, and `params.keys / marks / hold / run_time / upto / start / at`). Never read per-field environment variables. Copy the contract and LAYOUT block from `topics/paper42/manim_scenes.py`. Named scenes that hold still after their animation: `renderers/data_motion/__init__.py` `HOLD`.

## Camera, safe zone
Vertical 1080x1920. Artwork ends above y=1270 and stays inside 12%-78% of the height (captions own the band below). Dark background, large type (>= 56 px equivalent), at most 2 text elements. One camera idea per scene; do not repeat the previous video's layout.

## Look presets
Dark `#0b0f1a` base with one warm accent (paper42, today's only preset). Add a second and third preset before using this type twice in a row; the rotation rule blocks a repeated `look`.

## Render and check
`python -m pipeline.render_scene topics/<id> <scene id> --fps 60`, then LOOK at a still from the start, a milestone and the end (`ffmpeg -ss T -i video_out/clips/<id>.mp4 -frames:v 1 x.png`). Frame count must equal `clips.frames_of(scene, fps)`. A full video: `python -m pipeline.make topics/<id> --fps 60`.
Rules: Manim Community only (`manim`, not `manimgl`); numbers come from `facts.py`, never retyped; animation lengths come from scenes.json, never hard-coded; no scene over 8 s without a visual change; test one frame (`-s`) before a full render.

## Licence
Manim is MIT (see `docs/guardrails.md`). Do not copy 3b1b video scripts.

## Fit and weak spots
Fits: `quantity-growth` (best), `process-over-time` with counters. Weak spots: every paper42-derived video looks the same (counter + ruler + bars); one scene kind (`FoldCounter`) is paper-specific. Update this list after each real render.
