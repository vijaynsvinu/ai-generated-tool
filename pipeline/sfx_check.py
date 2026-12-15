"""Measure the sound-effects track against the cue sheet and the voice. A human still has to hear whether they feel right.

    python -m pipeline.sfx_check pilots/paper42

1. in sync    : every cue in sfx_log.json sits where sfx_cues.json + scenes.json say it should now (catches a stale track).
2. audible    : something is actually there around each cue (peak above -40 dBFS).
3. under voice: where a cue overlaps speech, its level stays below the voice.
4. no clipping: the effects track never hits full scale.
Exit code 1 if any check fails."""
import json, pathlib, sys
import numpy as np
from pipeline.music_check import read_wav, SR
from pipeline.sfx import resolve


def check(pilot):
    """-> (issues, metrics). An issue: {time, severity, what, cue}."""
    p = pathlib.Path(pilot); aud = p / "video_out" / "audio"
    scenes = json.loads((p / "scenes.json").read_text(encoding="utf-8"))
    cues = json.loads((p / "sfx_cues.json").read_text(encoding="utf-8"))
    log = json.loads((aud / "sfx_log.json").read_text(encoding="utf-8"))["cues"]
    x = read_wav(aud / "sfx.wav")
    v = read_wav(aud / "voice.wav") if (aud / "voice.wav").exists() else None
    issues, rows = [], []
    add = lambda t, sev, what, i=None: issues.append({"time": round(t, 2), "severity": sev, "what": what, "cue": i})
    if len(log) != len(cues):
        add(0.0, "major", f"sfx.wav was built from {len(log)} cues, sfx_cues.json has {len(cues)}: rebuild it")
    for i, (c, l) in enumerate(zip(cues, log)):
        want = resolve(scenes, c["at"]) + c.get("dt", 0.0)
        if abs(want - l["t"]) > 0.025:
            add(want, "major", f"effect {c['at']} is at {l['t']:.2f}s, its mark is now {want:.2f}s", i)
        a, b = max(0, int((want - 0.1) * SR)), min(len(x), int((want + 0.3) * SR))
        if b <= a:
            add(want, "major", f"effect {c['at']} is after the end of the track", i); continue
        peak = float(np.abs(x[a:b]).max())
        row = {"cue": i, "at": c["at"], "t": round(want, 3), "peak_dbfs": round(20 * np.log10(peak + 1e-9), 1), "below_voice_db": None}
        if peak < 0.01:
            add(want, "major", f"effect {c['at']} is inaudible (peak {row['peak_dbfs']} dBFS)", i)
        if v is not None:
            seg = v[a:min(b, len(v))]
            if len(seg) and np.sqrt((seg ** 2).mean()) > 0.02:       # someone is speaking here
                d = 20 * np.log10((np.sqrt((seg ** 2).mean()) + 1e-9) / (np.sqrt((x[a:b] ** 2).mean()) + 1e-9))
                row["below_voice_db"] = round(float(d), 1)
                if d < 0: add(want, "major", f"effect {c['at']} is {-d:.1f} dB louder than the voice it overlaps", i)
                elif d < 3: add(want, "minor", f"effect {c['at']} is only {d:.1f} dB under the voice", i)
        rows.append(row)
    clipped = int((np.abs(x) >= 0.999).sum())
    if clipped: add(float(np.argmax(np.abs(x) >= 0.999)) / SR, "major", f"effects track clips ({clipped} samples at full scale)")
    return issues, {"cues": rows, "clipped_samples": clipped}


def main():
    issues, m = check(sys.argv[1])
    for r in m["cues"]: print(f"{r['t']:7.2f}s  {r['at']:22s} peak {r['peak_dbfs']:6.1f} dBFS  below voice {r['below_voice_db']}")
    for i in issues: print(f"[{i['severity']}] {i['time']:.2f}s {i['what']}")
    print("FAIL" if issues else "PASS", "(measured only, not heard)")
    return 1 if any(i["severity"] != "minor" for i in issues) else 0

if __name__ == "__main__":
    sys.exit(main())
