---
name: shorts-music
description: Plan, generate and verify an exciting original soundtrack that follows a Short's voice and cuts. Use after voice and scene timings exist, or when asked for music, a score, a drop, or to make the video feel more energetic.
---
# Shorts music

Goal: a score that feels written for THIS video: it builds with the script, hits on the visual cuts, drops on the reveal, and
never fights the voice. Borrowed ideas are listed in `docs/music-references.md`; nothing is copied.

**You cannot hear audio.** Every claim about the music comes from a measurement or from a human. Say which. Never write
"it sounds great".

## Inputs that must exist
`pilots/<topic>/words.json` (word timestamps), `scenes.json` (after `pipeline.timing`), `script.json`,
and for the voice check `video_out/audio/voice.wav`.

## Steps
1. **Plan, not adjectives.** Decide per beat how much energy the script needs (0-1) and which single moment is THE drop
   (usually the reveal). Optionally write a `"music"` block in `script.json`:
   `{"mood":"drive","seed":7,"arc":[{"beat":"b1","energy":0.8}],"drop":{"beat":"b9","phrase":"Total","edge":"start"}}`.
   Defaults: hook high, dip, steady build, peak on the second-to-last beat, short resolve.
2. `python -m pipeline.music_plan pilots/<topic>`. It prints tempo, energy per beat and every cue with its time, and picks a
   tempo that puts the drop on a bar line. **Show this table to the user and wait for approval** before generating.
3. `python -m pipeline.music_arc pilots/<topic>` writes `video_out/audio/music.wav` (+ `music.json` licence sidecar).
   Drums, bass and arpeggio density follow the arc; a riser builds, the beat before the drop goes silent, the impact lands exactly
   on the cue; a soft accent lands on every scene cut.
4. `python -m pipeline.music_check pilots/<topic>` must PASS: cue onsets within 25 ms, voice 12-24 dB above music while
   speaking, music audible and rising in the gaps, no clipping. If it fails, change the plan or the level, never the thresholds.
5. Build the final (`pipeline.make --score arc`; without that flag `make` keeps the approved default bed). `compose.py` already ducks the music under the voice with a sidechain.
6. **Human listening gate.** Ask the user to listen to the FINAL mix once and answer: can every word be understood? does the
   drop land with "Total ... four hundred forty thousand"? is anything annoying or repetitive? Iterate on their words.

## Variety (policy, not decoration)
YouTube treats the same music and templates across many videos as repetitive content. Change `mood`, `seed` and the arc per
video, record them in `music.json`, and do not reuse a (mood, seed, bpm) combination from the last 20 videos.

## Choosing a different source
Default is the original synthesised score: no licence risk. Use anything else only when the user asks, and read the licence
first, quoting the clause: open-weight models (check the revenue/commercial terms of the exact version), CC0 libraries (keep
a link and date), never "free plan" cloud generators or tracks registered with Content ID. Log every non-synth source in
`out/<id>/licenses.json`.

## Don'ts
No copying a known song, melody or artist style by name. No loud music over speech to "add energy": energy comes from the
drums and the arc, level stays under the voice. Do not claim sync is good unless `music_check` printed the numbers.
