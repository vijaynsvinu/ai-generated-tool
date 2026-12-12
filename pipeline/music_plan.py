"""Plan the score from the video's own timings: energy arc + cue table + a tempo that puts the big drop on a downbeat.

    python -m pipeline.music_plan pilots/paper42            # prints the plan, writes video_out/audio/music_plan.json

Inputs (all already produced by earlier steps): words.json, scenes.json, script.json.
Optional hand control in script.json:
  "music": {"mood": "drive", "seed": 7,
            "arc":  [{"beat": "b1", "energy": 0.8}, ...],            # 0..1 per beat, overrides the default arc
            "drop": {"beat": "b9", "phrase": "Total", "edge": "start"}} # the one big moment (default: start of the beat
                                                                        # before the last, i.e. the reveal)
"""
import argparse, json, pathlib, re

def _norm(w): return re.sub(r"[^a-z0-9']", "", w.lower())

def load(pilot):
    p = pathlib.Path(pilot)
    rd = lambda n: json.loads((p / n).read_text(encoding="utf-8"))
    return rd("words.json"), rd("scenes.json"), rd("script.json")

def default_arc(order):
    """Hook high -> dip -> steady build -> peak on the reveal beat -> short resolve."""
    n = len(order)
    if n < 4: return {b: 0.7 for b in order}
    e = {order[0]: 0.8, order[1]: 0.45}
    mid = order[2:-2]
    for i, b in enumerate(mid):
        e[b] = 0.5 + 0.35 * (i + 1) / max(1, len(mid))
    e[order[-2]] = 1.0
    e[order[-1]] = 0.5
    return e

def beat_times(words):
    return {b["id"]: (b["start"], b["end"]) for b in words["beats"]}

def phrase_time(words, beat, phrase, edge):
    want = [_norm(x) for x in phrase.split()]
    ws = [w for w in words["words"] if w["beat"] == beat]
    toks = [_norm(w["word"]) for w in ws]
    for i in range(len(toks) - len(want) + 1):
        if toks[i:i + len(want)] == want:
            return ws[i]["start"] if edge == "start" else ws[i + len(want) - 1]["end"]
    raise SystemExit(f"phrase {phrase!r} not found in {beat}: {toks}")

def pick_bpm(t_drop, lo=100.0, hi=150.0, prefer=(120.0, 132.0)):
    """Search tempo so the drop lands on a bar line (4 beats). Returns (bpm, bars_before_drop, error_ms)."""
    best = None
    bpm = lo
    while bpm <= hi + 1e-9:
        bar = 240.0 / bpm
        k = round(t_drop / bar)
        if k >= 2:
            err = abs(t_drop - k * bar)
            pref = 0 if prefer[0] <= bpm <= prefer[1] else 1
            key = (round(err, 3), pref, abs(bpm - 126))
            if best is None or key < best[0]: best = (key, bpm, k, err)
        bpm = round(bpm + 0.05, 2)
    _, bpm, k, err = best
    return bpm, k, err * 1000.0

def build(pilot):
    words, scenes, script = load(pilot)
    order = [b["id"] for b in script["beats"]]
    bt = beat_times(words)
    m = script.get("music", {})
    dur = words["duration"]
    arc = default_arc(order)
    for a in m.get("arc", []): arc[a["beat"]] = float(a["energy"])
    d = m.get("drop") or {"beat": order[-2], "edge": "start"}
    if "phrase" in d: t_drop = phrase_time(words, d["beat"], d["phrase"], d.get("edge", "start"))
    else: t_drop = bt[d["beat"]][0] if d.get("edge", "start") == "start" else bt[d["beat"]][1]
    bpm, bars, err_ms = pick_bpm(t_drop)
    cues = [{"t": round(t_drop, 3), "kind": "drop", "label": f"{d['beat']} reveal", "grid_err_ms": round(err_ms, 1)}]
    for s in scenes:                        # every scene cut gets a soft accent exactly on the visual change
        if s.get("overlay") or s["start"] < 0.2: continue
        if abs(s["start"] - t_drop) < 0.25: continue
        cues.append({"t": round(s["start"], 3), "kind": "accent", "label": f"cut to {s['id']}"})
    cues.sort(key=lambda c: c["t"])
    energy = [[0.0, arc[order[0]]]]
    for b in order:
        s, e = bt[b]
        energy.append([round((s + e) / 2, 3), arc[b]])
    energy.append([round(dur, 3), arc[order[-1]] * 0.6])
    return {"duration": round(dur, 3), "bpm": bpm, "bars_before_drop": bars,
            "mood": m.get("mood", "drive"), "seed": int(m.get("seed", 1)),
            "cues": cues, "energy": energy, "arc_by_beat": arc}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); a = ap.parse_args()
    plan = build(a.pilot)
    out = pathlib.Path(a.pilot) / "video_out" / "audio" / "music_plan.json"
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(plan, indent=1))
    print(f"tempo {plan['bpm']} bpm, mood {plan['mood']}, seed {plan['seed']}, duration {plan['duration']} s")
    print("beat energy:", ", ".join(f"{b}={e:.2f}" for b, e in plan["arc_by_beat"].items()))
    for c in plan["cues"]: print(f"  {c['t']:7.3f}s  {c['kind']:6}  {c['label']}" + (f"  (bar-line error {c['grid_err_ms']} ms)" if "grid_err_ms" in c else ""))
    print("wrote", out)

if __name__ == "__main__": main()
