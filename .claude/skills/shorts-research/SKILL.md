---
name: shorts-research
description: Find and score topics for faceless educational Shorts, then build a sourced fact table. Use when asked to find topics, fill the queue, or research a topic before scripting.
---
# Shorts research

Two sections, always both (the studio asks for 5 + 5, change with `{"gems": N}` in `.studio/prefs.json`; print the exact brief with `python -m pipeline.studio --brief`):
- **Trending** (steps 1-6 below): what viewers already look for, found with web search.
- **Unknown gems**: topics that are NOT popular, to give viewers a different taste. See "Unknown gems" below.
Every idea also carries the runtime it needs (`runtime_s` + `runtime_why`): see "Time is decided by the concept".

1. Read `state.sqlite` titles (`python -m pipeline.state list`) so you never repeat a topic.
2. Web-search for candidates in the active niche (default: visual science / how numbers behave; see `docs/guardrails.md`). Prefer evergreen topics with one surprising, checkable number.
3. Score each 1-5: visual payoff (can code animate it?), surprise, searchability, and DIFFERENCE from the last 20 videos. Drop anything under 14/20.
4. For the chosen topic write `pilots/<topic>/research.json`:
   `{"topic","angle","claims":[{"id","text","value","unit","source_url","how_computed"}]}`
   Every number must have a source or a computation in `facts.py`. Primary sources first.
5. Run a second pass that tries to REFUTE each claim. Remove or fix anything shaky.
6. Never write advice on health, legal, finance or politics. Concepts only.

## Unknown gems (a second section of the idea list)
A gem is real, checkable and visual, but little covered: an odd record, a forgotten experiment, a strange unit or scale, a counter-intuitive mechanism, a place, an animal, a number nobody quotes. Not a gem: a popular fact with a new title, a myth, rumour, trivia that one blog asserts, or anything where good Shorts already exist.
1. **Find**: search sideways (primary sources, archives, agency data pages, papers' own figures, museum or survey databases), not "top 10 facts" lists. Brainstorm more than you need and keep the strangest verifiable ones.
2. **Prove it is under-covered** (`novelty_evidence`): WebSearch the topic AND its key number; write what exists ("two text articles, one 40-minute lecture, no Short"). If popular Shorts already cover it, drop it. This evidence is required and checked (at least 6 words).
3. **Verify harder than a trending idea.** Unknown topics are where wrong claims hide: one primary or institutional source for the key number, a second independent confirmation for every other number, and try to refute each claim. If a number rests on a single secondary source, drop the idea or the number. The studio tells the research stage when an idea is a gem.
4. **Score** visual payoff, surprise, verifiability (double weight) and difference from the last 20 videos. Unique is not random: it must hold a first-time viewer from the hook to the payoff, so the hook states why this odd thing matters in one sentence.
5. Present gems and trending ideas in the same list, labelled GEM / TREND, so the user can choose by taste. Record which kind each finished video was (`pipeline.abtest` logs it) so retention can later say whether gems beat trends.

## Time is decided by the concept
Claude, not a fixed target, decides how long the video needs: count the steps a first-time viewer must understand (define each term, show each step, give each big number something to compare with, state the payoff) and write `runtime_s` with the reason. 20 s for one sharp fact, 60-90 s for a mechanism, up to the platform limit of 180 s for a concept that truly needs it. The script repeats it as `runtime: {seconds, why}`; the check requires the spoken narration (words / 2.5) to land within 20% of it. Never speed up or slow down the voice to fit, never pad, never cut an explanation short: if the idea cannot be explained completely in 180 s, pick a narrower idea.
