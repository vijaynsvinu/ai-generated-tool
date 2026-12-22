import json, pathlib, shutil, sys
import pytest
ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import catalog, claude_cli, state, studio

PILOT = ROOT / "topics" / "paper42"


def test_catalog_knows_what_we_made_and_spots_repeats():
    done = catalog.done_videos()
    assert any(v["id"] == "paper42" and v["category"] == "Math and numbers" for v in done)
    assert catalog.too_similar("If you folded paper 42 times", done)
    assert catalog.too_similar("Why the ocean is salty", done) is None
    assert catalog.slug("If you folded paper 42 times!", {"if_you_folded_paper_42_times"}).endswith("_2")


def test_menu_validates_input_and_can_quit_or_reroll():
    answers = iter(["x", "0", "11", "3"])
    assert studio.choose("T", ["a", "b", "c"], input_fn=lambda _: next(answers)) == 2
    assert studio.choose("T", ["a"], input_fn=lambda _: "q") is None
    assert studio.choose("T", ["a"], input_fn=lambda _: "r") == -1
    assert studio.choose("T", ["a", "b"], preset=2) == 1


def fake_ideas(titles):
    return lambda *a, **k: {"cost": 0.1, "data": {"ideas": [{"title": t, "hook": "h", "key_number": "n", "why_viral": "w", "trend_evidence": "e",
                                                              "visual_plan": "v", "difficulty": "easy"} for t in titles]}}


def test_ideas_that_repeat_a_finished_video_are_dropped():
    done = catalog.done_videos()
    ideas, cost = studio.get_ideas({"name": "x", "description": "y"}, done, ask=fake_ideas(["Folding paper 42 times", "How deep is the ocean floor"]))
    assert [i["title"] for i in ideas] == ["How deep is the ocean floor"] and cost == 0.1


@pytest.fixture
def pilot(tmp_path, monkeypatch):
    p = tmp_path / "paper42"; shutil.copytree(PILOT, p, ignore=shutil.ignore_patterns("video_out", "stills", "approved.json", "studio_state.json"))
    monkeypatch.setattr(state, "DB", tmp_path / "state.sqlite")
    return p


