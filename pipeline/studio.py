"""Pick the idea, get the video. One command; Claude is the only brain. Two ways to reach Claude, chosen automatically:

  cli          you run it in your own terminal: arrow-key menus, and Claude is run headless (`claude -p`, your own login).
  claude-code  it runs inside a Claude Code session (env CLAUDECODE): Python never starts a second Claude. It does the mechanical
               steps, writes each thinking step as a task file topics/<id>/handoff/<stage>.md, and exits with code 10; the Claude Code
               session does that task and runs --resume. Same validators in both. Force one with --mode cli|claude-code.

    python -m pipeline.studio                       # cli: menus category -> 10 ideas -> iterations -> generation
    python -m pipeline.studio --resume <id>         # continue a video that stopped part-way (both modes)
    python -m pipeline.studio --category 2 --idea 4 --iterations 5     # skip the menus
    python -m pipeline.studio --plan-only           # menus and idea files only, no generation (no render cost)
    python -m pipeline.studio --history             # claude-code: what we already made
    python -m pipeline.studio --save-ideas F.json --category NAME      # claude-code: validate + number the ideas Claude wrote
    python -m pipeline.studio --pick 4 --iterations 5                  # claude-code: start idea 4 from .studio/ideas.json

Flow: categories (Claude: trends + what we already made) -> 10 ideas -> iterations -> research -> script -> visual_select
(the visual type, from `pipeline.state allowed-types`, written to brief.json) -> voice -> scenes (only that type's renderer,
plus at most one accent) -> sound -> render+mix -> review loop (Claude scores the frames) -> metadata + thumbnail -> private-ready candidate.
Never uploads. Ends at "ready for human review", not "approved". Everything is logged live and to <pilot>/video_out/progress.log.
"Iterations" = improvement passes of the review loop (review -> fix -> re-check); the loop may stop earlier when the video passes.
"""
import argparse, json, os, pathlib, re, shutil, subprocess, sys, time

from renderers import canonical as canonical_renderer
from pipeline import brief as brief_mod, catalog, claude_cli, loop, music, progress, review, state, streamers, tui, voice
from pipeline.claude_cli import ClaudeError, READ_ONLY, WRITE
from pipeline.progress import say

ROOT = pathlib.Path(__file__).resolve().parent.parent
ITERATIONS = (1, 5, 10, 15)
STAGES = ("research", "script", "visual_select", "voice", "scenes", "stills", "sound", "render", "review", "publish_kit")
LIGHT_MODEL = os.environ.get("STUDIO_LIGHT_MODEL", "sonnet")     # categories, ideas and metadata do not need the strongest model (set STUDIO_LIGHT_MODEL=default to skip)
CACHE_DAYS = 7                                                   # categories are cached this long: no web research on every run
GEMS = 5                                                       # of the 10 ideas, this many are "unknown gems" (the rest trending); override with {"gems": N} in .studio/prefs.json
PRIMARY_SHARE = 0.6        # with an accent type, the primary visual type still covers at least this share of the runtime
MAX_NARRATION_S = 170                                            # YouTube Shorts can be up to 3 minutes; this leaves room for the closing silence
HANDOFF_EXIT = 10                                                # claude-code mode: "a thinking step is waiting for the Claude Code session"

RULES = ("Project rules (CLAUDE.md applies): original visuals from code only, no third-party clips/characters/logos; every number comes from the "
         "topic's facts.py with a source; no health, legal, finance or political advice; upload is never part of this task.")

CATEGORY_SCHEMA = {"type": "object", "required": ["categories"], "properties": {"categories": {"type": "array", "minItems": 5, "maxItems": 8, "items": {
    "type": "object", "required": ["name", "description", "why_now", "made_so_far", "risk"], "properties": {
        "name": {"type": "string"}, "description": {"type": "string"}, "why_now": {"type": "string"},
        "made_so_far": {"type": "integer"}, "risk": {"type": "string"}}}}}}
IDEA_SCHEMA = {"type": "object", "required": ["ideas"], "properties": {"ideas": {"type": "array", "minItems": 10, "maxItems": 10, "items": {
    "type": "object", "required": ["kind", "title", "hook", "key_number", "why_viral", "trend_evidence", "novelty_evidence", "visual_plan", "difficulty", "runtime_s", "runtime_why"], "properties": {
        "kind": {"type": "string", "enum": ["trending", "gem"]},
        "title": {"type": "string"}, "hook": {"type": "string"}, "key_number": {"type": "string"}, "why_viral": {"type": "string"},
        "trend_evidence": {"type": "string"}, "novelty_evidence": {"type": "string"}, "visual_plan": {"type": "string"},
        "streamer": {"type": "string"}, "incident_date": {"type": "string"}, "sources": {"type": "array", "items": {"type": "string"}},
        "difficulty": {"type": "string", "enum": ["easy", "medium", "hard"]}, "runtime_s": {"type": "integer", "minimum": 20, "maximum": 180}, "runtime_why": {"type": "string"}}}}}}
JUDGE_SCHEMA = {"type": "object", "required": ["done"], "properties": {"done": {"type": "boolean"}}}


class StageError(Exception):
    pass


# ------------------------------------------------------------------ menus

def choose(title, options, input_fn=input, preset=None):
    """options: list of printable blocks (first line = the label, the rest = details). -> index (0-based), or None to quit.
    'r' re-rolls (returns -1). In a real terminal this is the arrow-key menu; with a preset or an input_fn it is the numbered prompt."""
    if preset is None and input_fn is input and tui.interactive():
        items = [(o.splitlines()[0].strip(), "\n".join(l.strip() for l in o.splitlines()[1:])) for o in options]
        return tui.select(title, items)
    print(f"\n{title}\n" + "-" * len(title))
    for i, block in enumerate(options, 1): print(f"{i:>2}. {block}")
    while True:
        if preset is not None:
            n = preset; preset = None
        else:
            raw = input_fn(f"\nType a number 1-{len(options)} (r = new list, q = quit): ").strip().lower()
            if raw == "q": return None
            if raw == "r": return -1
            n = int(raw) if raw.isdigit() else 0
        if 1 <= n <= len(options): return n - 1
        print("  not a valid choice")


def past_block(done):
    if not done: return "Nothing made yet."
    return "\n".join(f"  - [{v['category']}] {v['title']} ({v['status']})" for v in done)


def cached_categories(done, days=CACHE_DAYS, root=ROOT):
    """Categories found in the last `days` days (no web research needed), with their made-so-far counts refreshed from the catalog."""
    f = root / ".studio" / "categories.json"
    try: c = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError): return None
    if time.time() - c.get("saved", 0) > days * 86400: return None
    for cat in c["categories"]: cat["made_so_far"] = sum(1 for v in done if v["category"] == cat["name"])
    return with_pinned(c["categories"], done, root)


def with_pinned(cats, done=(), root=ROOT):
    """Categories the user asked to keep (docs/categories_pinned.json) are added after the researched ones, unless already there."""
    try: pinned = json.loads((root / "docs" / "categories_pinned.json").read_text(encoding="utf-8"))["categories"]
    except (OSError, ValueError, KeyError): return list(cats)
    have = {c.get("name") for c in cats}
    return list(cats) + [{**p, "made_so_far": sum(1 for v in done if v.get("category") == p["name"])} for p in pinned if p["name"] not in have]


def with_streamers(cats, done=()):
    """The streamer-incident category is permanent (a fixed format with its own rules), added after Claude's trend-based list."""
    if any(streamers.is_streamer_category(c.get("name")) for c in cats): return cats
    return list(cats) + [streamers.category_entry(sum(1 for v in done if streamers.is_streamer_category(v.get("category"))))]


def save_categories(cats, root=ROOT):
    cats = with_pinned(with_streamers(cats), root=root)
    (root / ".studio").mkdir(exist_ok=True)
    (root / ".studio" / "categories.json").write_text(json.dumps({"saved": time.time(), "categories": cats}, indent=1, ensure_ascii=False), encoding="utf-8")


def get_categories(done, ask=claude_cli.ask):
    prompt = (f"{RULES}\n\nYou are the research brain for a faceless educational YouTube Shorts channel (9:16, as long as the explanation needs, original code-made animation, "
              f"synthetic narration). Use WebSearch to see what educational short-form topics are trending right now, and read docs/strategy.md.\n\n"
              f"Videos we have already made:\n{past_block(done)}\n\nPropose 6-8 video CATEGORIES to choose from. For each: a short name, what kinds of videos it "
              f"covers, why_now (concrete trend evidence from your search, with the source name), made_so_far (how many of the videos above belong to it; 0 for new ones), "
              f"and risk (copyright/monetization/policy risk and whether code animation suits it). Include categories we have not tried. "
              f"Reply only with the structured answer.")
    r = ask(prompt, tools=READ_ONLY, schema=CATEGORY_SCHEMA, label="categories", timeout=900, model=model_arg())
    return r["data"]["categories"], r["cost"]


def gem_count():
    try: return max(0, min(10, int(json.loads((ROOT / ".studio" / "prefs.json").read_text(encoding="utf-8")).get("gems", GEMS))))
    except (OSError, ValueError, TypeError): return GEMS


STREAMER_FIELDS = ("Every idea needs: kind ('trending'), title (max 60 chars), hook (the first spoken sentence), key_number (the one checkable number in the story and its source), why_viral, trend_evidence (what makes it "
                   "talked about, with a source), novelty_evidence ('n/a'), visual_plan (the original-character scenes, shot by shot in one sentence), difficulty, streamer, incident_date, sources (a list of at least two URLs), "
                   "runtime_s (how many seconds the story needs; whatever the story needs, at most 180) and runtime_why. Do not repeat anything already made.")


