# Restructure plan: Visual Type layer, 3D depth, skill cleanup

Handoff for Claude Code. Written 2026-12-18 after reading `vijaynsvinu/ai-generated-tool` (commit 12b5594, 112 tracked files). Nothing in the repo was changed, run or rendered by the author. Everything below that says "untested" is a design, not a result.

> Saved verbatim from the user's message on branch `restructure`. See "Phase 0 report" at the end for how the repo differs from the snapshot this plan was written against.

## 0. How to use this file

Start Claude Code with:

> Read RESTRUCTURE.md fully. Work ONE phase at a time (section 8). Before each phase, list exactly which files you will move, delete or create and wait for my "go". After each phase run `pytest -q tests`, report what passed and what you did not test, and stop. Never delete a file I have not approved by name; move it to `_to_delete/` first. Do not claim any renderer works until you have rendered a still and looked at it.

## 1. What I found (diagnosis)

### Why every video looks the same

1. **The "choice" in `scenes.json` is a tool, not a look.** `renderer` is `manim | anidoodle | huashu`. Nothing says what kind of visual the video is, so Claude always builds the same thing: a dark `#0b0f1a` Manim data scene with one Anidoodle hook.
2. **The renderers are paper42 in disguise.** `pipeline/render_scene.py` passes `PAPER42_KEYS`, `PAPER42_MARKS`, `PAPER42_FPS` etc. as env vars. `manim_scenes.py` classes are `FoldCounter, ZoomRuler, DoublingBars, PaperToMoon, DoublingBoom`. `render_anidoodle.py` injects `folds` from `facts()["moon_fold"]` into `paperData.ts`; the films are `paperFold`, `paperBoom`, `paperKit`. `pipeline/timing.py` has `HOLD = {"FoldCounter": 0.5, "ZoomRuler": 2.0}`. A new topic therefore means "copy paper42 and edit it", which reproduces the same grammar (counter, ruler, bars).
3. **No variety control exists.** `shorts-scenes` says "rotate the style mix" but nothing records or enforces it. `state.sqlite` has `topic_id, title, script_hash, status, youtube_id` only, and `qa sameness` compares script text only, not visuals.
4. **`--look classic|enhanced` doubles the code paths.** Each scene carries a Manim version plus an `enhanced` override. That is a second, hidden decision.
5. **Visuals are squeezed.** Captions own everything below y=1270, so Manim is zoomed to 0.84 and lifted 125 px. All visuals live in the top 66% of the frame, and backgrounds do not bleed behind the captions.

### Why there is no 3D depth

- The repo contains no 3D path at all. A search for `ThreeD`, `depth`, `parallax` finds only the word "camera" in one Anidoodle film and the mythology skills.
- Manim Community's default renderer is 2D (Cairo), and `manim_scenes.py` monkeypatches `Scene.setup` with a 2D camera shift. (Manim has a `ThreeDScene`, but I have not tested it in your setup.)
- `mythology-luminous-diorama` describes "2.5D layered depth" but it is a prompt only, with no renderer behind it.

### Why Claude gets confused

- **Path conflicts.** Skills `shorts-research`, `shorts-script`, `shorts-qa`, `shorts-publish` say `out/<id>/...`. `CLAUDE.md` and the code use `pilots/<topic>/` and `video_out/final/`. `out/` is also gitignored.
- **Direct contradiction on SFX.** `CLAUDE.md` says "real CC0 recordings first, earshot bank only as fallback". `shorts-sound-design` says the earshot bank is the default and real recordings only on request (user feedback on paper42). Pick one (section 9, default: the skill wins).
- **README is stale.** It says voice is "not wired" (but `pipeline/voice.py` exists with Piper + Whisper), lists compose via `pipeline.compose spec.json` (the flow is `pipeline.make`), and omits several skills.
- **Four competing sound skills.** `shorts-sound-design`, `real-sound` (33 files, a multi-agent premium-film pipeline that `shorts-sound-design` itself says is not for Shorts), `earshot` (47 KB SKILL.md, whose listening tools are not installed), `openverse-sfx`. Their descriptions overlap on "sound design", "SFX", "music".
- **Weight.** Third-party and off-topic skills are about 50 of the 112 tracked files. By size, `earshot` + 7 `mythology-*` + `real-sound` + `openverse-sfx` SKILL.md files are about 171 KB; all nine of your own `shorts-*` skills together are about 17.5 KB.
- **Duplicates.** `shorts-publish` repeats its metadata bullet; the caption rule is in both `CLAUDE.md` and `shorts-captions`. `docs/strategy.md` (15 KB, status "plan only, untested") is still named "read before choosing assets" in `CLAUDE.md`.

## 2. Target flow (Claude chooses the visual type from the script)

Decision (user, 2026-12-18): the user does NOT pick the visual type up front. Claude picks it after the script exists, from what the script needs to show. If the user names a type in their request, that wins.

