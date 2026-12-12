---
name: shorts-sound-design
description: Decide and build the music bed and sound effects for a Short - which sound goes where, when and why - from scenes.json marks, then mix them under the voice. Use after scenes.json exists (and always before the final mix) for every Short; the user should never have to ask for music or sound effects.
---

# shorts-sound-design

Every Short ships with (1) a deep, surreal, curiosity-building music bed and (2) purposeful sound effects tied to
on-screen events. The user has asked for this once; do it every time without being asked.

## Inputs
`pilots/<topic>/scenes.json` (scene starts + `params.marks`, which are word-synced to the voice), `words.json`,
`script.json`. Tools: `pipeline/sfx.py`, `pipeline/music.py`, `pipeline/final.py`/`compose.py`, skills
`earshot` (SFX bank, `earshot sfx list`) and `openverse-sfx` (licensed real recordings).

## 1. Music brief (default for every Short)
- Feel: **deep and surreal, slow build, makes the viewer curious and focused** - reference style: slow organ/pad
  ostinato over a deep sub drone (think "Cornfield Chase"). Style reference only: never reproduce a melody, never
  download or sample the reference track.
- Default: `python -m pipeline.music <out>.wav --duration <voice+0.05> --mood surreal` (synthesised, original, no licence).
  Check the spectrum: ~50% of energy under 120 Hz is deep but still audible on phone speakers; >85% is too bassy.
- Alternative: one Openverse search (`openverse-sfx/scripts/sfx_search.py`, `--min-ms 30000`), CC0 only for
  monetised channels (CC-BY needs credit in the description); trim 40 s, loudnorm to -20 LUFS, fade 1.5 s in / 3 s out.
  Never pick by title alone and then call it good - hand the user several candidate mixes.
- Music must stay under the voice (compose.py sidechain-ducks it). Voice is always the loudest layer.

## 2. SFX cue sheet (`pilots/<topic>/sfx_cues.json`)
Write cues from the marks; times are `"<scene>.<mark>"` so retiming never breaks sync. Fields: `at, dt, sound,
weight, align (start|peak), dur, why`. Rules:
- **Every cue needs a `why`: something visible happened that the viewer should notice.** Nothing for ambient motion.
- Density: roughly one cue per 2-4 s at most; small/quiet for routine events, big only for the 2-3 payoffs.
- Vocabulary (earshot ids - run `earshot sfx list` for more):
  | Event | Sound |
  |---|---|
  | paper / object folding, slide in | `swipe/paper`, `swipe/cloth` |
  | label or text appears | `hover_tick/ping` (w 0.4) |
  | number/milestone reached | `drip/plink`, `pro_notify/ding_*` (w 0.3-0.5) |
  | bar/line grows or scene switch | `whoosh_fast/crisp|tight` (w 0.3) |
  | build-up toward a reveal | `riser/swell|build|tension` with `align: "peak"` on the reveal mark |
  | the reveal / payoff | `cut_hit/sub|punch`, `sub_drop/punch|long`, `impact/deep` (+ `dur` 2.5) |
  | magical / "space" label | `shimmer/m4` (dur 2) |
- Riser + hit pair for the big moments: riser peak aligned to the mark, hit exactly on the mark.
- Keep weights 0.25-0.5; the voice must stay clear. Hit on the word, not before it.
- For real recorded textures, use `openverse-sfx` (cc0 first, credits.txt for CC-BY).
- Build: `python -m pipeline.sfx pilots/<topic>` -> `video_out/audio/sfx.wav` + `sfx_log.json`.

## 3. Mix and verify
`pipeline.final --music <bed.wav>` mixes voice + ducked music + sfx, loudnorm -14 LUFS, TP <= -1.5.
Checks you CAN do: duration matches, LUFS/true peak, `pipeline.qa`, band energy of the bed, cue times printed by
`pipeline.sfx`, residual-energy comparison against the previous mix. Checks you CANNOT do: listen. Never say it
"sounds good"; give the user 5 timestamps to listen to (first cue, biggest hit, a quiet stretch, a voice+sfx overlap,
the ending) and ask.

## 4. Provenance
Record in `pilots/<topic>/licenses.json`: music (source, licence, creator or "synthesised pipeline/music.py"),
sfx engine (earshot bank / Openverse ids + licences), voice (Piper libritts_r, CC BY 4.0).
