"""Improve-and-retry loop around pipeline.review.

    python -m pipeline.loop pilots/paper42 --video pilots/paper42/video_out/final/x.mp4   # round 1: measure + frames
    # read the frames, write round_1/judged.json (see skill shorts-review), then:
    python -m pipeline.loop pilots/paper42        # score it, apply up to 3 fixes, re-run only those stages, measure round 2
    ... repeat until it stops.

Stops when: no blockers or majors and score >= 85 ("ready for human review") | 4 rounds | no improvement | nothing left it
may change. It never says "approved": only a person can. It never touches a scene marked "approved": true in scenes.json,
anything locked in <pilot>/approved.json, or a change it would be reverting.
"""
import argparse, json, pathlib, shutil, subprocess, sys
from pipeline import review, progress
from pipeline.progress import say

MAX_ROUNDS, MAX_FIXES, TARGET = 4, 3, 85
FLOOR = 80                      # "perfect in all aspects": READY also needs EVERY judged score at or above this, not just a good average
TIMING_KEYS = {"marks", "keys", "run_time", "hold"}      # written by pipeline.timing; editing them would be overwritten
LOCK_OF = {"sfx_cue": "sfx", "sfx_add": "sfx", "music_arc": "music", "music_style": "music", "caption_style": "captions", "voice_speed": "voice"}
READY, OPEN = "ready for human review", "stopped with open issues - needs human review"


class Refused(Exception):
    pass


def read(path, default=None):
    path = pathlib.Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def write(path, data):
    pathlib.Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def locks(pilot):
    return set((read(pathlib.Path(pilot) / "approved.json", {}) or {}).get("locked", []))


