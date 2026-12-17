"""Original background music, synthesised from code (numpy) - no samples, no downloads, no third-party licence.
Soft pad chords + sparse plucked arpeggio, seeded so it is reproducible.
python -m pipeline.music OUT.wav --duration 40.5 [--seed 1] [--mood STYLE]    STYLE: surreal curious calm epic glass pulse warm drift tense
Every style is a different instrument set, tempo and harmony; the seed transposes and re-rolls the notes, so two videos never share a bed."""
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

def make_surreal(duration, bpm=72, seed=1):
    """Deep, surreal, curiosity-building bed (organ-like pad + sub bass + slow minor arpeggio that grows).
    Style reference only (slow organ ostinato over a deep drone); no melody or recording is borrowed."""
    rnd = np.random.default_rng(seed)
    n = int(duration * SR); t = np.arange(n) / SR
    root = 45                                   # A2 region; bass an octave lower
    prog = [[0, 7, 12, 15], [-4, 3, 8, 12], [-7, 0, 5, 9], [-5, 2, 7, 10]]   # A-minor-ish: i  VI  iv  VII colours
    bar = 4 * 60.0 / bpm
    pad = np.zeros(n); sub = np.zeros(n); arp = np.zeros(n)
    inten = np.clip(0.35 + 0.65 * t / max(duration * 0.85, 1), 0, 1)          # slow build
    draw = [(1, 1.0), (2, 0.55), (3, 0.35), (4, 0.22), (6, 0.12), (8, 0.08)]   # organ drawbars
    for i in range(int(duration / bar) + 2):
        a, b = int(i * bar * SR), min(n, int((i + 1) * bar * SR + 0.8 * SR))
        if a >= n: break
        tt = t[a:b]; ch = prog[i % 4]; seg = np.zeros(b - a)
        for off in ch:
            f = hz(root + off)
            for mult, amp in draw:
                seg += amp * np.sin(2 * np.pi * f * mult * tt + rnd.uniform(0, 6.28)) * 0.10
        trem = 1 + 0.06 * np.sin(2 * np.pi * 0.35 * tt)                          # slow rotary shimmer
        pad[a:b] += seg * trem * env(b - a, 1.2, 1.6)
        fb = hz(root + ch[0] - 24)                                                 # deep sub
        sub[a:b] += (np.sin(2 * np.pi * fb * tt) + 0.25 * np.sin(2 * np.pi * 2 * fb * tt)) * 0.18 * env(b - a, 0.8, 1.4)
    cell = [0, 3, 7, 3, 10, 7, 3, 7]                                              # repeating arpeggio cell
    step = 60.0 / bpm / 2
    for j in range(int(duration / step)):
        bar_i = int(j * step / bar); ch = prog[bar_i % 4]
        m = root + 24 + ch[0] + cell[j % 8] + (12 if (j // 8) % 4 == 3 else 0)
        a = int(j * step * SR); L = int(1.6 * SR); b = min(n, a + L)
        if a >= n: break
        tt = np.arange(b - a) / SR; f = hz(m)
        tone = sum(amp * np.sin(2 * np.pi * f * mult * tt) for mult, amp in draw[:4])
        arp[a:b] += tone * np.exp(-tt * 2.2) * 0.14 * (0.5 + 0.5 * inten[a])
    out = pad * (0.6 + 0.4 * inten) + sub * (0.5 + 0.5 * inten) + arp
    for dly, g in ((0.41, 0.5), (0.83, 0.35), (1.31, 0.25), (1.9, 0.15)):       # cavernous echo
        d = int(dly * SR); w = np.zeros(n); w[d:] = out[:-d] * g; out = out + w
    out *= env(n, 2.0, 3.5)
    return (out / max(1e-9, np.abs(out).max()) * 0.8).astype(np.float32)

def write_wav(path, x):
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


# ------------------------------------------------------------------ more styles (each one a different sound world; all numpy, no samples)

def reverb(x, taps=((0.29, 0.45), (0.53, 0.3), (0.97, 0.2), (1.6, 0.12))):
    out = x.copy()
    for dly, g in taps:
        d = int(dly * SR)
        if d < len(x): out[d:] += x[:-d] * g
    return out


def finish(out, duration, fade=(1.5, 3.0), lowpass=4000):
    """Fade, soften the top end (a one-pole low-pass: synthetic tones get harsh above a few kHz) and normalise."""
    from scipy.signal import lfilter
    a = float(np.exp(-2 * np.pi * lowpass / SR)); out = lfilter([1 - a], [1, -a], out)
    out = out * env(len(out), *fade)
    return (out / max(1e-9, np.abs(out).max()) * 0.8).astype(np.float32)


def note(out, start, m, length, kind, amp=1.0):
    """Add one note of the given timbre to out at time `start` (s)."""
    a = int(start * SR)
    if a >= len(out): return
    b = min(len(out), a + int(length * SR)); t = np.arange(b - a) / SR; f = hz(m)
    if kind == "bell":      # glassy music-box: inharmonic partials, fast attack, long decay
        x = sum(g * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d) for r, g, d in ((1, 1.0, 2.2), (2.76, 0.35, 3.5), (5.4, 0.15, 5.5), (8.9, 0.06, 8)))
    elif kind == "epiano":  # FM-ish electric piano
        x = np.sin(2 * np.pi * f * t + 0.9 * np.exp(-t * 5) * np.sin(2 * np.pi * f * 2 * t)) * np.exp(-t * 2.2) + 0.25 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 4)
    elif kind == "saw":     # soft saw, low-passed by summing few harmonics
        x = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 7)) * np.exp(-t * 6) * 0.5
    elif kind == "sub":
        x = (np.sin(2 * np.pi * f * t) + 0.2 * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t * 1.8)
    else:
        x = np.sin(2 * np.pi * f * t) * np.exp(-t * 3)
    out[a:b] += x * amp * 0.3 * np.minimum(1, np.arange(b - a) / (0.004 * SR))     # 4 ms attack ramp: no clicks


