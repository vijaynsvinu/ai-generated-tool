"""Measure the score against the video. A human still has to listen; these checks only catch what numbers can.

    python -m pipeline.music_check pilots/paper42

1. cue alignment : the strongest onset in [cue-30 ms, cue+120 ms] is within 25 ms of the cue (lead-in sounds before it are fine).
2. under speech  : music power vs voice power while words are spoken (12-24 dB below the voice, same chain as compose.py).
3. in the gaps   : music is audible between words/beats (> -50 dBFS) and rises >= 3 dB vs under speech ('breathes').
4. no clipping   : dry music peak < 0.95.
Exit code 1 if any check fails."""
import json, pathlib, subprocess, sys, tempfile
import numpy as np

SR = 44100

def read_wav(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).astype(np.float64)

def onset_near(x, t, before=0.03, after=0.12):
    """time of the strongest rise in a 5 ms energy envelope in [t-before, t+after]. The hit must land ON the cue or just
    after it (a riser/whoosh may lead in before it), never earlier than 30 ms before."""
    h = int(0.005 * SR); a, b = max(0, int((t - before) * SR)), min(len(x), int((t + after) * SR))
    seg = x[a:b]; k = len(seg) // h
    if k < 3: return None
    env = np.sqrt((seg[:k * h].reshape(k, h) ** 2).mean(1) + 1e-12)
    rise = np.diff(np.log(env + 1e-6)); i = int(np.argmax(rise)) + 1
    return (a + i * h) / SR

def windows(words, dur, pad=0.03):
    sp = [(max(0, w["start"] - pad), w["end"] + pad) for w in words["words"]]
    mask = np.zeros(int(dur * SR) + 1, bool)
    for s, e in sp: mask[int(s * SR):int(e * SR)] = True
    return mask

def chain(voice, music, out):
    """exactly the compose.py music chain, minus loudnorm"""
    fc = ("[0:a]asplit=2[v][vs];[1:a]volume=0.45[m0];"
          "[m0][vs]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=400[m];"
          "[v][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(voice), "-i", str(music), "-filter_complex", fc,
                    "-map", "[a]", "-ar", str(SR), str(out)], check=True)

def db(p): return 10 * np.log10(max(p, 1e-12))

def levels(words, voice, music):
    """Voice vs ducked music, through the compose.py chain. Also used by review.py on the approved bed (no cue plan needed)."""
    with tempfile.TemporaryDirectory() as t:
        mix = pathlib.Path(t) / "mix.wav"; chain(voice, music, mix)
        x, v = read_wav(mix), read_wav(voice)
    n = min(len(x), len(v)); x, v = x[:n], v[:n]
    mask = windows(words, n / SR)[:n]
    Pm_s, Pv_s = (x[mask] ** 2).mean(), (v[mask] ** 2).mean()
    Pmusic_s = max(Pm_s - Pv_s, 1e-12)
    out = {"voice_over_music_db": float(db(Pv_s) - db(Pmusic_s)), "gap_dbfs": None, "gap_lift_db": None}
    gap = ~mask; gap[:int(0.2 * SR)] = False; gap[-int(0.2 * SR):] = False
    if gap.sum() > 0.3 * SR:
        lvl = db((x[gap] ** 2).mean()); out["gap_dbfs"], out["gap_lift_db"] = float(lvl), float(lvl - db(Pmusic_s))
    return out

def check(pilot):
    p = pathlib.Path(pilot); aud = p / "video_out" / "audio"
    plan = json.loads((aud / "music_plan.json").read_text())
    words = json.loads((p / "words.json").read_text(encoding="utf-8"))
    music, voice = aud / "music.wav", aud / "voice.wav"
    res, ok = [], True
    m = read_wav(music)
    for c in plan["cues"]:
        o = onset_near(m, c["t"])
        err = None if o is None else abs(o - c["t"]) * 1000
        good = err is not None and err <= 25
        ok &= good; res.append((f"cue {c['kind']} @ {c['t']:.2f}s", f"onset error {err:.0f} ms" if err is not None else "no onset found", good))
    pk = float(np.abs(m).max()); good = pk < 0.95; ok &= good; res.append(("peak", f"{pk:.2f}", good))
    if voice.exists():
        lv = levels(words, voice, music)
        good = 12 <= lv["voice_over_music_db"] <= 24; ok &= good
        res.append(("music under voice", f"voice is {lv['voice_over_music_db']:.1f} dB above music (need 12-24: clear voice, music not buried)", good))
        if lv["gap_dbfs"] is not None:
            good = lv["gap_dbfs"] > -50 and lv["gap_lift_db"] >= 3; ok &= good
            res.append(("music in gaps", f"{lv['gap_dbfs']:.1f} dBFS, {lv['gap_lift_db']:+.1f} dB vs under speech", good))
        else:
            res.append(("music in gaps", "no gaps longer than 0.3 s to measure", True))
    else:
        res.append(("voice check", "voice.wav not found, skipped", True))
    for k, msg, g in res: print(f"[{'PASS' if g else 'FAIL'}] {k}: {msg}")
    print("\nMeasured only. NOT heard. A human must listen to the final mix before upload.")
    return ok

if __name__ == "__main__":
    sys.exit(0 if check(sys.argv[1]) else 1)
