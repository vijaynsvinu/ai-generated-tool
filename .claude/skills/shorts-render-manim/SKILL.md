---
name: shorts-render-manim
description: Write and render Manim scenes for 1080x1920 Shorts with timings driven by scenes.json. Use when a scene's renderer is manim.
---
# Manim for Shorts

- Use Manim Community (`pip install manim`, import `from manim import *`). If the user asks for ManimGL (`manimgl`), the API differs; do not mix.
- Vertical setup at the top of the file:
  `config.pixel_width=1080; config.pixel_height=1920; config.frame_width=9; config.frame_height=16; config.frame_rate=30`
- Safe zone: keep key content between 12% and 78% of frame height (YouTube UI covers the bottom).
- Drive animation lengths from `scenes.json` durations (`run_time=`), never hardcode.
- Generate numbers from the topic's `facts.py`; do not retype them.
- Render one scene per file/class: `manim -qh --fps 30 file.py SceneName`, then move the mp4 to `out/<id>/clips/<scene id>.mp4`.
- Test a single frame first with `-s` before a full render.
- Dark background, high contrast, large type (>= 56 px equivalent), at most 2 text elements on screen.