```
STEP 1  CATEGORY / TOPIC   -> what it is about.                       (skill shorts-brief)
STEP 2  Research + fact table
STEP 3  Script             -> hook type chosen here; every beat gets a tool-neutral "visual_need"
STEP 4  VISUAL TYPE        -> Claude chooses from the script (NEW)     (skill shorts-visual-select)
STEP 5  Voice + word timestamps
STEP 6  Scene spec         -> uses ONLY the grammar of the chosen visual type
STEP 7  Render             -> one renderer per visual type
STEP 8  Sound design
STEP 9  Captions + compose
STEP 10 QA                 -> adds a frame contact-sheet review
STEP 11 Publish (private) -> STEP 12 Analytics
```

### One file stops the confusion: `topics/<id>/brief.json`, written in two stages

Stage 1 (step 1, `shorts-brief`): `topic_id`, `category`, `hook_type`, `duration_s`.
Stage 2 (step 4, `shorts-visual-select`): `visual_type`, `accent_type`, `look`, plus the audit trail below.
Every skill after step 4 starts with: "Read `brief.json`. If this skill is not for `visual_type`, stop and say so."

```json
{
  "topic_id": "paper42",
  "category": "visual-science",
  "hook_type": "number-shock",
  "duration_s": 45,
  "visual_type": "three-scene",
  "accent_type": "doodle-sketch",
  "look": "blueprint-light",
  "visual_rationale": "7 of 9 beats are quantity growth and true-scale comparison; camera climbing a stack shows it best",
  "runner_up": "data-motion",
  "chosen_by": "claude",
  "rotation_blocked": ["data-motion"]
}
```

Rules: one primary visual type (about 70% or more of the runtime) plus at most one accent type for the hook or payoff. `look` is a palette/type/music-mood preset that belongs to the visual type; it is not a separate level of decisions. `chosen_by` is `claude` or `user`.

### How Claude chooses (the `shorts-visual-select` rubric)

1. **The script describes needs, not tools.** `shorts-script` writes a `visual_need` per beat from this fixed list (plus a free-text line): `quantity-growth`, `true-scale-comparison`, `inner-structure`, `process-over-time`, `emergent-behaviour`, `ranking-or-geography`, `hypothetical-with-characters`, `concept-metaphor`, `history-place-time`, `code-or-network`, `text-led`. The script must not be bent to suit a tool.
2. **Mapping (starting point, tune after real results):**

| Dominant visual need | Candidate types |
|---|---|
| quantity-growth | `data-motion`, `three-scene`, `reveal-countdown`, `math-geometry` |
| true-scale-comparison | `3d-comparison`, `three-scene`, `split-compare`, `skeleton-3d` |
| inner-structure | `3d-cutaway` |
| process-over-time | `whiteboard`, `simulation`, `timelapse-build` |
| emergent-behaviour | `simulation`, `physics-race`, `audio-reactive` |
| ranking-or-geography | `ranking-race`, `map-timeline` |
| hypothetical-with-characters | `stickman-25d`, `skeleton-3d`, `flat-character-skit` |
| concept-metaphor | `doodle-sketch`, `whiteboard` |
| history-place-time | `depth-parallax`, `map-timeline` |
| code-or-network | `code-terminal`, `data-motion` |
| text-led | `kinetic-type`, `kinetic-cards`, `text-story` |

3. **Score:** for each allowed type, rate 0-3 how well it shows each beat's `visual_need`; the highest total wins; the category table in section 3 is only a tie-breaker.
4. **Allowed set comes from code, not memory:** `python -m pipeline.state allowed-types` returns only types that are (a) `status: ready` in `docs/visual-types.md` (has a proof still + clip), and (b) not blocked by the rotation rule below. Claude may not pick outside that list. Experimental types need an explicit "allow experimental" from the user.
5. **If the best fit is blocked by rotation,** take the next best; do not override the rule. **If no allowed type scores well** (for example under 60% of the maximum), do not force it: rewrite the weakest beats' `visual_need`, or return to research and pick a more visual topic.
6. **Write the audit trail** (`visual_rationale`, `runner_up`, `rotation_blocked`, `chosen_by`) into `brief.json` and show it to the user in two lines before rendering.

### Rotation rule (enforced by code, not by Claude's memory)

Add `visual_type, accent_type, look, category, hook_type` columns to `state.sqlite`. `python -m pipeline.state allowed-types` excludes any `visual_type` used in the last 3 videos and any `look` used in the last 2 (reading the last 20 rows). `shorts-visual-select` may only choose from what it returns. Extend `pipeline.qa sameness` to compare these fields as well as the script text.

## 3. Visual type catalogue (v1)

| id | Engine | Best for | Status |
|---|---|---|---|
| `data-motion` | Manim CE (2D) | numbers, growth, graphs, geometry, algorithms | exists (was `shorts-render-manim`) |
| `doodle-sketch` | Anidoodle | hooks, metaphors, objects, hand-drawn feel | exists (part of `shorts-render-art`) |
| `kinetic-cards` | huashu-art-motion | milestone cards, kinetic type, quick data events | exists (part of `shorts-render-art`); its own notes say it sits still between cues, so use for accents only |
| `three-scene` | Three.js in headless Chromium via Playwright (already needed for Anidoodle); Blender `bpy` as the optional hero renderer | real 3D: scale ladders, towers, orbit reveals, fly-throughs, exploded views | NEW, untested |
| `depth-parallax` | layered 2.5D (Three.js orthographic/perspective planes); Depth Anything V2 Small only when starting from a flat image | diorama, history, "enter the picture" shots | NEW, untested |

