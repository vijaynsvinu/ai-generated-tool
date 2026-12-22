# Cinematic 3D style rulebook (three-scene)

Rewritten 2026-12-22 after the user rejected the first full 3D video (1816): it reused the microwave sample's parts (a sun sphere, heat fields) for a volcano-and-snow story, in a black empty space, with tiny subjects.
What the approved Earth video and microwave sample teach is the CRAFT (lit solid objects, a camera that moves on the word, little text), not their setting. Earth was black because it is set in space; the microwave was a metal box because it is about a microwave oven.
These rules are checked by Claude at the stills stage (the meaning check) and, where marked [code], by the pipeline.

1. **The place comes from the content.** Pick `setting` (sky, ground, weather) from what the sentences are about: a farm in June is day + field, a storm at sea is overcast + sea + rain, an eruption is dusk + sea + ash, a computer is a lit interior. Space (black sky with stars) ONLY when the topic happens in space. A scene may change place when the story does. [code: setting required]
2. **Show the real thing that is said.** The viewer must recognise the named thing without reading a label: a volcano looks like a volcano, a crop looks like a crop. When the shared blocks do not have it, write it as a prop for this topic (`topics/<id>/props3d.js`). Never use a sun or star sphere, a heat field, a glass ball or a wave as a stand-in for something else.
3. **One hero, big.** One main subject fills about 30-60% of the picture above the captions. No tiny object in a big empty frame. [code: the camera may pull back only a little to clear the captions; a shot that still cannot be framed fails at the stills stage]
4. **The camera moves on the spoken word**, to reveal scale, structure or a change. Every sync name changes something on screen. [code: dead-word check]
5. **Solid, lit, detailed objects**: surfaces with shape and texture, lit by the setting's sun and sky, casting shadows. Glow only on things that emit light. Never flat fills, icons, dot grids or plain blocks.
6. **Little text**: a short title, one big number, at most one note (py 110 / 190 / 390), at most 2 at once. The picture carries the meaning; text only names or counts.
7. **Nothing important behind the captions** (below y=1270). Sky and ground may sit behind them (the lower third is darkened so captions stay readable); subjects may not. [code]
8. **Something is always moving**: weather falls, water moves, smoke rises, the camera drifts. A still frame for more than about 3 s is a fault.
9. **Every number comes from facts.py** (`"fact:<key>"`); a drawn size that stands for a number must match it, and a dramatised size (a plume far bigger than true scale) is never labelled as a measurement.

What to cut when a scene looks weak: fewer objects, one hero object, bigger, closer, better light. Do not add more text.
