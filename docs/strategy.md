# Faceless Shorts Channel: Strategy, Guardrails, Pipeline and Pilot

Prepared 2026-12-12. Channel ID UCyZbC0A-XvK5r1UDBLuWfvw (changed 2026-12-16 from UChgURSd_KjhgdC8jtNZRaPA: the user made a new channel for generated videos). Status: plan only. Nothing here has been rendered or uploaded. Manim is not installed in the build sandbox and installs were blocked, so all code below is an untested outline.

## 0. What I verified about your stack (and what I could not)

| Tool | What it actually is | Fit for 45 s educational Shorts |
|---|---|---|
| Manim (3b1b/manim, "ManimGL") | MIT. Python animation engine for math explainers. Package `manimgl`; needs Python 3.10+, FFmpeg, OpenGL. README does not confirm headless rendering. | Core engine for numbers, graphs, growth, geometry. For a server pipeline, test the community edition (`manim` package, Cairo renderer) first; it is a separate fork with a different package name and API. |
| Anidoodle | Apache-2.0. Agent skill + Node CLI producing hand-drawn style art and animation, deterministic output. Node 20+, ffmpeg, Playwright. Launch films in 9:16 with .srt/.vtt captions. | Good for doodle-style "object" scenes (paper, planets, people as stick figures). |
| Huashu Art Motion | MIT with exceptions (Clawd mascot not covered; demo character art demo-only; stroke data and fonts keep own licenses). 36 art-style recipes, 8 explainer-video grammars; JSON spec to MP4 via Playwright + ffmpeg; portrait supported. Docs in Chinese. | Good as the stylised "milestone card" and transition layer, and as a source of varied visual grammars. Do not ship the Clawd or demo artwork. |
| Vox Director | MIT. Agent skill for Vox-style paper-collage videos. Requires an Atlas Cloud API key (paid, AI-generated keyframes, motion, narration, music). 9:16 supported. | Not programmatic-from-scratch and not free. Bench for the pilot; consider for occasional story-style Shorts once costs are known. |
| Brag | MIT. Skill that turns a software project you built into a launch video; uses Hyperframes. | Wrong job for educational Shorts. Skip. |
| Lemo-Opuscar | 99 film styles built entirely in code. Default 1920x1080, other sizes on request. Needs ffmpeg 7+, Node 20+, Python 3.11+. One film takes about 30-60 min and a lot of tokens. License not visible in what I read. | Too heavy for daily Shorts on Claude Pro limits. Use as a style library for occasional hero videos. Check its LICENSE first. |
| "Claude Skills for Storytelling Animations" | I have not seen it. | Send me the folder and I will review it. |

Note: the Huashu and Lemo pages I read were stored copies, so details may have moved since.

## 1. Top 5 genres, ranked

Ranking is my judgment, weighing retention fit with animation, ad value, evergreen supply, and policy risk. The RPM evidence is thinner than most blogs imply.

RPM reality check:
- AIR Media-Tech (300 channels, May 2025 to May 2026) puts median long-form RPM at $10.22 for Education & Science against an all-niche median near $2.30. Business & Finance showed $2.01 but on very few channels.
- Shorts pay far less per view. AIR's Shorts study (274 channels) suggests Shorts RPM is roughly 3-8% of long-form in a niche. Other blogs quote $0.01-$0.45 per 1,000 Shorts views. Treat Shorts as a growth funnel to long-form, not a revenue engine.

| Rank | Genre | Why it fits programmatic animation | Retention | Ad value | Risk |
|---|---|---|---|---|---|
| 1 | Visual science and "how numbers behave" (exponentials, scale, probability, physics intuition) | Manim's home turf; a single surprising number is the hook; evergreen | High (payoff in 45 s) | Highest measured niche (Education & Science) | Low |
| 2 | Mental models and psychology concepts | Doodle/whiteboard stick figures (Anidoodle); easy to make visual metaphors | High | Mid | Medium: avoid health/therapy claims |
| 3 | Economics and money concepts (compound interest, inflation, opportunity cost) | Charts and counters in Manim | High | Highest advertiser demand | Medium-high: explain concepts only, never advice; AI "experts" giving financial tips is an explicitly named non-monetizable pattern |
| 4 | Tech and computing explainers (how algorithms, networks, AI work) | Data-structure and algorithm animation suits Manim | Medium-high | Mid-high | Low-medium: fast-moving facts need checking |
| 5 | History and geopolitics micro-stories (timelines, maps) | Timelines and callouts (Huashu, Vox-style) | Highest narrative pull | Lower; sensitive topics can limit ads | Medium-high: accuracy and neutrality |

Recommendation: start with #1, add #4 as a close sibling, and test #2 later. Hold #3 until you have a fact-checking routine you trust.

## 2. Copyright and monetization guardrails

### What original animation does and does not protect

