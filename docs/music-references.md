# Music: existing skills and what we borrowed

Read on 2026-12-12 from registry pages and the local clones. Licences are as shown on those pages; confirm in each repo
before reusing any code. We did not copy code.

| Source | What it does | Idea we used | Licence seen |
|---|---|---|---|
| Anidoodle (`alexgreensh/anidoodle`, `references/music/`) | Code-composed scores with a plan, a measuring gate and "one human listens before it ships" | Plan as data, measure, human listening gate; "styles give sound, never notes" | Apache-2.0 |
| music-to-video (HyperFrames, `heygen-com/hyperframes`) | Analyses a track once into an energy / onset / key-moment map, then cuts video on it | Energy phases and key moments drive the visuals. We run it the other way: the video's timings drive the music | Apache-2.0 on the page we read; another listing says MIT, check the repo |
| music-composer (`ellmos-ai/skills`) | Offline numpy + ffmpeg synthesis from a storyline JSON | Deterministic offline synthesis from a timeline | MIT per registry listing |
| beat-sync-video-editing (`ecliptic-ai/skills`) | Beat-synced cutting | Only seen as a listing, not read | unknown |
| freebeat music-video skill | Cloud service, needs a paid account and key | Not used (cloud, account, licence terms) | n/a |
| Stable Audio 3.0 (open weights) | Local AI music, commercial use with conditions | Optional upgrade path; read the exact licence and revenue terms before use | check |
