"""Original background music, synthesised from code (numpy) - no samples, no downloads, no third-party licence.
Soft pad chords + sparse plucked arpeggio, seeded so it is reproducible.
python -m pipeline.music OUT.wav --duration 40.5 [--bpm 84] [--seed 1] [--mood curious|calm|epic]"""
import argparse, json, pathlib, wave
import numpy as np

SR = 44100
MOODS = {  # root MIDI note, chord progression as semitone offsets (triads), scale for the arpeggio
    "curious": (57, [[0, 3, 7], [8, 12, 15], [3, 7, 10], [10, 14, 17]], [0, 3, 5, 7, 10]),  # A minor-ish, wondering
    "calm":    (53, [[0, 4, 7], [5, 9, 12], [7, 11, 14], [5, 9, 12]], [0, 2, 4, 7, 9]),
    "epic":    (50, [[0, 3, 7], [-4, 0, 3], [3, 7, 10], [-2, 2, 5]], [0, 3, 5, 7, 10]),
}

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)

def env(n, a, r):
    e = np.ones(n); na, nr = min(int(a * SR), n // 2), min(int(r * SR), n // 2)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e

def make(duration, bpm=84, seed=1, mood="curious"):
    root, chords, scale = MOODS[mood]
    rnd = np.random.default_rng(seed)
    n = int(duration * SR); out = np.zeros(n)
    beat = 60.0 / bpm; bar = beat * 4
    t_all = np.arange(n) / SR
    for i in range(int(duration / bar) + 1):               # one chord per bar: soft detuned pad
        a, b = int(i * bar * SR), min(n, int((i + 1) * bar * SR))
        if a >= n: break
        t = t_all[a:b]; ch = chords[i % len(chords)]; seg = np.zeros(b - a)
        for k, off in enumerate(ch):
            f = hz(root + off)
            for det in (-0.004, 0.0, 0.004):
                seg += np.sin(2 * np.pi * f * (1 + det) * t) * 0.5 + np.sin(2 * np.pi * f * 2 * (1 + det) * t) * 0.12
        seg += np.sin(2 * np.pi * hz(root + ch[0] - 12) * t) * 0.9   # bass
        out[a:b] += seg * env(b - a, 0.6, 0.8) * 0.07
    step = beat / 2                                          # plucks on some eighth notes
    for j in range(int(duration / step)):
        if rnd.random() < 0.45:
            bar_i = int(j * step / bar); ch = chords[bar_i % len(chords)]
            m = root + 12 + int(rnd.choice(scale)) + (12 if rnd.random() < 0.3 else 0)
            a = int(j * step * SR); L = int(1.1 * SR); b = min(n, a + L)
            t = np.arange(b - a) / SR; f = hz(m)
            tone = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t * 4.5)
            out[a:b] += tone * 0.06
    out *= env(n, 1.5, 3.0)                                  # fade in / out
    # simple feedback reverb for space
    d = int(0.37 * SR); wet = out.copy()
    for k in range(1, 5):
        wet[k * d:] += out[:-k * d] * (0.35 ** k)
    out = 0.65 * out + 0.35 * wet
    return (out / max(1e-9, np.abs(out).max()) * 0.8).astype(np.float32)

def write_wav(path, x):
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--bpm", type=int, default=84); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--mood", default="curious", choices=list(MOODS))
    a = ap.parse_args(); write_wav(a.out, make(a.duration, a.bpm, a.seed, a.mood))
    pathlib.Path(a.out).with_suffix(".json").write_text(json.dumps({
        "source": "synthesised in pipeline/music.py (numpy); original, no samples, no third-party licence",
        "duration": a.duration, "bpm": a.bpm, "seed": a.seed, "mood": a.mood}, indent=1))
    print(a.out)
