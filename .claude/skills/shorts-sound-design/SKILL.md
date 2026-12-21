---
name: shorts-sound-design
description: Music bed and sound effects for every faceless Short - decides which real sound goes where, when and why from the scene marks, sources real CC0 recordings (Openverse via pipeline.sfxlib), falls back to the earshot bank, builds the cue track and mixes it under the voice with ducking, loudness and a licence log. Use for EVERY Short after scenes.json exists and before the final mix; also whenever the user mentions music, sound effects, SFX, foley, whoosh, riser, impact, soundtrack or "the video feels silent". The user has asked for this once and must never have to ask again.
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

## Opening sound (standing rule, every Short)
The first second has a designed sound hook tied to the first picture: a **rising sweep that starts with the first frame** and an **impact at about 0.9 s** where the first visual event lands (the number appears, the object hits, the title word pops). Template cues (first scene id `s1`; adjust `dt` to the first visual event, 0.5-1.6 s):
```json
{"at":"s1.start","dt":0.0,"role":"riser","sound":"riser/build","dur":0.9,"align":"peak","weight":0.4,"why":"opening sweep into the first visual"},
{"at":"s1.start","dt":0.9,"role":"hit_sub","sound":"cut_hit/sub","weight":0.5,"why":"opening impact: first number lands"}
```
(`align: peak` on a riser puts its loudest moment on the cue time, so give the riser `dt` = the hit's time and `dur` = that time; it then starts at 0.) Enforced: the studio sound check refuses a cue sheet without a sweep in the first 0.35 s and an impact between 0.5 and 1.6 s; the review reports `opening_sound`. Keep it short and dry (no tail longer than 0.5 s) so it never masks the first word. Not verified by ear: ask for it in the listening round.

## Mix v2 (automatic; measured 2026-12-17 on the earths stems, not heard)
- **Stereo, 48 kHz.** The old mix was mono at 96 kHz (a loudnorm side effect). `pipeline.mixprep` widens the bed (mid/side, mono-safe: left+right equals the original); `pipeline.sfx` writes stereo with whooshes sweeping left/right, ticks and dings alternating slightly left/right, hits centred, and a short room tail on dings and impacts; `compose.audio_parts` ends with `aresample=48000`.
- **Variety.** The same sound is re-pitched (0, +2, -2, +1, -1 ... semitones) each time it repeats; ticks, dings, whooshes and paper only (never hits or risers). The review flags a sound that plays 3+ times at one pitch.
- **Breath before the reveal.** The bed drops 10 dB from 0.55 s to 0.08 s before every `hit_big` cue (or any cue with `"dip": true`) and swells back over 0.9 s, so the impact lands out of near-silence.
- **The approved voice is never processed** (no EQ/compression: `VOICE_CHAIN = "anull"`). The bed gets a -3 dB carve at 2.5 kHz, the speech band.
- Measured on the earths stems (old mix vs new): 1 ch / 96 kHz / -15.4 LUFS -> 2 ch / 48 kHz / -14.3 LUFS; word match by Whisper 90.4 % -> 89.4 % (one word: intelligibility unchanged); L/R correlation 0.991 (subtle width).
- **Finding: a hit does not stand out while the narrator speaks over it.** Raising a hit's weight from 0.45 to 0.8 changed the reveal's loudness by 0 LU when it landed on spoken words; moving it 0.5 s earlier into the 0.6 s pause before the phrase made the reveal 1.7-2.3 LU louder than the typical moment. So: put `hit_big` / `hit_sub` in a breath of the narration (before an `awe` or `hush` beat, `dt` negative), and use weight 0.6-0.8 only there. LRA is a poor yardstick for a 40 s clip; do not tune to it.
- Not verified by ear: whether the stereo width, panning or tails sound good. Ask the user to listen with headphones and a phone speaker once.

## LEVEL RULE (the bug that made music vanish)
Every bed must pass through `python -m pipeline.bed SRC OUT --start N --dur D` (measures LUFS, applies gain to
**-18 LUFS**, limits). ffmpeg single-pass `loudnorm` cannot lift quiet tracks and left real beds 7-10 dB too quiet,
which after the mix's ~-7 dB bed fader and ducking made them inaudible. After mixing, PROVE the bed is present:
render the mix with and without the bed and compare residual RMS (bed should sit ~9-12 dB under the voice,
`20*log10(rms_bed_residual/rms_voice)` between about -14 and -8 dB). Report that number.

## Rules carried over from the retired sound skills (their folders are in `_to_delete/`)
- **Openverse search/fetch** (`pipeline.sfxlib`): CC0 / PDM first; CC-BY only with a line in `credits.txt`; never NC/ND/SA; budget about 200 searches a day, so search a kind once and cache it. Normalise: SFX one-shots peak -3 dBFS, bed -18 LUFS (see LEVEL RULE).
- **Where sound goes:** only where something on screen happens; one material palette per video; the music drop lands on the hero reveal; no sound for cursor, scroll or hard cuts; about 5 effects per 10 s at most.
- **earshot (CLI in `.venv`):** only `earshot sfx list` / `earshot sfx render` (the default bank). Its listening tools (`realness`, `timeline`, `critique`) need about 2 GB of models + torch and are NOT installed: never claim earshot listened to anything unless `earshot doctor` shows the models loaded.
- The multi-agent premium-film pipeline of the old `real-sound` skill is not for Shorts.

## More effects (standing user request)
Aim for 3-5 effects per 10 s: one at EVERY scene change (whoosh or tick), one on every number or label that appears, build-ups and hits on the payoff, a soft ambience-style tick on each reveal. Keep weights <= 0.5 and under the voice. `pipeline.review` measures density and lists scene cuts with no sound.

## Flow (all automatic)
1. **Cue sheet** `topics/<topic>/sfx_cues.json` from scenes.json marks. Fields: `at "<scene>.<mark>"`, `dt`, `role`,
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
2. `python -m pipeline.sfx topics/<topic>` (bank; add `--real` only for an A/B variant, after `python -m pipeline.sfxlib --all`) -> `video_out/audio/sfx.wav`
   + `sfx_log.json` (each cue's time, file, `real:`/`bank:`).
3. **Music**: brief = deep, surreal, slow build, curiosity (style reference: slow organ ostinato over a drone, like
   "Cornfield Chase" - style only). Get 2-3 candidates: `python -m pipeline.sfxlib --music "dark ambient drone" --out
   video_out/music_real/<q>` (and `"space ambient cinematic"`); it ranks by measured low-band share (~0.4-0.6 wanted;
   >0.85 is too bassy for phones) and steadiness. Trim and level with `pipeline.bed` (see LEVEL RULE). Offer the synth bed (`pipeline.music --mood surreal`) as an alternative.
4. **Mix** `python -m pipeline.final topics/<topic> --fps 60 --name X.mp4 --music <bed.wav>`: voice + sidechain-ducked
   music + sfx, loudnorm -14 LUFS, TP <= -1.5. Build one mix per music candidate; the user picks by ear.
5. **Licences** write `topics/<topic>/licenses.json` (music creator/licence/URL, every real sfx from the manifest,
   voice model). CC0 = no credit needed; any CC BY item -> credit line in the video description.

## Listening round (human gate, every Short)
`python -m pipeline.listening topics/<topic>` (runs in the publish kit) writes `video_out/final/listening.md`: the exact times to jump to (opening, the biggest hit, the longest narration pause, first whoosh, the ending) and the questions. The user listens twice: headphones (stereo, panning, tails, the breath before the reveal), then a phone speaker (is the music still there, is every word clear, anything thin or harsh). Never report the sound as good: report the measurements and hand over listening.md. Verdicts are recorded, not forgotten: a music style that sounds bad goes into `docs/music_blocklist.json` (the picker never chooses it again and the script check rejects it); a bad effect gets a different `sound`/`role` in the cue sheet and a note in this file.

## Verify (measurement only - we cannot hear)
Duration = voice length; LUFS/true peak; `pipeline.qa`; cue log times vs marks; sfx peaks not masking speech (weights
<= 0.5); bed band shares. Never say it "sounds good". Hand the user timestamps to listen to (first cue, biggest hit,
quiet stretch, voice+sfx overlap, the ending) and ask. Licence is as reported by Openverse and not re-verified on
the source page - say so.

## User verdict 2026-12-21 (cinematic space video)
- The ambient synthesised bed (`pipeline.music`, default `--score bed`) is what the user wants. `--score arc` (drums) was taken as "the background music was removed": use it only when the user asks for an energetic score.
- Effects must be heard, not just logged. Measure each cue's 150 ms against the 300 ms before it: the median was about 0 dB in the videos the user criticised (buried). Effects +6 dB measured +4 dB and the user approved that sample: it is now the default (`SFX_GAIN_DB` in `pipeline/compose.py`).
