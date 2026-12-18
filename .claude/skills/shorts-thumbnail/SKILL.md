---
name: shorts-thumbnail
description: Make the thumbnail of a finished Short (1080x1920 Shorts shape plus 1280x720) from its most striking frame, one big number or word and a short phrase, in the video's own look. Use after the final render and before shorts-publish, or when the user asks for a thumbnail.
---
# shorts-thumbnail

Every finished video ships with a thumbnail (CLAUDE.md); make it without being asked.

1. Read `topics/<id>/brief.json` (`look`, `visual_type`) and `metadata.json`. The thumbnail must look like the video: same palette and type feel, not a generic template.
2. Write in `metadata.json`: `"thumbnail": {"big": "<=10 chars, the number or word", "small": "<=34 chars, the phrase"}`. One subject, one big number, readable at phone size. Numbers come from `facts.py`. No clickbait the video does not deliver; no real person's face or third-party art.
3. Run `python -m pipeline.thumbnail topics/<id> --video video_out/final/<name>.mp4 [--time T]`. It picks the frame by measurement (colour, contrast, detail), then writes `video_out/final/thumbnail.png` (1080x1920) and `thumbnail_169.png` (1280x720). Keep text clear of the Shorts UI (bottom 22 %, top 8 %).
4. LOOK at both PNGs (Read them) at phone size. If the frame is flat or the number is hard to read, pass `--time` for a better frame. Say what you checked.
5. `shorts-publish` uploads `thumbnail.png`.

Honest limits: `pipeline/thumbnail.py` does not read `brief.json` itself; matching the look is a judgement made here, not enforced by code. Frame choice is measured, the design is only checked by looking. Whether Studio accepts the thumbnail is checked at upload.
