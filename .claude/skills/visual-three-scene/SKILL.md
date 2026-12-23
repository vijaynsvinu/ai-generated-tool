---
name: visual-three-scene
description: Visual type three-scene (READY, the default) - cinematic 3D in Three.js for ANY topic - a real setting chosen from the content (sky, ground, weather, light), the topic's own 3D props written per video, and scene data for a shots director, rendered frame by frame in headless Chromium. Use when brief.json says three-scene, or to extend renderers/three_scene.
---
# visual-three-scene (status: ready, the default type: user, 2026-12-22)

Why it was rebuilt: the first full studio video (1816, a volcano and summer snow) was rejected. It forced the topic into the microwave sample's parts (a sun sphere as the volcano, heat fields as farmland) in black empty space, with tiny subjects. The parts list must never decide what a video shows: the CONTENT decides, and anything missing is built for that topic.

**First:** read `topics/<id>/brief.json`. If neither `visual_type` nor `accent_type` is `three-scene`, stop and say so. Then read `docs/style-rulebook.md` (9 rules).

## The method, for any topic
1. **List what each sentence names** (the things, places, changes, numbers). That list is what the viewer must SEE.
2. **Pick the place per scene** (`setting`) from the content. Space only for space topics.
3. **Map each named thing to a 3D object**: a shared block when it truly IS that thing (a glass ball for a drop of water, a sphere `earth` for the planet), otherwise a prop you write for this topic in `topics/<id>/props3d.js`. A stand-in that only works with a label is wrong.
4. **Shoot it**: one hero big in frame, the camera moves on the word that names or changes it, at most 2 text items at once.
5. **Look**: the stills stage renders a sheet; do the meaning check (below) honestly.

## What you write
Per scene, in `scenes.json`: `{"id","renderer":"three-scene","beats":[...],"params":{...}}`. Never write start/end/marks (pipeline.timing derives them from `params.sync`).

```
params: {
  "kind": "film", "film": "shots", "look": "cosmos",
  "setting": {"sky": "day"|"overcast"|"dusk"|"night"|"space", "ground": "field"|"snow"|"sea"|"desert"|"rock"|"city"|"none",
              "weather": "none"|"snow"|"rain"|"ash", "flat"?: 8, "hills"?: 0..3, "mountains"?: 0..30, "sun"?: [azimuth deg, elevation deg]},
  "props": true,                                   only if you wrote topics/<id>/props3d.js
  "sync":  [{"name","beat","phrase","edge":"start"}, ...]
  "world": [ {"id","block", ...params, "at":[x,y,z], "rot"?:[x,y,z], "scale"?: s, "onGround"?: true}, ... ]    onGround: at[1] is the height above the terrain
  "cam":   [ [at, [eye x,y,z], [target x,y,z], fov], ... ]      at least 2 keys; a key's time is a sync name, "start", "end", seconds, or "name+0.8"
  "anim":  { "<object id>.<prop>": [[at, value], ...], "set.snow": [...], "set.weather": [...], "set.dim": [...], "set.sunEl": [...] }
  "measures"?: [ {"at","out"?, "a":[x,y,z], "b":[x,y,z], "label":""} ]
  "text":  [ {"at","out"?,"text","py","size","n"?,"decimals"?,"count"?:[a,b],"spacing"?,"color"?} ]   py 110 title (size 58), 190 big number (size 150-180), 390 note (size 52)
}
```
Scale: the ground's flat middle (radius `flat`, default 8) is where things stand, at y = 0; 1 unit is about 1 metre for everyday things. Keep the hero within about 2-8 units of the camera so it is big. Scenes may be in different places; keep each scene's world list to what that scene needs.

### Setting (page/sets.js): sky dome with sun, clouds and stars, matching fog, sun light with shadows, sky light and reflections
| sky | look | ground | look | weather |
|---|---|---|---|---|
| day | blue sky, clouds, warm sun | field | green farmland with crop rows | snow, rain, ash: particles falling around the camera |
| overcast | grey cloud cover, soft light | snow | snow cover | |
| dusk | low orange sun, dark blue top | sea | moving water | |
| night | dark blue, stars | desert / rock | sand / stone | |
| space | black with stars (space topics only) | city / none | asphalt with a street grid / no ground | |

Animate the place with `set.snow` (0..1 snow spreads over the ground), `set.weather` (0..1 how much falls), `set.dim` (0..1 smoke or ash darkens sky and light), `set.sunEl` (sun height in degrees: a sunset). The lower third of the frame is darkened automatically so captions stay readable on a bright sky.