### Extended catalogue (build after v1, in this order; all untested)

| # | id | Engine (code-only, no paid service) | Best for |
|---|---|---|---|
| 6 | `simulation` | numpy/Canvas or Three.js particles: gravity, Galton board, diffusion, flocking, cellular automata, fractals | probability, physics, "watch it emerge"; hard to make look templated |
| 7 | `kinetic-type` | HTML/CSS or huashu `y5_kinetic_type`: text-only motion | myth-busts, quotes, countdowns, cheap fast videos |
| 8 | `whiteboard` | Anidoodle / SVG stroke-draw: diagrams drawn live on a board | mental models, step-by-step ideas |
| 9 | `code-terminal` | HTML/CSS animated terminal, code editor, packets on a network | tech and computing explainers |
| 10 | `map-timeline` | D3 or Manim with public-domain Natural Earth data | history, geography, "how it spread" |
| 11 | `cutout-collage` | SVG shapes with layered motion (code route); Vox Director only as a paid option | story-style Shorts |
| 12 | `pixel-retro` | canvas sprites at 360x640, scaled 3x with nearest-neighbour | playful topics, games, computing history |

Needs an image or character generator that this repo does not have (off until one is chosen and its licence checked):
- `ai-footage` (Vox Director / Atlas Cloud, paid API; realistic output needs the YouTube altered-content disclosure).
- The seven `mythology-*` styles: pixel art, chibi cartoon, cinematic cel, cutout puppets, folk scroll, luminous diorama, painterly storybook. Keep them only if you still make mythology reels.

Grammars, not separate types: A-vs-B split screen, countdown, before/after, top-N list. They live inside the type that suits them (usually `data-motion` or `three-scene`).

### Trending additions (research of 2026-12-18; all untested)

| # | id | Engine | What it is | Evidence (weak to medium; see section 10) |
|---|---|---|---|---|
| 13 | `stickman-25d` | HTML canvas characters (code-drawn, original) + Three.js camera plan + Blender EEVEE or Three.js sets | Flat 2D characters with thick outlines inside 3D scenes; the camera almost never stops | A public write-up describes an 11-step Claude Code pipeline for this look and claims a 32M-view Short (unverified). Trend trackers list physics and science thought experiments as a recurring pattern |
| 14 | `3d-cutaway` | `three-scene` engine | Cross-sections and exploded views of buildings, machines, biology | A 3D urban-engineering explainer is listed at 8.6M TikTok views |
| 15 | `3d-comparison` | `three-scene` engine | Objects at true scale (animal eyes, planets, the universe) | A creator names 3D comparison animations as a viral format |
| 16 | `satisfying-loop` | `three-scene` engine + a physics library (for example Rapier or cannon-es; verify licences) | 5-10 s procedural physics loops (marbles, balls, shape transitions) | vidIQ sample of one channel: 48 Shorts in 10 days, median 193K views, median length 6 s, top 2.97M. Easy to copy, so high policy risk if templated |
| 17 | `ranking-race` | `data-motion` (Manim) or D3 via Playwright, public-domain Natural Earth and open datasets | Bar-chart races, country comparisons on a map | Data channels post these as Shorts |
| 18 | `isometric-lowpoly` | `three-scene` engine (orthographic camera) | Tilted miniature worlds, low-poly or clay look | Listed among 2026 animation trends |

Key point: types 13-16 and 18 share the `three-scene` engine. Build that engine first (phase 5); each of these is then a scene grammar plus a look preset, not a new renderer.