def apply_fix(pilot, fix, state):
    """Apply one machine-readable fix. Returns (stages to re-run, description). Raises Refused with the reason."""
    p = pathlib.Path(pilot); op = fix.get("op")
    if op == "voice_speed":
        raise Refused("voice speed is suggest-only: it re-records the narration and re-times every scene")
    if LOCK_OF.get(op) in locks(p):
        raise Refused(f"{LOCK_OF[op]} was approved by the user (approved.json)")
    if op in ("scene_param", "rerender"):
        scenes = read(p / "scenes.json"); s = next((x for x in scenes if x["id"] == fix["scene"]), None)
        if s is None: raise Refused(f"no scene {fix['scene']}")
        if s.get("approved"): raise Refused(f"scene {s['id']} is marked approved")
        if op == "rerender":                                   # the scene's drawing code was edited by hand
            return [f"render:{s['id']}", "final"], f"re-render {s['id']}: {fix.get('note', 'scene code edited')}"
        key, new = fix["key"], fix["value"]
        if key in TIMING_KEYS: raise Refused(f"params.{key} is owned by pipeline.timing")
        old = s["params"].get(key)
        _not_a_revert(state, f"{s['id']}.params.{key}", old, new)
        s["params"][key] = new; write(p / "scenes.json", scenes)
        return [f"render:{s['id']}", "final"], f"{s['id']}.params.{key}: {old!r} -> {new!r}"
    if op == "sfx_cue":
        cues = read(p / "sfx_cues.json"); i = fix["index"]
        if not 0 <= i < len(cues): raise Refused(f"no sfx cue {i}")
        sid = cues[i]["at"].split(".")[0]
        if next((s for s in read(p / "scenes.json") if s["id"] == sid), {}).get("approved"):
            raise Refused(f"cue {i} belongs to approved scene {sid}")
        said = []
        for key, new in fix["set"].items():
            old = cues[i].get(key); _not_a_revert(state, f"cue{i}.{key}", old, new)
            cues[i][key] = new; said.append(f"cue {i} ({cues[i]['at']}).{key}: {old!r} -> {new!r}")
        write(p / "sfx_cues.json", cues)
        return ["sfx", "final"], "; ".join(said)
    if op == "sfx_add":
        from pipeline import sfx
        cues = read(p / "sfx_cues.json"); c = dict(fix["cue"]); scenes = read(p / "scenes.json")
        try: t = sfx.resolve(scenes, c["at"]) + c.get("dt", 0.0)
        except (KeyError, StopIteration, ValueError): raise Refused(f"'{c.get('at')}' is not a scene mark")
        if any(abs(t - (sfx.resolve(scenes, x["at"]) + x.get("dt", 0.0))) < 0.4 for x in cues if x.get("at")): raise Refused("a cue already sits within 0.4s of that moment")
        c["weight"] = min(float(c.get("weight", 0.35)), 0.5)
        cues.append(c); write(p / "sfx_cues.json", cues)
        return ["sfx", "final"], f"added sound effect at {c['at']} ({c.get('sound') or c.get('role')}, weight {c['weight']})"
    if op == "music_style":
        from pipeline import music
        if fix["style"] not in music.STYLES: raise Refused(f"unknown music style {fix['style']!r} (have: {', '.join(music.STYLES)})")
        if state["settings"].get("score") == "arc": raise Refused("this video uses the planned arc score")
        old = state["settings"].get("music_style", "pilot default"); _not_a_revert(state, "music_style", old, fix["style"])
        state["settings"]["music_style"] = fix["style"]; state["settings"]["music_seed"] = int(fix.get("seed", 2))
        return ["music_style", "final"], f"background music: {old} -> {fix['style']} (seed {state['settings']['music_seed']})"
    if op == "caption_style":
        old = state["settings"]["caption_style"]; new = fix["style"]
        if new == old: raise Refused(f"captions already use {new}")
        _not_a_revert(state, "caption_style", old, new); state["settings"]["caption_style"] = new
        return ["final"], f"caption style: {old} -> {new}"
    if op == "music_arc":
        if state["settings"].get("score") != "arc":
            raise Refused("this video uses the approved bed, not the planned arc score")
        script = read(p / "script.json"); arc = script.setdefault("music", {}).setdefault("arc", [])
        row = next((a for a in arc if a["beat"] == fix["beat"]), None)
        old = row["energy"] if row else None; _not_a_revert(state, f"arc.{fix['beat']}", old, fix["energy"])
        if row: row["energy"] = fix["energy"]
        else: arc.append({"beat": fix["beat"], "energy": fix["energy"]})
        write(p / "script.json", script)
        return ["music", "final"], f"music arc {fix['beat']}: {old} -> {fix['energy']}"
    raise Refused(f"unknown knob {op!r}")


def _not_a_revert(state, key, old, new):
    if old == new: raise Refused(f"{key} is already {new!r}")
    history = state.setdefault("history", {}).setdefault(key, [old])
    if new in history: raise Refused(f"{key}={new!r} was already tried; not flipping back")
    history.append(new)


def stop_reason(rounds, max_rounds=MAX_ROUNDS):
    """rounds: [{score, blockers, majors}] so far. Returns (status, why) or None to continue."""
    r = rounds[-1]
    low = r.get("floor") is not None and r["floor"] < FLOOR
    if r["blockers"] == 0 and r["majors"] == 0 and r["score"] >= TARGET and not low:
        return READY, f"no blockers or majors, score {r['score']} >= {TARGET}, lowest single score {r.get('floor')} >= {FLOOR}"
    if low and len(rounds) >= max_rounds: return OPEN, f"{max_rounds} rounds reached and one score is still below {FLOOR} ({r.get('worst')}: {r['floor']})"
    if len(rounds) >= max_rounds:
        return OPEN, f"{max_rounds} rounds reached"
    if len(rounds) > 1:
        q = rounds[-2]
        if r["score"] <= q["score"] and (r["blockers"], r["majors"]) >= (q["blockers"], q["majors"]):
            return OPEN, "the last round gave no improvement"
    return None


