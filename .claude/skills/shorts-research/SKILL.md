---
name: shorts-research
description: Find and score topics for faceless educational Shorts, then build a sourced fact table. Use when asked to find topics, fill the queue, or research a topic before scripting.
---
# Shorts research

1. Read `state.sqlite` titles (`python -m pipeline.state list`) so you never repeat a topic.
2. Web-search for candidates in the active niche (default: visual science / how numbers behave; see `docs/strategy.md`). Prefer evergreen topics with one surprising, checkable number.
3. Score each 1-5: visual payoff (can code animate it?), surprise, searchability, and DIFFERENCE from the last 20 videos. Drop anything under 14/20.
4. For the chosen topic write `out/<id>/research.json`:
   `{"topic","angle","claims":[{"id","text","value","unit","source_url","how_computed"}]}`
   Every number must have a source or a computation in `facts.py`. Primary sources first.
5. Run a second pass that tries to REFUTE each claim. Remove or fix anything shaky.
6. Never write advice on health, legal, finance or politics. Concepts only.
