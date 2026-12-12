"""Real-recording sound library for Shorts (Openverse, CC0/PDM first) with measured selection and a manifest.
Roles are reusable across videos: the first video that needs 'whoosh' searches and measures; later videos reuse it.

python -m pipeline.sfxlib --role whoosh              # search+select+cache one role
python -m pipeline.sfxlib --all                      # every role in ROLES
python -m pipeline.sfxlib --music "dark ambient drone" --out DIR   # music candidates (long files), measured

Audio lives in assets/sfx_library/ (gitignored); the manifest (licence, creator, URL, measurements) is committed.
We cannot hear: selection is by measurement only (attack, noise floor, length, brightness). A human listens before publish.
"""
import argparse, json, pathlib, subprocess, urllib.parse, urllib.request
import numpy as np

SR = 44100
ROOT = pathlib.Path(__file__).resolve().parent.parent
LIB = ROOT / "assets" / "sfx_library"; MANIFEST = ROOT / "assets" / "sfx_manifest.json"
API = "https://api.openverse.org/v1/audio/"
# role -> search query, target trimmed length (s), max length kept (s), max source length (ms)
ROLES = {
    "paper":   dict(q="paper fold", target=0.5, cap=0.9, src_max=6000),
    "tick":    dict(q="ui click tick", target=0.12, cap=0.25, src_max=3000),
    "ding":    dict(q="bell ding single", target=1.2, cap=2.0, src_max=8000),
    "whoosh":  dict(q="whoosh", target=0.8, cap=1.4, src_max=6000),
    "riser":   dict(q="riser", target=2.2, cap=3.0, src_max=10000),
    "hit_sub": dict(q="sub bass hit", target=1.2, cap=2.0, src_max=8000),
    "hit_big": dict(q="cinematic impact", target=2.5, cap=3.0, src_max=10000),
}

def decode(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, dtype="<f4").astype(np.float64)

def db(x): return 20 * np.log10(max(x, 1e-9))

def trim_head(x, thresh_db=-40):
    pk = np.abs(x).max()
    if pk <= 0: return x
    idx = np.nonzero(np.abs(x) > pk * 10 ** (thresh_db / 20))[0]
    return x[max(0, idx[0] - int(0.003 * SR)):] if len(idx) else x

def measure(x):
    """Numbers only. attack = time from -30 dB to peak; floor = tail level vs peak; centroid in Hz."""
    pk = np.abs(x).max(); n = len(x)
    ip = int(np.argmax(np.abs(x)))
    above = np.nonzero(np.abs(x[:ip + 1]) > pk * 10 ** (-30 / 20))[0]
    attack = (ip - above[0]) / SR if len(above) else 0.0
    tail = x[int(n * 0.85):]
    floor = db(np.sqrt((tail ** 2).mean())) - db(pk) if len(tail) else 0.0
    S = np.abs(np.fft.rfft(x[:SR * 3])); f = np.fft.rfftfreq(min(n, SR * 3), 1 / SR)
    cen = float((S * f).sum() / max(S.sum(), 1e-9))
    return dict(dur=round(n / SR, 3), peak_db=round(db(pk), 1), attack=round(attack, 4), tail_db=round(floor, 1), centroid=round(cen))

def score(role, x, m):
    """Lower is better. Rewards length near target, a fast clean start, a decayed tail, no clipping, enough level."""
    s = abs(np.log((m["dur"] + 1e-3) / role["target"]))
    s += min(m["attack"], 0.5) * (4 if role["target"] < 0.5 else 1)
    s += 0.5 if m["tail_db"] > -25 and role["target"] < 1 else 0          # sound should decay, not hang
    s += 3 if m["peak_db"] > -0.2 else 0                                   # clipped source
    s += 3 if m["peak_db"] < -30 else 0
    return s

def search(q, licences, max_ms, min_ms=0, n=20):
    qs = urllib.parse.urlencode({"q": q, "license": licences, "source": "freesound,jamendo", "page_size": n})
    req = urllib.request.Request(API + "?" + qs, headers={"User-Agent": "faceless-shorts-sfxlib/1.0"})
    with urllib.request.urlopen(req, timeout=40) as r: data = json.load(r)
    return [x for x in data.get("results", []) if min_ms <= (x.get("duration") or 0) <= max_ms]

