# Faceless Shorts Studio

Goal: automated, original, faceless educational YouTube Shorts (9:16, 40-48 s) for channel UChgURSd_KjhgdC8jtNZRaPA.

Rules (always):
- All visuals generated from code or our own skills. No third-party clips, characters, logos, or mascots.
- Every number comes from the topic's `facts.py` and has a source. No health, legal, finance or political advice.
- Upload PRIVATE only. Never publish or schedule publicly without explicit approval per video.
- Never claim a tool works until it has been run. Say what was and was not tested.
- Keep Claude usage low: Claude does research/script/scene spec/QA; scripts in `pipeline/` do rendering, mixing, upload.
- Read `docs/strategy.md` and `docs/licenses.md` before choosing assets.

Flow: shorts-research -> shorts-script -> (voice + timestamps) -> shorts-scenes -> render (shorts-render-manim, anidoodle, huashu-art-motion) -> pipeline.compose -> shorts-qa -> shorts-publish.