Generating every frame from code removes the biggest source of claims: third-party footage. It does not by itself guarantee no claims. Remaining exposure:
- Music: use only music you generate or that is explicitly licensed for commercial use; log the license per track.
- Voice: confirm the TTS model's commercial-use terms. Never clone a real person's voice.
- Bundled assets: fonts, stroke data, mascots, sample packs. Huashu's Clawd and demo art are excluded from its MIT license.
- Script text: write from facts and your own structure; do not paraphrase a single source closely.
- Look-alike IP: never prompt for known characters or logos.
- Content ID can still false-positive. Keep a license log so disputes are quick.

### The monetization policy that actually matters

- The "reused content" policy targets clips, compilations, reactions. Original animation clears it.
- The relevant risk is "inauthentic content" (renamed from "repetitious content" in July 2025; its guidance was re-clarified in July 2026). The 2026 guidance lists three categories: (1) generic or repetitive, template-looking content that feels repetitive after several videos in a row; (2) unsatisfying or off-putting content, including interchangeable formats, emotional manipulation and deceptive visuals; (3) AI personas presented as human experts on health, legal, finance or politics. YouTube describes this as a clarification, not a new rule.
- YouTube's spam policy gives a close-to-your-setup example: the same background music and repetitive AI imagery across many videos, each reading an AI-generated script.
- AI use itself is not disqualifying; YouTube says AI tools are allowed provided the content is original and authentic.

How to design against the policy (genuine quality, not disguise):
1. Original insight per video: each Short needs a non-obvious angle or computed takeaway, not a retelling.
2. Vary the visual grammar across videos (different layouts, charts, metaphors, pacing) instead of one Manim template. Rotate between Manim, doodle and card styles by topic type.
3. Unique music/sound design per video or small rotating set, logged.
4. Keep the narrator a clearly synthetic voice, never a fake human "expert." For finance/health topics, explain concepts, no advice.
5. Human review gate for the first 30 videos: private upload, you approve.
6. Automated "sameness" check: compare each new script and scene spec to the last 20 and block if too similar.
7. Cite sources in the description and keep a fact table per video.

### AI disclosure