def test_script_check_rejects_unsourced_claims_and_wrong_length(pilot):
    with pytest.raises(studio.StageError, match="research.json"):
        studio.check_research(pilot, "paper42")
    (pilot / "research.json").write_text("{}")
    studio.check_research(pilot, "paper42")
    s = json.loads((pilot / "script.json").read_text(encoding="utf-8"))
    s["beats"][0]["claims"] = ["made_up_number"]
    (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8")
    with pytest.raises(studio.StageError, match="made_up_number"):
        studio.check_script(pilot, "paper42")
    s["beats"] = s["beats"][:2]
    (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8")
    with pytest.raises(studio.StageError, match="beats"):
        studio.check_script(pilot, "paper42")


def test_scene_and_sound_checks_pass_on_the_pilot_and_catch_bad_marks(pilot):
    sc = json.loads((pilot / "scenes.json").read_text(encoding="utf-8"))          # paper42 now names anidoodle hooks itself; studio-made videos are manim-only
    with pytest.raises(studio.StageError, match="renderer .manim."): studio.check_scenes(pilot, "paper42")
    (pilot / "scenes.json").write_text(json.dumps([{**x, "renderer": "manim"} for x in sc]), encoding="utf-8")
    studio.check_scenes(pilot, "paper42")
    cues = json.loads((pilot / "sfx_cues.json").read_text(encoding="utf-8"))
    with pytest.raises(studio.StageError, match="opening"): studio.check_sound(pilot, "paper42")       # paper42 predates the opening-sound rule
    cues = [{"at": "s1.start", "dt": 0.0, "sound": "whoosh_fast/crisp", "role": "riser", "weight": 0.4, "why": "opening sweep"},
            {"at": "s1.start", "dt": 0.9, "sound": "cut_hit/sub", "role": "hit_sub", "weight": 0.5, "why": "opening hit"}] + cues
    (pilot / "sfx_cues.json").write_text(json.dumps(cues), encoding="utf-8")
    studio.check_sound(pilot, "paper42")
    cues[2]["at"] = "s1.nonexistent"
    (pilot / "sfx_cues.json").write_text(json.dumps(cues), encoding="utf-8")
    with pytest.raises(studio.StageError, match="not a scene mark"):
        studio.check_sound(pilot, "paper42")


def test_claude_stage_sends_the_check_error_back_once(pilot):
    calls = []
    def ask(prompt, **k):
        calls.append(prompt)
        s = json.loads((PILOT / "script.json").read_text(encoding="utf-8"))
        if len(calls) == 1: s["beats"] = s["beats"][:2]            # first attempt is wrong
        (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8")
        return {"cost": 0.5, "data": None, "text": ""}
    cost = [0.0]
    studio.claude_stage("script", pilot, "paper42", {"title": "t", "hook": "h", "key_number": "n", "visual_plan": "v"}, [], studio.check_script, cost, ask)
    assert len(calls) == 2 and "failed this check" in calls[1] and cost[0] == 1.0


def test_claude_stage_gives_up_after_one_retry(pilot):
    def ask(prompt, **k): (pilot / "script.json").write_text("{}"); return {"cost": 0, "data": None, "text": ""}
    with pytest.raises(studio.StageError):
        studio.claude_stage("script", pilot, "paper42", {"title": "t", "hook": "h", "key_number": "n", "visual_plan": "v"}, [], studio.check_script, [0.0], ask)


def test_claude_is_run_headless_without_shell_tools(monkeypatch):
    seen = {}
    class P:
        stdout = iter([json.dumps({"type": "result", "subtype": "success", "result": "{}", "total_cost_usd": 0.01}) + "\n"]); stderr = iter([]); returncode = 0
        def wait(self): pass
    monkeypatch.setenv("CLAUDE_BIN", "claude-fake")
    monkeypatch.setattr(claude_cli.subprocess, "Popen", lambda cmd, **k: seen.update(cmd=cmd) or P())
    claude_cli.ask("hi", schema={"type": "object"}, label="t")
    c = seen["cmd"]
    assert c[0] == "claude-fake" and "-p" in c and "Bash" in c[c.index("--disallowedTools") + 1:]


# ------------------------------------------------------------------ visual_select stage

WHY = "beats need true scale and a concept metaphor drawn by hand, step by step"


def choice(pilot, **kw):
    c = {"hook_type": "comparison", "visual_type": "doodle-sketch", "accent_type": None, "look": "crayon-night", "rationale": WHY, "runner_up": "kinetic-cards", **kw}
    (pilot / "visual_choice.json").write_text(json.dumps(c), encoding="utf-8")


def with_needs(pilot):
    s = json.loads((pilot / "script.json").read_text(encoding="utf-8"))
    for b in s["beats"]: b["visual_need"] = "concept-metaphor"
    (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8")


def test_visual_select_runs_between_script_and_voice():
    assert studio.STAGES[1:4] == ("script", "visual_select", "voice")


def test_blocked_unready_and_unexplained_choices_are_refused(pilot):
    with_needs(pilot)
    state.set_brief("earlier", visual_type="data-motion", look="cream-lab")
    for bad, why in (({"visual_type": "data-motion"}, "not allowed"), ({"visual_type": "3d-comparison"}, "not allowed"),
                     ({"rationale": ""}, "rationale"), ({"look": "cream-lab"}, "look")):
        choice(pilot, **bad)
        with pytest.raises(studio.StageError, match=why): studio.check_visual_select(pilot, "paper42")
    assert not studio.brief_mod.load(pilot).get("visual_type")
    choice(pilot); studio.check_visual_select(pilot, "paper42")
    b = studio.brief_mod.load(pilot)
    assert all(b[k] for k in ("visual_type", "look", "visual_rationale", "runner_up", "chosen_by", "hook_type")) and b["rotation_blocked"] == ["data-motion"]
    assert state.recent(1, ("topic_id", "visual_type", "look"))[0] == {"topic_id": "paper42", "visual_type": "doodle-sketch", "look": "crayon-night"}
    state.set_brief("later", visual_type="doodle-sketch", look="x")          # a later video must not make an earlier choice illegal
    studio.brief_mod.check(pilot)
    (pilot / "brief.json").write_text(json.dumps({**b, "visual_type": "depth-parallax"}), encoding="utf-8")
    with pytest.raises(studio.brief_mod.BriefError, match="not allowed"): studio.brief_mod.check(pilot)


def test_scenes_use_only_the_chosen_renderer(pilot):
    (pilot / "brief.json").write_text(json.dumps({"visual_type": "doodle-sketch", "accent_type": None}), encoding="utf-8")
    with pytest.raises(studio.StageError, match="doodle-sketch"): studio.check_scenes(pilot, "paper42")
    p = studio.prompts("paper42", {"title": "t", "hook": "h", "key_number": "n", "visual_plan": "v"}, [], pilot)["scenes"]
    assert "'doodle-sketch' for EVERY scene" in p and "manim_scenes.py" not in p


def old_topic(tmp_path, monkeypatch, state_file):
    """A copy of a finished older topic (no brief.json), stopped after the script; voice is stubbed to fail so nothing is rendered."""
    t = tmp_path / "topics" / "old"; src = ROOT / "topics" / "how_many_earths_fit_across_t"
    shutil.copytree(src, t, ignore=shutil.ignore_patterns("video_out", "stills", "__pycache__", "scenes.json", "brief.json"))
    (t / "studio_state.json").write_text(json.dumps(state_file), encoding="utf-8")
    monkeypatch.setattr(studio, "ROOT", tmp_path); monkeypatch.setattr(state, "DB", tmp_path / "state.sqlite")
    monkeypatch.setattr(studio, "run_cmd", lambda *a, **k: (1, "stub: no voice in tests"))
    monkeypatch.setattr(studio.progress, "to_file", lambda *a: None)
    return t


def test_resume_of_an_older_topic_skips_the_stage(tmp_path, monkeypatch, capsys):
    t = old_topic(tmp_path, monkeypatch, {"done": ["research", "script"], "cost": 0.0, "iterations": 1})
    def ask(*a, **k): raise AssertionError("Claude must not be asked")
    assert studio.generate("old", {"title": "t"}, 1, ask=ask, mode="cli") is False      # stops at the stubbed voice step
    assert "SKIPPED: older topic without brief.json" in capsys.readouterr().out
    assert "visual_select" in studio.load_state(t)["done"] and not (t / "brief.json").exists()


def test_new_topic_in_claude_code_mode_waits_for_the_choice(tmp_path, monkeypatch):
    t = old_topic(tmp_path, monkeypatch, {"done": ["research", "script"], "cost": 0.0, "brief_flow": True})
    idea = {"title": "t", "hook": "h", "key_number": "n", "visual_plan": "v", "category": "Math and numbers"}
    assert studio.generate("old", idea, 1, mode="claude-code") is None and studio.exit_for(None) == 10
    assert "visual_choice.json" in (t / "handoff" / "visual_select.md").read_text(encoding="utf-8")


def test_two_videos_in_a_row_never_share_a_narrator(tmp_path):
    import json, os
    for name, speaker, age in (("old", "af_heart", 100), ("latest", "am_michael", 200), ("current", "bm_george", 300)):
        (tmp_path / name).mkdir(); w = tmp_path / name / "words.json"
        w.write_text(json.dumps({"engine": "kokoro", "speaker": speaker})); os.utime(w, (age, age))
    assert studio.last_narrator(tmp_path, "current") == "am_michael"


def test_closing_the_idea_menu_does_not_throw_the_ideas_away(tmp_path):
    ideas = [{"title": "Why Wires Sing in a Winter Wind"}]
    studio.keep_ideas("Everyday physics", ideas, root=tmp_path)
    assert studio.cached_ideas("Everyday physics", [], root=tmp_path) == ideas
    assert studio.cached_ideas("Math and numbers", [], root=tmp_path) is None


def test_pinned_categories_are_added_once(tmp_path):
    from pipeline import studio
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "categories_pinned.json").write_text(json.dumps({"categories": [{"name": "P", "description": "d", "why_now": "w", "made_so_far": 0, "risk": "r"}]}), encoding="utf-8")
    out = studio.with_pinned([{"name": "A"}], [{"category": "P"}], root=tmp_path)
    assert [c["name"] for c in out] == ["A", "P"] and out[1]["made_so_far"] == 1
    assert [c["name"] for c in studio.with_pinned(out, root=tmp_path)] == ["A", "P"]          # never twice
