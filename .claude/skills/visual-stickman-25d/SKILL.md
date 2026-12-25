---
name: visual-stickman-25d
description: Visual type stickman-25d (EXPERIMENTAL) - a story told by our own flat, outlined characters (faces, poses, walking, talking, costumes) standing inside cinematic 3D sets, built on the three-scene engine. Use when brief.json says stickman-25d (needs the user's recorded allow_experimental until the status is ready), for story-shaped scripts (history, what-ifs, thought experiments), or to extend renderers/three_scene/page/characters.js.
---
# visual-stickman-25d (status: experimental since 2026-12-24)

**First:** read `topics/<id>/brief.json`. If neither `visual_type` nor `accent_type` is `stickman-25d`, stop and say so. Then read skill **visual-three-scene** in full: settings, props, camera, text, the meaning check and every rule there apply here too. This skill adds the characters.

**Then read `references/cartoon-shorts-method.md`** (story shape, shot sizes and camera numbers, places, acting, sound). It decides HOW the video is directed.

## Ours, never a copy
The character look is our own. Never imitate another channel's or a known cartoon's characters, mascots, costumes-as-signature or running gags. A reference channel may teach pacing and staging only.

## The method: tell it as a story
1. For every sentence decide WHO is on screen, WHERE they are and WHAT they do or feel. No sentence without an actor, except a short insert of the object being discussed.
2. 2 to 4 characters for the whole video, told apart by hat, outfit and colour. The same character keeps the same params in every scene.
3. Shot rhythm: a new framing about every 2 s, using the table in the method reference; move, land, hold.

## Characters (world entries; the director turns them to the camera)
`{"id": "farmer", "block": "person", "at": [x, 0, z], "height": 1.7, "hair": "tuft|bob|bald|curls|bun", "hairColor": "#...", "hat": "none|straw|bonnet|cap|tophat|crown|hood", "outfit": "shirt|coat|dress|apron|robe", "color": "#...", "trim": "#...", "phase": 0}`
`at` is where the feet stand. `height` 1.2 for a child. Give each a different `phase` so they do not move in step.

| anim track | values |
|---|---|
| `<id>.face` | 0 calm, 1 happy, 2 shocked, 3 angry, 4 sad, 5 thinking, 6 worried. Switch with keys 0.01 s apart |
| `<id>.talk` | 0..1 mouth moving (the character who is "speaking" the thought) |
| `<id>.point` `.cheer` `.shrug` `.cold` `.think` | 0..1 arm poses; ease in over about 0.25 s; one pose at a time |
| `<id>.walk` | 0..1 stepping; pair it with `.move` |
| `<id>.hop` | 0..1 one jump with squash and stretch (a surprised take) |
| `<id>.move` | metres sideways from `at` (entering and leaving the frame) |
| `<id>.look` | -1..1 eyes and head turn |
| `<id>.on` | 0..1 pops the character in |

## Framing (9:16 is narrow)
- Full-body two-shot: characters at x = -0.8 and 0.8, camera about [0, 1.5, 6.5] looking at [0, 1.1, 0], fov 42.
- Close-up of a face: camera about [x, 1.45, 2.8] looking at [x, 1.3, 0].
- More than two people side by side do not fit: stagger them in depth (z) or move the camera.
- Sets and hand-held objects are props (`props3d.js`) placed around the characters, never covering a face.

## Checks you will hit
`check_three_scene` (with `person` allowed) and `check_stickman` (hat, outfit, hair names); the video needs at least one person; stills gates and the meaning check: does the frame show who does what the sentence says?

## Extending
New poses, faces, hats and outfits go in `renderers/three_scene/page/characters.js`, loaded only when a scene has a `person`, so other visual types are unaffected.