def ideas_brief(category=None):
    """The instructions for the idea list, shared by the cli path and the claude-code handoff: two sections, trending and unknown gems, each with the runtime it needs."""
    if category is not None and streamers.is_streamer_category(category):
        b = streamers.brief()
        if b is None: raise StageError("the streamer list is empty: put the streamers you choose in docs/streamers.json (at most 12), then try again")
        return b + " " + STREAMER_FIELDS
    g = gem_count(); t = 10 - g
    return (f"Give EXACTLY 10 different video ideas for a faceless channel, in TWO sections.\n"
            f"SECTION 1, kind 'trending' ({t} ideas): use WebSearch to find what is trending and performing in this niche right now (recent popular educational Shorts, search interest, seasonal hooks); "
            f"trend_evidence = what you found, with a source name or URL; novelty_evidence = 'n/a'.\n"
            f"SECTION 2, kind 'gem' ({g} ideas): UNKNOWN GEMS, a different taste for our viewers. Topics that are NOT popular: obscure, surprising, little-covered things that are still real, checkable and visual "
            f"(an odd record, a forgotten experiment, a strange unit or scale, a counter-intuitive mechanism, a place, an animal, a number nobody quotes). Rules: (a) prove it is under-covered: WebSearch the topic and its key number and "
            f"say what exists in novelty_evidence (e.g. 'top results are 2 text articles and 1 long lecture; no Short found'); if good popular Shorts already exist it is NOT a gem; (b) it still needs ONE checkable number with a "
            f"primary or institutional source, and must be explainable honestly (no myths, no unverifiable claims, nothing a single blog asserts); (c) unique does not mean random: it must hold a first-time viewer for the whole video; "
            f"(d) trend_evidence = why a curious viewer would care now (or 'evergreen').\n"
            f"Every idea needs: kind, title (max 60 chars), hook (the first spoken sentence), key_number (the one surprising checkable number and its source), why_viral (the specific reason a viewer stays and shares), "
            f"trend_evidence, novelty_evidence, visual_plan (what the code-drawn animation shows), difficulty (easy/medium/hard for code animation), runtime_s (how many seconds THIS concept needs to be explained completely and "
            f"perfectly, 20-180: count the steps a first-time viewer must understand, one idea per beat, do not pad or squeeze) and runtime_why (those steps in one sentence). "
            f"Do not repeat or lightly rename anything already made. Prefer one clear number the viewer can check.")


def get_ideas(category, done, ask=claude_cli.ask):
    prompt = (f"{RULES}\n\nCategory chosen: {category['name']} - {category['description']}\n\nWe have already made:\n{past_block(done)}\n\n"
              + ideas_brief(category["name"]) + " Reply only with the structured answer.")
    r = ask(prompt, tools=READ_ONLY, schema=IDEA_SCHEMA, label="ideas", timeout=1200, model=model_arg())
    ideas = r["data"]["ideas"]
    clean = []
    for i in ideas:
        dup = catalog.too_similar(i["title"], done)
        if dup: say(f"  dropped idea '{i['title']}': too close to '{dup}'")
        else: clean.append(i)
    return clean, r["cost"]


