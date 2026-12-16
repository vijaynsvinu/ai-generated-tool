# Music styles: what was measured and what was not

Previews: `python -m pipeline.music <out.wav> --duration 30 --mood <style>` (the 9 styles; the 30 s files used here were written to `video_out/music_preview/`, gitignored).

Measured on 30 s previews, seed 1 (2026-12-16):

| style | LUFS | key centre (top pitch classes) | notes/s | note |
|---|---|---|---|---|
| surreal | -18.5 | A, E, D | 0.7 | the approved bed; dyn range small (6.7 dB) |
| curious | -15.6 | C, A, G | 0.4 | sparsest |
| calm | -16.2 | A#, F, C | 0.5 | |
| epic | -15.9 | D, F, A | 0.7 | |
| glass | -16.9 | G#, A#, C# | 1.2 | brightest (centroid 900 Hz) |
| pulse | -19.8 | A#, A | 1.1 | A# 44 %: very static harmony |
| warm | -20.5 | B, C#, F# | 0.6 | widest dynamics (27.7 dB) |
| drift | -13.6 | A#, D# | 0.6 | loudest, 87 % of energy below 200 Hz |
| tense | -17.0 | F, C, F# | 1.5 | busiest, 95 % below 200 Hz |

- No clipping in any style (peak 0.8). Loudness differs by up to 7 dB, but the mix sets music relative to the voice, so this does not reach the viewer.
- Similar tonal centres: calm/epic (0.90) and surreal/curious (0.89): do not use these pairs back to back.
- Possible weakness: drift and tense put most energy under 200 Hz and almost none above 2.5 kHz, so on a phone speaker they may sound thin or muddy. Phone speakers cannot reproduce bass, so the bed may be mostly inaudible there.

NOT verified: how any of it sounds (nobody here can hear it), whether it is pleasant, or whether it fits a topic. A person must listen to the 9 files once and strike any style that sounds bad: record that decision here.
