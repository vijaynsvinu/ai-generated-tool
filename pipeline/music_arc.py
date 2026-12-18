"""Energetic, original score synthesised from code (numpy), shaped by music_plan.json so it follows the video.

    python -m pipeline.music_arc topics/paper42     # reads video_out/audio/music_plan.json, writes music.wav + music.json

What follows the plan: drums/bass/arpeggio density follow the energy arc; a riser builds into the drop, the last beat
before it goes silent, then an impact lands exactly on the cue time; soft accents land exactly on scene cuts.
Everything is generated from formulas: no samples, no downloads, no third-party licence. Deterministic for a given seed.
You cannot hear this from code. A human must listen before it ships (see the shorts-music skill)."""
import argparse, json, pathlib
import numpy as np
from pipeline.music import MOODS, hz, write_wav, SR

TARGET_RMS_DB = -16.0   # average music level before compose.py's 0.45 gain and sidechain
MOODS = dict(MOODS)
MOODS["drive"] = (45, [[0, 3, 7], [-4, 0, 3], [3, 7, 10], [-2, 2, 5]], [0, 3, 5, 7, 10, 12])   # A minor, driving, bright arp

def _ar(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(d, 1e-4))

def _add(out, start, x):
    a = int(round(start * SR))
    if a >= len(out) or a + len(x) <= 0: return
    lo = max(0, -a); b = min(len(out), a + len(x))
    out[a + lo:b] += x[lo:b - a]

def kick(rnd):
    n = int(0.28 * SR); t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 11)

def clap(rnd):
    n = int(0.18 * SR); t = np.arange(n) / SR
    x = rnd.standard_normal(n); x = x - np.convolve(x, np.ones(24) / 24, "same")   # crude high-pass
    return x * np.exp(-t * 26) * 0.5

def hat(rnd, open_=False):
    n = int((0.16 if open_ else 0.045) * SR); t = np.arange(n) / SR
    x = rnd.standard_normal(n); x = x - np.convolve(x, np.ones(8) / 8, "same")
    return x * np.exp(-t * (18 if open_ else 90)) * 0.35

def pluck(f):
    n = int(0.5 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t * 7)

def impact(rnd):
    n = int(1.6 * SR); t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * np.cumsum(32 + 70 * np.exp(-t * 9)) / SR) * np.exp(-t * 2.6)
    burst = rnd.standard_normal(n) * np.exp(-t * 7) * 0.35
    return thump * 1.2 + burst

def whoosh(rnd, n_s=0.35):
    n = int(n_s * SR); t = np.arange(n) / SR
    x = rnd.standard_normal(n); x = x - np.convolve(x, np.ones(16) / 16, "same")
    return x * np.sin(np.pi * t / n_s) ** 2 * 0.25

def riser(length, rnd):
    n = int(length * SR); t = np.arange(n) / SR; u = t / length
    f = 180 * (1 + 9 * u ** 2)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
    noise = rnd.standard_normal(n); noise = noise - np.convolve(noise, np.ones(12) / 12, "same")
    return (0.5 * tone + 0.5 * noise) * (u ** 2.2) * 0.55