def make_glass(duration, seed=1):
    """Bright, airy music-box over a soft major pad, 96 bpm. For wonder, small-scale-to-huge, gentle reveals."""
    rnd = np.random.default_rng(seed); n = int(duration * SR); out = np.zeros(n); root = 60 + seed % 5
    beat = 60 / 96; bar = beat * 4; prog = [[0, 4, 7, 11], [-3, 0, 4, 9], [-7, -3, 0, 4], [-5, -1, 2, 7]]
    t = np.arange(n) / SR
    for i in range(int(duration / bar) + 2):
        a, b = int(i * bar * SR), min(n, int((i + 1) * bar * SR + 0.5 * SR))
        if a >= n: break
        tt = t[a:b]; seg = sum(np.sin(2 * np.pi * hz(root - 12 + o) * tt) for o in prog[i % 4]) * 0.05
        out[a:b] += seg * env(b - a, 0.8, 1.2)
    scale = [0, 2, 4, 7, 9, 12, 14, 16]; k = 0
    for j in range(int(duration / (beat / 2)) + 1):
        if rnd.random() < 0.62:
            ch = prog[int(j * beat / 2 / bar) % 4]; m = root + 12 + (ch[rnd.integers(0, 4)] if rnd.random() < 0.55 else int(rnd.choice(scale)))
            note(out, j * beat / 2, m, 2.5, "bell", 0.7 + 0.3 * rnd.random())
    return finish(reverb(out), duration)


