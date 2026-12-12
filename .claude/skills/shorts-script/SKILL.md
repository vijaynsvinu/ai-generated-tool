---
name: shorts-script
description: Write a 40-48 second Shorts script as beats with claim ids, from a finished fact table. Use after shorts-research.
---
# Shorts script

Input: `out/<id>/research.json`. Output: `out/<id>/script.json`:
`{"beats":[{"id","text","claims":["c1"],"visual_hint"}]}`

Rules:
- 110-125 words total. Hook in the first 3 seconds, ideally a surprising number or a "what if".
- One escalating idea and ONE original insight the viewer will not get from a plain retelling. If you cannot name it, pick another topic.
- Narration must use only numbers produced by `facts.py`; reference them by claim id.
- Short sentences, spoken style, no filler, no "like and subscribe" padding. One closing line.
- Do not mirror any single source's wording.
- Vary structure from the last 5 videos (check `python -m pipeline.qa sameness`).
