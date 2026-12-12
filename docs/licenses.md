# Third-party notes (verify before relying on any of this)

| Tool | License as seen on its repo | Watch out for |
|---|---|---|
| Manim (3b1b) / ManimCE | MIT | CE and GL are different packages (`manim` vs `manimgl`). Do not copy 3b1b video scripts. |
| Anidoodle | Apache-2.0 | Optional 373 MB sound pack: check its license before using audio commercially. |
| Huashu Art Motion | MIT with exceptions | Clawd mascot and Huashu demo art are NOT MIT. Do not ship them. Fonts/stroke data keep their own licenses. |
| Vox Director | MIT | Needs paid Atlas Cloud API; check that service's terms for generated media. |
| Brag | MIT | Not used (launch videos for software projects). |
| Lemo-Opuscar | Custom LICENSE + LICENSES/ folder | The LICENSES folder contains CC-BY-NC-4.0 text and a Clawd license. NC assets must not be used in a monetized channel. Read `vendor/lemo-opuscar/LICENSE` and REUSE.toml and keep to assets you are cleared to use. |

Keep a per-video license log in `out/<topic>/licenses.json` (music, fonts, voice model).
