---
name: shorts-qa
description: Quality, fact, policy and sameness checks before any upload. Use before publishing or when asked to review a finished Short.
---
# QA gate

Run: `python -m pipeline.qa check video_out/final/<name>.mp4 topics/<topic>/script.json`
Then review manually:
1. **Facts**: every number in the narration matches `facts.py` and has a source. Re-check anything the refute pass flagged.
2. **Policy** (YouTube inauthentic-content guidance): original insight present? Not templated vs the last 20? No AI "expert" giving health/legal/finance/political advice? No deceptive visuals or manipulative framing?
3. **Copyright**: music, font, voice model each have a line in `topics/<topic>/licenses.json`; no mascot or third-party art (see `docs/guardrails.md`).
4. **AI disclosure**: is anything photorealistic or a real person's voice? If unsure, disclose.
5. **Audio/video**: 1080x1920, at most 3 min, speech clearly above music, captions not clipped.
6. **Look at it** (a green script is not enough): `python -m pipeline.qa contact video_out/final/<name>.mp4` writes a contact sheet (one frame every 2 s); Read the PNG and answer the checklist for the video's `visual_type` (from `brief.json`): is the subject above y=1270, is there a visible change every few seconds, does each frame show what the narration says, is any frame flat or empty, does anything float or crop? Say what you saw. `python -m pipeline.qa frames <mp4>` prints advisory WARN lines (flat background over 3 s; detail below y=1270 on a clip without captions).
7. **Sameness**: `python -m pipeline.qa sameness topics/<topic>` compares the script text with the other topics AND the brief (visual type, look, hook type, category) with the recent videos; it exits 1 on a script over 0.25 or a repeated visual type or look.
Return PASS or a list of blocking issues. Never mark PASS if any check is unverified.
