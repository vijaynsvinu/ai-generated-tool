---
name: shorts-publish
description: Upload a QA-passed Short to YouTube as private with metadata, then record it. Use only after shorts-qa passes and the user approves.
---
# Publish

- Always upload as **private**. Never switch to public or schedule publicly unless the user explicitly says so for that video.
- Check duplicates first: `python -m pipeline.state check <script_hash>`.
- Every finished Short gets `pilots/<topic>/metadata.json` (title, description, tags, ai_disclosure) and `video_out/final/thumbnail.png` without being asked; check each source URL before writing it into a description.
- STYLE (user standing request): title and description are formatted and use emojis.
  - Title: under 70 chars, 1-2 relevant emojis, main hook first; no clickbait the video does not deliver.
  - Description: hook line with emoji -> short explanation -> emoji-headed sections (e.g. key numbers as bullets) -> takeaway -> assumption -> sources (label, URL on its own line) -> voice/music credit -> 3-5 hashtags. Blank lines between sections. Plain text only (YouTube shows no rich formatting; no < >). Emojis support the text, at most one or two per line.
  - Then run `python -m pipeline.metadata pilots/<topic>` and point the user to `metadata.txt` for copy-paste (never ask them to copy from the JSON).
- Metadata: title (under 70 chars, no clickbait that the video does not deliver), description with a one-line summary, sources, and `#Shorts`; 3-5 tags.
- Run: `python -m pipeline.upload out/<id>/final.mp4 out/<id>/metadata.json`
- Record the returned video id: `python -m pipeline.state mark <topic_id> uploaded <video_id>`.
- If the API rejects or locks the video private because the project is unaudited, tell the user; do not retry in a loop.
- Weekly: pull analytics (views, average view duration, swipe-away rate) and write learnings to `docs/learnings.md`.