def pick_fixes(pilot, issues, state):
    """Apply at most MAX_FIXES fixes, worst issues first. -> (stages, applied, refused)."""
    stages, applied, refused, seen = [], [], [], set()
    for i in issues:
        fix = i.get("fix")
        if len(applied) >= MAX_FIXES or not fix or i["severity"] == "minor" and applied: continue
        key = json.dumps(fix, sort_keys=True)
        if key in seen: continue
        seen.add(key)
        try:
            st, said = apply_fix(pilot, fix, state)
        except Refused as e:
            refused.append(f"{i['what']} -> not changed: {e}"); continue
        applied.append({"issue": i["what"], "change": said, "source": i["source"]})
        stages += [s for s in st if s not in stages]
    return stages, applied, refused


def sh(*cmd):
    say("  running: python -m " + " ".join(cmd))
    subprocess.run([sys.executable, "-W", "ignore", "-m", *cmd], check=True)
    say("  done: " + cmd[0])


def run_stages(pilot, stages, state, out):
    """Re-run only what the fixes touched. 'final' always last."""
    p = pathlib.Path(pilot); s = state["settings"]; aud = p / "video_out" / "audio"
    ids = [st.split(":")[1] for st in stages if st.startswith("render:")]
    if ids:
        from pipeline import parallel
        parallel.render_scenes(p, [x for x in read(p / "scenes.json") if x["id"] in ids], s["fps"], s["look"])
    if "sfx" in stages: sh("pipeline.sfx", str(p))
    if "music_style" in stages:
        dur = read(p / "words.json")["duration"]
        sh("pipeline.music", str(aud / "music.wav"), "--duration", f"{dur + 0.05:.2f}", "--mood", s["music_style"], "--seed", str(s.get("music_seed", 2)))
        sh("pipeline.bed", str(aud / "music.wav"), str(aud / "bed.wav"), "--dur", f"{dur + 0.05:.2f}")
    if "music" in stages:
        dur = read(p / "words.json")["duration"]
        sh("pipeline.music_plan", str(p)); sh("pipeline.music_arc", str(p))
        sh("pipeline.bed", str(aud / "music.wav"), str(aud / "bed.wav"), "--dur", f"{dur + 0.05:.2f}")
    bed = aud / "bed.wav"
    name = f"review_{out.parent.name}.mp4"
    sh("pipeline.final", str(p), "--fps", str(s["fps"]), "--name", name, "--caption-style", s["caption_style"],
       *(["--music", str(bed)] if bed.exists() else []))
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(p / "video_out" / "final" / name, out)


def log(pilot, text):
    f = pathlib.Path(pilot) / "video_out" / "review" / "log.md"; f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists(): f.write_text("# Review change log\n", encoding="utf-8")
    with f.open("a", encoding="utf-8") as h: h.write(text + "\n")


def table(state):
    lines = ["| round | score | blocker/major/minor | changes made after it |", "|---|---|---|---|"]
    for r in state["rounds"]:
        lines.append(f"| {r['round']} | {r['score']} | {r['blockers']}/{r['majors']}/{r['minors']} | {'; '.join(r.get('changes', [])) or 'none'} |")
    return "\n".join(lines)