def render(plan):
    dur, bpm, seed = plan["duration"], plan["bpm"], plan["seed"]
    root, chords, scale = MOODS[plan["mood"]]
    rnd = np.random.default_rng(seed)
    n = int(dur * SR); out = np.zeros(n)
    beat = 60.0 / bpm; bar = 4 * beat
    et, ev = zip(*plan["energy"])
    E = lambda t: float(np.interp(t, et, ev))
    drops = [c["t"] for c in plan["cues"] if c["kind"] == "drop"]
    t_drop = drops[0] if drops else None
    gap_a = t_drop - beat if t_drop else None                 # the beat before the drop is left empty for contrast
    in_gap = lambda t: gap_a is not None and gap_a - 1e-6 <= t < t_drop - 1e-6
    t_all = np.arange(n) / SR
    # pad: one chord per bar, level follows energy
    for i in range(int(dur / bar) + 2):
        a, b = int(i * bar * SR), min(n, int((i + 1) * bar * SR))
        if a >= n: break
        t = t_all[a:b]; ch = chords[i % len(chords)]; seg = np.zeros(b - a)
        for off in ch:
            f = hz(root + 12 + off)
            for det in (-0.004, 0.0, 0.004):
                seg += np.sin(2 * np.pi * f * (1 + det) * t) * 0.4
        seg *= (0.05 + 0.09 * E(i * bar + bar / 2))
        out[a:b] += seg * np.minimum(1, np.minimum(np.arange(b - a) / (0.25 * SR), (b - a - np.arange(b - a)) / (0.4 * SR)))
    k_, c_, h_, ho_ = kick(rnd), clap(rnd), hat(rnd), hat(rnd, True)
    nb = int(dur / beat) + 1
    for j in range(nb * 4):                                     # sixteenth-note grid
        t = j * beat / 4; e = E(t)
        if t >= dur or in_gap(t): continue
        bar_i = int(t / bar); ch = chords[bar_i % len(chords)]
        pos = j % 16                                            # position inside the bar, in sixteenths
        if pos % 4 == 0 and e > 0.55: _add(out, t, k_ * (0.55 + 0.4 * e))               # four on the floor
        if pos in (4, 12) and e > 0.7: _add(out, t, c_ * 0.8)                           # backbeat
        if e > 0.45 and (pos % 2 == 0 if e < 0.85 else True): _add(out, t, (ho_ if pos % 8 == 6 else h_) * (0.4 + 0.5 * e))
        if pos % 2 == 0 and e > 0.35:                                                   # bass on eighths, root of the chord
            _add(out, t, np.sin(2 * np.pi * hz(root + ch[0]) * np.arange(int(0.2 * SR)) / SR) * _ar(int(0.2 * SR), 0.005, 0.12) * (0.18 + 0.25 * e))
        if rnd.random() < 0.15 + 0.6 * e and e > 0.3:                                   # arpeggio density follows energy
            m = root + 24 + int(rnd.choice(scale)) + (12 if rnd.random() < 0.2 else 0)
            _add(out, t, pluck(hz(m)) * (0.05 + 0.08 * e))
    for c in plan["cues"]:
        if c["kind"] == "drop":
            L = min(bar * 2, c["t"] - 0.05)
            _add(out, c["t"] - L, riser(L, rnd) * 0.8)
            _add(out, c["t"], impact(rnd) * 0.9)
            _add(out, c["t"], k_ * 1.0)
        elif c["kind"] == "accent":
            _add(out, c["t"] - 0.12, whoosh(rnd, 0.12) * 0.7)       # whoosh ends exactly at the cut
            _add(out, c["t"], pluck(hz(root + 36)) * 0.35)
    fade = np.ones(n); fi, fo = int(0.15 * SR), int(1.4 * SR)
    fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
    out *= fade
    d = int(0.29 * SR); wet = out.copy()                        # light feedback reverb
    for k in range(1, 4): wet[k * d:] += out[:-k * d] * (0.3 ** k)
    out = 0.75 * out + 0.25 * wet
    rms = np.sqrt((out ** 2).mean()) + 1e-12                    # level by loudness, not by peak, so every mood/seed sits the same
    out = out / rms * 10 ** (TARGET_RMS_DB / 20)                # under the voice; tanh is a soft limiter for the drum peaks
    out = np.tanh(out * 1.2) / np.tanh(1.2)
    return (out / max(1.0, np.abs(out).max() / 0.92)).astype(np.float32)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); ap.add_argument("--out"); a = ap.parse_args()
    p = pathlib.Path(a.pilot); aud = p / "video_out" / "audio"
    plan = json.loads((aud / "music_plan.json").read_text())
    out = pathlib.Path(a.out) if a.out else aud / "music.wav"
    write_wav(out, render(plan))
    out.with_suffix(".json").write_text(json.dumps({
        "source": "synthesised in pipeline/music_arc.py (numpy) from music_plan.json; original, no samples, no third-party licence",
        "bpm": plan["bpm"], "mood": plan["mood"], "seed": plan["seed"], "duration": plan["duration"],
        "cues": plan["cues"]}, indent=1))
    print(out)

if __name__ == "__main__": main()