YouTube requires disclosure for altered or synthetic content that seems realistic (for example a synthetic version of a real person's voice). Clearly unrealistic or animated content generally does not. YouTube states that disclosing does not limit audience or monetization eligibility. Check the Studio "Altered content" question for each upload; when unsure, answer honestly.

### Getting monetized

- Ad revenue tier: 1,000 subscribers plus 4,000 public long-form watch hours, or 10M public Shorts views in 90 days. Shorts-feed watch hours do not count toward the 4,000 hours.
- Early tier: 500 subscribers, 3 public uploads in 90 days, plus 3,000 watch hours or 3M Shorts views in 90 days (fan funding features).
- WARNING: one secondary source (vidIQ) says the ad-revenue thresholds rise on 1 Feb 2027 to 8,000 watch hours or 20M Shorts views. I could not confirm this on YouTube's own pages. Verify in YouTube Studio before planning around the numbers.

## 3. End-to-end pipeline

Principle: Claude does the judgment steps (research, scripting, scene specs, QA); plain scripts do the repeatable steps (rendering, mixing, upload). That keeps Claude Pro usage low and the pipeline deterministic.

```
shorts/
  state.sqlite           # topics, status, hashes, upload ids
  topics/<id>/
    research.json        # sources + fact table
    script.json          # beats with text, claim ids
    voice.wav + words.json   # TTS + word timestamps
    scenes.json          # renderer, params, start/end
    clips/               # per-scene mp4
    final.mp4, captions.ass, metadata.json
```

1. Topic research (Claude + web search, weekly batch): candidate topics scored on searchability, visual payoff, number-of-surprise, and sameness vs. last 20. Output: ranked queue.
2. Fact table: every number in the script has a source, a computation, and a claim id. A second, separate pass tries to refute each claim.
3. Script (45 s, about 115-125 words): hook in first 3 s, one escalating idea, one genuine insight, short close. Written as beats.
4. Voiceover: local open-source TTS (candidates: Kokoro, Piper; verify license and quality) or a paid service if quality demands. Produce word-level timestamps (forced alignment) so visuals sync.
5. Scene spec (Claude): scenes.json maps each beat to a renderer: `manim`, `anidoodle` or `huashu`, plus parameters and duration from the timestamps.
6. Render: one adapter per renderer, run by script, 1080x1920, 30 fps. Cache per-scene so a fix re-renders one scene.
7. Compose: ffmpeg concat, voice, music at about -20 dB under voice, loudness to about -14 LUFS, burned-in captions from word timestamps, safe zones for Shorts UI.
8. Automated QA: duration, resolution, audio levels, black/frozen frame detection, caption overflow, sameness score, license log complete.
9. Human gate (first 30 videos): preview file in a folder; approve with a flag.
10. Upload: YouTube Data API `videos.insert` as private, set title, description with sources, tags, AI-disclosure flag; promote to public after approval. Caveat: API projects that have not passed YouTube's audit can be forced to private; check quota and audit status before building around automated public publishing.
11. Analytics loop (weekly): pull views, average view duration, swipe-away rate, subscribers via the YouTube Analytics API; feed winners and losers into the next topic scoring.

Cost: near zero cash if using open-source TTS and your own music. The real constraint is Claude Pro usage; keep Claude to steps 1-5 and 11.

## 4. Pilot Short: "If you folded paper 42 times"

Niche: visual science / how numbers behave. Length about 45 s. Format 9:16.

Numbers (paper 0.1 mm thick, folded in half each time, ignoring that this is physically impossible):
- 10 folds: 102 mm (about 10 cm)
- 20 folds: 104.9 m
- 27 folds: 13.4 km (26 folds give 6.7 km; Everest is 8.85 km)
- 30 folds: 107 km (above the 100 km Karman line)
- 41 folds: 219,902 km
- 42 folds: 439,805 km; Moon average distance is about 384,400 km
- Fold 42 alone adds exactly what the first 41 built, about 220,000 km.

Verify before publishing: paper thickness assumption (typical copy paper is about 0.1 mm), Moon distance and Karman line figures against a source.

### Script

| Time | Narration |
|---|---|
| 0:00 | If you could fold a sheet of paper forty-two times, the stack would reach past the Moon. |
| 0:04 | Sounds impossible. So let's count. |
| 0:07 | Paper is about a tenth of a millimeter thick. Ten folds: ten centimeters. |
| 0:13 | Twenty folds: a hundred and five meters. |
| 0:17 | Twenty-seven folds, and you've passed Mount Everest. |
| 0:21 | Thirty: past the edge of space. |
| 0:24 | Here's the trick. Every fold adds as much height as the whole stack already has. |
| 0:30 | So fold forty-two alone adds two hundred twenty thousand kilometers, as much as the first forty-one combined. |
| 0:38 | Total: four hundred forty thousand kilometers. The Moon is three hundred eighty-four thousand. |
| 0:44 | Doubling feels slow, then suddenly enormous. |

About 120 words; confirm duration against actual TTS output.

### Scene plan mapped to tools

| # | Beat | Visual | Tool |
|---|---|---|---|
| 1 | Hook | Hand-drawn sheet of paper folding; Moon doodle appears at top of frame | Anidoodle (doodle stills/loop, 9:16) |
| 2 | "Let's count" | Cut to clean dark canvas; fold counter "0" and thickness readout "0.1 mm" | Manim |
| 3 | Folds 1-10 | Stack grows; readout auto-switches mm to cm; fold counter ticks | Manim |
| 4 | Folds 10-30 | Camera zooms out on a log-scaled vertical ruler; landmarks lock in at 105 m, Everest, space | Manim |
| 5 | Milestone callouts | Stylised card for each landmark with distance label | Huashu Art Motion (explainer grammar, portrait) |
| 6 | The trick | Two stacked bars: "stack so far" and "next fold adds" equal height, repeating | Manim |
| 7 | Fold 42 reveal | Ruler reaches Moon marker, overshoots; numbers 439,805 vs 384,400 side by side | Manim |
| 8 | Close | Doodle of tiny paper next to big Moon, text "doubling" | Anidoodle |

Benched for this pilot: Vox Director (paid API, collage style off-topic), Brag (wrong purpose), Lemo-Opuscar (too heavy for a 45 s Short).

### Animation code structure (outline, untested)

```
pilot_paper42/
  facts.py        # compute heights from thickness and n; assert against script numbers
  script.json     # beats + claim ids
  scenes.json     # [{id, renderer, start, end, params}]
  manim_scenes.py # FoldCounter (2-3), ZoomRuler (4, 7), DoublingBars (6)
  doodle/         # anidoodle source for scenes 1 and 8
  cards.json      # huashu spec for scene 5
  build.py        # TTS -> timestamps -> render each scene -> ffmpeg compose
```

`facts.py` is the single source of truth: it computes `height(n) = 0.1e-3 * 2**n` meters and the script numbers are generated from it, so narration and visuals can never disagree.

`manim_scenes.py` outline:
- config: pixel_width 1080, pixel_height 1920, frame size matched to 9:16, 30 fps.
- `ZoomRuler(Scene)`: build a log-scaled vertical axis from 0.1 mm to 500,000 km; a `ValueTracker` for fold number n; an updater that sets bar height to `log10(height(n))` and formats the readout with auto units; landmark lines at 0.1 m, 105 m, 8.85 km, 100 km, 384,400 km; `self.play(n.animate.set_value(k), run_time=durations[k])` for each beat, with durations read from the word timestamps.
- `DoublingBars(Scene)`: two rectangles whose heights are equal by construction at each step, to show "adds as much as the whole stack."

`build.py` outline: read scenes.json; for each scene call the adapter for its renderer; verify clip duration equals the planned span; concat; mix; burn captions; run QA; write metadata.json; upload as private.

## 5. Open items and next steps

1. Install and test Manim (community and GL variants) on a machine with network access; confirm headless 1080x1920 rendering.
2. Choose and test the TTS and forced-alignment tools.
3. Review the custom "Storytelling Animations" skill folder once shared.
4. Check Lemo-Opuscar license and whether Hyperframes is useful as a renderer.
5. Confirm the 1 Feb 2027 YPP threshold change in YouTube Studio.
6. Set up YouTube API project, check upload quota and audit requirements.
7. Produce the pilot as a private upload for your review.
