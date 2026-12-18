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
