---
name: shorts-brief
description: Step 1 of every Short - decide the category/topic, and the hook type, and write brief.json stage 1. Use before shorts-research, when starting a new video, or when the user asks what the next Short should be about. Research may not start before brief.json exists.
---
# shorts-brief (step 1)

Writes stage 1 of `topics/<id>/brief.json`: `category`, `hook_type`. There is no duration here: length follows the concept, and the pipeline writes `duration_s` itself after the voice, from the measured length. The visual type is NOT chosen here: it is chosen after the script by `shorts-visual-select`.

1. Pick the category and topic (the studio idea list, or the user's request; two sections: trending + unknown gems). Category examples: Visual science / how numbers behave, Mental models, Economics concepts (no advice), Tech / computing, History micro-stories, Streamer incidents (animated).
2. Pick a hook type from `number-shock, what-if, myth-bust, comparison, countdown, paradox`. Not one used in the last 5 videos; the command below refuses a repeat and says what is left.
3. Run `python -m pipeline.brief init topics/<id> --category "..." --hook-type <type>`. It writes `brief.json` and records category + hook in `state.sqlite`.
4. Then `shorts-research`. If the user names a visual type in their request, note it for step 4 (`chosen_by: user`); do not decide it here.

In the one-command studio, the `visual_select` stage writes stage 1 itself (category from the idea, a hook type not used recently) when brief.json has none. Not tested end to end with a real Claude run.