### Shared blocks (use only when the object IS that thing)
| block | params | anim props |
|---|---|---|
| sphere | kind glass / earth / jupiter / sun / arc / bet, radius: a drop, a lens, a planet, a STAR (only an actual star) | on (scale), turn |
| plume | height, radius, count, hot, ash, size: an eruption, smoke or steam column | rise, spread, cool, shock (0..1), on |
| meter | length, segments, thick, color, track: a segmented gauge for "N out of M" | value (cells lit), on |
| dust | count, spread, color, size, fall: specks in the air, embers (fall < 0) | |
| wave | length, wavelength, amplitude, color: an actual wave (light, sound, radio) | on, grow, run, shift |
| field | radius, spacing, hot, cold, lift: an actual energy or heat pattern on a surface | on |
| disc, room | a platform; a metal room or box (an oven, a chamber) | spin; lamp |

### Props: the topic's own objects (`topics/<id>/props3d.js`)
When the narration names something the blocks do not have (a volcano, a farmhouse, wheat, a ship, a heart, a circuit board, a bridge), write it. Each prop is a function `(ctx, params) -> {group, update(get, time)}`:
```js
export const PROPS = {
  // a simple house; params come from the world entry, animation from get("<prop>", fallback)
  house(ctx, { color = "#b8a48c", roof = "#6b3b2a" }) {
    const { THREE } = ctx, group = new THREE.Group();
    const walls = new THREE.Mesh(new THREE.BoxGeometry(2, 1.4, 1.6), new THREE.MeshStandardMaterial({ color, roughness: 0.9 }));
    walls.position.y = 0.7; group.add(walls);
    const top = new THREE.Mesh(new THREE.ConeGeometry(1.6, 0.9, 4), new THREE.MeshStandardMaterial({ color: roof, roughness: 0.8 }));
    top.position.y = 1.85; top.rotation.y = Math.PI / 4; group.add(top);
    return { group, update: (get, time) => { group.visible = get("on", 1) > 0.01; } };
  },
};
```
`ctx` gives: `THREE`, `rng(seed)` (the only randomness allowed), `groundY(x, z)` (terrain height), `fbm2(x, y)` (smooth noise 0..1 for rock, terrain, bark), `sprite()` (a round soft texture for any particles: never square points), `NOISE` (GLSL noise for your own shaders), `k` (render scale).
Craft: real silhouettes (lathe and extruded shapes, vertices displaced with `fbm2`, many small parts), MeshStandardMaterial with colour variation, instanced copies for many things (crops, trees, houses), moving parts in `update` (smoke rising, wheels turning, leaves swaying). No clock, no Math.random, no loading files: the frame must be a pure function of time. Keep topic words out of prop names (`volcano`, not `tambora`) so they can be reused.

## Meaning check (stills stage, and before you finish)
For every cell of `topics/<id>/video_out/stills3d/sheet_*.png`: write the spoken words, then say whether the frame SHOWS them (the named thing is visible, recognisable and big). It FAILS when it only works because of the text label, when the frame is black or empty, or when something stands in for something else. Fix every failing cell.

## Checks you will hit
- Stage `scenes`: `check_three_scene` (setting valid, ids unique, blocks known or defined in props3d.js, props3d.js uses no clock/random/loading, camera keys, anim ids or `set.*`).
- Stage `stills`: sheets at every key word, plus the gates: a word that changes nothing, a subject behind the captions, a page error (a broken props3d.js shows up here).
- The render re-checks the same gates frame by frame.

## Speed
GPU WebGL plus a JPEG frame grab: about 0.3 s a frame with one worker on the user's laptop; the studio renders up to 3 scenes at once. A 100 s video at 60 fps rendered in about 18 minutes (2026-12-22, before settings existed; shadows and the sky add some cost, not yet measured).

## Older scene kinds (still supported, not used by the studio)
`scale_ladder`, `scale_compare` (look daylight-lab, see skill visual-3d-comparison), and `cosmos` (planets and stars at true scale; used by the Earth video). Old shots scenes without `setting` use `params.mood` (dark space); the studio no longer accepts them.

## Extending the shared library
A prop that proved useful in a video can move into `renderers/three_scene/page/blocks/basic.js` (added to `BLOCKS` there and in `renderers/three_scene/__init__.py`; a test keeps the lists equal). Never put a topic's words or numbers in a block.