Suggested build order after v1: `3d-comparison` (fits visual science, easiest to verify), `3d-cutaway`, `stickman-25d` (original characters only; never imitate Alan Becker's or any known characters), `ranking-race`, `isometric-lowpoly`, `satisfying-loop` last (teaches nothing, easiest to copy).

Hold or skip (not code-only, or policy risk):
- Photoreal AI "satisfying" clips: need a video generator you do not have, and carry AI-labelling rules.
- Fandom meme animatics (song-timed templates that insert existing characters): breaks the no-third-party-characters rule.
- AI-avatar "experts" and emotionally manipulative story content: fall into YouTube's non-monetisable buckets.
- Calm study/ambient loops: low value per view for Shorts.

Policy reminder: YouTube's July 2026 clarification targets material easily made with AI, CGI or templates with little variation from video to video. The more templated a type is (loops, ranking races), the more the rotation rule and per-video originality matter.

### Round 2 additions (research of 2026-12-18, second pass; all untested)

Sources are again mostly tool-vendor and trend blogs. I give the claim as the page makes it and do not treat any as proof. Only formats a code-only pipeline can make are listed; ones that need camera footage, a person or a video generator are in the skip list below.

| # | id | Engine | What it is | Best `visual_need` | Evidence and caveat |
|---|---|---|---|---|---|
| 19 | `skeleton-3d` | `three-scene` engine with a procedural low-poly skeleton you build yourself (no AI-generated or downloaded character) | A skeleton "presenter" next to props and charts: facts, size comparisons, "what would happen if" | `hypothetical-with-characters`, `true-scale-comparison` | One marketing post names a channel with 44M+ views and calls it the top Shorts trend of 2026; none of that is sourced or verified. Many channels likely use the same look, so keep your own skeleton design and vary the sets |
| 20 | `text-story` | HTML/CSS (Playwright) text reveal + a procedurally generated background (flowing gradients, particles, shader). Never reuse stock "satisfying" footage | Sentences appear line by line over a calm moving background; the voiceover reads them | `text-led`, `concept-metaphor` | Listed first among eight faceless formats by one dev blog; air.io lists the "silent hook" (visuals and text carry it with no voice) as faceless-friendly. Low effort means a high templating risk, so use it sparingly |
| 21 | `split-compare` | HTML/CSS or `data-motion`; wipe and slider transitions | Two panels, before/after wipes, a pros-and-cons scorecard filling in | `true-scale-comparison`, `process-over-time` | Comparison and before/after both appear in FlowShorts' list of ten formats. A split-screen guide says a second moving panel keeps people watching. Do not use gameplay or other people's footage as the second panel; draw your own |
| 22 | `timelapse-build` | `three-scene` or `doodle-sketch` stepped faster and faster | A thing is built or assembled in seconds (a city, a circuit, a cell, an argument) | `process-over-time`, `inner-structure` | "Process speedrun" is on air.io's 13 formats and marked faceless-friendly |
| 23 | `reveal-countdown` | `kinetic-cards` + shader blur/unmask or a hidden-object reveal | A slow build with the payoff in the last seconds: a blurred object sharpens, a number counts down, a "wait for it" | `quantity-growth`, `concept-metaphor` | "Wait for it" reveal and countdown tension appear on air.io and virvid lists. It is a pacing device as much as a look, so it also works as an accent on any type |
| 24 | `flat-character-skit` | SVG or canvas rig with original characters; Anidoodle for motion | Simple flat characters acting out a short scene with speech bubbles; humour or "relatable pain" | `hypothetical-with-characters` | air.io lists humorous animation and animated pain-point videos as faceless; the anijam trends page lists meme animation. Highest effort and hardest to keep consistent; original characters only |
| 25 | `audio-reactive` | `three-scene` or a GLSL shader driven by the audio waveform | Shapes pulse with the voice or music; waveforms, frequencies, resonance | `emergent-behaviour`, `concept-metaphor` | Opus lists audio-reactive visuals among 2026 aesthetics (the page describes AI-generated ones). Our version is generated by code, so it fits sound, wave and music topics best |
| 26 | `physics-race` | 2D physics (for example matter.js) or `three-scene` + a physics library | Marbles or shapes race through tracks with labels and a scoreboard; each result illustrates a rule (rolling, probability, friction) | `emergent-behaviour`, `ranking-or-geography` | Marble runs and races are a long-running spectator genre (a Dutch channel built a league around them; a chain-reaction channel reports 25M+ views). Not Shorts-specific evidence |
| 27 | `math-geometry` | Manim (already installed) | Proofs without words, fractal zooms, number patterns, shape transformations | `quantity-growth`, `concept-metaphor` | No trend source found; this is my addition because Manim is already in the repo, so it is the cheapest new look. Treat it as a test |

Merged rather than added: the "Vox / video essay" style is covered by `map-timeline` plus `kinetic-cards` (the archival footage part is not code-only); "screen recording of an AI tool" is `code-terminal` with a fake window; "silent hook" is a mode of `kinetic-type` or `text-story`; "looping Short" is a technique (end on the opening frame) that any type can use and `satisfying-loop` depends on.

Skip list additions (not code-only, or policy risk): hands-only ASMR and flat-lay (need real footage); talking-head, UGC review and POV skits (need a person); Reddit-story or split-screen over gameplay (relies on other people's footage and sits in the reused-content bucket); AI avatar "experts"; fandom animatics; "AI music-video morphs" that need an image or video generator.

### Variety budget (how many types you actually need)

- With the rule "no same type in the last 3 videos", you need at least 5 `ready` types to publish at all and about 8 to keep real variety. All 27 are not needed at once.
- Count distinct looks, not distinct ids. Types sharing the `three-scene` engine (13-16, 18, 19, 22, 25, 26) can look alike to a viewer if their palettes and cameras match. Give each its own `look` presets, and the rotation rule should also avoid the same engine twice in a row.
- Suggested first eight to get `ready`, one per engine family so the feed really changes: `data-motion` (Manim), `doodle-sketch` (Anidoodle), `kinetic-cards` (huashu), `three-scene` (Three.js), `depth-parallax`, `3d-comparison`, `whiteboard`, `text-story`. Then add `simulation`, `split-compare`, `ranking-race`, `stickman-25d` as you prove them.
- Test each new type with 3-5 private uploads and compare retention before putting it in regular rotation. Drop types that retain worse than your median.

### Category x visual type (tie-breaker priors only; the script's `visual_need` decides, see section 2)

| Category | First choice | Second | Accent |
|---|---|---|---|
| Visual science / how numbers behave | `three-scene` | `data-motion` | `doodle-sketch` |
| Mental models / psychology | `doodle-sketch` | `kinetic-cards` | none |
| Economics concepts (no advice) | `data-motion` | `kinetic-cards` | `doodle-sketch` |
| Tech / computing | `data-motion` | `three-scene` | `kinetic-cards` |
| History micro-stories | `depth-parallax` | `doodle-sketch` | `kinetic-cards` |

### What each `visual-*` skill must contain (same template, keeps them consistent)

1. When to use / when not to use (one line each).
2. Scene grammar: the 4-6 scene kinds this type may use, with the JSON params for each.
3. Camera and motion rules, and the safe-zone rule (section 7).
4. Look presets (2-3: palette hex, font, caption style, music mood).
5. Render command, expected time per scene, and the one still-frame check before a full render.
6. Licence notes for anything it pulls in.
7. A "known weak spots" list that gets updated after each real render.
8. Its `visual_need` fit (which needs from section 2 it serves best) and its `status` (`ready` only after a proof still and clip; otherwise `experimental`).

### Reference links (look only; do not copy other creators' visuals, characters or scripts)

| Visual type | Link |
|---|---|
| `data-motion` | https://docs.manim.community/en/stable/examples.html |
| `doodle-sketch` | https://github.com/alexgreensh/anidoodle |
| `kinetic-cards` | https://github.com/alchaincyf/huashu-art-motion |
| `three-scene` | https://threejs.org/examples/ |
| `depth-parallax` | https://flavioow.github.io/threejs-depth-portrait/ |
| `simulation` | https://ncase.me and https://github.com/blob42/awesome-explorables |
| `kinetic-type` | https://www.creativebloq.com/typography/examples-kinetic-typography-11121304 and https://wyzowl.com/kinetic-typography/ |
| `whiteboard` | https://www.b2w.tv/blog/best-whiteboard-explainer-videos and https://justcreative.com/best-whiteboard-videos/ |
| `code-terminal` | https://github.com/ines/termynal and https://docs.asciinema.org/ |
| `map-timeline`, `ranking-race` | https://observablehq.com/@d3/-/collection/gallery |
| `cutout-collage` | https://github.com/Alisa0808/vox-director (paid API in that repo; ours is code-only) |
| `pixel-retro` | https://creativebloq.com/illustration/examples-pixel-art-2132036 and https://itch.io/misc/tag-animation/tag-pixel-art |
| `stickman-25d` | https://youmind.com/landing/x-viral-articles/viral-25d-stickman-claude-kit (pipeline write-up) |
| trend data | https://virlo.ai/agents/cinematic-stick-figure-ugthb9 and https://vidiq.com/youtube-stats/channel/@satisfyingshortly/videos/index.md |
| `skeleton-3d` | https://vibeeffect-eil.pages.dev/blog/skull-video-viral-trend-2026 (marketing post; claims unverified) |
| `text-story` | https://dev.to/wedgemethoddev/how-to-make-viral-short-form-videos-without-showing-your-face-37hl |
| `split-compare`, `timelapse-build`, `reveal-countdown`, `flat-character-skit` | https://air.io/en/youtube-hacks/13-types-of-shorts-that-always-go-viral-with-examples and https://www.flowshorts.app/blog/best-video-ideas and https://virvid.ai/blog/viral-shorts-structures-faceless-2026 |
| `split-compare` (why it holds attention) | https://ghostshorts.com/guides/split-screen |
| `audio-reactive` | https://www.opus.pro/blog/editing-aesthetics-dominating-short-form-2026 |
| `physics-race` | https://nerdbot.com/2026/09/08/why-the-internet-cannot-stop-watching-marble-runs-and-falling-balls/ and https://wepresent.wetransfer.com/story/kaplamino-olivia-solon/ |
| `math-geometry` | https://docs.manim.community/en/stable/examples.html |

## 4. Skills: keep, merge, remove, add

### Keep (small edits)

| Skill | Change |
|---|---|
| `shorts-research` | fix paths to `topics/<id>/`; read `brief.category` |
| `shorts-script` | add `hook_type` library (number-shock, what-if, myth-bust, comparison, countdown, paradox); pick one not used in the last 5. Replace the free-text `visual_hint` with a required `visual_need` per beat from the fixed list in section 2 (tool-neutral), plus one line of free text |
| `shorts-scenes` | read `brief.json`; only use the grammar of `visual_type` (+ one accent); drop the "rotate the style mix" line (code does it now) |
| `shorts-captions` | keep as is |
| `shorts-sound-design` | keep as the ONLY sound entry point; resolve the SFX contradiction |
| `shorts-qa` | fix paths; add the contact-sheet review (section 6) |
| `shorts-publish` | fix paths; remove the duplicated metadata bullet; move the weekly analytics bullet out |

### Split

`shorts-render-manim` becomes `visual-data-motion`. `shorts-render-art` splits into `visual-doodle-sketch` and `visual-kinetic-cards`.

### Add

| New skill | Job |
|---|---|
| `shorts-brief` | Step 1: decides category/topic, hook type and duration; creates `brief.json` stage 1. Research may not start before it exists. |
| `shorts-visual-select` | Step 4: reads `script.json`, applies the section 2 rubric, picks `visual_type`, `accent_type` and `look` from `python -m pipeline.state allowed-types`, writes the audit trail into `brief.json`. If the user named a type, uses it (`chosen_by: user`) after the rotation check. Voice and scenes may not start before stage 2 exists. |
| `visual-three-scene` | 3D scenes (section 7) |
| `visual-depth-parallax` | 2.5D layered depth (section 7) |
| `shorts-analytics` | weekly pull of views, average view duration, swipe-away rate; writes `docs/learnings.md` (referenced today but the file does not exist); feeds category/visual-type scoring |
| `shorts-thumbnail` | CLAUDE.md says every video ships a thumbnail, but no skill or pipeline module makes one. Own small skill, same `look` as the video |

### Remove from `.claude/skills/` (move to `_to_delete/` first, you confirm)

| Item | Reason |
|---|---|
| `real-sound` (33 files) | `shorts-sound-design` already says its full pipeline is for premium films; its rules are already copied into `shorts-sound-design`; it competes for the same triggers |
| `earshot` SKILL.md (47 KB) | keep the `earshot` CLI as a tool dependency, but do not load it as a skill; one line in `shorts-sound-design` covers `earshot sfx list/render` |
| `openverse-sfx` | keep only if `pipeline/sfxlib.py` calls its scripts; otherwise fold the three rules that matter (CC0 first, credits.txt for CC-BY, search budget) into `shorts-sound-design` |
| 7 `mythology-*` | different channel type, prompts with no tools. Move to `docs/archive/style-library/` and mine them for ideas (layer counts, parallax ratios, pixel grid) for the new visual types. Delete outright if no mythology reels are planned |
| `vox-director`, `brag`, `lemo-opuscar` from `scripts/install_skills.sh` | paid API / wrong job / non-commercial assets in a monetised channel. Re-add only when a visual type needs one |
| `skills-lock.json` entries for anything removed | keep the file consistent |

If a third-party skill must stay, put it outside `.claude/skills/` (for example `vendor/`) so its description is not in Claude's skill list, or, if your Claude Code version supports it, set `disable-model-invocation: true` in its frontmatter (check the current Claude Code docs; I did not verify the option).

Result for v1: 19 skill folders become 16 (11 shared pipeline skills, including `shorts-brief` and `shorts-visual-select`, + 5 visual types), all with non-overlapping triggers, and every one is yours. Each extended or trending type adds one more `visual-*` skill: 23 in total at 12 types, up to 38 at all 27 code-only types (11 shared + 27 visual). You do not need all of them: see the variety budget in section 3 (aim for about 8 ready types first).

## 5. Target repo structure

```
CLAUDE.md                  # <= 60 lines: hard rules + flow + "read brief.json first"
README.md                  # human setup only; matches reality
RESTRUCTURE.md             # this file (delete after migration)
docs/
  guardrails.md            # merge of strategy.md section 2 + licenses.md (policy, licences, disclosure)
  visual-types.md          # catalogue, category matrix, rotation rule (single source of truth)
  learnings.md             # written by shorts-analytics
  archive/                 # old strategy.md, style-library/ (mythology)
.claude/skills/
  shorts-brief/            # NEW  step 1: category/topic
  shorts-visual-select/    # NEW  step 4: Claude picks the visual type from the script
  shorts-research/  shorts-script/  shorts-scenes/
  visual-data-motion/  visual-doodle-sketch/  visual-kinetic-cards/
  visual-three-scene/  visual-depth-parallax/          # NEW
  shorts-sound-design/  shorts-captions/  shorts-qa/
  shorts-thumbnail/  shorts-publish/  shorts-analytics/ # last two partly NEW
renderers/
  __init__.py              # REGISTRY = {"data-motion": ..., "doodle-sketch": ..., ...}
  base.py                  # contract: render(scene, topic_dir, fps) -> mp4; always ends in clips.normalize
  data_motion/  doodle_sketch/  kinetic_cards/  three_scene/  depth_parallax/
  # extended/trending types get their own folder only if they need their own renderer;
  # 3d-cutaway, 3d-comparison, stickman-25d, satisfying-loop, isometric-lowpoly reuse three_scene/
pipeline/                  # topic-agnostic stages only: voice timing captions music bed sfx sfxlib
                           # final compose qa state upload metadata clean preview clips make
topics/<id>/               # replaces pilots/: brief.json research.json facts.py script.json scenes.json ...
```

## 6. Code changes (small, each testable)

1. **Registry dispatcher.** `render_scene.py` shrinks to: load the scene, `REGISTRY[scene["visual_type"]].render(scene, topic_dir, fps)`, then `clips.normalize`. Remove the `--look classic|enhanced` flag and the `enhanced` override blocks in `scenes.json` (each scene names its visual type directly).
2. **Kill the `PAPER42_*` env vars.** Write the resolved scene to `video_out/scene_<id>.json` and pass its path in one env var (`SCENE_JSON`). Rename Manim classes to grammar names (`CounterScene`, `LogRuler`, `EqualBars`, ...) and move paper42-specific ones into `topics/paper42/`.
3. **`timing.py`:** move the `HOLD` table into each visual type's grammar definition.
4. **`render_anidoodle.py`:** stop injecting `folds`; pass generic `params` into `paperData.ts` (rename to `sceneData.ts`).
5. **`state.py`:** add the brief columns; add `python -m pipeline.state recent --fields visual_type,look` and `python -m pipeline.state allowed-types` (types that are `status: ready` in `docs/visual-types.md` and not blocked by the rotation rule; this is the only list `shorts-visual-select` may choose from).
6. **`qa.py`:** add `contact_sheet(final.mp4)` (ffmpeg `fps=1/2,tile=4x3` into one PNG). `shorts-qa` tells Claude to Read it and answer the type's checklist, so nobody claims "looks good" without looking. Also check that nothing important sits below y=1270 and that the background is not a flat colour for more than 3 s.
7. **Tests:** keep `test_pilot` for paper42 as a regression; add one test per renderer that renders a 1-second synthetic scene and asserts the frame count (the `clips.normalize` contract).

## 7. 3D and depth plan

### Depth that reads on a phone (put this checklist in both new skills)

Perspective camera (about 35-50 degree FOV) that dollies along the depth axis, not just a zoom; a foreground occluder passing the lens; atmospheric fade/fog so far objects lose contrast; soft contact shadows; slight depth of field; layers moving at different speeds; rim light. Flat lighting and a static camera are what make 3D look 2D.

### Safe-zone change (affects every type)

Captions need clear space, but that applies to the subject, not the background. Render the full 1080x1920 frame; keep the subject and key text above y=1270; let background and depth planes bleed full-frame behind the captions. This replaces the 0.84 zoom hack and gives back about a third of the frame.

### `visual-three-scene` (untested design)

- Engine: a small Three.js page, stepped by frame (`window.renderFrame(i)`), screenshotted by Playwright and encoded by ffmpeg. Same pattern as `render_anidoodle.py`: deterministic, pure function of frame, no clock. Headless Chromium has software WebGL, so it should work without a GPU but may be slow; measure time per frame on your machine before promising anything.
- Scene grammar: `scale-ladder` (stack or towers growing, camera climbs), `orbit-reveal`, `fly-through` (data along the z axis), `exploded-view`, `number-towers` (3D bars in perspective).
- Optional hero path: Blender via the `bpy` Python module. The `bpy` package is installable with pip (Modal's Blender example pins `bpy==4.5.0` on Python 3.11) and renders headlessly with Eevee or Cycles, but expect a large install and slower renders. Use only for occasional showpiece scenes.
- Alternative engine: Remotion (React). Free for individuals and companies of up to 3 people, including commercial use; a company licence is required above that. Not needed unless you prefer React.

### `visual-depth-parallax` (untested design)

- **Route A (preferred, no AI model):** build art as separate layers (SVG/code), assign each a z-depth, move a virtual camera. True parallax, no depth estimation, no disocclusion holes. Mine the `mythology-luminous-diorama` notes (5-7 layers, conservative parallax ratios, one camera move at a time).
- **Route B (single flat image to depth):** Depth Anything V2 estimates depth from one image. Only the **Small** model is Apache-2.0; Base, Large and Giant are CC-BY-NC-4.0, which this channel must not use because of monetisation. Keep camera moves small (a few percent) because pixels revealed behind foreground objects must be invented. The source image must be original; this repo has no image generator, so Route B needs a source you make or own.
- Add every model and weight to `licenses.json` per video.

### First proof (acceptance test for 3D)

Re-do the paper42 hook as a `three-scene` `scale-ladder`: a stack of sheets, camera climbing past a landmark, perspective and fog. Deliverables: one still, one 3-second clip, the measured time per frame, and a side-by-side contact sheet against the 2D version. Stop and report.

## 8. Migration phases (each ends with tests + a report, then waits for "go")

| Phase | Work | Done when |
|---|---|---|
| 0 | New branch `restructure`; run `pytest -q tests`; record the baseline | baseline results written down |
| 1 | Cleanup only: move third-party/off-topic skills to `_to_delete/` or `docs/archive/`; trim `install_skills.sh` and `skills-lock.json`; no code changes | tests still pass; 9 of your own skills remain (the 16 is reached by phase 7) |
| 2 | Docs: slim `CLAUDE.md`; merge `strategy.md` section 2 + `licenses.md` into `guardrails.md`; archive the rest of `strategy.md`; fix README; fix `out/` vs `pilots/` paths in skills; resolve the SFX contradiction | one path convention everywhere (`topics/<id>/`) |
| 3 | Code: registry, `SCENE_JSON`, rename grammar classes, remove `--look`, move `pilots/` to `topics/`, `state.sqlite` columns | `pytest` passes; paper42 re-renders one scene with the correct frame count |
| 4 | New skills `shorts-brief` and `shorts-visual-select`; `visual_need` field in `shorts-script`; split the render skills into `visual-*`; add `docs/visual-types.md` with a `status: ready/experimental` per type | a dry-run on a sample script picks a type from `allowed-types`, writes the audit trail into `brief.json`, and the rotation check fires on a repeat |
| 5 | `visual-three-scene` proof (section 7) | still + 3 s clip + timing report |
| 6 | `visual-depth-parallax` Route A proof | still + 3 s clip |
| 7 | `shorts-analytics`, `shorts-thumbnail`, contact-sheet QA, brief fields in `sameness` | one full topic made end to end with a non-paper42 visual type, private upload only |
| 8 | Add extended and trending types one at a time in the order in section 3 (engine-sharing ones first), each with its own `visual-*` skill from the template | each type has a still, a 3 s clip, a timing report and a "known weak spots" list before its status becomes `ready` and `shorts-visual-select` may choose it |

## 9. Decisions I made by default (change if you disagree)

1. SFX default is the earshot bank, as `shorts-sound-design` says (it records your feedback on paper42); `CLAUDE.md` gets corrected.
2. Mythology styles are archived, not deleted. Delete them if you will not make mythology reels.
3. Three.js first for 3D; Blender only as an optional hero renderer.
4. Per video: one primary visual type plus at most one accent.
5. Folder name `topics/` replaces `pilots/`.
6. The visual type is chosen by Claude after the script (user decision), only from types marked `ready` and allowed by the rotation rule. Open risk: a script written before the type is known may lean on easy visuals; the fixed `visual_need` list and the "no good fit, rewrite the beats or change topic" rule are the guard. If you see the same two types winning every time, widen the mapping table or add a "least used type gets +1" tie-break.

## 10. Not verified

- No renderer, TTS, Playwright/WebGL run or Blender install was tested by the author; the 3D/depth designs are untested.
- Manim `ThreeDScene` behaviour in your environment is unchecked.
- Depth Anything V2 licensing is from its Roboflow licence summary and the repo's model table; confirm on the model card before downloading any weight.
- Claude Code skill frontmatter options (`disable-model-invocation`) are unchecked against current docs.
- The 1 Feb 2027 monetisation threshold change noted in the old strategy doc is still unconfirmed on YouTube's own pages.
- Trend evidence (section 3) comes mostly from tool-vendor blogs and trend trackers; YouTube publishes nothing on visual styles. View counts are as listed on those pages (the 32M claim is from the pipeline article's author). The only channel-level data is one vidIQ sample. Treat all of it as signals, and test each type with a few private uploads before committing.
- Some outlets report that YouTube's algorithm now favours on-camera hosts, which would hurt faceless channels regardless of AI use. This is a report, not confirmed by YouTube.
- Round 2 types (19-27): the 44M-view skeleton-channel claim is unsourced marketing copy; `math-geometry` has no trend source at all; `physics-race` evidence is about marble channels in general, not Shorts. Fetches showed page text only; I did not watch any example video, and `anijam`, `FlowShorts`, `virvid` and `revid` are tool vendors who sell the formats they list.
- The reference links above were found by search; the author did not open them or play their videos.

---

## Phase 0 report (2026-12-18, branch `restructure`, from commit `6b54dbe`)

- Branch `restructure` created from `shorts-review` (pushed, untouched). `main` not touched.
- Baseline: `python -m pytest -q tests` -> **57 passed** (about 52 s). Not tested: any render, voice synthesis, or Chrome step.
- Repo differs from the snapshot this plan describes (commit 12b5594, 112 tracked files, 19 skills):
  - Now 172 tracked files and 28 folders in `.claude/skills/` (two, `huashu-art-motion` and `vox-director`, have no tracked files).
  - Added since: skills `shorts-studio`, `shorts-visual-design`, `shorts-review`, `shorts-review-audio`, `shorts-review-story`, `shorts-music`, `shorts-streamer-stories`; modules `pipeline/studio.py`, `review.py`, `loop.py`, `kokoro_tts.py`, `mixprep.py`, `listening.py`, `streamers.py`, `thumbnail.py`, `abtest.py`; a 3D film `renderers/anidoodle_films/sizeLadder3d.ts`; a Kokoro voice engine; a thumbnail module (so "no skill/module makes thumbnails" is out of date).
  - The plan does not yet say what to do with these. They need decisions before Phase 1.
