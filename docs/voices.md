# Voice engines

| engine | where | licence | notes |
|---|---|---|---|
| kokoro (default for new videos) | `.venv-kokoro/` (own virtualenv) + `models/kokoro/` | Kokoro-82M weights Apache-2.0; `kokoro-onnx` package MIT-style (read before install: no network/exec calls) | 7 voices auditioned and approved by the user (see `KOKORO_VOICES` in `pipeline/voice.py`); about 0.5-0.8x real time on this CPU; speed is the only expressive control |
| piper (fallback) | main venv, `models/piper/` | engine GPL-3, voice CC BY 4.0 | 1 voice family (libritts_r), pace/noise/pause control |

Claude chooses the narrator from the script and visuals (`voice.engine/name/why` in script.json, validated by the studio check).

## Setup on a new machine
```
python -m venv .venv-kokoro
.venv-kokoro/Scripts/python.exe -m pip install kokoro-onnx
mkdir models/kokoro   # then download from https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0 :
#   kokoro-v1.0.int8.onnx (92,361,271 bytes, sha256 6e742170...06cb)   voices-v1.0.bin (28,214,398 bytes, sha256 bca610b8...f9cb)
```
Tested 2026-12-17: 3-beat script, engine kokoro, voice am_michael: all 27 words matched by Whisper, 1.6 s closing tail, words.json records engine/voice. NOT tested: a full-length script, voices other than am_michael in the pipeline, the studio flow with a Kokoro script.