def make_pulse(duration, seed=1):
    """Minimal electronic: pulsing soft-saw ostinato over a sub, 112 bpm, light ticks; builds. For machines, speed, data, counting."""
    rnd = np.random.default_rng(seed); n = int(duration * SR); out = np.zeros(n); root = 45 + seed % 6
    beat = 60 / 112; step = beat / 2; cell = [0, 0, 7, 0, 10, 0, 7, 3]; prog = [0, -2, -4, -5]
    for j in range(int(duration / step) + 1):
        bar_i = int(j * step / (beat * 4)); grow = min(1.0, 0.45 + 0.55 * j * step / max(duration * 0.8, 1))
        note(out, j * step, root + 12 + prog[bar_i % 4] + cell[j % 8], 0.5, "saw", grow * (1.0 if j % 4 == 0 else 0.6))
        if j % 8 == 0: note(out, j * step, root - 12 + prog[bar_i % 4], 1.6, "sub", 1.4)
        if j % 2 == 1 and rnd.random() < 0.8:        # tick: short filtered noise
            a = int(j * step * SR); L = int(0.03 * SR)
            if a + L < n: out[a:a + L] += rnd.normal(0, 1, L) * np.exp(-np.arange(L) / (0.006 * SR)) * 0.025 * grow
    return finish(reverb(out, ((0.19, 0.3), (0.41, 0.2))), duration)


def make_warm(duration, seed=1):
    """Lo-fi warm: swung electric-piano chords, soft sub, faint tape hiss, 80 bpm. For everyday, human-scale, friendly topics."""
    rnd = np.random.default_rng(seed); n = int(duration * SR); out = np.zeros(n); root = 53 + seed % 5
    beat = 60 / 80; bar = beat * 4; prog = [[0, 4, 7, 11], [5, 9, 12, 16], [2, 5, 9, 12], [7, 11, 14, 17]]
    for i in range(int(duration / bar) + 1):
        ch = prog[i % 4]
        for k, o in enumerate(ch): note(out, i * bar + k * 0.02, root + o, 3.2, "epiano", 0.55)
        note(out, i * bar, root + ch[0] - 24, 2.4, "sub", 1.2)
        for q in (1.5, 2.5, 3.0):                                    # swung off-beat comps
            if rnd.random() < 0.7: note(out, i * bar + (q + 0.17 * (q % 1 == 0.5)) * beat, root + ch[int(rnd.integers(1, 4))] + 12, 1.2, "epiano", 0.35)
    out += rnd.normal(0, 1, n) * 0.004
    return finish(reverb(out, ((0.23, 0.3), (0.47, 0.18))), duration, lowpass=2800)


def make_drift(duration, seed=1):
    """Ambient drone with slow swells and no rhythm. For space, deep time, huge scales."""
    rnd = np.random.default_rng(seed); n = int(duration * SR); t = np.arange(n) / SR; root = 38 + seed % 6
    out = np.zeros(n)
    for k, (o, d) in enumerate(((0, 0), (7, 0.003), (12, -0.002), (19, 0.004), (24, 0.0), (28, -0.003))):
        lfo = 0.5 + 0.5 * np.sin(2 * np.pi * (0.03 + 0.017 * k) * t + rnd.uniform(0, 6.28))
        out += np.sin(2 * np.pi * hz(root + o) * (1 + d) * t + rnd.uniform(0, 6.28)) * lfo * (0.5 / (1 + k * 0.4))
    for j in range(int(duration / 6.5)):                              # a distant high shimmer every few seconds
        note(out, 2 + j * 6.5 + rnd.random() * 2, root + 36 + int(rnd.choice([0, 2, 7, 9])), 5, "bell", 0.35)
    return finish(reverb(out, ((0.7, 0.4), (1.3, 0.3), (2.1, 0.2))), duration, (3.0, 4.0))


