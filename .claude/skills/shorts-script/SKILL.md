---
name: shorts-script
description: Write a Shorts script, as long as the idea needs (never squeezed to a target time), as beats with claim ids, from a finished fact table. Use after shorts-research.
---
# Shorts script

Input: `topics/<topic>/research.json`. Output: `topics/<topic>/script.json`:
`{"beats":[{"id","text","claims":["c1"],"visual_need","visual_note","emotion"}],"voice":{"tone"},"music":{"style"}}`
Start from `topics/<id>/brief.json` stage 1 (skill `shorts-brief`): the script uses its `hook_type`.

**`visual_need` (required per beat, tool-neutral):** what the beat must SHOW, from this fixed list: `quantity-growth, true-scale-comparison, inner-structure, process-over-time, emergent-behaviour, ranking-or-geography, hypothetical-with-characters, concept-metaphor, history-place-time, code-or-network, text-led`; plus `visual_note`, one free-text line. Write needs, not tools: do not bend the script to suit a renderer. `shorts-visual-select` reads these to choose the visual type after the script.

**Choose the narrator from the content** (you decide; the user approved these 7 voices by ear): `"voice":{"engine":"kokoro","name":<id>,"tone":<calm|curious|energetic|serious>,"why":"one sentence on why this voice fits this topic"}`. Catalogue with measured pitch range and what each is good for: `pipeline/voice.py` `KOKORO_VOICES` (e.g. am_michael for big numbers and energetic hooks, bm_george for space and documentary reveals, am_adam for serious or heavy topics, af_heart for wonder and human stories, af_bella for everyday explainers, af_nicole for calm or reflective, bf_emma for history/culture). Match the voice to the script's mood AND to the visuals planned (a vast cosmic reveal wants a different narrator than a playful kitchen experiment); vary the narrator across consecutive videos unless the content clearly calls for the same one. `tone` sets pace and pauses. Piper (`"engine":"piper"`) remains only as a fallback. The studio check refuses a script without engine, a valid name and a `why`.

**Choose the music the same way**: `"music":{"style":<id>,"why":"..."}` (see skill `shorts-music`; the check requires the reason). Put the biggest impact cue in a breath of the narration (an `awe` or `hush` beat creates one).

Every beat gets an `emotion` (hook, wonder, awe, excited, urgent, warm, serious, playful, hush, neutral) - at least 3 different ones; the studio check refuses a script without them. Add `"stress": ["word", ...]` (1-2 words that appear in the beat) to the beats that carry a key number or term, about every second or third beat: the narrator says those words louder; the pace of the voice never changes. Read `shorts-visual-design` first: the hook, the visual variety and which beat is the 3D hero scene shape the script.

Plan the runtime first: `"runtime":{"seconds":N,"why":"the steps a first-time viewer must understand"}` (whole seconds, at most 180). The idea's `runtime_s` is the starting estimate; change it if the script needs more or less. The spoken narration (words / 2.5) must land within 20% of it; the studio check refuses a mismatch.

Rules:
- Length is yours to decide from the concept (user rule): explain every step the viewer needs, one idea per beat, and stop when the idea is complete. There is no typical or preferred length and a longer Short is fine when the script and content keep the viewer interested; the only limit is YouTube's 3 minutes. Never cut an explanation short to hit a time, never pad. NEVER speed the voice up or slow it down to fit a length - the pipeline keeps one natural pace. Hook in the first 3 seconds, ideally a surprising number or a "what if".
- One escalating idea and ONE original insight the viewer will not get from a plain retelling. If you cannot name it, pick another topic.
- Narration must use only numbers produced by `facts.py`; reference them by claim id.
- Short sentences, spoken style, no filler, no "like and subscribe" padding. One closing line.
- Do not mirror any single source's wording.
- Hook type: the one in `brief.json` (number-shock, what-if, myth-bust, comparison, countdown, paradox); not one used in the last 5 videos.
- Vary structure from the last 5 videos (check `python -m pipeline.qa sameness`).
