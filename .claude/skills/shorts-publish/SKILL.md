---
name: shorts-publish
description: Upload every finished Short to the Dreamloom YouTube channel as PRIVATE through the user's signed-in Chrome (Claude in Chrome), with metadata, thumbnail and AI disclosure, then record it. Runs automatically after each render; making it public always needs the user's explicit word for that video.
---
# Publish

## Standing user instruction (2026-12-16): after EVERY finished render, upload it to the channel as PRIVATE, without being asked
Channel: **Dreamloom, `UCyZbC0A-XvK5r1UDBLuWfvw`** (the old channel ID is retired). Upload the best candidate (`video_out/final/<id>_CANDIDATE.mp4`, or the file the user names) together with `metadata.json` and `thumbnail.png`. This is private-only: the user reviews it in Studio. Public or scheduled needs the user's explicit word for that video, every time.
The API route (`pipeline.upload`) is NOT used: the user does not want Google Cloud. Use the browser:
1. **Browser**: `/chrome` must be connected in the session. Load the `mcp__claude-in-chrome__*` tools with ONE ToolSearch, call `tabs_context_mcp {createIfEmpty:true}` (it opens its own window/tab in the user's signed-in Chrome; never reuse the user's own tabs). If Chrome is not running or not connected, start it with the user's normal profile (`start chrome` from PowerShell/Bash), wait, retry once; if it still fails, STOP and tell the user (do not loop).
2. **Check the channel first**: open `https://studio.youtube.com/channel/UCyZbC0A-XvK5r1UDBLuWfvw/videos/upload?d=ud`. If Studio says "no permission" or shows another channel, STOP and ask.
3. **Size**: any size is fine (user decision 2026-12-22: never stop because of size). `file_upload` takes at most 10 MB per call, so for bigger files use the route TESTED 2026-12-22 on the 61 MB 1816 video: serve a folder holding ONLY the mp4 (plus metadata.json and thumbnail.png) on 127.0.0.1 with CORS for https://studio.youtube.com (a small SimpleHTTPRequestHandler subclass), then in the open upload dialog run javascript_tool: fetch the mp4 -> File -> DataTransfer -> set it on the dialog's input[type=file] and dispatch 'change'. Studio accepts it and uploads. Fill title and description the same way (fetch metadata.json, document.execCommand('insertText') into the two #textbox contenteditables; emojis survive). Stop the server and close the tab afterwards. If the page's fetch of the video fails with 'Failed to fetch' while small files load (seen 2026-12-25), serve the video under a neutral name such as payload.bin and give the File its .mp4 name in the page. DOES NOT WORK here: clicking Select files and driving the Windows Open dialog (no native dialog opens for an extension click). A custom thumbnail and clickable description links need the channel's one-time phone verification: never attempt it, tell the user.
4. `find` the hidden file input in the upload dialog, `file_upload` the mp4 (never click "Select files": it opens a native dialog we cannot see).
5. Fill, in this order: title (select all, type), description (type the full text from metadata.json, sources included; close the hashtag suggestion popup by clicking a blank area), thumbnail (`file_upload` to the thumbnail input; if Studio refuses, say so), audience **No, not made for kids**, Show more: tags, **Education** category, English language, AI use = Yes when metadata.json `ai_disclosure` is true.
6. Visibility: select **Private**, then Save. Reload the Shorts list and confirm the row shows Private.
7. Record it (`python -m pipeline.state mark <topic_id> uploaded <video_id>` if the id is visible in the Studio URL) and tell the user: title, Private, file used, what could not be checked. Close the tab you opened.
8. Never enter passwords or approve Google prompts (captcha, "confirm it's you"): stop and tell the user.


- Always upload as **private**. Never switch to public or schedule publicly unless the user explicitly says so for that video.
- Check duplicates first: `python -m pipeline.state check <script_hash>`.
- Every finished Short gets `topics/<topic>/metadata.json` (title, description, tags, ai_disclosure) and `video_out/final/thumbnail.png` without being asked; check each source URL before writing it into a description.
- STYLE (user standing request): title and description are formatted and use emojis.
  - Title: under 70 chars, 1-2 relevant emojis, main hook first; no clickbait the video does not deliver.
  - Description: hook line with emoji -> short explanation -> emoji-headed sections (e.g. key numbers as bullets) -> takeaway -> assumption -> sources (label, URL on its own line) -> voice/music credit -> 3-5 hashtags. Blank lines between sections. Plain text only (YouTube shows no rich formatting; no < >). Emojis support the text, at most one or two per line.
  - Then run `python -m pipeline.metadata topics/<topic>` and point the user to `metadata.txt` for copy-paste (never ask them to copy from the JSON).
- (API route, unused: `python -m pipeline.upload <mp4> <metadata.json>`; the browser route above is the standing method.)
- Record the video id: `python -m pipeline.state mark <topic_id> uploaded <video_id>`.
- If the API rejects or locks the video private because the project is unaudited, tell the user; do not retry in a loop.
- Weekly analytics: skill `shorts-analytics` (writes `docs/learnings.md`). Thumbnail: skill `shorts-thumbnail`.