def step(pilot, video=None, fps=60, look="enhanced", caption_style="bold", gemini=False, max_rounds=MAX_ROUNDS):
    p = pathlib.Path(pilot); rv = p / "video_out" / "review"; sf = rv / "state.json"
    progress.to_file(p / "video_out" / "progress.log")
    state = read(sf)
    if state is None:
        if not video: raise SystemExit("first run: pass --video <rendered mp4>")
        rv.mkdir(parents=True, exist_ok=True)
        score = "arc" if (p / "video_out" / "audio" / "music_plan.json").exists() else "bed"
        state = {"settings": {"fps": fps, "look": look, "caption_style": caption_style, "score": score}, "max_rounds": max_rounds, "rounds": [], "current": 1, "done": None}
        review.measure(p, video, 1, caption_style, state["settings"]); write(sf, state)
        log(p, f"\n## Round 1\nBaseline: {video}")
        print(f"AWAITING FRAME REVIEW: read round_1 frames, write {review.round_dir(p, 1) / 'judged.json'}, then run again."); return state
    if state["done"]:
        print(f"Loop already finished: {state['done']}\n{table(state)}"); return state
    n = state["current"]; rdir = review.round_dir(p, n)
    if not (rdir / "judged.json").exists():
        print(f"AWAITING FRAME REVIEW: {rdir / 'judged.json'} is missing."); return state
    say(f"=== loop: scoring round {n} (measured issues + your frame review) ===")
    r = review.merge(p, n)
    if gemini:
        from pipeline import gemini_review
        gemini_review.add_to_review(rdir)
    try: sc = {k: v for k, v in json.loads((rdir / "judged.json").read_text(encoding="utf-8")).get("scores", {}).items() if isinstance(v, (int, float))}
    except (OSError, ValueError): sc = {}
    worst = min(sc, key=sc.get) if sc else None
    row = {"round": n, "score": r["score"], "blockers": r["counts"]["blocker"], "majors": r["counts"]["major"],
           "minors": r["counts"]["minor"], "changes": [], "floor": sc[worst] if worst else None, "worst": worst}
    state["rounds"].append(row)
    log(p, f"Score {row['score']}, {row['blockers']} blocker / {row['majors']} major / {row['minors']} minor.")
    say(f"round {n}: score {row['score']}, {row['blockers']} blocker / {row['majors']} major / {row['minors']} minor (round {n} of at most {state.get('max_rounds', MAX_ROUNDS)})")
    stop = stop_reason(state["rounds"], state.get("max_rounds", MAX_ROUNDS))
    if not stop:
        say("choosing up to 3 fixes (approved scenes and locked sound are skipped)")
        stages, applied, refused = pick_fixes(p, r["issues"], state)
        for a in applied: say(f"  APPLIED: {a['change']}")
        for x in refused: say(f"  SKIPPED: {x}")
        say("re-running only: " + (", ".join(stages) or "nothing"))
        for a in applied: log(p, f"- changed ({a['source']}): {a['change']}  — for: {a['issue']}")
        for x in refused: log(p, f"- {x}")
        row["refused"] = refused
        if not applied:
            stop = (OPEN, "nothing left that the loop is allowed or able to change")
        else:
            row["changes"] = [a["change"] for a in applied]; write(sf, state)
            out = review.round_dir(p, n + 1) / "final.mp4"
            run_stages(p, stages, state, out)
            state["current"] = n + 1
            log(p, f"\n## Round {n + 1}\nRe-ran: {', '.join(stages)}")
            review.measure(p, out, n + 1, state["settings"]["caption_style"], state["settings"])
            write(sf, state)
            print(f"AWAITING FRAME REVIEW: round_{n + 1}."); return state
    state["done"] = f"{stop[0]} ({stop[1]})"
    best = max(state["rounds"], key=lambda x: (-x["blockers"], x["score"]))
    state["best_round"] = best["round"]
    write(sf, state)
    log(p, f"\n## Result: {state['done']}\nBest round: {best['round']} ({review.round_dir(p, best['round']) / 'final.mp4'})\n\n{table(state)}\n\n"
           "Human gate (only a person can answer):\n" + "\n".join(f"- [ ] {q}" for q in review.HUMAN_GATE))
    print(f"{state['done']}\n{table(state)}\nBest round: {best['round']}")
    return state


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); ap.add_argument("--video"); ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--look", default="enhanced", choices=["classic", "enhanced"])
    ap.add_argument("--caption-style", default="bold", choices=["bold", "pill", "editorial"])
    ap.add_argument("--max-rounds", type=int, default=MAX_ROUNDS, help="most review rounds before it stops (first run only; default 4)")
    ap.add_argument("--gemini", action="store_true", help="second opinion from Gemini: SENDS THE VIDEO TO GOOGLE; needs GEMINI_API_KEY")
    a = ap.parse_args()
    step(a.pilot, a.video, a.fps, a.look, a.caption_style, a.gemini, a.max_rounds)

if __name__ == "__main__":
    main()
