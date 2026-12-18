# Guardrails: policy, licences, disclosure

Single source for what we may use and say. Read before choosing assets. (Merged from the old `docs/strategy.md` section 2 and `docs/licenses.md` on 2026-12-18; the rest of the old strategy is in `docs/archive/strategy.md`.)

## 1. Copyright and monetization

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

## 2. Third-party tools (verify before relying on any of this)

| Tool | License as seen on its repo | Watch out for |
|---|---|---|
| Manim (3b1b) / ManimCE | MIT | CE and GL are different packages (`manim` vs `manimgl`). Do not copy 3b1b video scripts. |
| Anidoodle | Apache-2.0 | Optional 373 MB sound pack: check its license before using audio commercially. |
| Huashu Art Motion | MIT with exceptions | Clawd mascot and Huashu demo art are NOT MIT. Do not ship them. Fonts/stroke data keep their own licenses. |
| Vox Director | MIT | Not used. Needs the paid Atlas Cloud API; realistic AI output needs the YouTube altered-content disclosure. |
| Lemo-Opuscar | Custom LICENSE + LICENSES/ folder | Not used. Contains CC-BY-NC-4.0 text and a Clawd license: NC assets must not be used on a monetized channel. |
| Brag | MIT | Not used (launch videos for software projects). |
| earshot (CLI in `.venv`) | see its repo | Only `earshot sfx list/render` is used (fallback and default SFX bank). |
| Openverse audio | per file: CC0 / PDM / CC-BY | Prefer CC0. CC-BY needs a `credits.txt` line. Never NC/ND/SA. |

## 3. Per-video licence log

Keep `pilots/<topic>/licenses.json` for every video: music, every sound effect, fonts, voice model. Log every track.
