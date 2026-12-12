"""Build one sound-effects track from a cue sheet.
python -m pipeline.sfx pilots/<topic> [--real]   (default = earshot bank, the sound the user approved; --real = Openverse recordings) (reads <topic>/sfx_cues.json + scenes.json; writes video_out/audio/sfx.wav + sfx_log.json)

sfx_cues.json: [{"at": "s3.reveal_105m", "dt": 0.0, "sound": "hover_tick/ping", "weight": 0.4, "align": "start|peak", "dur": null, "why": "label appears"}]
  at   = "<scene id>.<mark name>" or "<scene id>.start" (times follow scenes.json, so retiming never breaks sync)
  role = key of pipeline.sfxlib.ROLES (real recording); sound = earshot bank id used only as fallback (earshot sfx list) ; weight = level vs peak (0.5 = -6 dB) ; align=peak puts the loudest moment on the cue.
"""
import json, pathlib, subprocess, sys
import numpy as np, soundfile as sf
from pipeline import sfxlib

SR = 44100

def resolve(scenes, at):
    sid, name = at.split(".", 1); s = next(x for x in scenes if x["id"] == sid)
    return s["start"] + (0.0 if name == "start" else s["params"]["marks"][name])

def render(sound, seed, dur, out):
    cmd = [sys.executable, "-m", "earshot", "sfx", "render", sound, "-o", str(out), "--sr", str(SR), "--seed", str(seed), "--peak", "-1", "--json"]
    if dur: cmd += ["--dur", str(dur)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: raise RuntimeError(f"earshot failed for {sound}: {r.stderr[-300:]}")
    return json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}

def build(pilot, total=None, prefer="bank"):
    p = pathlib.Path(pilot); scenes = json.loads((p / "scenes.json").read_text(encoding="utf-8"))
    cues = json.loads((p / "sfx_cues.json").read_text(encoding="utf-8"))
    total = total or scenes[-1]["end"]; vo = p / "video_out"; cache = vo / "sfx"; cache.mkdir(parents=True, exist_ok=True)
    track = np.zeros(int((total + 1) * SR)); log = []
    for i, c in enumerate(cues):
        t = resolve(scenes, c["at"]) + c.get("dt", 0.0)
        role = c.get("role"); man = sfxlib.load_manifest()
        if prefer == "real" and role and role in man and (sfxlib.LIB / man[role]["file"]).exists():        # real recording (preferred)
            x, sr = sf.read(str(sfxlib.LIB / man[role]["file"]), always_2d=True); src = f"real:{role}:{man[role]['file']}"
            if c.get("dur"): x = x[:int(c["dur"] * sr)].copy(); k = min(int(0.03 * sr), len(x) // 4); x[-k:] *= np.linspace(1, 0, k)[:, None]
        else:                                                                           # fallback: earshot bank
            f = cache / f"{i:02d}_{c['sound'].replace('/', '_')}.wav"; render(c["sound"], c.get("seed", 0), c.get("dur"), f)
            x, sr = sf.read(str(f), always_2d=True); src = f"bank:{c['sound']}"
        x = x.mean(axis=1) * c.get("weight", 0.5)
        lead = float(np.argmax(np.abs(x)) / sr) if c.get("align") == "peak" else 0.0
        a = max(0, int((t - lead) * SR)); b = min(len(track), a + len(x))
        fade = min(int(0.02 * SR), len(x) // 4); x = x.copy(); x[-fade:] *= np.linspace(1, 0, fade)   # no clicks at the cut-off
        track[a:b] += x[:b - a]
        log.append({"t": round(t, 3), "sound": src, "weight": c.get("weight", 0.5), "align": c.get("align", "start"), "why": c.get("why", "")})
    track = np.clip(track, -1, 1)
    out = vo / "audio" / "sfx.wav"; out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out), track[:int(total * SR)].astype("float32"), SR, subtype="PCM_16")
    (vo / "audio" / "sfx_log.json").write_text(json.dumps({"engine": "real Openverse recordings (assets/sfx_manifest.json) with earshot-bank fallback", "cues": log}, indent=1), encoding="utf-8")
    return out, log

if __name__ == "__main__":
    out, log = build(sys.argv[1], prefer="real" if "--real" in sys.argv else "bank")
    for l in log: print(f"{l['t']:7.2f}s  {l['sound']:24s} w={l['weight']}  {l['why']}")
    print(out)
