---
name: visual-kinetic-cards
description: Visual type kinetic-cards - huashu-art-motion parametric clips (finance-style charts, kinetic type, milestone cards) for accents in a Short. Use when brief.json says visual_type or accent_type kinetic-cards, or a scene's renderer is kinetic-cards / huashu.
---
# visual-kinetic-cards (status: ready, use as an accent)

**First:** read `topics/<id>/brief.json`. If neither `visual_type` nor `accent_type` is `kinetic-cards`, stop and say so. Read the `huashu-art-motion` skill for the engine.

## When to use / not
- Use: milestone cards, kinetic type, a data chart with an event every 1-3 s; `text-led` beats.
- Not as the primary type of a whole video: the paper42 test showed the chart sitting still about 6 s between cues. Keep it to an accent unless the scene has frequent data events.

## Scene grammar
Scene: `{"renderer":"kinetic-cards","spec":"huashu/<id>.json"}` (old name `huashu` works). `pipeline/render_huashu.py` fills `"value": "fact:<key>"` from facts.py and turns cue `"at"` mark names into seconds. Grammars: `t3_finance_chart`, `y5_kinetic_type`, others in the skill. One highlight only for t3.

## Camera, safe zone, look
Width 1080, height 1920, theme matching the video's `look` (paper42: `#0b0f1a`). Artwork above y=1270. No blue-purple gradients.

## Render and check
`python -m pipeline.render_scene topics/<id> <scene id> --fps 60`, then LOOK at frames at each cue.

## Licence
MIT with exceptions: never ship the Clawd mascot or Huashu demo art; fonts keep their own licences (`docs/guardrails.md`). No Huashu audio or voice: sound is `shorts-sound-design`.

## Fit and weak spots
Fits: `text-led`, `quantity-growth` (as accent). Weak spots: stillness between cues (above). Update after each render.
