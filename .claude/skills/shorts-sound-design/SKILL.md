---
name: shorts-sound-design
description: Music bed and sound effects for every faceless Short - decides which real sound goes where, when and why from the scene marks, sources real CC0 recordings (Openverse via pipeline.sfxlib, openverse-sfx skill), falls back to the earshot bank, builds the cue track and mixes it under the voice with ducking, loudness and a licence log. Use for EVERY Short after scenes.json exists and before the final mix; also whenever the user mentions music, sound effects, SFX, foley, whoosh, riser, impact, soundtrack or "the video feels silent". The user has asked for this once and must never have to ask again.
---

# shorts-sound-design

Every Short ships with a deep, surreal, curiosity-building music bed and purposeful, **real-recording** sound effects
tied to on-screen events. Run this automatically after `shorts-scenes`; do not wait to be asked.

## Source order (user-validated: read before changing)
USER FEEDBACK (paper42): the earshot-bank effects + synthesised surreal bed were "good"; the all-real-recording
version had worse effects and an inaudible bed. So:
1. **SFX default = earshot bank** (`pipeline.sfx` default; `earshot sfx list`). Do NOT switch a video to real
   recordings unless the user asks; `python -m pipeline.sfx <pilot> --real` renders the Openverse-recording variant
   (library built by `pipeline/sfxlib.py`, CC0/PDM first, manifest in `assets/sfx_manifest.json`) for A/B only.
   Real recordings here were picked by measurement alone and a 1.4 s bell/ding repeated 6 times was one likely weak
   spot; improve by choosing short, dry recordings per role and listening feedback, not by default.
2. **Music default = a synthesised bed that VARIES per video** (`pipeline.music --pilot <pilot>`: the script's `music.style`, else the least-used fitting style; styles: surreal curious calm epic glass pulse warm drift tense, each a different instrument set/tempo/harmony; the seed transposes and re-rolls it). Pick by content: wonder/scale -> glass or drift, tech/counting -> pulse, everyday -> warm, mystery/risk -> tense. Never reuse the previous video's style (the review flags a repeated bed). Only a user-locked video (approved.json) keeps surreal seed 1. Optionally layered with a real CC0
   drone (`pipeline.bed --layer`). A pure real-recording bed is an alternative to offer, never the silent default.
3. Never use AI-generated sound, YouTube rips, NC/ND/SA licences, or the reference track the user names.

## LEVEL RULE (the bug that made music vanish)
Every bed must pass through `python -m pipeline.bed SRC OUT --start N --dur D` (measures LUFS, applies gain to
**-18 LUFS**, limits). ffmpeg single-pass `loudnorm` cannot lift quiet tracks and left real beds 7-10 dB too quiet,
which after the mix's ~-7 dB bed fader and ducking made them inaudible. After mixing, PROVE the bed is present:
render the mix with and without the bed and compare residual RMS (bed should sit ~9-12 dB under the voice,
`20*log10(rms_bed_residual/rms_voice)` between about -14 and -8 dB). Report that number.

## Skills used and for what
| skill | use it for |
|---|---|
| `openverse-sfx` | search/fetch policy, CC0/CC-BY filter, `credits.txt`, ~200 searches/day (search a kind once), `-3 dBTP` SFX / `-20 LUFS` bed normalisation rules, `verify_mix.py` |
| `real-sound` | principles: sound only where something on screen happens; one material palette; music drop on the hero reveal; no sound for cursor/scroll/hard cuts; real recordings only; licence audit + credits; ~5 effects per 10 s ceiling. Its full multi-agent pipeline is for premium films - for Shorts apply its rules via the lite flow below |
| `earshot` | `earshot sfx list/render` (fallback bank). Listening tools (`realness`, `timeline`, `critique`) need ~2 GB of models + torch: NOT installed. Do not claim earshot listened to anything unless `earshot doctor` shows the models loaded |

## More effects (standing user request)
Aim for 3-5 effects per 10 s: one at EVERY scene change (whoosh or tick), one on every number or label that appears, build-ups and hits on the payoff, a soft ambience-style tick on each reveal. Keep weights <= 0.5 and under the voice. `pipeline.review` measures density and lists scene cuts with no sound.

## Flow (all automatic)
1. **Cue sheet** `pilots/<topic>/sfx_cues.json` from scenes.json marks. Fields: `at "<scene>.<mark>"`, `dt`, `role`,
   `sound` (fallback id), `weight`, `align start|peak`, `dur`, `why`. Every cue needs a `why` = a visible event.
   | event | role | notes |
   |---|---|---|
   | paper/object fold or slide | `paper` | |
   | label/text appears | `tick` | w ~0.5 |
   | milestone / number reached | `ding` | w 0.25-0.3, same voice each time |
   | bar grows, scene switch | `whoosh` | w 0.3 |
   | build-up to a reveal | `riser` | `align: peak` on the reveal mark |
   | reveal / payoff | `hit_sub` (low) or `hit_big` (+`dur`), `align: peak` | 2-3 per Short, w 0.4-0.5 |
   Add roles by editing `ROLES` in `pipeline/sfxlib.py` (query, target length) and run `python -m pipeline.sfxlib --role X`.
2. `python -m pipeline.sfx pilots/<topic>` (bank; add `--real` only for an A/B variant, after `python -m pipeline.sfxlib --all`) -> `video_out/audio/sfx.wav`
   + `sfx_log.json` (each cue's time, file, `real:`/`bank:`).
3. **Music**: brief = deep, surreal, slow build, curiosity (style reference: slow organ ostinato over a drone, like
   "Cornfield Chase" - style only). Get 2-3 candidates: `python -m pipeline.sfxlib --music "dark ambient drone" --out
   video_out/music_real/<q>` (and `"space ambient cinematic"`); it ranks by measured low-band share (~0.4-0.6 wanted;
   >0.85 is too bassy for phones) and steadiness. Trim and level with `pipeline.bed` (see LEVEL RULE). Offer the synth bed (`pipeline.music --mood surreal`) as an alternative.
4. **Mix** `python -m pipeline.final pilots/<topic> --fps 60 --name X.mp4 --music <bed.wav>`: voice + sidechain-ducked
   music + sfx, loudnorm -14 LUFS, TP <= -1.5. Build one mix per music candidate; the user picks by ear.
5. **Licences** write `pilots/<topic>/licenses.json` (music creator/licence/URL, every real sfx from the manifest,
   voice model). CC0 = no credit needed; any CC BY item -> credit line in the video description.

## Verify (measurement only - we cannot hear)
Duration = voice length; LUFS/true peak; `pipeline.qa`; cue log times vs marks; sfx peaks not masking speech (weights
<= 0.5); bed band shares. Never say it "sounds good". Hand the user timestamps to listen to (first cue, biggest hit,
quiet stretch, voice+sfx overlap, the ending) and ask. Licence is as reported by Openverse and not re-verified on
the source page - say so.
