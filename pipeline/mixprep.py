"""Mix preparation: turn the mono music bed into a stereo bed that breathes with the story.

    python -m pipeline.mixprep pilots/<topic> --music video_out/audio/bed.wav --out video_out/audio/bed_stereo.wav

1. Width: mid/side widening. The side signal is the high-passed bed delayed 17 ms, so the left+right sum equals the original
   (mono-safe: on a phone speaker nothing cancels).
2. Breath before the reveal: for every cue that is a big impact (role hit_big, or "dip": true in sfx_cues.json) the bed drops by
   DIP_DB in the half-second before the hit and swells back after it, so the hit lands out of near-silence instead of on top of the
   music. This is what gives a Short contrast: loudness range, not loudness.
"""
import argparse, json
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt

DIP_DB, PRE, HOLD, POST = -10.0, 0.55, 0.08, 0.9
SIDE_DELAY, SIDE_GAIN, SIDE_HPF = 0.017, 0.55, 300


def widen(x, sr):
    sos = butter(2, SIDE_HPF, "high", fs=sr, output="sos"); d = int(SIDE_DELAY * sr)
    side = np.concatenate([np.zeros(d), sosfilt(sos, x)[:len(x) - d]]) * SIDE_GAIN
    return np.stack([x + side, x - side], axis=1)


def dip_times(pilot):
    from pipeline.sfx import resolve
    p = Path(pilot); scenes = json.loads((p / "scenes.json").read_text(encoding="utf-8")); cues = json.loads((p / "sfx_cues.json").read_text(encoding="utf-8"))
    out = []
    for c in cues:
        if c.get("role") == "hit_big" or c.get("dip"):
            try: out.append(resolve(scenes, c["at"]) + c.get("dt", 0.0))
            except (KeyError, StopIteration, ValueError): pass
    return sorted(out)


def dip_curve(n, sr, times):
    g = np.ones(n); lo = 10 ** (DIP_DB / 20)
    for T in times:
        a, b, c = int((T - PRE) * sr), int((T - HOLD) * sr), int((T + POST) * sr)
        for i0, i1, v0, v1 in ((a, b, 1.0, lo), (b, int(T * sr), lo, lo), (int(T * sr), c, lo, 1.0)):
            i0, i1 = max(0, i0), min(n, i1)
            if i1 > i0: g[i0:i1] = np.minimum(g[i0:i1], np.linspace(v0, v1, i1 - i0))
    return g


def prepare(pilot, music, out):
    x, sr = sf.read(str(music), always_2d=True); x = x.mean(axis=1)
    st = widen(x, sr); times = dip_times(pilot) if (Path(pilot) / "sfx_cues.json").exists() else []
    st = st * dip_curve(len(x), sr, times)[:, None]
    sf.write(str(out), st.astype("float32"), sr, subtype="PCM_16"); return times


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); ap.add_argument("--music", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    t = prepare(a.pilot, a.music, a.out); print(f"{a.out}: stereo bed, {len(t)} dip(s) before impacts at {[round(v, 2) for v in t]}")
