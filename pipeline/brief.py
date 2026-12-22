"""topics/<id>/brief.json in two stages (RESTRUCTURE.md section 2). The rules are enforced here, not left to memory.

    python -m pipeline.brief init   topics/<id> --category C --hook-type T                   # stage 1 (skill shorts-brief)
    python -m pipeline.brief select topics/<id> --visual-type V --look L --runner-up R \\
        --rationale "why, from the beats' visual_need" [--accent-type A] [--chosen-by claude|user]   # stage 2 (skill shorts-visual-select)
    python -m pipeline.brief check  topics/<id>
    python -m pipeline.brief duration topics/<id>     # duration_s = the MEASURED length in words.json (the pipeline calls this after the voice)

Length follows the concept, so nobody types a target: duration_s appears only once a voice has been measured.

select refuses a visual type that is not in `python -m pipeline.state allowed-types` (status ready AND not blocked by the
rotation rule), a look used in the last 2 videos, a script whose beats lack a valid visual_need, and a missing rationale.
Both stages are also recorded in state.sqlite so the next video's rotation sees them.
"""
import argparse, json, pathlib, sys

from pipeline import state

HOOK_TYPES = ("number-shock", "what-if", "myth-bust", "comparison", "countdown", "paradox")
VISUAL_NEEDS = ("quantity-growth", "true-scale-comparison", "inner-structure", "process-over-time", "emergent-behaviour",
                "ranking-or-geography", "hypothetical-with-characters", "concept-metaphor", "history-place-time",
                "code-or-network", "text-led")
HOOK_MEMORY = 5          # a hook type used in the last 5 videos is not offered again


class BriefError(Exception):
    pass


def _path(topic):
    return pathlib.Path(topic) / "brief.json"


def load(topic):
    p = _path(topic)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _save(topic, d):
    _path(topic).write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def init(topic, category, hook_type):
    topic = pathlib.Path(topic); tid = topic.name
    if not category.strip(): raise BriefError("category is empty")
    if hook_type not in HOOK_TYPES: raise BriefError(f"hook_type must be one of {HOOK_TYPES}")
    used = [r["hook_type"] for r in state.recent(HOOK_MEMORY) if r["hook_type"] and r["topic_id"] != tid]
    if hook_type in used: raise BriefError(f"hook_type '{hook_type}' was used in the last {HOOK_MEMORY} videos; pick one of {[h for h in HOOK_TYPES if h not in used]}")
    topic.mkdir(parents=True, exist_ok=True)
    d = {**load(topic), "topic_id": tid, "category": category.strip(), "hook_type": hook_type}
    _save(topic, d); state.set_brief(tid, category=d["category"], hook_type=hook_type)
    return d


def record_duration(topic):
    """Write duration_s from the voice that was actually produced. -> seconds, or None if the topic has no brief.json or no words.json."""
    w = pathlib.Path(topic) / "words.json"
    if not (_path(topic).exists() and w.exists()): return None
    seconds = round(float(json.loads(w.read_text(encoding="utf-8"))["duration"]), 2)
    _save(topic, {**load(topic), "duration_s": seconds})
    return seconds


def _check_script(topic):
    sp = pathlib.Path(topic) / "script.json"
    if not sp.exists(): raise BriefError("script.json does not exist yet: the visual type is chosen AFTER the script")
    beats = json.loads(sp.read_text(encoding="utf-8")).get("beats", [])
    bad = [b.get("id") for b in beats if b.get("visual_need") not in VISUAL_NEEDS]
    if bad: raise BriefError(f"beats {bad} have no valid visual_need (one of {VISUAL_NEEDS})")
    return beats


