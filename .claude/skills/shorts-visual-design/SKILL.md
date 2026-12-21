---
name: shorts-visual-design
description: How a Short should look and feel so it holds attention - the hook, scene variety, 3D hero scenes, camera moves, thumbnail, and the per-beat emotion of the voice. Use while writing the script and scenes of EVERY Short, and when a video looks flat, repetitive or slow.
---
# Visual design for Shorts (applies to every video)

Why this exists: the first earths video was the same flat orange disc on navy for most of its length, read at one pace in one voice. These rules are the fix. They are widely used short-form conventions, not measured on our channel: judge them against our own analytics (retention graph in Studio) once there is data, and edit this file with what we learn.

## 1. Hook (0-3 s)
- Open on the most surprising picture AND the most surprising number together, already moving at frame 0. No title card, no fade-in from black, no "In this video".
- First narration beat has `"emotion": "hook"`. Its first words are the claim or the question, not a greeting.
- One open loop: pose a question in beat 1 that is answered only at the payoff, so the viewer stays for the answer.

## 2. Visual variety (no dead air)
- A new picture composition at every beat (different layout, scale, camera angle). The same shape in the same place for two beats is a failure.
- Something visibly changes about every 2-3 s: an object appears when it is named, a camera move, a number counts, a comparison is drawn.
- Alternate close and wide, flat and deep. Never three scenes in a row in the same renderer look.
- Make the key number BIG (a third of the frame width at least) and give it a punch (scale pop + sound hit) when it is spoken.
- Fill the frame: subject at least half the visible area above y=1270; no large empty background with a small object.
- Colour: one palette per video with one accent colour for the key subject. No blue-purple gradients or neon-on-dark "AI" look (huashu rule).

## 3. 3D hero scene (ONLY when a 3D type is `ready`; topics about size, distance, scale, space, objects, machines)
- This section applies only when `docs/visual-types.md` marks a 3D type (three-scene, depth-parallax, 3d-comparison) `ready` AND brief.json chose it. Today none is ready, so no video has to contain a 3D scene, and the renderer is never changed away from the brief's `visual_type`/`accent_type`.
- Then give the video one lit 3D scene: the hook or the payoff, whichever shows scale or depth.
- A "how big / how far" topic should be a CAMERA PULL-BACK through real depth (template: `renderers/anidoodle_films/sizeLadder3d.ts`), not flat circles beside each other.
- Keep one medium per scene; do not paste a 3D object onto a 2D drawn background. Manim scenes remain right for graphs and equations.

## 4. Camera and motion
- Slow push-in or pull-back on every static scene (never a locked frame for more than 2 s). A fast push/punch only on the key number or the reveal.
- Vary the camera across the video: push, pull-back, orbit, truck. Not the same move every scene.

## 5. Voice emotion (set in script.json, rendered by pipeline.voice)
Per beat `"emotion"`: `hook` (lively opener), `wonder`, `awe` (a breath before the reveal), `excited`, `urgent`, `warm`, `serious`, `playful`, `hush` (quiet line just before the payoff), `neutral`.
- Use at least 3 different emotions; opener `hook`; the single biggest number or insight `awe` or `excited`; the line before it `hush`; the closing line `warm` or `serious`.
- Kokoro (default engine) takes only a speed, so the narration has ONE steady speed (a per-beat speed made whole scenes sound slowed down: never do that); emotion = a breath before the beat, and expression lives on single words via `"stress": ["word"]` in the beat (louder on those words only, via `pipeline.voice.emphasize`, gain only); the narrator itself is chosen per topic (shorts-script). Honest limit for Piper libritts_r: it changes pace, intonation variation and breath only. It is a change of delivery, not acting. Listen with `python -m pipeline.voice --audition DIR` (also writes one sample per emotion). A more expressive engine (see below) needs the user's decision.
- A beat may set `"speaker": N` ONLY for a quoted voice; do not change the narrator mid-video.

## 6. Thumbnail
Designed by `python -m pipeline.thumbnail topics/<topic> --video <mp4>` (runs in the publish kit): picks the most colourful/contrasty frame, a big number in the frame's own accent colour, a short phrase, the caption band and Shorts UI zone darkened. Writes `thumbnail.png` (1080x1920) and `thumbnail_169.png`. `metadata.json` must carry `thumbnail: {big (max 10 chars), small (max 34, never repeats big)}`. LOOK at the result before upload; known flaw: a faint ghost of the video's own caption can remain in the dark band.

## 8. Learn from our own numbers
`python -m pipeline.abtest log` runs automatically; after a few days enter Studio's "average percentage viewed" with `python -m pipeline.abtest stats <topic> --retention N --views N`; `python -m pipeline.abtest report` compares hook, voice, music and 3D choices once 6 videos have numbers. Between videos change ONE thing so the comparison means something.

## 7. Checks before render
List the beats with: emotion, composition, renderer, camera move. If two neighbours share composition (or a `ready` 3D type was chosen and no scene uses it), change it before rendering.

## User verdict 2026-12-21: how to show quantities (all categories)
- Never show a quantity as flat dots, a dot cube, blocks or other infographic shapes inside a cinematic scene. The user called the dot "Earth cube" very bad and unattractive.
- Show it with lit, textured 3D versions of the thing itself (many small Earths filling a glass Sun; rows of Earths along width, height and depth). Say on screen what each object stands for.
- Space and scale topics: one continuous 3D world with camera moves on the spoken words (skill visual-three-scene, kind `cosmos`) is the look the user approved. No 2D part followed by a 3D part.
