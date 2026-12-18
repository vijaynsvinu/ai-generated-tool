---
name: shorts-analytics
description: Weekly read-only pull of Shorts analytics (views, average view duration, swipe-away rate) from YouTube Studio through the user's signed-in Chrome, written to docs/learnings.md and used to adjust topic and visual-type choices. Use when the user asks how the videos are doing, weekly, or before picking the next topic. Never uses the Google Cloud API.
---
# shorts-analytics (UNTESTED: written 2026-12-19, never run against Studio)

Read-only. Follow the same Chrome rules as `shorts-publish`: tools via ToolSearch, `tabs_context_mcp`, work in your own tab, stop and ask if Chrome is not connected, the channel is not Dreamloom (`UCyZbC0A-XvK5r1UDBLuWfvw`), or Google asks for any sign-in step. Never enter passwords or approve Google prompts. Change no settings; do not click publish, delete or edit anything.

1. Open `https://studio.youtube.com/channel/UCyZbC0A-XvK5r1UDBLuWfvw/analytics/tab-overview/period-default` (and the per-video pages of the last videos). Read with get_page_text / screenshots.
2. Per video (the last 5-10): views, average view duration and % viewed, swipe-away rate (if shown), subscribers gained, visibility. Record only what the page shows, with the period. If a number is not visible, write "not shown": never estimate.
3. Join with our records: `python -m pipeline.state recent --fields topic_id,title,status,youtube_id,visual_type,look,hook_type,category` (visual fields are empty for videos made before the brief existed).
4. Write/append `docs/learnings.md`: date, period, a table (video, views, avg duration, swipe-away, visual type, hook type, category), then 3-5 lines of what the numbers suggest. Few videos means noise: say so; do not conclude from fewer than about 5 videos or a single outlier.
5. Use it: compare each visual type's retention to the channel median before changing rotation (`RESTRUCTURE.md` variety budget: test a new type with 3-5 private/unlisted uploads; drop types that retain worse than the median). Propose changes to the user; do not change `docs/visual-types.md` statuses on your own.

Private videos show limited analytics. Report that instead of guessing.
