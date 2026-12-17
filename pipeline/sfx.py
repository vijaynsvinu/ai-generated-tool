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
PITCHED = ("tick", "ping", "ding", "whoosh", "paper", "notify", "hover")     # short sounds that may be re-pitched; hits and risers keep their weight
PITCH_STEPS = (0, 2, -2, 1, -1, 3, -3)        # semitones, cycled per repeat of the same sound: the same file never sounds twice the same
ROOMY = ("ding", "notify", "hit_big", "hit_sub", "impact", "riser")       # these get a short room tail


def repitch(x, semitones):
    if not semitones: return x
    f = 2 ** (semitones / 12); return np.interp(np.arange(0, len(x) - 1, f), np.arange(len(x)), x)


def room_tail(x, seed, seconds=0.55, wet=0.14):
    """A short decorrelated stereo room tail from seeded decaying noise: the sound sits in a space instead of being pasted on."""
    from scipy.signal import fftconvolve
    r = np.random.default_rng(seed); n = int(seconds * SR); env = np.exp(-np.arange(n) / (0.12 * SR))
    tails = [fftconvolve(x, r.standard_normal(n) * env * 0.05) for _ in range(2)]      # length len(x) + n - 1
    out = np.zeros((len(x) + n - 1, 2)); out[:len(x), 0] += x; out[:len(x), 1] += x
    out[:, 0] += wet * tails[0]; out[:, 1] += wet * tails[1]; return out


def pan_curve(kind, n, k):
    """-> (left, right) gains, constant power. Whooshes sweep (alternating direction); ticks and dings sit slightly left/right in turn; hits stay centred."""
    if kind == "sweep":
        p = np.linspace(-0.7, 0.7, n) * (1 if k % 2 == 0 else -1)
    elif kind == "side": p = np.full(n, 0.3 if k % 2 == 0 else -0.3)
    else: p = np.zeros(n)
    a = (p + 1) * np.pi / 4; return np.cos(a), np.sin(a)

def resolve(scenes, at):
    sid, name = at.split(".", 1); s = next(x for x in scenes if x["id"] == sid)
    return s["start"] + (0.0 if name == "start" else s["params"]["marks"][name])

SWEEP_WORDS = ("riser", "whoosh", "sweep")
HIT_WORDS = ("hit", "impact", "boom", "thud")


def opening_problems(cues, scenes):
    """The designed opening sound (standing rule): a rising sweep that starts with the first picture (within 0.35 s) and an impact
    inside the first 1.6 s (not before 0.5 s), so the first second has a sound hook. -> list of problems, empty when satisfied."""
    times = []
    for c in cues:
        try: times.append((resolve(scenes, c["at"]) + c.get("dt", 0.0), (c.get("role") or "") + " " + c.get("sound", "")))
        except (KeyError, StopIteration, ValueError): pass
    sweep = any(t <= 0.35 and any(w in k for w in SWEEP_WORDS) for t, k in times)
    hit = any(0.5 <= t <= 1.6 and any(w in k for w in HIT_WORDS) for t, k in times)
    out = []
    if not sweep: out.append("no rising sweep (role riser or whoosh) in the first 0.35 s")
    if not hit: out.append("no impact (role hit_sub or hit_big) between 0.5 s and 1.6 s")
    return out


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
    track = np.zeros((int((total + 1) * SR) + SR, 2)); log = []; used = {}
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
        key = c.get("role") or c["sound"]; k = used.get(key, 0); used[key] = k + 1          # k = how many times this sound was already used in this video
        semis = PITCH_STEPS[k % len(PITCH_STEPS)] if any(w in key for w in PITCHED) else 0
        x = repitch(x, semis)
        lead = float(np.argmax(np.abs(x)) / sr) if c.get("align") == "peak" else 0.0
        fade = min(int(0.02 * SR), len(x) // 4); x = x.copy(); x[-fade:] *= np.linspace(1, 0, fade)   # no clicks at the cut-off
        kind = "sweep" if "whoosh" in key else "side" if any(w in key for w in ("tick", "ping", "ding", "notify", "hover", "paper")) else "centre"
        st = room_tail(x, seed=i + 1) if any(w in key for w in ROOMY) else np.stack([x, x], axis=1)
        gl, gr = pan_curve(kind, len(st), i); st = st * np.stack([gl, gr], axis=1) * np.sqrt(2)
        a = max(0, int((t - lead) * SR)); b = min(len(track), a + len(st))
        track[a:b] += st[:b - a]
        log.append({"t": round(t, 3), "sound": src, "weight": c.get("weight", 0.5), "align": c.get("align", "start"), "why": c.get("why", ""), "pitch_semitones": semis, "pan": kind})
    track = np.clip(track, -1, 1)
    out = vo / "audio" / "sfx.wav"; out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out), track[:int(total * SR)].astype("float32"), SR, subtype="PCM_16")
    (vo / "audio" / "sfx_log.json").write_text(json.dumps({"engine": "real Openverse recordings (assets/sfx_manifest.json) with earshot-bank fallback", "cues": log}, indent=1), encoding="utf-8")
    return out, log

if __name__ == "__main__":
    out, log = build(sys.argv[1], prefer="real" if "--real" in sys.argv else "bank")
    for l in log: print(f"{l['t']:7.2f}s  {l['sound']:24s} w={l['weight']}  {l['why']}")
    print(out)