def select(topic, visual_type, look, rationale, runner_up, accent_type=None, chosen_by="claude"):
    topic = pathlib.Path(topic); tid = topic.name
    d = load(topic)
    if not d.get("hook_type"): raise BriefError("stage 1 missing: run `pipeline.brief init` (skill shorts-brief) first")
    _check_script(topic)
    ok, blocked, blocked_looks = state.allowed_types(exclude=tid)
    if visual_type not in ok:
        raise BriefError(f"visual_type '{visual_type}' is not allowed. allowed: {ok or '(none)'}; blocked by rotation: {blocked}; "
                         f"anything else is not status 'ready' in docs/visual-types.md")
    if look in blocked_looks: raise BriefError(f"look '{look}' was used in the last {state.LAST_LOOKS} videos {blocked_looks}")
    if not look.strip(): raise BriefError("look is empty")
    if accent_type and (accent_type == visual_type or accent_type not in state.ready_types()):
        raise BriefError("accent_type must be a ready type different from visual_type")
    if len(rationale.split()) < 8: raise BriefError("visual_rationale: at least 8 words, from the beats' visual_need")
    if not runner_up or runner_up == visual_type: raise BriefError("runner_up must be a different visual type")
    if chosen_by not in ("claude", "user"): raise BriefError("chosen_by must be claude or user")
    d.update(visual_type=visual_type, accent_type=accent_type, look=look, visual_rationale=rationale, runner_up=runner_up,
             chosen_by=chosen_by, rotation_blocked=blocked)
    _save(topic, d); state.set_brief(tid, visual_type=visual_type, accent_type=accent_type, look=look)
    return d


def check(topic):
    """The stored choice must be complete AND still legal: a ready type the rotation rule allowed, a real rationale."""
    d = load(topic)
    need = ("topic_id", "category", "hook_type", "visual_type", "look", "visual_rationale", "runner_up", "chosen_by")
    missing = [k for k in need if not d.get(k)]
    if missing: raise BriefError(f"brief.json incomplete, missing: {missing}")
    ready = state.ready_types(); tid = pathlib.Path(topic).name
    ok, blocked, _ = state.allowed_types(as_of=tid)                     # rotation against the videos made before this one
    allow = d.get("allow_experimental")                                 # the user's explicit "allow experimental" for this video: {"type", "by", "date"}
    allowed_exp = isinstance(allow, dict) and allow.get("type") == d["visual_type"] and allow.get("by") == "user"
    if d["visual_type"] not in ready and not allowed_exp:
        raise BriefError(f"visual_type '{d['visual_type']}' is not allowed: it is not status 'ready' in docs/visual-types.md (an experimental type needs the user's explicit allow_experimental in brief.json)")
    if d["visual_type"] not in ok and not (allowed_exp and d["visual_type"] not in blocked): raise BriefError(f"visual_type '{d['visual_type']}' is not allowed: blocked by rotation {blocked}")
    a = d.get("accent_type")
    if a and (a == d["visual_type"] or a not in ready): raise BriefError("accent_type must be a ready type different from visual_type")
    if len(d["visual_rationale"].split()) < 8: raise BriefError("visual_rationale: at least 8 words, from the beats' visual_need")
    return d


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("init"); a.add_argument("topic"); a.add_argument("--category", required=True); a.add_argument("--hook-type", required=True)
    b = sub.add_parser("select"); b.add_argument("topic"); b.add_argument("--visual-type", required=True); b.add_argument("--look", required=True)
    b.add_argument("--rationale", required=True); b.add_argument("--runner-up", required=True); b.add_argument("--accent-type"); b.add_argument("--chosen-by", default="claude")
    c = sub.add_parser("check"); c.add_argument("topic")
    e = sub.add_parser("duration"); e.add_argument("topic")
    n = ap.parse_args(argv)
    try:
        if n.cmd == "init": d = init(n.topic, n.category, n.hook_type)
        elif n.cmd == "duration":
            if record_duration(n.topic) is None: raise BriefError("needs both brief.json and words.json")
            d = load(n.topic)
        elif n.cmd == "select": d = select(n.topic, n.visual_type, n.look, n.rationale, n.runner_up, n.accent_type, n.chosen_by)
        else: d = check(n.topic)
    except BriefError as e:
        print(f"BRIEF REFUSED: {e}", file=sys.stderr); return 1
    print(json.dumps(d, indent=1, ensure_ascii=False)); return 0


if __name__ == "__main__":
    sys.exit(main())
