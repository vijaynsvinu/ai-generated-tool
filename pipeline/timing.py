"""Derive scene timings from word timestamps.

    python -m pipeline.timing topics/paper42            # prints the table + flags, rewrites scenes.json
    python -m pipeline.timing topics/paper42 --dry-run  # print only

Rules
- A beat's start/end = its first/last word in words.json.
- A scene starts when its first beat starts (the first scene starts at 0) and ends when the beat AFTER its
  last beat starts (the 0.3 s breath between beats belongs to the preceding scene, so there are no black frames);
  the last scene ends at the end of the audio.
- Scenes may overlap (an overlay scene covers beats another scene also covers); they are marked "overlay".
- params.sync is a list of word-anchored milestones: {"name", "beat", "phrase" (optional), "edge": start|end, "fold" (optional)}.
  They resolve to times relative to the scene start: params.marks {name: t} and, for those with a fold,
  params.keys [[t, fold], ...] (starting at [0, params.start]). Scenes interpolate between keys.
- Manim scenes get params.run_time = last milestone time (or duration - hold when there are none) and
  params.hold = the still tail after it, so run_time + hold == the scene's duration.
"""
import argparse, json, re
from pathlib import Path

from renderers import canonical
CAMERA_TYPES = ("three-scene", "3d-comparison", "depth-parallax", "3d-cutaway", "stickman-25d")      # a camera move runs for the whole scene, so a long scene is not static
from renderers.data_motion import HOLD       # seconds a data-motion scene stays still after its animation ends
LONG = 8.0                                       # flag scenes longer than this with no visual change


def _norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def resolve_sync(scene, words):
    """-> (marks {name: seconds since scene start}, keys [[t, fold], ...])

    A milestone with a fold ARRIVES at that fold at its time. If it has "ramp_from" (same beat/phrase/edge form),
    the previous fold is held until that time and the climb happens between the two - so numbers are never
    on screen before they are spoken. Without ramp_from the climb starts at the previous milestone."""
    p, marks, keys = scene["params"], {}, []
    bw = {}
    for w in words["words"]:
        bw.setdefault(w["beat"], []).append(w)
    bts = {b["id"]: b for b in words["beats"]}

    def when(m):
        beat = m["beat"]
        if "phrase" in m:
            want = [_norm(x) for x in m["phrase"].split()]
            toks = [_norm(w["word"]) for w in bw[beat]]
            hit = next((i for i in range(len(toks) - len(want) + 1) if toks[i:i + len(want)] == want), None)
            if hit is None:
                raise SystemExit(f"{scene['id']}: phrase {m['phrase']!r} not found in {beat}: {toks}")
            first, last = bw[beat][hit], bw[beat][hit + len(want) - 1]
            t = first["start"] if m.get("edge", "end") == "start" else last["end"]
        else:
            t = bts[beat]["start"] if m.get("edge", "start") == "start" else bts[beat]["end"]
        return round(t - scene["start"], 3)

    arrivals = []
    for m in p.get("sync", []):
        t = when(m)
        marks[m["name"]] = t
        if "fold" in m:
            arrivals.append((t, m))
    prev_fold, prev_t = p.get("start", 0), 0.0
    keys = [[0.0, prev_fold]]
    for t, m in sorted(arrivals, key=lambda x: x[0]):
        if "ramp_from" in m:
            t_from = max(when(m["ramp_from"]), prev_t)
            if t_from > prev_t + 1e-6 and t_from < t:
                keys.append([t_from, prev_fold])
        keys.append([t, m["fold"]])
        prev_fold, prev_t = m["fold"], t
    return marks, (keys if len(keys) > 1 else [])