def make_tense(duration, seed=1):
    """Low pulsing ostinato, minor second colour and a rising noise sweep. For mysteries, risks, 'wait, what?' reveals."""
    rnd = np.random.default_rng(seed); n = int(duration * SR); out = np.zeros(n); t = np.arange(n) / SR; root = 40 + seed % 5
    beat = 60 / 92
    for j in range(int(duration / (beat / 2)) + 1):
        a = j * beat / 2; grow = 0.4 + 0.6 * min(1, a / max(duration * 0.9, 1))
        note(out, a, root + (1 if (j // 8) % 4 == 3 else 0) + (0 if j % 8 < 6 else 7), 0.6, "sub", grow * (1.3 if j % 2 == 0 else 0.7))
        if j % 8 == 4: note(out, a, root + 24 + 3, 1.8, "bell", 0.3 * grow)
    noise = rnd.normal(0, 1, n) * (t / max(duration, 1)) ** 2 * 0.03                         # the sweep gets louder over the whole video
    k = int(SR * 0.002); noise = np.convolve(noise, np.ones(k) / k, mode="same")
    return finish(reverb(out + noise, ((0.31, 0.35), (0.62, 0.25))), duration)


STYLES = {
    "surreal": lambda d, seed: make_surreal(d, 72, seed), "curious": lambda d, seed: make(d, 84, seed, "curious"),
    "calm": lambda d, seed: make(d, 72, seed, "calm"), "epic": lambda d, seed: make(d, 90, seed, "epic"),
    "glass": make_glass, "pulse": make_pulse, "warm": make_warm, "drift": make_drift, "tense": make_tense,
}
# what each style is for (the script's music.style, or this table + rotation, picks one per video)
FIT = {"wonder": ["glass", "drift", "curious"], "scale": ["drift", "glass", "surreal"], "tech": ["pulse", "curious", "tense"],
       "everyday": ["warm", "calm", "glass"], "mystery": ["tense", "surreal", "drift"], "energy": ["pulse", "epic", "tense"]}


def blocked():
    """Styles the user struck after a listening round (docs/music_blocklist.json)."""
    try: return set(json.loads((pathlib.Path(__file__).resolve().parents[1] / "docs" / "music_blocklist.json").read_text(encoding="utf-8")).get("styles", []))
    except (OSError, ValueError): return set()


def pick_style(pilot_dir, mood=None):
    """Style for this video: the script's music.style if set, else the least-used fitting style (so the channel does not repeat one bed)."""
    pilot_dir = pathlib.Path(pilot_dir)
    try: want = json.loads((pilot_dir / "script.json").read_text(encoding="utf-8")).get("music", {}).get("style")
    except (OSError, ValueError): want = None
    if want in STYLES and want not in blocked(): return want
    used = {}
    for f in pilot_dir.parent.glob("*/video_out/audio/music.json"):
        if f.parent.parent.parent == pilot_dir: continue
        try: k = json.loads(f.read_text(encoding="utf-8")); k = k.get("style") or k.get("mood")
        except ValueError: continue
        used[k] = used.get(k, 0) + 1
    pool = [x for x in (FIT.get(mood) or list(STYLES)) if x not in blocked()]
    return min(pool + [x for x in STYLES if x not in pool and x not in blocked()], key=lambda x: (used.get(x, 0), (pool + list(STYLES)).index(x)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--bpm", type=int, default=84, help="only for curious/calm/epic"); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--mood", default="curious", choices=list(STYLES), help="the style (kept as --mood for old commands)")
    ap.add_argument("--pilot", help="pilot folder: pick the style from its script.music.style or by rotation, ignoring --mood")
    a = ap.parse_args()
    style = music_style = pick_style(a.pilot) if a.pilot else a.mood
    if style in ("curious", "calm", "epic"): x = make(a.duration, a.bpm, a.seed, style)
    elif style == "surreal": x = make_surreal(a.duration, min(a.bpm, 72) if a.bpm == 84 else a.bpm, a.seed)
    else: x = STYLES[style](a.duration, a.seed)
    write_wav(a.out, x)
    pathlib.Path(a.out).with_suffix(".json").write_text(json.dumps({
        "source": "synthesised in pipeline/music.py (numpy); original, no samples, no downloads, no third-party licence",
        "duration": a.duration, "bpm": a.bpm, "seed": a.seed, "mood": style, "style": style}, indent=1))
    print(f"{a.out}  (style {style}, seed {a.seed})")
