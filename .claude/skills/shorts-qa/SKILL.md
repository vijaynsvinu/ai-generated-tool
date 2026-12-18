---
name: shorts-qa
description: Quality, fact, policy and sameness checks before any upload. Use before publishing or when asked to review a finished Short.
---
# QA gate

Run: `python -m pipeline.qa check video_out/final/<name>.mp4 topics/<topic>/script.json`
Then review manually:
1. **Facts**: every number in the narration matches `facts.py` and has a source. Re-check anything the refute pass flagged.
2. **Policy** (YouTube inauthentic-content guidance): original insight present? Not templated vs the last 20? No AI "expert" giving health/legal/finance/political advice? No deceptive visuals or manipulative framing?
3. **Copyright**: music, font, voice model each have a line in `topics/<topic>/licenses.json`; no mascot or third-party art (see `docs/licenses.md`).
4. **AI disclosure**: is anything photorealistic or a real person's voice? If unsure, disclose.
5. **Audio/video**: 1080x1920, under 60 s, speech clearly above music, captions not clipped.
Return PASS or a list of blocking issues. Never mark PASS if any check is unverified.
