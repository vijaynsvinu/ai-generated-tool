---
name: shorts-review-audio
description: Audio review of a rendered Short - narration pace and smoothness, closing silence, effects density, background-music variety. Use with shorts-review, or when the user says the voice sounds fast, the video ends too early, there are too few effects or the music repeats.
---
# Shorts audio review

You cannot hear. These checks are numbers from files (`pipeline.review`, section `speech` and `audio` of `measured.json`); the user's ears decide.

| check | measured how | limit | knob |
|---|---|---|---|
| pace | script words / spoken span | 120-160 wpm clean; >160 minor; >170 major | voice tone/pace (re-records the narration: suggest-only in the loop; in the studio fix it before scenes exist) |
| beat pace | each beat's wpm vs the median beat | a beat >25% faster than the median (and >160) is rushed; for old per-beat-speed narrations a beat >15% slower drags (major below 75%) | `pipeline/voice.py`: ONE Kokoro speed for the whole narration (`words.json` kokoro_speed); beats differ only by their natural pauses |
| tail | video length minus the last word's end | <0.6 s blocker, <1.2 s major | `voice.py` closing silence (profile `tail`), last scene hold |
| ending heard | final-mix transcript ends with the script's last 3 tokens | missing = blocker | cut-off or masked ending |
| effects | cues per 10 s; scene cuts with no cue within 0.6 s | >=3 per 10 s, a sound at every cut | `sfx_add` / `sfx_cue` |
| music reuse | style + seed vs other pilots' `music.json` | identical = major | `music_style` |
| music level | voice over music (dB) | 12-24 | `music_arc` |

Narration profiles live in `pipeline/voice.py` (`PROFILES`: calm, curious, energetic, serious): they change pace, breaths and rhythm, NOT the timbre. Set `"voice": {"tone": "calm"}` in script.json; the timbre is a speaker id (`python -m pipeline.voice --audition DIR` writes 5 samples; the user picks once, saved in `.studio/prefs.json`). Never say a voice "suits the content" as a fact: say which profile you chose and why, and that only the user can judge the sound.
Never squeeze or stretch the voice to hit a duration.
One steady speed, expression on words: with the Kokoro engine the speed is one value for the whole narration (`words.json` `kokoro_speed`); a per-beat speed search (and the emotion pace multipliers before it) made whole scenes sound slowed down even when words-per-minute looked flat (measured on the first Date Computers video: 268-345 ms per word between beats). Emotion only adds a breath before a beat. Expression comes from `"stress": ["word"]` in a beat: those 1-2 words are said louder (+3 dB, gain only, no stretch). Honest limit: Kokoro has no emphasis control, so this is intensity only; a human must listen.
