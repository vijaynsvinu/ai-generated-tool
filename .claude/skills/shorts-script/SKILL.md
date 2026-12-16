---
name: shorts-script
description: Write a Shorts script, as long as the idea needs (never squeezed to a target time), as beats with claim ids, from a finished fact table. Use after shorts-research.
---
# Shorts script

Input: `out/<id>/research.json`. Output: `out/<id>/script.json`:
`{"beats":[{"id","text","claims":["c1"],"visual_hint","emotion"}],"voice":{"tone"},"music":{"style"}}`

Every beat gets an `emotion` (hook, wonder, awe, excited, urgent, warm, serious, playful, hush, neutral) - at least 3 different ones; the studio check refuses a script without them. Read `shorts-visual-design` first: the hook, the visual variety and which beat is the 3D hero scene shape the script.

Rules:
- Length follows the content: explain every step the viewer needs, one idea per beat, and stop when the idea is complete. Typically 8-16 beats and 110-260 words (about 45-100 s); never cut an explanation short to hit a time, never pad. NEVER speed the voice up or slow it down to fit a length - the pipeline keeps one natural pace. Hook in the first 3 seconds, ideally a surprising number or a "what if".
- One escalating idea and ONE original insight the viewer will not get from a plain retelling. If you cannot name it, pick another topic.
- Narration must use only numbers produced by `facts.py`; reference them by claim id.
- Short sentences, spoken style, no filler, no "like and subscribe" padding. One closing line.
- Do not mirror any single source's wording.
- Vary structure from the last 5 videos (check `python -m pipeline.qa sameness`).
