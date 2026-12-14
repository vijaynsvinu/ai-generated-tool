---
name: shorts-captions
description: Animated, word-synced captions for every faceless Short - style, fonts, colours, size, animation and the safe placement that clears the YouTube Shorts channel name, title and buttons. Use whenever captions or subtitles are added, restyled or moved, when the user mentions caption font, colour, size, animation or position, and before any final mix.
---
# shorts-captions

Built by `pipeline/captions.py`, applied by `pipeline.final` / `pipeline.make --caption-style bold|pill|editorial`.

## Placement (user complaint: the channel name covered the captions)
- Caption centre y = 1345 of 1920 (70 %), max width 700 px (x 190-890). Nothing below y = 1440.
- Keep clear: bottom ~480 px (channel name, title, subscribe) and right ~190 px (like/comment/share).
  These are conservative third-party/Google-ad figures, not an official organic-Shorts spec: check on a phone.
- **Visuals must end above y = 1270.** Manim: the LAYOUT block at the top of `manim_scenes.py` (zoom 0.84, lift
  125 px). Anidoodle: `stage(c)` from `paperKit.ts` after the backdrop. New topics copy both.

## Styles
| style | font | look | use |
|---|---|---|---|
| bold (default) | Bricolage Grotesque 800, 92 px | up to 3 words; spoken word turns yellow #F5D76E and pops; numbers stay yellow | explainers |
| pill | Bricolage 800, 74 px | sky-blue pill jumps word to word | playful topics |
| editorial | Instrument Serif 92 px, italic keys 129 px | words blur in, lowercase | story / calm topics |

## Text rules
Number words become digits (`digits()`: "four hundred forty thousand" -> 440,000). Phrases break at punctuation and
pauses; max 2 rows. Key words: numbers plus `KEYWORDS` (add topic words there).

## Check before shipping (measurement, not taste)
`captions.still(words, t, total, style)` for stills; pull frames from the final video and confirm no art sits under
the caption and nothing is below y=1440. Word timing comes from Whisper (about +/-0.1 s): a human watches it.
Fonts are SIL OFL (`assets/fonts/`, licence files beside them). Style ideas follow Daydream's free caption
templates (daydreamvideo.com/captionskills); their code is not copied (no licence stated).
