"""Build one sound-effects track from a cue sheet.
python -m pipeline.sfx topics/<topic> [--real]   (default = earshot bank, the sound the user approved; --real = Openverse recordings) (reads <topic>/sfx_cues.json + scenes.json; writes video_out/audio/sfx.wav + sfx_log.json)

sfx_cues.json: [{"at": "s3.reveal_105m", "dt": 0.0, "sound": "hover_tick/ping", "weight": 0.4, "align": "start|peak", "dur": null, "why": "label appears"}]
  at   = "<scene id>.<mark name>" or "<scene id>.start" (times follow scenes.json, so retiming never breaks sync)
  role = key of pipeline.sfxlib.ROLES (real recording); sound = earshot bank id used only as fallback (earshot sfx list) ; weight = level vs peak (0.5 = -6 dB) ; align=peak puts the loudest moment on the cue.
"""
import json, pathlib, subprocess, sys
import numpy as np, soundfile as sf
from pipeline import sfxlib

SR = 44100
AUDIBLE_PEAK = 0.025      # a ducked effect keeps at least this peak (-32 dBFS): sfx_check calls anything under -40 dBFS inaudible
UNDER_VOICE_DB = 8.0      # effects that overlap speech sit at least this far under it (sfx_check fails at 0 dB, warns under 3; two cues on one word add up)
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
    track = np.zeros((int((total + 1) * SR) + SR, 2)); log = []; used = {}; placed = []
    vf = vo / "audio" / "voice.wav"
    from pipeline.music_check import read_wav                                   # the voice exactly as pipeline.sfx_check reads it (resampled to SR)
    voice = read_wav(vf) if vf.exists() else None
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
        # a slow swell (shimmer, riser) is near-silent for its first 0.3 s: started on the word it would not be heard there, so its peak goes on the word
        swell = float(np.abs(x[:int(0.3 * sr)]).max()) < 0.2 * float(np.abs(x).max())
        lead = float(np.argmax(np.abs(x)) / sr) if c.get("align") == "peak" or swell else 0.0
        fade = min(int(0.02 * SR), len(x) // 4); x = x.copy(); x[-fade:] *= np.linspace(1, 0, fade)   # no clicks at the cut-off
        kind = "sweep" if "whoosh" in key else "side" if any(w in key for w in ("tick", "ping", "ding", "notify", "hover", "paper")) else "centre"
        st = room_tail(x, seed=i + 1) if any(w in key for w in ROOMY) else np.stack([x, x], axis=1)
        gl, gr = pan_curve(kind, len(st), i); st = st * np.stack([gl, gr], axis=1) * np.sqrt(2)
        a = max(0, int((t - lead) * SR)); b = min(len(track), a + len(st))
        # never louder than the speech it lands on: measured the way pipeline.sfx_check measures it (0.1 s before to 0.3 s after
        # the mark), the effect is turned down until it sits UNDER_VOICE_DB below the voice. A hit in a pause keeps its level.
        duck = 1.0
        if voice is not None:
            va, vb = max(0, int((t - 0.1) * SR)), min(len(voice), int((t + 0.3) * SR))
            seg = voice[va:vb]; vr = float(np.sqrt((seg ** 2).mean())) if len(seg) else 0.0
            ea, eb = max(0, va - a), max(0, min(len(st), vb - a)); er = float(np.sqrt((st[ea:eb].mean(axis=1) ** 2).mean())) if eb > ea else 0.0
            if vr > 0.02 and er > 0: duck = min(1.0, vr * 10 ** (-UNDER_VOICE_DB / 20) / er)
        floor = min(1.0, AUDIBLE_PEAK / max(float(np.abs(st).max()), 1e-9)); duck = max(duck, floor)
        track[a:b] += st[:b - a] * duck; placed.append([a, b, st[:b - a], duck, t, floor])
        log.append({"t": round(t, 3), "sound": src, "weight": c.get("weight", 0.5), "ducked_db": round(20 * np.log10(duck), 1), "align": c.get("align", "start"), "why": c.get("why", ""), "pitch_semitones": semis, "pan": kind})
    # second pass: effects that land on the same word add up, so re-measure each word window on the summed track and turn down
    # every effect in a window that is still too close to the voice
    if voice is not None:
        for _ in range(3):
            changed = False
            for a, b, st, duck, t, _floor in placed:
                va, vb = max(0, int((t - 0.1) * SR)), min(len(voice), int((t + 0.3) * SR))
                vr = float(np.sqrt((voice[va:vb] ** 2).mean())) if vb > va else 0.0
                er = float(np.sqrt((track[va:vb].mean(axis=1) ** 2).mean())) if vb > va else 0.0    # only this window, not the whole track
                if vr > 0.02 and er > vr * 10 ** (-(UNDER_VOICE_DB - 2) / 20):
                    g = vr * 10 ** (-UNDER_VOICE_DB / 20) / er
                    for p in placed:
                        if p[0] < vb and p[1] > va:
                            gi = max(g, p[5] / p[3]) if p[3] > 0 else 1.0          # never below the audible floor
                            if gi < 1: track[p[0]:p[1]] -= p[2] * p[3] * (1 - gi); p[3] *= gi
                    changed = True
            if not changed: break
        for l, p in zip(log, placed): l["ducked_db"] = round(20 * np.log10(max(p[3], 1e-6)), 1)
    peak = float(np.abs(track).max())
    if peak > 0.89: track *= 0.89 / peak                                          # one gentle gain instead of hard clipping
    track = np.clip(track, -1, 1)
    out = vo / "audio" / "sfx.wav"; out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out), track[:int(total * SR)].astype("float32"), SR, subtype="PCM_16")
    (vo / "audio" / "sfx_log.json").write_text(json.dumps({"engine": "real Openverse recordings (assets/sfx_manifest.json) with earshot-bank fallback", "cues": log}, indent=1), encoding="utf-8")
    return out, log

if __name__ == "__main__":
    out, log = build(sys.argv[1], prefer="real" if "--real" in sys.argv else "bank")
    for l in log: print(f"{l['t']:7.2f}s  {l['sound']:24s} w={l['weight']}  {l['why']}")
    print(out)