def build(pilot: Path):
    script = json.loads((pilot / "script.json").read_text(encoding="utf-8"))
    words = json.loads((pilot / "words.json").read_text(encoding="utf-8"))
    scenes = json.loads((pilot / "scenes.json").read_text(encoding="utf-8"))
    order = [b["id"] for b in script["beats"]]
    bt = {b["id"]: b for b in words["beats"]}
    total = words["duration"]
    problems = []

    covered = {b: [] for b in order}
    for s in scenes:
        for b in s["beats"]:
            if b not in covered: problems.append(f"{s['id']} references unknown beat {b}")
            else: covered[b].append(s["id"])
    for b, ids in covered.items():
        if not ids: problems.append(f"beat {b} has NO scene covering it")
        elif len(ids) > 1: problems.append(f"beat {b} is covered by several scenes: {', '.join(ids)}")

    def next_start(last_beat):
        i = order.index(last_beat)
        return bt[order[i + 1]]["start"] if i + 1 < len(order) else total

    seen = set()
    for s in scenes:
        first, last = s["beats"][0], s["beats"][-1]
        s["start"] = 0.0 if first == order[0] else bt[first]["start"]
        s["end"] = round(next_start(last), 3)
        s["start"] = round(s["start"], 3)
        s["duration"] = round(s["end"] - s["start"], 3)
        s["overlay"] = all(b in seen for b in s["beats"])
        seen.update(s["beats"])
        p = s["params"]
        for k in ("marks", "keys", "run_time", "hold"): p.pop(k, None)
        if p.get("sync"):
            p["marks"], keys = resolve_sync(s, words)
            if keys: p["keys"] = keys
            if any(m <= 0 for m in p["marks"].values()) and not keys:
                pass
            last = keys[-1][0] if keys else max(p["marks"].values())
            if keys:
                p["run_time"] = round(last, 3)
                p["hold"] = round(s["duration"] - last, 3)
            else:                                  # marks-only scene (DoublingBars): moves for the whole scene
                tail = words.get("tail", 0.0) if s["end"] >= total - 1e-6 else 0.0   # ...except the closing silence: the finished picture is held there
                p["run_time"] = round(s["duration"] - tail, 3); p["hold"] = round(tail, 3)
            if p["hold"] < 0: problems.append(f"{s['id']}: last milestone is after the scene ends")
        elif canonical(s["renderer"]) == "data-motion" and p.get("scene") in HOLD:
            p["hold"] = HOLD[p["scene"]]
            p["run_time"] = round(s["duration"] - p["hold"], 3)

        if s["duration"] > LONG:
            motion = None
            if canonical(s["renderer"]) == "data-motion":
                motion = p.get("run_time")
            if canonical(s["renderer"]) in CAMERA_TYPES:
                pass                                            # the camera moves for the whole scene (3D / parallax types)
            elif canonical(s["renderer"]) != "data-motion":
                problems.append(f"{s['id']} ({s['renderer']}) runs {s['duration']:.1f}s - cannot tell if it changes visually; check the render")
            elif motion is not None and motion < s["duration"] - LONG:
                problems.append(f"{s['id']} ({p.get('scene')}) runs {s['duration']:.1f}s but only ~{motion:.0f}s of it moves: "
                                f"{s['duration'] - motion:.1f}s static")
            elif motion is not None and s["duration"] - motion > LONG:
                problems.append(f"{s['id']} static tail {s['duration'] - motion:.1f}s")
    return script, words, scenes, problems


def table(script, words, scenes):
    bt = {b["id"]: b for b in words["beats"]}
    lines = ["BEATS", f"{'beat':5}{'start':>8}{'end':>8}{'len':>7}  text"]
    for b in script["beats"]:
        t = bt[b["id"]]
        lines.append(f"{b['id']:5}{t['start']:8.2f}{t['end']:8.2f}{t['end']-t['start']:7.2f}  {b['text'][:52]}")
    lines += ["", "SCENES", f"{'scene':6}{'renderer':11}{'beats':12}{'start':>8}{'end':>8}{'dur':>7}{'run_time':>10}{'hold':>6}"]
    for s in scenes:
        p = s["params"]
        lines.append(f"{s['id']:6}{s['renderer']:11}{','.join(s['beats']):12}{s['start']:8.2f}{s['end']:8.2f}{s['duration']:7.2f}"
                     f"{p.get('run_time', ''):>10}{p.get('hold', ''):>6}" + ("  (overlay)" if s["overlay"] else ""))
        if p.get("marks"):
            lines.append("      sync: " + "  ".join(f"{k}={v:.2f}" for k, v in p["marks"].items()))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pilot")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    pilot = Path(a.pilot)
    script, words, scenes, problems = build(pilot)
    print(table(script, words, scenes))
    print("\nFLAGS" if problems else "\nno flags")
    for p in problems: print(" -", p)
    if not a.dry_run:
        (pilot / "scenes.json").write_text(json.dumps(scenes, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nwrote {pilot / 'scenes.json'}")


if __name__ == "__main__":
    main()