def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "faceless-shorts-sfxlib/1.0"})
    with urllib.request.urlopen(req, timeout=90) as r, open(dest, "wb") as f: f.write(r.read())

def load_manifest(): return json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}

def fetch_role(name, force=False):
    man = load_manifest()
    if name in man and not force and (LIB / man[name]["file"]).exists(): return man[name]
    role = ROLES[name]; LIB.mkdir(parents=True, exist_ok=True)
    res = search(role["q"], "cc0,pdm", role["src_max"], 80)                  # CC0/PDM only: no credit duty
    if len(res) < 3: res += search(role["q"], "by", role["src_max"], 80)     # then CC BY (credit required, logged)
    best = None
    for r in res[:10]:
        try:
            tmp = LIB / "_tmp.src"; download(r["url"], tmp); x = decode(tmp)
        except Exception: continue
        if len(x) < SR * 0.05: continue
        x = trim_head(x); x = x[:int(role["cap"] * SR)]
        if np.abs(x).max() < 1e-4: continue
        m = measure(x); sc = score(role, x, m)
        if best is None or sc < best[0]: best = (sc, r, x, m)
    (LIB / "_tmp.src").unlink(missing_ok=True)
    if not best: raise RuntimeError(f"no usable recording for role {name}")
    sc, r, x, m = best
    fade = min(int(0.03 * SR), len(x) // 4); x = x.copy(); x[-fade:] *= np.linspace(1, 0, fade)
    x = x / np.abs(x).max() * 10 ** (-3 / 20)                                 # peak-normalise to -3 dBFS (openverse-sfx rule)
    fn = f"{name}_{r['id'][:8]}.wav"
    import soundfile as sf; sf.write(str(LIB / fn), x.astype("float32"), SR, subtype="PCM_16")
    man[name] = dict(file=fn, query=role["q"], title=r.get("title"), creator=r.get("creator"), license=r.get("license"),
                     license_url=r.get("license_url"), landing=r.get("foreign_landing_url"), attribution=r.get("attribution"),
                     source=r.get("source"), measured=measure(x), score=round(float(sc), 2),
                     licence_note="licence as reported by Openverse API; not re-verified on the source page")
    MANIFEST.write_text(json.dumps(man, indent=1), encoding="utf-8")
    return man[name]

def music_candidates(query, out, n=3, min_s=40, max_s=400):
    """Download long CC0/PDM tracks and rank them by measured depth (energy share under 150 Hz near 40-65%) and steadiness."""
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    res = search(query, "cc0,pdm", max_s * 1000, min_s * 1000)
    rows = []
    for r in res[:8]:
        try:
            f = out / f"{r['id'][:8]}.src"; download(r["url"], f); x = decode(f)
        except Exception: continue
        if len(x) < SR * min_s: continue
        seg = x[SR * 5:SR * 5 + SR * 45] if len(x) > SR * 50 else x
        S = np.abs(np.fft.rfft(seg)) ** 2; fr = np.fft.rfftfreq(len(seg), 1 / SR)
        low = float(S[fr < 150].sum() / S.sum())
        rms = np.array([np.sqrt((seg[i:i + SR] ** 2).mean()) for i in range(0, len(seg) - SR, SR)])
        steady = float(rms.std() / (rms.mean() + 1e-9))
        rows.append(dict(id=r["id"], title=r.get("title"), creator=r.get("creator"), license=r.get("license"), file=f.name,
                         dur=round(len(x) / SR, 1), low_share=round(low, 2), steadiness=round(steady, 2), landing=r.get("foreign_landing_url"),
                         attribution=r.get("attribution"), score=abs(low - 0.5) + steady))
    rows.sort(key=lambda r: r["score"]); (out / "candidates.json").write_text(json.dumps(rows[:n * 2], indent=1), encoding="utf-8")
    return rows[:n]

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--role"); ap.add_argument("--all", action="store_true")
    ap.add_argument("--force", action="store_true"); ap.add_argument("--music"); ap.add_argument("--out", default="music_candidates")
    a = ap.parse_args()
    if a.music:
        for r in music_candidates(a.music, a.out): print(r)
    for name in (list(ROLES) if a.all else [a.role] if a.role else []):
        m = fetch_role(name, a.force); print(name, m["file"], m["license"], m["creator"], m["measured"])