def cached_ideas(category, done, days=CACHE_DAYS, root=ROOT):
    """The last idea list for this category, if recent, minus anything made since. Closing the menu must not cost a second research run."""
    try: c = json.loads((root / ".studio" / "ideas.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): return None
    if c.get("category") != category or time.time() - c.get("saved", 0) > days * 86400: return None
    return [i for i in c.get("ideas", []) if not catalog.too_similar(i["title"], done)] or None


def keep_ideas(category, ideas, root=ROOT):
    (root / ".studio").mkdir(exist_ok=True)
    (root / ".studio" / "ideas.json").write_text(json.dumps({"saved": time.time(), "category": category, "ideas": ideas}, indent=1, ensure_ascii=False), encoding="utf-8")


def model_arg():
    return None if LIGHT_MODEL in ("", "default") else LIGHT_MODEL


def show_categories(cats):
    return [f"{c['name']}  (made so far: {c['made_so_far']})\n      {c['description']}\n      trend: {c['why_now']}\n      risk: {c['risk']}" for c in cats]


def show_ideas(ideas):
    tag = lambda i: ("GEM" if i.get("kind") == "gem" else "TREND")
    return [f"{tag(i)} | {i['title']}   [{i['difficulty']}, about {i.get('runtime_s', '?')}s]\n      hook: {i['hook']}\n      number: {i['key_number']}\n      viral: {i['why_viral']}\n      "
            + (f"why unknown: {i.get('novelty_evidence', '')}" if i.get("kind") == "gem" else f"trend: {i['trend_evidence']}") + f"\n      needs about {i.get('runtime_s', '?')}s because: {i.get('runtime_why', '')}" for i in ideas]


# ------------------------------------------------------------------ helpers for stages

def run_cmd(cmd, label):
    """Run a pipeline step, echoing its output line by line. -> (returncode, last 60 lines)."""
    say(f"START {label}")
    t0 = time.time(); tail = []
    p = subprocess.Popen(cmd, cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    for line in p.stdout:
        line = line.rstrip()
        if line: tail.append(line); tail = tail[-60:]; say("    " + line[:160])
    p.wait()
    say(f"{'DONE ' if p.returncode == 0 else 'FAILED'} {label} in {int(time.time() - t0)}s")
    return p.returncode, "\n".join(tail)


def py(*args): return [sys.executable, "-W", "ignore", "-m", *args]


def read_json(path, what):
    try: return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except OSError: raise StageError(f"{what} was not written ({path})")
    except ValueError as e: raise StageError(f"{what} is not valid JSON: {e}")


def fact_keys(pilot):
    r = subprocess.run([sys.executable, "-c", "import json, facts; print(json.dumps(sorted(facts.facts())))"], cwd=str(pilot), capture_output=True, text=True)
    if r.returncode: raise StageError(f"facts.py does not run: {r.stderr.strip()[-300:]}")
    return set(json.loads(r.stdout.strip().splitlines()[-1]))


# ------------------------------------------------------------------ validators

def check_research(pilot, pid):
    keys = fact_keys(pilot)
    src = (pilot / "facts.py").read_text(encoding="utf-8")
    if len(re.findall(r"https?://|\b[a-z0-9-]+\.(?:com|org|gov|edu|net|io|int|ac\.uk)\b", src)) < 2:
        raise StageError("facts.py needs a source (URL or site name) beside each number; found fewer than 2")
    if not keys: raise StageError("facts() returned no facts")
    if not (pilot / "research.json").exists(): raise StageError("research.json missing")


def used_music_styles(root=ROOT):
    out = []
    for f in sorted((root / "topics").glob("*/video_out/audio/music.json"), key=lambda p: p.stat().st_mtime):
        k = catalog.read(f); out.append(k.get("style") or k.get("mood"))
    return [x for x in out if x]


def last_narrator(topics, pid):
    """Kokoro voice of the most recently voiced OTHER topic, or None: two videos in a row never share a narrator."""
    for w in sorted(pathlib.Path(topics).glob("*/words.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        if w.parent.name == pid: continue
        k = catalog.read(w) or {}
        return k.get("speaker") if k.get("engine") == "kokoro" else None
    return None


def check_script(pilot, pid):
    s = read_json(pilot / "script.json", "script.json")
    beats = s.get("beats") or []
    if len(beats) < 3: raise StageError(f"script has {len(beats)} beats: it needs at least a hook, an explanation and a payoff (one idea per beat, as many as the concept needs)")
    n = len(" ".join(b["text"] for b in beats).replace("-", " ").split())
    if n / 155 * 60 > MAX_NARRATION_S: raise StageError(f"script is about {n / 155 * 60:.0f}s spoken: a Short can be at most 3 minutes")
    rt = s.get("runtime") or {}
    if not (isinstance(rt.get("seconds"), int) and 0 < rt["seconds"] <= 180): raise StageError("runtime.seconds must be a whole number of at most 180: how long this concept needs (the platform limit is 3 minutes)")
    if len((rt.get("why") or "").split()) < 5: raise StageError("runtime.why: the steps a first-time viewer must understand, which is why the concept needs that long")
    spoken = n / 2.5
    if abs(spoken - rt["seconds"]) > 0.2 * rt["seconds"]: raise StageError(f"the script is about {spoken:.0f}s spoken but runtime.seconds is {rt['seconds']}: change the plan or the script until they agree within 20% (never speed the voice to fit)")
    keys = fact_keys(pilot)
    bad = sorted({c for b in beats for c in b.get("claims", [])} - keys)
    if bad: raise StageError(f"claims {bad} are not keys of facts()")
    if s.get("topic_id") != pid: raise StageError(f"topic_id must be '{pid}'")
    tone = (s.get("voice") or {}).get("tone")
    if tone is not None and tone not in voice.PROFILES: raise StageError(f"voice.tone '{tone}' is not one of {sorted(voice.PROFILES)}")
    for b in beats:
        if b.get("voice_name") and b["voice_name"] not in voice.KOKORO_VOICES: raise StageError(f"beat {b.get('id')}: voice_name '{b['voice_name']}' is not one of {sorted(voice.KOKORO_VOICES)}")
    if (catalog.read(pilot / "idea.json") or {}).get("streamer"):
        bad = streamers.script_problems(s)
        if bad: raise StageError("streamer video guardrails: " + "; ".join(bad))
    sv = s.get("voice") or {}
    if sv.get("engine") not in voice.ENGINES: raise StageError(f"voice.engine must be one of {list(voice.ENGINES)} (kokoro is the default for new videos); choose the narrator from the content")
    if sv["engine"] == "kokoro":
        if sv.get("name") not in voice.KOKORO_VOICES: raise StageError(f"voice.name must be one of {sorted(voice.KOKORO_VOICES)}")
        if sv["name"] == last_narrator(pilot.parent, pid): raise StageError(f"voice.name '{sv['name']}' narrated the last video: choose a different narrator")
        if len((sv.get("why") or "").split()) < 5: raise StageError("voice.why: one sentence on why this narrator fits THIS topic and script (mood, subject, hook)")
    emos = [b.get("emotion") for b in beats]
    badE = sorted({e for e in emos if e and e not in voice.EMOTIONS})
    if badE: raise StageError(f"beat emotion {badE} is not one of {sorted(voice.EMOTIONS)}")
    if len({e for e in emos if e}) < 3: raise StageError("give each beat an emotion (hook, awe, wonder, warm, serious, hush, excited...): a narration needs at least 3 different deliveries, with the opening beat 'hook' and the reveal 'awe' or 'excited'")
    for b in beats:                                                   # "visual_need": tool-neutral, from a fixed list (optional here so older scripts still pass; shorts-visual-select requires it)
        if b.get("visual_need") is not None and b["visual_need"] not in brief_mod.VISUAL_NEEDS:
            raise StageError(f"beat {b.get('id')}: visual_need must be one of {brief_mod.VISUAL_NEEDS}")
    for b in beats:                                                   # "stress": the 1-2 key words of a beat that the narrator says louder (never slower)
        st = b.get("stress")
        if st is None: continue
        if not (isinstance(st, list) and 1 <= len(st) <= 2 and all(isinstance(w, str) and w.strip() for w in st)): raise StageError(f"beat {b.get('id')}: stress must be a list of 1 or 2 words from that beat")
        low = [w.lower().strip(".,?!;:'\"()") for w in b["text"].replace("-", " ").split()]
        miss = [w for w in st if w.lower().strip(".,?!;:'\"()") not in low]
        if miss: raise StageError(f"beat {b.get('id')}: stress word(s) {miss} are not in the beat text")
    style = (s.get("music") or {}).get("style")
    if style is not None and style not in music.STYLES: raise StageError(f"music.style '{style}' is not one of {sorted(music.STYLES)}")
    if style and len(((s.get("music") or {}).get("why") or "").split()) < 5: raise StageError("music.why: one sentence on why this bed fits the topic, the narrator and the visuals")
    if style in music.blocked(): raise StageError(f"music.style '{style}' was struck by the user after listening (docs/music_blocklist.json): pick another")
    used = used_music_styles(pilot.parent.parent) if pilot.parent.name == "topics" else []
    if style and used and style == used[-1]: raise StageError(f"music.style '{style}' was the last video's background music: pick a different style")
    text = " ".join(b["text"] for b in beats)
    try: state.register(pid, s.get("title", pid), text)
    except Exception as e:
        if "UNIQUE" in str(e) and "script_hash" in str(e): raise StageError("this script duplicates one already made")
        if "UNIQUE" not in str(e): raise


def check_visual_select(pilot, pid):
    """Claude only proposes (visual_choice.json); pipeline.brief applies and re-checks the choice, so the rules are enforced by code."""
    c = read_json(pilot / "visual_choice.json", "visual_choice.json")
    if not isinstance(c, dict): raise StageError("visual_choice.json must be one JSON object")
    text = lambda k: str(c.get(k) or "").strip()
    try:
        if not brief_mod.load(pilot).get("hook_type"):                  # stage 1 was not written by shorts-brief: write it now
            idea = catalog.read(pilot / "idea.json") or {}
            brief_mod.init(pilot, idea.get("category") or "unspecified", text("hook_type"))
        brief_mod.select(pilot, text("visual_type"), text("look"), text("rationale"), text("runner_up"), text("accent_type") or None, text("chosen_by") or "claude")
        brief_mod.check(pilot)
    except brief_mod.BriefError as e:
        raise StageError(f"pipeline.brief refused the choice: {e}")


def scene_types(pilot):
    """-> (primary, accent) from brief.json; topics without a brief are manim-only, as before."""
    b = brief_mod.load(pilot)
    return b.get("visual_type") or "data-motion", b.get("accent_type")


def props_syntax(f):
    """-> None, or the first syntax error of a props3d.js (Node parses it as a module). A broken file stops every 3D page from starting."""
    import tempfile
    if not shutil.which("node"): return None
    with tempfile.TemporaryDirectory() as t:
        m = pathlib.Path(t) / "props.mjs"; m.write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
        r = subprocess.run(["node", "--check", str(m)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode == 0: return None
    lines = [l for l in (r.stderr or "").splitlines() if l.strip()]
    where = next((l.rsplit(":", 1)[-1] for l in lines if l.endswith(tuple("0123456789")) and "props.mjs" in l), "?")
    return f"line {where}: " + next((l for l in lines if "Error" in l), "syntax error")


def check_stickman(s):
    """-> a problem text, or None. The character params (page/characters.js) are checked before any frame is drawn."""
    people = [o for o in (s.get("params") or {}).get("world") or [] if o.get("block") == "person"]
    hats, outfits, hairs = ("none", "straw", "bonnet", "cap", "tophat", "crown", "hood"), ("shirt", "coat", "dress", "apron", "robe"), ("tuft", "bob", "bald", "curls", "bun")
    for o in people:
        if o.get("hat", "none") not in hats: return f"object {o.get('id')}: hat must be one of {list(hats)}"
        if o.get("outfit", "shirt") not in outfits: return f"object {o.get('id')}: outfit must be one of {list(outfits)}"
        if o.get("hair", "tuft") not in hairs: return f"object {o.get('id')}: hair must be one of {list(hairs)}"
    return None


def check_three_scene(s, pilot=None, extra=()):
    """-> a problem text, or None. The shots director reads only data (plus the topic's own props3d.js), so it is checked here, before any frame is drawn."""
    from renderers import three_scene as T
    p = s.get("params") or {}
    if p.get("kind") != "film" or p.get("film") != "shots": return 'params needs "kind": "film" and "film": "shots"'
    if p.get("look", "cosmos") != "cosmos": return 'params.look must be "cosmos" (the page look); the place goes in params.setting'
    st = p.get("setting")
    if not isinstance(st, dict): return 'params.setting is required: {"sky": day|overcast|dusk|night|space, "ground": field|snow|sea|desert|rock|city|none, "weather": none|snow|rain|ash} chosen from the content'
    if st.get("sky") not in T.SKIES: return f"setting.sky must be one of {list(T.SKIES)}"
    if st.get("ground", "none") not in T.GROUNDS: return f"setting.ground must be one of {list(T.GROUNDS)}"
    if st.get("weather", "none") not in T.WEATHERS: return f"setting.weather must be one of {list(T.WEATHERS)}"
    props = []
    if p.get("props"):
        f = pathlib.Path(pilot or ".") / "props3d.js"
        if not f.is_file(): return "params.props is true but topics/<id>/props3d.js does not exist"
        src = f.read_text(encoding="utf-8")
        if "export const PROPS" not in src: return "props3d.js must `export const PROPS = { name: (ctx, params) => ({group, update}) }`"
        if re.search(r"\b(fetch|XMLHttpRequest|import\s*\(|WebSocket|localStorage|Date\.now|Math\.random|performance\.now)\b", src): return "props3d.js may not load anything, use the clock or Math.random (use ctx.rng(seed))"
        bad = props_syntax(f)
        if bad: return f"props3d.js does not parse as a JavaScript module: {bad}"
        props = re.findall(r"^\s*(?:function\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*(?:\(|[:=]\s*(?:\(|function))", src, re.M)
    world = p.get("world")
    if not isinstance(world, list) or not world: return "params.world must be a non-empty list of objects"
    ids = [o.get("id") for o in world]
    if len(set(ids)) != len(ids) or not all(ids): return "every world object needs a unique id"
    for o in world:
        if o.get("block") not in T.BLOCKS and o.get("block") not in props and o.get("block") not in extra: return f"object {o.get('id')}: block must be one of {list(T.BLOCKS)} or a prop in props3d.js"
    cam = p.get("cam")
    if not isinstance(cam, list) or len(cam) < 2 or not all(isinstance(k, list) and len(k) >= 3 and len(k[1]) == 3 and len(k[2]) == 3 for k in cam):
        return "params.cam needs at least 2 keys [at, [x,y,z] eye, [x,y,z] target, fov]"
    for name in (p.get("anim") or {}):
        if name.split(".")[0] not in ids + ["set"]: return f"anim track {name}: no object with that id (or 'set' for the setting)"
    return None


def check_cutaway(s):
    """-> a problem text, or None. The extra cutaway params (page/cutaway.js) are checked before any frame is drawn."""
    p = s.get("params") or {}; world = p.get("world") or []; ids = [o.get("id") for o in world]
    for o in world:
        if o.get("cut") and not (isinstance(o["cut"], dict) and len(o["cut"].get("normal", [0, 0, 1])) == 3): return f"object {o.get('id')}: cut must be {{normal: [x,y,z], cap: '#hex'}}"
        if o.get("explode") is not None and not isinstance(o.get("explode"), (int, float)): return f"object {o.get('id')}: explode is a distance in scene units"
    for l in p.get("labels") or []:
        if not l.get("at") or not l.get("text"): return "every label needs at and text"
        if l.get("id") not in ids and not l.get("point"): return f"label {l.get('text')!r}: id must name a world object (or give a point)"
        if l.get("side", "left") not in ("left", "right"): return f"label {l.get('text')!r}: side is left or right"
    return None


def check_scenes(pilot, pid):
    from pipeline import timing
    sc = read_json(pilot / "scenes.json", "scenes.json")
    primary, accent = scene_types(pilot)
    allowed = {primary, accent} - {None}
    for s in sc:
        kind = canonical_renderer(s.get("renderer"))
        if kind not in allowed:
            want = "use renderer 'manim'" if allowed == {"data-motion"} else f"use only renderer {sorted(allowed)}"
            raise StageError(f"{s.get('id')}: {want} (brief.json: visual_type {primary}, accent_type {accent})")
        if kind == "data-motion":
            if not (pilot / "manim_scenes.py").exists(): raise StageError("manim_scenes.py missing")
            if f"class {s['params'].get('scene')}" not in (pilot / "manim_scenes.py").read_text(encoding="utf-8"):
                raise StageError(f"{s['id']}: class {s['params'].get('scene')} not in manim_scenes.py")
        elif kind == "doodle-sketch" and not (s.get("film") and (ROOT / "renderers" / "anidoodle_films" / f"{s['film']}.ts").exists()):
            raise StageError(f"{s['id']}: needs \"film\": a film in renderers/anidoodle_films/<film>.ts")
        elif kind in ("three-scene", "3d-cutaway", "stickman-25d"):
            if kind != "three-scene": s = {**s, "params": {"kind": "film", "film": "shots", "look": "cosmos", **(s.get("params") or {})}}
            bad = check_three_scene(s, pilot, ("person",) if kind == "stickman-25d" else ()) or (check_cutaway(s) if kind == "3d-cutaway" else check_stickman(s) if kind == "stickman-25d" else None)
            if bad: raise StageError(f"{s['id']}: {bad}")
        elif kind == "kinetic-cards" and not (s.get("spec") and (pilot / s["spec"]).exists()):
            raise StageError(f"{s['id']}: needs \"spec\": a clip spec file inside the topic folder (huashu/<id>.json)")
    toons = [s for s in sc if canonical_renderer(s.get("renderer")) == "stickman-25d"]
    if toons and not any(o.get("block") == "person" for s in toons for o in (s.get("params") or {}).get("world") or []):
        raise StageError("a stickman-25d video is told through characters: put a person block in the world of at least one scene")
    cut_scenes = [s for s in sc if canonical_renderer(s.get("renderer")) == "3d-cutaway"]
    if cut_scenes and not any(o.get("cut") or o.get("explode") or o.get("ghost") for s in cut_scenes for o in (s.get("params") or {}).get("world") or []):
        raise StageError("a 3d-cutaway video opens something up: give an object cut, explode or ghost in at least one scene (and animate <id>.cut / .explode / .ghost)")
    try: _, _, built, problems = timing.build(pilot)
    except SystemExit as e: raise StageError(f"timing: {e}")
    if problems: raise StageError("timing problems: " + "; ".join(problems))
    total = sum(x["duration"] for x in built)
    main = sum(x["duration"] for x in built if canonical_renderer(x["renderer"]) == primary)
    if total and main < PRIMARY_SHARE * total:
        raise StageError(f"{primary} covers only {main / total:.0%} of the runtime: it is the video's visual type (at least {PRIMARY_SHARE:.0%}); {accent} is an accent")
    thin = [f"{x['id']} runs {x['duration']:.0f}s with only {len(x['params'].get('marks') or {})} synced visual event(s)" for x in built
            if x["duration"] > 8 and len(x["params"].get("marks") or {}) < int(x["duration"] // 3)]
    if thin: raise StageError("scenes are too thin for their length (add a synced event roughly every 3 s: an object appears when it is named, a comparison is drawn, a number counts up): " + "; ".join(thin))


def check_metadata(pilot, pid):
    m = read_json(pilot / "metadata.json", "metadata.json")
    if not m.get("title") or len(m["title"]) > 70: raise StageError("metadata title missing or over 70 characters")
    if len(m.get("description", "")) < 200 or "http" not in m["description"]: raise StageError("description is too short or lists no source URL")
    if re.search(r"[<>]", m["title"] + m["description"]): raise StageError("title/description may not contain < or >")
    if (catalog.read(pilot / "idea.json") or {}).get("streamer") and streamers.DISCLOSURE not in m["description"].lower():
        raise StageError(f"the description of a streamer video must say '{streamers.DISCLOSURE}' (original characters, not real footage) and list the 2+ source URLs")
    t = m.get("thumbnail") or {}
    if not (t.get("big") and t.get("small")): raise StageError("metadata needs thumbnail {big (the key number or one word, max 10 chars), small (3-5 words, max 34 chars, does not repeat the big text)}")
    if len(t["big"]) > 10 or len(t["small"]) > 34: raise StageError("thumbnail.big max 10 chars, thumbnail.small max 34 chars")


def check_sound(pilot, pid):
    from pipeline import sfx
    cues = read_json(pilot / "sfx_cues.json", "sfx_cues.json")
    scenes = json.loads((pilot / "scenes.json").read_text(encoding="utf-8"))
    total = read_json(pilot / "words.json", "words.json")["duration"]
    want = max(8, int(total / 3.2))                      # about one effect every 3 s, more is fine
    if len(cues) < want: raise StageError(f"only {len(cues)} sound-effect cues for {total:.0f}s of video (want at least {want}: one at every scene change, every label or number, the build-up and the payoff)")
    if len(cues) > int(total / 1.2): raise StageError(f"{len(cues)} cues in {total:.0f}s is too busy (at most {int(total / 1.2)})")
    bad = sfx.opening_problems(cues, scenes)
    if bad: raise StageError("the opening needs a designed sound hook (skill shorts-sound-design, 'Opening sound'): " + "; ".join(bad))
    for c in cues:
        try: sfx.resolve(scenes, c["at"])
        except (KeyError, StopIteration, ValueError): raise StageError(f"cue at '{c.get('at')}' is not a scene mark in scenes.json")


# ------------------------------------------------------------------ Claude stages

class Handoff(Exception):
    """claude-code mode: a thinking step is written to a task file and the run stops here (exit code 10) for the Claude Code session."""
    def __init__(self, stage, path, why=""):
        super().__init__(stage); self.stage, self.path, self.why = stage, path, why


def write_handoff(pilot, pid, name, text):
    d = pilot / "handoff"; d.mkdir(parents=True, exist_ok=True); f = d / f"{name}.md"
    f.write_text(text + f"\n\n---\nWhen the files are written, run:  python -m pipeline.studio --resume {pid} --mode claude-code\n"
                 "(it checks your files with code and carries on; long steps such as rendering must use run_in_background).\n", encoding="utf-8")
    return f


STREAMER_RULES = ("STREAMER-INCIDENT VIDEO (skill shorts-streamer-stories, read it): an ORIGINAL animated dramatization of a documented public incident of {s}. Sources: {src}. Original characters only (no real likeness, no stream clips, no logos, "
                  "no real footage, no licensed music). Facts and numbers only from the sources (facts.py); a line is quoted only if a source prints it, otherwise it is dramatized dialogue and the description says 'animated dramatization'. "
                  "Never crime, abuse, sexual conduct, minors, death, self-harm, illness, legal cases, politics, hate, family or relationships, rumours. Script.json carries incident:{{streamer, date, sources:[2+ URLs], dramatized:true}}; "
                  "characters speak with their own voice: a beat may set voice_name (one of the approved Kokoro voices) for a character line; the narrator voice stays voice.name. ")


def ctx(pid, idea, done):
    extra = STREAMER_RULES.format(s=idea["streamer"], src=", ".join(idea.get("sources", []))) + "\n" if idea.get("streamer") else ""
    return (f"{RULES}{extra and chr(10) + extra}\n\nTopic id: {pid}. Working folder: topics/{pid}/ (create it if needed; never touch other topics).\n"
            f"Chosen idea: {idea['title']} ({'UNKNOWN GEM: under-covered, so sources must be primary or institutional and every claim double-checked' if idea.get('kind') == 'gem' else 'trending'}). Hook: {idea['hook']}. Key number: {idea['key_number']}. Visual plan: {idea['visual_plan']}. "
            f"Runtime the idea was estimated to need: {idea.get('runtime_s', 'decide it')} s ({idea.get('runtime_why', '')}).\n"
            f"Already made (do not repeat): {[v['title'] for v in done]}\nFormat reference: topics/paper42/ (read only the file you are told to copy). "
            f"The pipeline code validates your files and sends you its error if one is wrong.\n")


SCENE_RULES = {
    "data-motion": "Renderer 'manim' (= data-motion): params.scene = a class name; write topics/{pid}/manim_scenes.py. Copy the contract and the LAYOUT block from topics/paper42/manim_scenes.py: scenes read the resolved scene "
                   "through scene_value() from the file named in SCENE_JSON (never from environment variables per field), config.frame_rate from scene_value(\"fps\", 30), scene zoomed to 0.84 and lifted so artwork ends above y=1270 and "
                   "stays inside 12%-78% of the height (captions own the band below), large type, numbers imported from facts.py.",
    "doodle-sketch": "Renderer 'doodle-sketch': each scene has \"film\": \"<name>\" and you write renderers/anidoodle_films/<name>.ts (a NEW file for this topic; never edit an existing film). No scene of this type may run over 8 s.",
    "three-scene": "Renderer 'three-scene' = cinematic 3D in a REAL PLACE. Read skill visual-three-scene first (all of it). Every scene has params {\"kind\":\"film\",\"film\":\"shots\",\"look\":\"cosmos\","
                   "\"setting\":{\"sky\":day|overcast|dusk|night|space,\"ground\":field|snow|sea|desert|rock|city|none,\"weather\":none|snow|rain|ash}, \"props\":true if you wrote props3d.js, "
                   "\"world\":[objects], \"cam\":[[at,[eye],[target],fov],...], \"anim\":{\"<id>.<prop>\" or \"set.snow|weather|dim|sunEl\":[[at,value],...]}, \"text\":[...]} plus sync. "
                   "Choose the setting from WHAT THE SENTENCES ARE ABOUT (a farm in summer = day + field; a storm at sea = overcast + sea + rain; space only when the topic is in space). "
                   "Show the real things the narration names as 3D objects: when the shared blocks do not have them, WRITE topics/{pid}/props3d.js (export const PROPS = {name: (ctx, params) => ({group, update(get, time)})}, "
                   "three.js meshes with MeshStandardMaterial, ctx.rng(seed) for randomness, ctx.groundY(x,z) to stand on the ground) and set params.props true. "
                   "NEVER use a sun or star sphere, a heat field, a glass ball or a wave as a stand-in for something else; never a black empty frame. One hero object fills 30-60% of the frame above the captions; "
                   "scenes may change place (a new setting per scene is fine). 'at' is a sync name from this scene (the camera moves ON the spoken word); each sync name must change the picture. "
                   "Numbers are \"fact:<key>\" (derived keys go in facts.py). Text sits at py 110 (title), 190 (big number), 390 (note); at most 2 text items at once.",
    "3d-cutaway": "Renderer '3d-cutaway' = cinematic 3D that OPENS SOMETHING UP to show how it works inside. Read skills visual-3d-cutaway and visual-three-scene first (all of both). "
                  "Scene params are the three-scene ones (setting, props, world, cam, anim, text, sync) plus: on the object being explained, cut {normal, cap} and/or explode <distance> and/or ghost true, "
                  "animated with \"<id>.cut\" / \"<id>.explode\" / \"<id>.ghost\" (0..1) ON the words that name what is inside; and params.labels [{at, out?, id, part, text, side}] naming the parts as they are spoken. "
                  "Build the object in topics/{pid}/props3d.js as NAMED parts (mesh.name = 'piston', ...; mark the outer casing userData.shell = true) so it can be cut, exploded, seen through and labelled. "
                  "One object per scene, big in frame; at most 3 labels at once; numbers are \"fact:<key>\".",
    "stickman-25d": "Renderer 'stickman-25d' = A STORY TOLD BY OUR FLAT CHARACTERS inside 3D sets. Read skills visual-stickman-25d and visual-three-scene first (all of both). "
                    "Scene params are the three-scene ones (setting, props, world, cam, anim, text, sync). Characters are world entries {\"block\":\"person\", at (feet), height, hair, hairColor, hat, outfit, color, trim, phase}; "
                    "animate \"<id>.face|talk|point|cheer|shrug|cold|think|walk|look|move\" ON the words. Sets and objects are props in topics/{pid}/props3d.js. Someone on screen acts out every sentence: "
                    "a new framing about every 2 s (move, land, hold), each new place its own lit setting with background life, never a character standing still with nothing happening.",
    "kinetic-cards": "Renderer 'kinetic-cards': each scene has \"spec\": \"huashu/<scene id>.json\" and you write that clip spec inside topics/{pid}/; numbers are \"fact:<key>\". No scene of this type may run over 8 s.",
}


def scenes_task(pid, pilot):
    primary, accent = scene_types(pilot)
    how = " ".join(SCENE_RULES.get(t, f"Renderer '{t}': follow skill visual-{t}.").replace("{pid}", pid) for t in (primary, accent) if t)
    skills = " and ".join(f"visual-{t}" for t in (primary, accent) if t)
    only = (f"visual_type '{primary}' for every scene, except that accent_type '{accent}' may be used for the hook or the payoff ('{primary}' covers at least {PRIMARY_SHARE:.0%} of the runtime)"
            if accent else f"visual_type '{primary}' for EVERY scene (no accent was chosen)")
    return (f"TASK: follow skills shorts-scenes and {skills}. words.json (exact word timings), script.json and brief.json are in topics/{pid}/. brief.json fixes the look and the renderer: {only}. "
            f"Write topics/{pid}/scenes.json (params.sync = word-anchored milestones exactly like topics/paper42/scenes.json; never write start/end/marks/keys/run_time/hold, pipeline.timing derives them). {how} "
            "Scenes differ visually from the other topics and cover every beat exactly once.\n"
            "ELABORATE, DO NOT RUSH: every scene must SHOW the idea step by step in sync with the words (an object appears when it is named, a comparison is drawn, a number counts up, an arrow shows how one thing leads to the next): "
            "a synced event about every 3 s, build the picture up rather than swapping whole pictures, label only what the viewer must read (at most 6 text items on screen), no scene static for more than ~4 s, "
            "a different composition from the scene before. Keep animations smooth (ease in/out, no jumps). The LAST scene must finish its animation by the last spoken word and then simply hold: the video continues 1.6 s "
            "in silence after the last word so the ending can land. Do not make a scene longer than the narration needs.")


def visual_task(pid, pilot):
    ok, blocked, looks = state.allowed_types(exclude=pid)
    used = [r["hook_type"] for r in state.recent(brief_mod.HOOK_MEMORY) if r["hook_type"] and r["topic_id"] != pid]
    have = brief_mod.load(pilot).get("hook_type")
    hook = f"already set to '{have}' (leave it out)" if have else f"one of {[h for h in brief_mod.HOOK_TYPES if h not in used]}"
    return (f"TASK: follow skill shorts-visual-select. Read topics/{pid}/script.json. Every beat needs a visual_need from {list(brief_mod.VISUAL_NEEDS)}; add any that are missing (change nothing else in the script). "
            f"Then write topics/{pid}/visual_choice.json: {{hook_type, visual_type, accent_type (or null), look, rationale, runner_up, chosen_by:'claude'}}. Do NOT write brief.json: code writes it and refuses a bad choice.\n"
            f"From `python -m pipeline.state allowed-types`, the ONLY types you may use for visual_type and accent_type: {ok}. Blocked by rotation: {blocked or '-'}. Looks not to reuse: {looks or '-'}. "
            f"hook_type: {hook}. rationale: 8 words or more, citing the beats' visual_need. runner_up: a different visual type.\n"
            + ("DEFAULT: choose 'three-scene' (cinematic 3D in a real setting: sky, ground, weather, lit objects, a moving camera) whenever the beats can be shown that way. "
               "Choose another type only when the beats are mainly characters acting, a list or ranking of text, or a plain data chart; say which beats force it. "
               "For three-scene the look is the setting's sky (day, overcast, dusk, night, space) chosen from the content." if "three-scene" in ok else ""))


def prompts(pid, idea, done, pilot=None):
    c = ctx(pid, idea, done)
    pilot = pilot or ROOT / "topics" / pid
    styles = ", ".join(music.STYLES); recent = ", ".join(dict.fromkeys(used_music_styles()[-3:])) or "none yet"
    return {
        "research": c + "TASK: follow skill shorts-research (steps 3-6) for this topic. Write topics/%s/facts.py in the style of topics/paper42/facts.py: every constant has a source URL in its comment "
                    "(primary sources first; use WebSearch/WebFetch to verify each), computed values live in def facts() -> dict, every number the narration will use is a key. Gather enough verified facts and "
                    "comparisons that the idea can be EXPLAINED completely (define each quantity, give each big number something to compare with). Try to refute each claim and fix "
                    "or drop shaky ones. Also write topics/%s/research.json {topic, angle, claims:[{id,text,value,unit,source_url,how_computed}]}." % (pid, pid),
        "script": c + "TASK: follow skill shorts-script. Write topics/%s/script.json like topics/paper42/script.json: {topic_id:'%s', title, runtime:{seconds,why}, voice:{engine:'kokoro',name,tone,why}, music:{style,why}, beats:[{id:'b1',text,claims:[keys of facts()],visual_hint,visual_need,emotion}]}.\n"
                      "RUNTIME IS YOURS TO DECIDE: runtime.seconds = how long THIS concept needs to be explained completely and perfectly (whole seconds, at most 180, the platform limit), runtime.why = the steps a first-time viewer must understand; "
                      "the spoken narration (words / 2.5 per second) must land within 20%% of it. Perfect means: every term defined before use, every step shown, the payoff stated, nothing padded, nothing rushed.\n"
                      "voice.engine 'kokoro' and voice.name chosen BY YOU from the content and the planned visuals, one of %s (catalogue with what each suits: pipeline/voice.py KOKORO_VOICES), voice.why = one sentence; vary the narrator from the last videos. "
                      "Every beat has an emotion, one of %s (at least 3 different: first beat 'hook', the reveal 'awe' or 'excited', the line before it 'hush'). music.why = one sentence on why this bed fits the topic, narrator and visuals.\n"
                      "Emphasis lives on WORDS, never on whole beats: the narration keeps one steady speed. Give the beats that carry the key number or term (about every second or third beat) \"stress\": [one or two words from that beat], for example the big number or the surprising word; the narrator says those words louder. Do not ask for slower or faster beats.\n"
                      "LENGTH FOLLOWS THE CONTENT: explain every step a first-time viewer needs, one idea per beat; there is no typical or preferred length, and a longer Short is fine when the content earns it; the only limit is YouTube's 3 minutes. "
                      "Never squeeze an explanation to hit a time and never pad: the pipeline never speeds the voice up or slows it down to fit a length, so do not write for a target time. Be thorough but not long-winded: each beat earns its place.\n"
                      "Hook in the first beat; define each term before using it; numbers spelled as words and only numbers that facts.py produces; short spoken sentences with commas where a person would breathe; one original insight; "
                      "the last beat states the payoff plainly and ends the idea (the video already adds 1.6 s of silence after the last word, so no filler outro); a different structure from the videos already made.\n"
                      "voice.tone, one of calm|curious|energetic|serious, chosen to suit the content (calm for awe and scale, curious for puzzles, energetic for fast surprising facts, serious for risk or history). "
                      "music.style, one of %s, chosen to suit the content (wonder/scale: glass or drift, tech/counting: pulse, everyday: warm, mystery/risk: tense, otherwise surreal/curious/calm/epic). "
                      "Recently used styles to avoid: %s." % (pid, pid, ", ".join(voice.KOKORO_VOICES), ", ".join(voice.EMOTIONS), styles, recent) + "\nEvery beat also has visual_need (what it must show), one of " + ", ".join(brief_mod.VISUAL_NEEDS) + ".",
        "visual_select": c + visual_task(pid, pilot),
        "scenes": c + scenes_task(pid, pilot),
        "stills": c + stills_prompt(pid, pilot),
        "sound": c + "TASK: follow skill shorts-sound-design (default path: the approved earshot-bank effects, 'sound' ids as in topics/paper42/sfx_cues.json; reuse sound ids that appear there). Write topics/%s/sfx_cues.json: "
                     "like topics/paper42/sfx_cues.json, each 'at' = '<scene id>.<mark name>' or '<scene id>.start' using marks that exist in topics/%s/scenes.json (after pipeline.timing), with role/weight/why. "
                     "MORE EFFECTS (standing user request): about one cue every 2-3 s of video - one at EVERY scene change, one on every label or number that appears, a build-up riser and a hit on the payoff, soft ticks on reveals. "
                     "Vary the sounds (the same id no more than 3 times in a row), nothing louder than the voice (weight <= 0.5; only a hit placed in a pause of the narration may use 0.6-0.8), no cue closer than 0.4 s to another. "
                     "OPENING SOUND (required, the check refuses without it): a rising sweep (role riser, dur about 0.9) starting at the first frame and an impact (role hit_sub) at about 0.9 s where the first visual lands (see 'Opening sound' in skill shorts-sound-design). "
                     "Put the biggest impact (role hit_big) in a breath before the reveal, with a negative dt." % (pid, pid),
        "metadata": c + "TASK: follow skill shorts-publish style rules. Write topics/%s/metadata.json {title (max 70 chars, emoji-formatted), description (emoji sections, the numbers, assumptions, a SOURCES list of real URLs from facts.py, "
                        "synthetic-voice note, original-animation note, hashtags), tags, categoryId:'27', ai_disclosure:true, thumbnail:{big:'the key number or one word, max 10 chars, e.g. 109x', small:'3-5 words, max 34 chars, adds to the big text, never repeats it'}} in the style of topics/paper42/metadata.json. No < or > characters. Open each source URL with WebFetch first." % (pid,),
    }


def claude_stage(name, pilot, pid, idea, done, validate, cost, ask=claude_cli.ask, mode="cli", model=None):
    """Claude writes the files; code validates them. cli: ask headless Claude, resend the error once. claude-code: write the task file and stop for the session."""
    prompt = prompts(pid, idea, done, pilot)[name]
    if mode == "claude-code":
        req = pilot / "handoff" / f"{name}.md"
        if not req.exists(): raise Handoff(name, write_handoff(pilot, pid, name, prompt))
        try: validate(pilot, pid)
        except StageError as e:
            say(f"  CHECK FAILED ({name}): {e}")
            raise Handoff(name, write_handoff(pilot, pid, name, prompt + f"\n\nYour previous files failed this check: {e}\nFix the files in topics/{pid}/ and make sure they pass."), str(e))
        say(f"  checked: {name} files are valid"); os.replace(req, req.with_suffix(".done.md")); return
    for attempt in (1, 2):
        cost[0] += ask(prompt, tools=WRITE, label=name if attempt == 1 else f"{name} (fix)", timeout=3600 if name == "scenes" else 1800, model=model)["cost"]
        try:
            validate(pilot, pid); say(f"  checked: {name} files are valid"); return
        except StageError as e:
            say(f"  CHECK FAILED ({name}): {e}")
            if attempt == 2: raise
            prompt = prompts(pid, idea, done, pilot)[name] + f"\n\nYour previous files failed this check: {e}\nFix the files in topics/{pid}/ and make sure they pass."


def render_stage(pilot, pid, idea, done, fps, cost, ask=claude_cli.ask, mode="cli", jobs=None):
    name = f"{pid}_v1.mp4"
    for attempt in (1, 2, 3):
        rc, tail = run_cmd(py("pipeline.make", str(pilot), "--fps", str(fps), "--skip-voice", "--name", name, *(["--jobs", str(jobs)] if jobs else [])), f"render + mix ({name})")
        if rc == 0: return pilot / "video_out" / "final" / name
        if attempt == 1 and re.search(r"page did not start|ERR_CONNECTION_REFUSED|Target page, context or browser has been closed", tail):
            say("  the 3D page failed to start (a machine or browser hiccup, not the scene): trying the render once more before asking Claude"); continue
        task = (ctx(pid, idea, done) + f"TASK: `python -m pipeline.make topics/{pid}` failed. Last output:\n{tail}\n\nFix the cause in topics/{pid}/ "
                f"(its scene sources, scenes.json params, sfx_cues.json). Do not edit pipeline/ or other topics. Keep the layout rules and facts.py numbers.")
        if mode == "claude-code": raise Handoff("render_repair", write_handoff(pilot, pid, "render_repair", task), "render failed")
        if attempt == 3: raise StageError("render kept failing; last output:\n" + tail[-800:])
        say(f"  asking Claude to repair the render failure (attempt {attempt})")
        cost[0] += ask(task, tools=WRITE, label="render repair", timeout=1800)["cost"]
        final = pilot / "video_out" / "final" / name
        if "step failed: pipeline.qa" in tail and final.exists():   # only the QA check failed: the video is rendered, so re-check it instead of rendering everything again (about 30 min)
            rc2, _ = run_cmd(py("pipeline.qa", "check", str(final), str(pilot / "script.json")), "qa re-check")
            if rc2 == 0: return final


def check_stills(pilot, pid):
    f = pilot / "props3d.js"
    bad = props_syntax(f) if f.exists() else None                     # fail fast: a broken file would time out every page, one minute each
    if bad: raise StageError(f"topics/{pid}/props3d.js does not parse as a JavaScript module: {bad}")
    r = run_cmd(py("pipeline.stills3d", str(pilot)), "3D stills and gates")
    rep = read_json(pilot / "video_out" / "stills3d" / "report.json", "stills3d report")
    if rep["problems"]: raise StageError("3D stills check: " + "; ".join(rep["problems"]))


def stills_stage(pilot, pid, idea, done, cost, ask=claude_cli.ask, mode="cli"):
    """Minutes, not hours: render one still per key word, run the gates, let Claude LOOK and fix the scene data once, then check again."""
    from pipeline import stills3d
    if not stills3d.three_scenes(pilot): say("  SKIPPED: no three-scene scenes"); return
    run_cmd(py("pipeline.stills3d", str(pilot)), "3D stills and gates")          # so the sheets exist when Claude looks
    claude_stage("stills", pilot, pid, idea, done, check_stills, cost, ask, mode)


def stills_prompt(pid, pilot):
    rep = pilot / "video_out" / "stills3d" / "report.json"
    probs = (json.loads(rep.read_text(encoding="utf-8")).get("problems") if rep.exists() else None) or []
    return (f"TASK: look before the long render. Read docs/style-rulebook.md. The pipeline rendered stills of every 3D scene: topics/{pid}/video_out/stills3d/sheet_*.png "
            "(one row per scene, scene id in green; each cell is the frame just after a key word, the last cell is the end of the scene). "
            f"Automatic gates found: {probs or 'nothing'}. Open EVERY sheet with Read. The reference sheets docs/references/cinematic/*.jpg show the approved CRAFT (lit solid objects, framing), not a setting to copy. "
            "MEANING CHECK, cell by cell: write down the spoken words for that key word, then say whether the frame SHOWS it (the named thing is visible, recognisable and large enough). "
            "A frame that only works because of its text label FAILS. A black or empty frame FAILS. A sun, star, glass ball, heat field or wave standing in for something else FAILS. "
            f"Fix every failing cell and what else is weak in topics/{pid}/scenes.json (and topics/{pid}/props3d.js, derived numbers in facts.py): a subject too small, hidden or overlapping, text on top of text, a word that changes nothing. "
            "Edit only files in the topic folder, never renderers/ or pipeline/. One round: leave what works alone. The code re-renders the sheets and re-checks the gates after you finish.")


def judge_prompt(pid, pilot, n):
    rd = review.round_dir(pilot, n)
    m = read_json(rd / "measured.json", "measured.json")
    issues = [f"- [{i['severity']}] {i['time']}s {i['what']} (knob: {i['knob']})" for i in m["measured_issues"]] or ["- none"]
    return (f"{RULES}\n\nYou are the frame reviewer (skills shorts-review, shorts-review-story, shorts-review-audio). You cannot watch video or hear audio: you score still frames and read the script.\n"
            f"Round {n} of topics/{pid}. Open and LOOK AT every image: " + ", ".join(str(rd / f) for f in m["frames_to_review"]) + f". Also read topics/{pid}/script.json and topics/{pid}/scenes.json.\n"
            f"Measured issues already found by code:\n" + "\n".join(issues) + "\n\n"
            f"Write {rd / 'judged.json'} exactly: {{\"video_sha\": \"{m['video_sha']}\", \"scores\": {{{', '.join(chr(34) + k + chr(34) + ': 0-100' for k in review.RUBRIC + review.EXTRA)}}}, "
            f"\"issues\": [{{\"time\": s, \"severity\": \"blocker|major|minor\", \"what\": \"concrete\", \"knob\": \"...\", \"fix\": null or a fix}}]}}.\n"
            f"Be honest and harsh: 90+ only if you would post it. Rubric: visual_clarity, readability, motion, hierarchy, consistency, safe_zones (captions own y>1270; nothing under them); "
            f"explanation (is every term explained before it is used, does each beat show what it says, nothing skipped); ending (the payoff is spoken, its picture is on screen while it is spoken and holds for the closing silence, "
            f"nothing new appears in the last second, the last frame is complete).\n"
            f"Fix forms the loop can apply (max 3 per round): {{\"op\":\"rerender\",\"scene\":\"s2\",\"note\":\"...\"}} AFTER you edited that scene's class in topics/{pid}/manim_scenes.py; "
            f"{{\"op\":\"scene_param\",\"scene\":\"s2\",\"key\":\"...\",\"value\":...}}; {{\"op\":\"sfx_cue\",\"index\":N,\"set\":{{\"weight\":0.3}}}}; "
            f"{{\"op\":\"sfx_add\",\"cue\":{{\"at\":\"s3.start\",\"sound\":\"<id used in sfx_cues.json>\",\"weight\":0.3,\"why\":\"...\"}}}}; "
            f"{{\"op\":\"music_style\",\"style\":\"<one of {', '.join(music.STYLES)}>\",\"seed\":N}}; {{\"op\":\"caption_style\",\"style\":\"pill\"}}. "
            f"Never change numbers (facts.py) or the narration, and never ask for the voice to be sped up. Fix at most the 3 most important problems by editing code yourself when you attach a rerender fix. "
            f"Label only what you saw; say nothing about sound quality you cannot hear.")


def review_stage(pilot, pid, video, iterations, fps, cost, ask=claude_cli.ask, mode="cli"):
    st = loop.step(pilot, video, fps=fps, caption_style="bold", max_rounds=iterations + 1)
    while not st["done"]:
        n = st["current"]; judged = review.round_dir(pilot, n) / "judged.json"
        if mode == "claude-code":
            if not judged.exists(): raise Handoff(f"review_round_{n}", write_handoff(pilot, pid, f"review_round_{n}", judge_prompt(pid, pilot, n)))
        else:
            say(f"=== review round {n}: Claude is scoring the frames ===")
            cost[0] += ask(judge_prompt(pid, pilot, n), tools=WRITE, label=f"frame review round {n}", timeout=1800)["cost"]
            if not judged.exists(): raise StageError(f"Claude did not write round_{n}/judged.json")
        st = loop.step(pilot, fps=fps, caption_style="bold", max_rounds=iterations + 1)
    return st


def publish_kit(pilot, pid, idea, done, best_video, cost, ask=claude_cli.ask, mode="cli"):
    claude_stage("metadata", pilot, pid, idea, done, check_metadata, cost, ask, mode, model=model_arg())
    rc, tail = run_cmd(py("pipeline.metadata", str(pilot)), "metadata.txt")
    if rc: raise StageError("metadata check failed: " + tail[-300:])
    thumb = pilot / "video_out" / "final" / "thumbnail.png"
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(best_video)]).decode().strip())
    rc, tail = run_cmd(py("pipeline.thumbnail", str(pilot), "--video", str(best_video)), "thumbnail")
    if rc or not thumb.exists():       # never block the kit on the design step: fall back to a plain frame
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.0, dur - 3.0):.2f}", "-i", str(best_video), "-frames:v", "1", str(thumb)], check=True)
        say(f"  designed thumbnail failed ({tail[-200:]}), used a plain frame: {thumb}")
    else: say(f"  designed thumbnail (look at it before upload): {thumb}")
    run_cmd(py("pipeline.listening", str(pilot), "--video", str(best_video)), "listening kit")     # exact times for the human headphones + phone-speaker pass
    rc, tail = run_cmd(py("pipeline.abtest", "log", str(pilot)), "ab log")      # remember the creative choices; Studio numbers are added later by hand
    if rc: say(f"  note: A/B log skipped ({tail[-120:]})")


# ------------------------------------------------------------------ the run

def load_state(pilot):
    f = pilot / "studio_state.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"done": [], "cost": 0.0, "brief_flow": True}


def save_state(pilot, st): (pilot / "studio_state.json").write_text(json.dumps(st, indent=1), encoding="utf-8")


def detect_mode(arg=None):
    """cli = our own terminal (menus, headless Claude); claude-code = inside a Claude Code session (no second Claude is started)."""
    if arg in ("cli", "claude-code"): return arg
    if os.environ.get("CLAUDECODE") or os.environ.get("CLAUDE_CODE_ENTRYPOINT"): return "claude-code"
    return "cli" if tui.interactive() else "claude-code"


def generate(pid, idea, iterations, fps=60, ask=claude_cli.ask, mode="cli", jobs=None):
    pilot = ROOT / "topics" / pid; pilot.mkdir(parents=True, exist_ok=True)
    progress.to_file(pilot / "video_out" / "progress.log")
    st = load_state(pilot); cost = [st.get("cost", 0.0)]
    done = [v for v in catalog.done_videos() if v["id"] != pid]
    (pilot / "idea.json").write_text(json.dumps(idea, indent=1, ensure_ascii=False), encoding="utf-8")
    say(f"=== STUDIO ({mode} mode): making '{idea['title']}' in topics/{pid}  ({iterations} improvement pass(es) at most, {fps or 'auto'} fps) ===")
    say(f"live log: {pilot / 'video_out' / 'progress.log'}")

    def stage(name, fn):
        i = STAGES.index(name) + 1
        if name in st["done"]: say(f"[{i}/{len(STAGES)}] {name}: already done, skipping"); return None
        say(f"[{i}/{len(STAGES)}] {name}")
        out = fn(); st["done"].append(name); st["cost"] = cost[0]; save_state(pilot, st); say(f"[{i}/{len(STAGES)}] {name}: OK"); return out

    try:
        stage("research", lambda: claude_stage("research", pilot, pid, idea, done, check_research, cost, ask, mode))
        stage("script", lambda: claude_stage("script", pilot, pid, idea, done, check_script, cost, ask, mode))

        def visual_select():
            b = brief_mod.load(pilot)
            if b.get("visual_type"):
                try: brief_mod.check(pilot)
                except brief_mod.BriefError as e: raise StageError(f"brief.json does not pass pipeline.brief check: {e}")
                say(f"  brief.json already names visual_type '{b['visual_type']}'"); return
            if not b and (not st.get("brief_flow") or (pilot / "scenes.json").exists()):     # made before this stage existed
                say("  SKIPPED: older topic without brief.json; it keeps its manim scenes and no visual type is recorded"); return
            ok, blocked, _ = state.allowed_types(exclude=pid)
            if not ok: raise StageError(f"no visual type is allowed for this video (blocked by rotation: {blocked}); another type has to be marked ready in docs/visual-types.md")
            claude_stage("visual_select", pilot, pid, idea, done, check_visual_select, cost, ask, mode)
        stage("visual_select", visual_select)
        if fps is None:
            fps = 60                                    # 3D too: about 18 min for 100 s with 3 workers (2026-12-22)
            say(f"  frame rate: {fps} fps (pass --fps to change it)")

        def make_voice():
            rc, tail = run_cmd(py("pipeline.voice", str(pilot / "script.json")), "voice + word timestamps (Piper + Whisper)")
            if rc: raise StageError("voice failed:\n" + tail[-500:])
            w = read_json(pilot / "words.json", "words.json")
            say(f"  narration: {w['speech_end']:.1f}s of speech (+{w['tail']:.1f}s closing silence), tone {w['tone']}, about {w['pace_wpm']} words/min")
            if w["speech_end"] > MAX_NARRATION_S: raise StageError(f"narration is {w['speech_end']:.0f}s: a Short can be at most 3 minutes. Shorten the script (no speed-up is applied).")
            if w["speech_end"] < 12: raise StageError(f"narration is only {w['speech_end']:.0f}s: too short to explain anything")
        stage("voice", make_voice)
        stage("scenes", lambda: claude_stage("scenes", pilot, pid, idea, done, check_scenes, cost, ask, mode))
        run_cmd(py("pipeline.timing", str(pilot)), "scene timings")
        stage("stills", lambda: stills_stage(pilot, pid, idea, done, cost, ask, mode))
        stage("sound", lambda: claude_stage("sound", pilot, pid, idea, done, check_sound, cost, ask, mode))
        video = stage("render", lambda: render_stage(pilot, pid, idea, done, fps, cost, ask, mode, jobs)) or next((pilot / "video_out" / "final").glob(f"{pid}_v1.mp4"))
        b = brief_mod.load(pilot)
        if b.get("visual_type"):                                        # the video exists now: make sure the rotation rule sees what it used
            state.set_brief(pid, visual_type=b["visual_type"], accent_type=b.get("accent_type"), look=b.get("look"))
        stage("review", lambda: review_stage(pilot, pid, video, iterations, fps, cost, ask, mode))
        rs = loop.read(pilot / "video_out" / "review" / "state.json"); best = review.round_dir(pilot, rs["best_round"]) / "final.mp4"
        cand = pilot / "video_out" / "final" / f"{pid}_CANDIDATE.mp4"; shutil.copyfile(best, cand)
        stage("publish_kit", lambda: publish_kit(pilot, pid, idea, done, cand, cost, ask, mode))
    except Handoff as h:
        say(f"WAITING FOR CLAUDE CODE: stage '{h.stage}' needs the session's brain" + (f" (last check failed: {h.why})" if h.why else ""))
        print(f"\nNEXT FOR CLAUDE (this is not a failure)\n  1. Read {h.path}\n  2. Do exactly that task: write the files it names\n"
              f"  3. Run: python -m pipeline.studio --resume {pid} --mode claude-code\n")
        return None
    except (StageError, ClaudeError, subprocess.CalledProcessError) as e:
        say(f"STOPPED: {e}")
        say(f"Nothing is lost: fix the cause, then continue with   python -m pipeline.studio --resume {pid}")
        print(f"\nFAILED. Log: {pilot / 'video_out' / 'progress.log'}\nResume: python -m pipeline.studio --resume {pid}")
        return False
    rows = rs["rounds"]; last = rows[-1]
    print("\n" + "=" * 64 + f"\nSUCCESS: '{idea['title']}' is ready for HUMAN REVIEW (not approved)\n" + "=" * 64)
    print(f"Video     : {cand}\nThumbnail : {pilot / 'video_out' / 'final' / 'thumbnail.png'}\nMetadata  : {pilot / 'metadata.txt'}\nListen    : {pilot / 'video_out' / 'final' / 'listening.md'}  (headphones, then phone speaker)")
    print(f"Review    : {len(rows)} round(s), best round {rs['best_round']}, last score {last['score']}  ->  {rs['done']}")
    print(f"Compare   : every round kept in {pilot / 'video_out' / 'review'}  (log.md has the change log)")
    if mode == "cli": print(f"Claude use: about ${cost[0]:.2f} of API-equivalent usage")
    print("\nYour turn (only you can answer): is every word clear and the pace comfortable? does the ending land? does the music help or fight the voice?\n"
          "do the effects feel right? are the captions easy to read? would you stop scrolling?\nNothing was uploaded. Upload stays private and needs your explicit approval.")
    return True


def exit_for(result):
    return HANDOFF_EXIT if result is None else (0 if result else 1)


# ------------------------------------------------------------------ claude-code mode helpers (no menus, no second Claude)

def history_text(done):
    cats = cached_categories(done)
    return ("Already made:\n" + past_block(done) + "\n\nCached categories (from an earlier run, refresh with web research if older than a week or missing):\n"
            + ("\n".join(f"  - {c['name']} (made so far: {c['made_so_far']})" for c in cats) if cats else "  none"))


def save_ideas(path, category, done):
    data = catalog.read(path); ideas = data.get("ideas", data) if isinstance(data, dict) else data
    if not isinstance(ideas, list) or not ideas: sys.exit(f"{path}: expected {{\"ideas\": [...]}}")
    need = ("kind", "title", "hook", "key_number", "why_viral", "trend_evidence", "novelty_evidence", "visual_plan", "difficulty", "runtime_s", "runtime_why"); clean = []
    for i in ideas:
        miss = [k for k in need if k not in i]
        if miss: sys.exit(f"idea {i.get('title', '?')!r} lacks {miss}")
        if i["kind"] not in ("trending", "gem"): sys.exit(f"idea {i['title']!r}: kind must be 'trending' or 'gem'")
        if not (isinstance(i["runtime_s"], int) and 0 < i["runtime_s"] <= 180): sys.exit(f"idea {i['title']!r}: runtime_s must be a whole number of seconds, at most 180")
        if i["kind"] == "gem" and len(str(i["novelty_evidence"]).split()) < 6: sys.exit(f"gem {i['title']!r}: novelty_evidence must say what a search found (why it is under-covered)")
        if streamers.is_streamer_category(category):
            bad = streamers.problems(i)
            if bad: say(f"  dropped streamer idea '{i['title']}': " + "; ".join(bad)); continue
        dup = catalog.too_similar(i["title"], done)
        if dup: say(f"  dropped idea '{i['title']}': too close to '{dup}'")
        else: clean.append(i)
    if streamers.is_streamer_category(category):
        if not clean: sys.exit("no streamer idea passed the checks (listed streamer, 2 sources from different sites, no sensitive topic)")
    elif len(ideas) >= 8 and sum(1 for i in ideas if i["kind"] == "gem") < min(3, gem_count()): sys.exit("the list needs its unknown-gems section: kind 'gem' ideas (see the brief: python -m pipeline.studio --brief)")
    (ROOT / ".studio").mkdir(exist_ok=True)
    (ROOT / ".studio" / "ideas.json").write_text(json.dumps({"category": category, "ideas": clean}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Ideas for '{category}' (pick one with --pick N):")
    for n, i in enumerate(clean, 1): print(f"{n:>2}. {'GEM' if i['kind'] == 'gem' else 'TREND'} | {i['title']} [{i['difficulty']}, about {i['runtime_s']}s]\n      hook: {i['hook']}\n      number: {i['key_number']}\n      viral: {i['why_viral']}")


def start(idea, n, a, done, mode):
    pid = catalog.slug(idea["title"], {v["id"] for v in done})
    pilot = ROOT / "topics" / pid; pilot.mkdir(parents=True, exist_ok=True)
    (pilot / "studio_state.json").write_text(json.dumps({"done": [], "cost": 0.0, "iterations": n, "brief_flow": True}), encoding="utf-8")
    if a.plan_only:
        (pilot / "idea.json").write_text(json.dumps(idea, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"\nPlan saved: topics/{pid}/idea.json ({n} passes). Generate it with: python -m pipeline.studio --resume {pid}"); return 0
    return exit_for(generate(pid, idea, n, a.fps, mode=mode, jobs=a.jobs))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--resume"); ap.add_argument("--category"); ap.add_argument("--idea", type=int); ap.add_argument("--pick", type=int)
    ap.add_argument("--iterations", type=int, choices=ITERATIONS); ap.add_argument("--fps", type=int, default=None, help="default: 30 for 3D videos (about 1 s per frame), 60 for the others")
    ap.add_argument("--plan-only", action="store_true"); ap.add_argument("--mode", choices=["cli", "claude-code"])
    ap.add_argument("--jobs", type=int, default=None, help="scenes rendered at the same time (default: CPU cores minus 2, at most 6)")
    ap.add_argument("--brief", action="store_true", help="print the instructions for the 10 ideas (trending + unknown gems) and stop"); ap.add_argument("--history", action="store_true"); ap.add_argument("--save-ideas"); ap.add_argument("--save-categories")
    a = ap.parse_args()
    os.chdir(ROOT); progress.to_file(ROOT / ".studio" / "studio.log")
    mode = detect_mode(a.mode); done = catalog.done_videos()
    if a.history: print(history_text(done)); return
    if a.save_categories:
        data = catalog.read(a.save_categories); cats = data.get("categories", data)
        save_categories(cats); print(f"saved {len(cats)} categories for {CACHE_DAYS} days"); return
    if a.brief:
        try: print(ideas_brief(a.category)); return
        except StageError as e: sys.exit(str(e))
    if a.save_ideas: save_ideas(a.save_ideas, a.category or "unspecified", done); return
    if a.resume:
        pilot = ROOT / "topics" / a.resume
        idea = catalog.read(pilot / "idea.json"); st = catalog.read(pilot / "studio_state.json")
        if not idea: sys.exit(f"nothing to resume in {pilot}")
        sys.exit(exit_for(generate(a.resume, idea, a.iterations or st.get("iterations") or 5, a.fps, mode=mode, jobs=a.jobs)))
    if a.pick:                                                         # claude-code mode: the idea list Claude saved with --save-ideas
        data = catalog.read(ROOT / ".studio" / "ideas.json")
        if not data or not 1 <= a.pick <= len(data["ideas"]): sys.exit("no such idea: run --save-ideas first, then --pick N")
        idea = data["ideas"][a.pick - 1]; idea["category"] = data["category"]
        sys.exit(start(idea, a.iterations or 5, a, done, mode))
    if mode == "claude-code":
        print("CLAUDE CODE MODE: no menus here; the session is the brain and the chooser. Steps for the session:\n"
              "  1. python -m pipeline.studio --history                   what we already made + cached categories\n"
              "  2. propose categories (WebSearch yourself; trends + gaps), let the user choose (AskUserQuestion allows 4 options: list the rest as text)\n"
              "  3. write 10 ideas as JSON, then: python -m pipeline.studio --save-ideas ideas.json --category NAME\n"
              "  4. the user picks a number and 1/5/10/15 passes, then: python -m pipeline.studio --pick N --iterations K\n"
              "  5. each time it exits with code 10, do the task file it names, then run --resume <id>. Details: skill shorts-studio.\n"
              "Want menus and headless Claude instead? run it in your own terminal, or add --mode cli.")
        return
    print("Already made:\n" + past_block(done))
    cat = idea = None; force = fresh = False
    while idea is None:
        if cat is None:
            cats = None if force else cached_categories(done)
            if cats: say(f"using the categories found earlier (no web research); press r in the menu for a fresh list")
            else:
                say("asking Claude for categories (web research, about 1-2 minutes)"); cats, _ = get_categories(done); save_categories(cats)
            j = None if a.category is None else (int(a.category) if str(a.category).isdigit() else None)
            i = choose("Select a video category", show_categories(cats), preset=j); a.category = None
            if i is None: return
            if i == -1: force = True; continue
            cat = cats[i]
        ideas = None if fresh else cached_ideas(cat["name"], done)
        if ideas: say("using the ideas found earlier for this category (no web research); press r for a new list")
        else:
            say(f"asking Claude for 10 ideas in '{cat['name']}' (trend research, a few minutes; costs usage)")
            ideas, _ = get_ideas(cat, done); keep_ideas(cat["name"], ideas)
        i = choose(f"Select an idea - {cat['name']}", show_ideas(ideas), preset=a.idea); a.idea = None
        if i is None: return
        if i == -1: fresh = True; continue
        idea = ideas[i]; idea["category"] = cat["name"]
    n = a.iterations
    if n is None:
        j = choose("How many improvement passes? (each = frame review + fixes + re-render; most videos pass in 2-3, it stops early when they do)",
                   [f"{k} pass{'es' if k > 1 else ''}" for k in ITERATIONS])
        if j is None or j == -1: return
        n = ITERATIONS[j]
    sys.exit(start(idea, n, a, done, mode))


if __name__ == "__main__":
    main()
