"""Tests for: arrow menu, two-path studio (cli / claude-code), voice pace + closing tail, parallel render, music styles, review checks."""
import io, json, pathlib, shutil, subprocess, sys
import numpy as np
import pytest
ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import catalog, loop, music, parallel, qa, review, state, studio, tui, voice

PILOT = ROOT / "topics" / "paper42"


@pytest.fixture
def pilot(tmp_path, monkeypatch):
    root = tmp_path / "topics"; root.mkdir()
    p = root / "paper42"; shutil.copytree(PILOT, p, ignore=shutil.ignore_patterns("video_out", "stills", "approved.json", "studio_state.json"))
    monkeypatch.setattr(state, "DB", tmp_path / "state.sqlite")
    return p


# ---- arrow-key menu
def run_menu(keys, items=None):
    it = iter(keys); out = io.StringIO()
    items = items or [("Math and numbers", "made so far: 1"), ("Space", "detail two"), ("Human body", "")]
    return tui.select("Select a category", items, key_fn=lambda: next(it), out=out, width=80), out.getvalue()


def test_menu_moves_with_arrows_wraps_and_returns_the_choice():
    assert run_menu(["enter"])[0] == 0
    assert run_menu(["down", "down", "enter"])[0] == 2
    assert run_menu(["up", "enter"])[0] == 2 and run_menu(["down", "down", "down", "enter"])[0] == 0
    assert run_menu(["j", "k", "k", "enter"])[0] == 2 and run_menu(["2", "enter"])[0] == 1
    assert run_menu(["q"])[0] is None and run_menu(["esc"])[0] is None and run_menu(["ctrl-c"])[0] is None
    assert run_menu(["r"])[0] == -1


def test_menu_draws_colours_pointer_and_the_details_of_the_highlighted_item():
    _, text = run_menu(["down", "enter"])
    assert "\x1b[36m" in text and "Space" in text and "detail two" in text and "Select a category" in text


def test_choose_keeps_the_numbered_prompt_when_not_a_terminal():
    answers = iter(["2"])
    assert studio.choose("T", ["a\n  detail", "b"], input_fn=lambda _: next(answers)) == 1


# ---- two paths
def test_mode_detection(monkeypatch):
    for k in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"): monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(tui, "interactive", lambda: True); assert studio.detect_mode() == "cli"
    monkeypatch.setattr(tui, "interactive", lambda: False); assert studio.detect_mode() == "claude-code"
    monkeypatch.setattr(tui, "interactive", lambda: True); monkeypatch.setenv("CLAUDECODE", "1"); assert studio.detect_mode() == "claude-code"
    assert studio.detect_mode("cli") == "cli"


IDEA = {"title": "t", "hook": "h", "key_number": "n", "visual_plan": "v"}


def test_claude_code_mode_writes_a_task_file_never_starts_claude_and_checks_the_files_on_resume(pilot):
    def never(*a, **k): raise AssertionError("a second Claude must not be started in claude-code mode")
    (pilot / "script.json").unlink()
    with pytest.raises(studio.Handoff) as h:
        studio.claude_stage("script", pilot, "paper42", IDEA, [], studio.check_script, [0.0], never, mode="claude-code")
    task = pathlib.Path(h.value.path).read_text(encoding="utf-8")
    assert "--resume paper42 --mode claude-code" in task and "LENGTH FOLLOWS THE CONTENT" in task and "40-48" not in task
    (pilot / "research.json").write_text("{}")
    (pilot / "script.json").write_text("{}")                                    # the session wrote something wrong
    with pytest.raises(studio.Handoff) as h2:
        studio.claude_stage("script", pilot, "paper42", IDEA, [], studio.check_script, [0.0], never, mode="claude-code")
    assert "failed this check" in pathlib.Path(h2.value.path).read_text(encoding="utf-8")
    shutil.copyfile(PILOT / "script.json", pilot / "script.json")               # the session fixed it
    studio.claude_stage("script", pilot, "paper42", IDEA, [], studio.check_script, [0.0], never, mode="claude-code")
    assert (pilot / "handoff" / "script.done.md").exists()


def test_review_waits_for_the_session_to_score_frames(pilot, monkeypatch):
    monkeypatch.setattr(loop, "step", lambda *a, **k: {"done": None, "current": 2})
    monkeypatch.setattr(studio, "judge_prompt", lambda *a: "judge it")
    with pytest.raises(studio.Handoff) as h:
        studio.review_stage(pilot, "paper42", pilot / "x.mp4", 1, 30, [0.0], ask=None, mode="claude-code")
    assert h.value.stage == "review_round_2"


def test_categories_are_cached_for_a_week(tmp_path):
    done = [{"id": "a", "title": "t", "category": "Space", "status": "video made"}]
    assert studio.cached_categories(done, root=tmp_path) is None
    studio.save_categories([{"name": "Space", "made_so_far": 0}], root=tmp_path)
    assert studio.cached_categories(done, root=tmp_path)[0]["made_so_far"] == 1       # count refreshed from the catalog
    assert studio.cached_categories(done, days=-1, root=tmp_path) is None


# ---- length follows the content
def test_a_long_script_is_fine_but_a_too_long_or_unstyled_one_is_not(pilot):
    (pilot / "research.json").write_text("{}")
    s = json.loads((pilot / "script.json").read_text(encoding="utf-8"))
    base = s["beats"][:]
    s["beats"] = [dict(base[i % len(base)], id=f"b{i}") for i in range(14)]                    # ~14 beats, ~200+ words: allowed
    s["runtime"] = {"seconds": 62, "why": "a longer concept: fourteen steps a first-time viewer must follow"}
    (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8"); studio.check_script(pilot, "paper42")
    s["voice"] = {"tone": "shouty"}; (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8")
    with pytest.raises(studio.StageError, match="voice.tone"): studio.check_script(pilot, "paper42")
    s["voice"] = {"engine": "piper", "tone": "calm"}; s["music"] = {"style": "nonsense"}; (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8")
    with pytest.raises(studio.StageError, match="music.style"): studio.check_script(pilot, "paper42")


def test_qa_allows_long_shorts_up_to_three_minutes():
    assert qa.MAX_SHORT_S == 180


def test_sound_check_wants_more_effects_for_longer_videos(pilot):
    w = json.loads((pilot / "words.json").read_text(encoding="utf-8")); w["duration"] = 120.0
    (pilot / "words.json").write_text(json.dumps(w), encoding="utf-8")
    with pytest.raises(studio.StageError, match="sound-effect cues for 120s"): studio.check_sound(pilot, "paper42")


# ---- voice: pace, breaths, closing tail, lock
def test_clauses_split_at_commas_but_keep_tiny_ones_joined():
    assert voice.clauses("Line up Earths across the Sun, and you'll need one hundred nine of them.") == ["Line up Earths across the Sun,", "and you'll need one hundred nine of them."]
    assert voice.clauses("Yes, it is so.") == ["Yes, it is so."]


def test_every_profile_has_a_tail_and_only_legacy_has_none():
    assert all(p["tail"] >= 1.4 for k, p in voice.PROFILES.items() if k != "legacy") and voice.PROFILES["legacy"]["tail"] == 0
    assert voice.PROFILES["calm"]["target_wpm"] < voice.PROFILES["curious"]["target_wpm"] < voice.PROFILES["energetic"]["target_wpm"]


def test_an_approved_voice_is_never_re_recorded():
    assert voice.locked(PILOT / "script.json")


# ---- parallel render
def test_scenes_render_side_by_side_in_their_own_media_folders_and_all_failures_are_reported(tmp_path, monkeypatch):
    calls = []
    def fake_run(cmd, **k):
        calls.append(cmd); bad = cmd[cmd.index("pipeline.render_scene") + 2] in ("s2", "s4")
        return subprocess.CompletedProcess(cmd, 1 if bad else 0, "", "Traceback\nboom " + cmd[cmd.index("pipeline.render_scene") + 2] if bad else "")
    monkeypatch.setattr(parallel.subprocess, "run", fake_run)
    scenes = [{"id": f"s{i}", "renderer": "manim", "duration": 3.0, "params": {"scene": "X"}} for i in range(1, 6)] + [{"id": "s6", "renderer": "huashu", "duration": 3.0, "params": {}}]
    with pytest.raises(SystemExit) as e: parallel.render_scenes(tmp_path, scenes, 30, jobs=3)
    msg = str(e.value); assert "s2" in msg and "s4" in msg and "s1" not in msg
    assert len(calls) == 6 and all("--media-dir" in c for c in calls if "s6" not in c) and all("--media-dir" not in c for c in calls if c[c.index("pipeline.render_scene") + 2] == "s6")


# ---- music variety
def test_every_style_makes_finite_normalised_audio_and_styles_differ():
    sig = {k: fn(6.0, 3) for k, fn in music.STYLES.items()}
    assert len(sig) >= 9 and all(np.isfinite(x).all() and 0.5 < np.abs(x).max() <= 0.81 for x in sig.values())
    names = list(sig); assert max(abs(np.corrcoef(sig[a], sig[b])[0, 1]) for i, a in enumerate(names) for b in names[i + 1:]) < 0.5


def test_the_seed_changes_the_music_and_the_pick_avoids_styles_already_used(tmp_path):
    assert not np.allclose(music.make_glass(5.0, 1), music.make_glass(5.0, 2))
    for name, style in (("a", "glass"), ("b", "glass"), ("c", "pulse")):
        d = tmp_path / "topics" / name / "video_out" / "audio"; d.mkdir(parents=True); (d / "music.json").write_text(json.dumps({"style": style, "seed": 1}))
    new = tmp_path / "topics" / "new"; new.mkdir()
    assert music.pick_style(new, "wonder") == "drift"                           # glass is used twice: next fitting style
    (new / "script.json").write_text(json.dumps({"music": {"style": "warm"}})); assert music.pick_style(new) == "warm"


def test_reused_music_is_flagged_with_a_fix_and_loop_applies_it_unless_locked(tmp_path):
    for name in ("a", "b"):
        d = tmp_path / "topics" / name / "video_out" / "audio"; d.mkdir(parents=True)
        (d / "music.json").write_text(json.dumps({"style": "surreal", "seed": 1}))
    p = tmp_path / "topics" / "b"; m = {}
    found = review.music_reuse(p, m)
    assert found[0]["severity"] == "major" and found[0]["fix"]["op"] == "music_style" and m["music_style"]["same_as"] == ["a"]
    state_ = {"settings": {"fps": 30, "caption_style": "bold", "score": "bed"}}
    stages, said = loop.apply_fix(p, found[0]["fix"], state_)
    assert stages == ["music_style", "final"] and state_["settings"]["music_style"] == found[0]["fix"]["style"]
    (p / "approved.json").write_text(json.dumps({"locked": ["music"]}))
    with pytest.raises(loop.Refused, match="approved"): loop.apply_fix(p, found[0]["fix"], {"settings": {"score": "bed"}})


# ---- review: effects density, sfx_add
def test_sfx_density_lists_scene_cuts_without_a_sound(pilot):
    cues = json.loads((pilot / "sfx_cues.json").read_text(encoding="utf-8"))
    sc = json.loads((pilot / "scenes.json").read_text(encoding="utf-8"))
    keep = [c for c in cues if not c["at"].startswith("s5.")][:3]
    (pilot / "sfx_cues.json").write_text(json.dumps(keep), encoding="utf-8")
    m = {}; out = review.sfx_density(pilot, m)
    assert "s5" in m["sfx_density"]["scene_cuts_without_sound"] and any("cut to scene s5" in i["what"] for i in out) and any("only 3 sound effects" in i["what"] for i in out)


def test_loop_can_add_a_sound_effect_but_not_on_top_of_another(pilot):
    st = {"settings": {}}; cues = json.loads((pilot / "sfx_cues.json").read_text(encoding="utf-8"))
    new = {"at": "s3.start", "dt": 0.0, "sound": cues[0]["sound"], "weight": 0.9, "why": "scene change"}
    (pilot / "sfx_cues.json").write_text(json.dumps([c for c in cues if not c["at"].startswith("s3")]), encoding="utf-8")     # make room at s3's start
    stages, said = loop.apply_fix(pilot, {"op": "sfx_add", "cue": new}, st)
    assert stages == ["sfx", "final"] and json.loads((pilot / "sfx_cues.json").read_text(encoding="utf-8"))[-1]["weight"] == 0.5
    with pytest.raises(loop.Refused, match="within 0.4s"): loop.apply_fix(pilot, {"op": "sfx_add", "cue": new}, st)


def test_beat_emotions_are_validated_and_add_a_breath_before_the_beat(pilot):
    from pipeline import voice
    s = json.loads((pilot / "script.json").read_text(encoding="utf-8"))
    for b in s["beats"]: b.pop("emotion", None)
    (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8")
    with pytest.raises(studio.StageError, match="emotion"): studio.check_script(pilot, "paper42")
    s["beats"][0]["emotion"] = "sparkly"; (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8")
    with pytest.raises(studio.StageError, match="sparkly"): studio.check_script(pilot, "paper42")
    beats = [{"emotion": "neutral"}, {"emotion": "awe"}, {"emotion": "hush"}]
    assert voice.gap_before(beats, 1, 0.5) == pytest.approx(0.8) and voice.gap_before(beats, 2, 0.5) == pytest.approx(0.85)


def test_metadata_must_carry_thumbnail_text_and_the_thumbnail_and_ab_log_work(pilot, tmp_path, monkeypatch):
    from pipeline import abtest, thumbnail
    m = json.loads((pilot / "metadata.json").read_text(encoding="utf-8")); m.pop("thumbnail", None)
    (pilot / "metadata.json").write_text(json.dumps(m), encoding="utf-8")
    with pytest.raises(studio.StageError, match="thumbnail"): studio.check_metadata(pilot, "paper42")
    m["thumbnail"] = {"big": "42 folds", "small": "to the Moon"}; (pilot / "metadata.json").write_text(json.dumps(m), encoding="utf-8")
    studio.check_metadata(pilot, "paper42")
    assert thumbnail.texts(pilot, m) == ("42 FOLDS", "TO THE MOON")
    from PIL import Image
    img = thumbnail.design(Image.new("RGB", (1080, 1920), (20, 60, 160)), "109X", "EARTHS FIT ACROSS THE SUN")
    assert img.size == (1080, 1920) and thumbnail.design(Image.new("RGB", (1080, 1920)), "1", "x", "landscape").size == (1280, 720)
    monkeypatch.setattr(abtest, "LOG", tmp_path / "ab.json")
    f = abtest.features(pilot); assert f["has_3d"] is False and f["hook_emotion"] == "hook"
    abtest.cmd_log(type("A", (), {"pilot": str(pilot), "video_id": None})())
    abtest.cmd_stats(type("A", (), {"topic": str(pilot), "views": 10, "retention": 70.0, "swipe_away": None, "likes": None, "subs": None})())
    assert abtest.load()["paper42"]["stats"]["retention"] == 70.0


def test_script_needs_an_engine_and_a_reasoned_kokoro_narrator(pilot):
    s = json.loads((pilot / "script.json").read_text(encoding="utf-8"))
    def run(v):
        s["voice"] = v; (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8"); studio.check_script(pilot, "paper42")
    with pytest.raises(studio.StageError, match="engine"): run({"tone": "calm"})
    with pytest.raises(studio.StageError, match="voice.name"): run({"engine": "kokoro", "name": "am_santa", "why": "a long enough reason here"})
    with pytest.raises(studio.StageError, match="why"): run({"engine": "kokoro", "name": "am_michael"})
    run({"engine": "kokoro", "name": "am_michael", "tone": "energetic", "why": "big numbers and a lively hook suit this narrator"})


def test_stereo_bed_is_mono_safe_and_dips_before_an_impact_and_sfx_vary(tmp_path):
    import numpy as np
    from pipeline import mixprep, sfx
    sr = 44100; x = np.random.default_rng(1).standard_normal(sr * 3) * 0.1
    st = mixprep.widen(x, sr); assert np.allclose(st.sum(axis=1) / 2, x, atol=1e-9)          # left+right = the original: nothing cancels on a phone speaker
    g = mixprep.dip_curve(sr * 3, sr, [2.0]); assert g[int(1.9 * sr)] < 0.35 and g[0] == 1.0 and g[-1] == 1.0
    assert [sfx.PITCH_STEPS[k % len(sfx.PITCH_STEPS)] for k in range(3)] == [0, 2, -2]
    assert len(sfx.repitch(np.ones(1000), 12)) < 600 and sfx.repitch(np.ones(10), 0).shape == (10,)
    l, r = sfx.pan_curve("sweep", 100, 0); assert l[0] > r[0] and l[-1] < r[-1] and np.allclose(l ** 2 + r ** 2, 1)


def test_the_approved_voice_is_not_processed_in_the_mix():
    from pipeline import compose
    assert compose.VOICE_CHAIN == "anull" and "loudnorm" in " ".join(compose.audio_parts(1, 2, 3)) and "aresample=48000" in " ".join(compose.audio_parts(1, 2, 3))


def test_opening_sound_rule_and_music_blocklist(monkeypatch, tmp_path):
    from pipeline import sfx, music
    scenes = [{"id": "s1", "start": 0.0, "params": {"marks": {}}}]
    good = [{"at": "s1.start", "dt": 0.0, "role": "riser"}, {"at": "s1.start", "dt": 0.9, "role": "hit_sub"}]
    assert sfx.opening_problems(good, scenes) == []
    assert len(sfx.opening_problems([{"at": "s1.start", "dt": 1.0, "role": "riser"}], scenes)) == 2                  # sweep too late, no hit
    assert sfx.opening_problems(good[:1], scenes) == ["no impact (role hit_sub or hit_big) between 0.5 s and 1.6 s"]
    (tmp_path / "docs").mkdir(); (tmp_path / "docs" / "music_blocklist.json").write_text('{"styles": ["drift"]}')
    monkeypatch.setattr(music.pathlib.Path, "resolve", lambda self: tmp_path / "pipeline" / "music.py" if self.name == "music.py" else self)
    assert music.blocked() == {"drift"}


def test_runtime_is_planned_by_claude_and_must_match_the_script(pilot):
    s = json.loads((pilot / "script.json").read_text(encoding="utf-8"))
    def run(rt):
        s["runtime"] = rt; (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8"); studio.check_script(pilot, "paper42")
    with pytest.raises(studio.StageError, match="runtime.seconds"): run({"seconds": 300, "why": "far too long for the platform limit"})
    with pytest.raises(studio.StageError, match="runtime.why"): run({"seconds": 44, "why": "x"})
    with pytest.raises(studio.StageError, match="agree within 20%"): run({"seconds": 90, "why": "a plan that does not match the written script"})
    run({"seconds": 44, "why": "the doubling rule, three milestones and the payoff"})


def test_idea_sections_runtime_and_perfection_floor(tmp_path, monkeypatch):
    from pipeline import loop
    base = dict(kind="trending", title="T", hook="h", key_number="n", why_viral="w", trend_evidence="e", novelty_evidence="n/a", visual_plan="v", difficulty="easy", runtime_s=45, runtime_why="three steps")
    ideas = [dict(base, title=f"Trend {k}") for k in range(5)] + [dict(base, kind="gem", title=f"Gem {k}", novelty_evidence="a search found two text articles and no Short about it") for k in range(5)]
    f = tmp_path / "ideas.json"; f.write_text(json.dumps({"ideas": ideas}), encoding="utf-8"); monkeypatch.setattr(studio, "ROOT", tmp_path)
    studio.save_ideas(str(f), "cat", [])
    assert [i["kind"] for i in json.loads((tmp_path / ".studio" / "ideas.json").read_text(encoding="utf-8"))["ideas"]].count("gem") == 5
    f.write_text(json.dumps({"ideas": [dict(i, kind="trending") for i in ideas]}), encoding="utf-8")
    with pytest.raises(SystemExit, match="gems"): studio.save_ideas(str(f), "cat", [])
    assert "GEM |" in studio.show_ideas([ideas[7]])[0] and "needs about 45s" in studio.show_ideas([ideas[0]])[0]
    ok = {"score": 90, "blockers": 0, "majors": 0, "floor": 82}; assert loop.stop_reason([ok])[0] == loop.READY
    assert loop.stop_reason([dict(ok, floor=70)]) is None and loop.stop_reason([dict(ok, floor=70)] * 4)[0] == loop.OPEN


def test_streamer_category_guardrails(pilot, tmp_path, monkeypatch):
    from pipeline import streamers
    lst = tmp_path / "streamers.json"; lst.write_text(json.dumps({"streamers": [{"name": "Alex Example"}]}), encoding="utf-8"); monkeypatch.setattr(streamers, "FILE", lst)
    monkeypatch.setattr(studio, "ROOT", tmp_path)
    good = dict(kind="trending", title="The tuna bet", hook="He bet his chair on a fish.", key_number="3 million", why_viral="w", trend_evidence="e", novelty_evidence="n/a", visual_plan="v", difficulty="easy",
                streamer="Alex Example", incident_date="2026-11-02", sources=["https://a.example.com/x", "https://news.example.org/y"], runtime_s=40, runtime_why="setup, escalation, twist, punchline")
    assert streamers.problems(good) == []
    assert any("not on" in p for p in streamers.problems(dict(good, streamer="Someone Else")))
    assert any("2 different sites" in p for p in streamers.problems(dict(good, sources=["https://a.example.com/x", "https://a.example.com/y"])))
    assert any("never retell" in p for p in streamers.problems(dict(good, hook="He was arrested after the stream")))
    cats = studio.with_streamers([{"name": "Space"}]); assert [c["name"] for c in cats].count(streamers.CATEGORY) == 1 and studio.with_streamers(cats) == cats
    assert "Alex Example" in studio.ideas_brief(streamers.CATEGORY) and "at least TWO URLs" in studio.ideas_brief(streamers.CATEGORY)
    lst.write_text(json.dumps({"streamers": []}), encoding="utf-8")
    with pytest.raises(studio.StageError, match="streamer list is empty"): studio.ideas_brief(streamers.CATEGORY)
    lst.write_text(json.dumps({"streamers": [{"name": "Alex Example"}]}), encoding="utf-8")
    f = tmp_path / "i.json"; f.write_text(json.dumps({"ideas": [good, dict(good, title="Bad", hook="a lawsuit followed")]}), encoding="utf-8"); studio.save_ideas(str(f), streamers.CATEGORY, [])
    saved = json.loads((tmp_path / ".studio" / "ideas.json").read_text(encoding="utf-8"))["ideas"]; assert [i["title"] for i in saved] == ["The tuna bet"]
    # script and description guardrails on a pilot whose idea is a streamer incident
    (pilot / "research.json").write_text("{}"); (pilot / "idea.json").write_text(json.dumps(good), encoding="utf-8")
    s = json.loads((pilot / "script.json").read_text(encoding="utf-8")); s["voice"] = {"engine": "kokoro", "name": "am_michael", "tone": "energetic", "why": "a lively narrator suits a funny story"}
    s["runtime"] = {"seconds": 44, "why": "setup, escalation, twist and punchline"}; (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8")
    with pytest.raises(studio.StageError, match="guardrails"): studio.check_script(pilot, "paper42")
    s["incident"] = {"streamer": "Alex Example", "date": "2026-11-02", "sources": good["sources"], "dramatized": True}; s["beats"][1]["voice_name"] = "nobody"
    (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8")
    with pytest.raises(studio.StageError, match="voice_name"): studio.check_script(pilot, "paper42")
    del s["beats"][1]["voice_name"]; (pilot / "script.json").write_text(json.dumps(s), encoding="utf-8"); studio.check_script(pilot, "paper42")
    m = json.loads((pilot / "metadata.json").read_text(encoding="utf-8")); m["thumbnail"] = {"big": "3M", "small": "the fish that cost a chair"}
    (pilot / "metadata.json").write_text(json.dumps(m), encoding="utf-8")
    with pytest.raises(studio.StageError, match="animated dramatization"): studio.check_metadata(pilot, "paper42")
    m["description"] += "\nThis is an animated dramatization with original characters, not real footage."; (pilot / "metadata.json").write_text(json.dumps(m), encoding="utf-8"); studio.check_metadata(pilot, "paper42")


def test_kokoro_one_speed_for_every_beat_and_word_emphasis():
    """The narration uses ONE speed (per-beat speeds made scenes sound slowed down); stress words get louder, nothing else changes."""
    import numpy as np
    from pipeline import voice
    speeds = []

    class Fake:
        def say(self, text, nm, speed, lang):
            speeds.append(speed); n = int(24000 * len(text.split()) / (2.6 * speed)); return 24000, (np.ones(n) * 8000).astype(np.int16)
    beats = [{"id": f"b{i}", "text": " ".join(["word"] * 12), "emotion": "hush" if i % 2 else "neutral"} for i in range(6)]
    voice.synth_all_kokoro(Fake(), beats, "af_bella", voice.PROFILES["curious"], fit=155)
    assert len(set(speeds[-6:])) == 1, speeds                      # the last pass used a single speed for all six beats
    pcm = (np.ones(24000) * 4000).astype(np.int16)
    out, hit = voice.emphasize(pcm, 24000, [("one", 0.1, 0.3), ("two", 0.4, 0.6)], ["Two"])
    assert hit == ["two"] and out[int(0.5 * 24000)] > 4000 and out[int(0.2 * 24000)] == 4000 and len(out) == len(pcm)


def test_state_brief_columns_and_rotation_rule(tmp_path, monkeypatch):
    import sqlite3
    db = tmp_path / "old.sqlite"
    c = sqlite3.connect(db)                                     # a database from before the new columns existed
    c.execute("CREATE TABLE videos(topic_id TEXT PRIMARY KEY, title TEXT, script_hash TEXT UNIQUE, status TEXT DEFAULT 'draft', youtube_id TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")
    c.execute("INSERT INTO videos(topic_id,title,script_hash) VALUES('old','Old video','h1')"); c.commit(); c.close()
    monkeypatch.setattr(state, "DB", db)
    doc = tmp_path / "vt.md"
    doc.write_text("| id | Engine | Best for | Status |\n|---|---|---|---|\n| a | x | y | ready (as renderer) |\n| b | x | y | ready |\n"
                   "| c | x | y | ready |\n| d | x | y | ready |\n| e | x | y | experimental, untested |\n", encoding="utf-8")
    assert state.ready_types(doc) == ["a", "b", "c", "d"]
    assert state.allowed_types(doc) == (["a", "b", "c", "d"], [], [])           # nothing recorded yet, old row survives
    assert state.recent(5, ("topic_id", "title"))[0]["title"] == "Old video"
    for i, (t, look) in enumerate([("a", "l1"), ("b", "l2"), ("c", "l3")]):
        state.set_brief(f"v{i}", visual_type=t, look=look, category="x", hook_type="what-if")
        sqlite3.connect(db).execute("UPDATE videos SET created=? WHERE topic_id=?", (f"2026-12-1{i} 10:00:00", f"v{i}")).connection.commit()
    ok, blocked_types, looks = state.allowed_types(doc)
    assert ok == ["d"] and blocked_types == ["c", "b", "a"] and looks == ["l3", "l2"]   # last 3 types and last 2 looks are blocked
    state.set_brief("v1", visual_type="d")
    assert "d" not in state.allowed_types(doc)[0]                                      # using it blocks it for the next video
    with pytest.raises(ValueError): state.set_brief("v1", colour="red")
    assert state.ready_types()[:3] == ["data-motion", "doodle-sketch", "kinetic-cards"]   # the real catalogue


def test_brief_dry_run_picks_from_allowed_types_and_rotation_fires(tmp_path, monkeypatch):
    from pipeline import brief
    monkeypatch.setattr(state, "DB", tmp_path / "s.sqlite")
    doc = tmp_path / "vt.md"
    doc.write_text("| id | Engine | Best for | Status |\n|---|---|---|---|\n| data-motion | m | n | ready |\n| doodle-sketch | m | n | ready |\n"
                   "| kinetic-cards | m | n | ready |\n| three-scene | m | n | experimental |\n", encoding="utf-8")
    monkeypatch.setattr(state, "VISUAL_DOC", doc)

    def topic(name, needs):
        d = tmp_path / name; d.mkdir()
        (d / "script.json").write_text(json.dumps({"beats": [{"id": f"b{i}", "visual_need": n} for i, n in enumerate(needs)]}), encoding="utf-8")
        return d
    why = "seven of nine beats are quantity growth so the chart-driven type shows it best"
    t1 = topic("t1", ["quantity-growth"] * 3)
    with pytest.raises(brief.BriefError, match="stage 1"): brief.select(t1, "data-motion", "l1", why, "doodle-sketch")
    with pytest.raises(brief.BriefError, match="hook_type"): brief.init(t1, "Math", "nonsense")
    brief.init(t1, "Math", "number-shock")
    with pytest.raises(brief.BriefError, match="not allowed"): brief.select(t1, "three-scene", "l1", why, "data-motion")      # experimental
    with pytest.raises(brief.BriefError, match="rationale"): brief.select(t1, "data-motion", "l1", "short", "doodle-sketch")
    d = brief.select(t1, "data-motion", "l1", why, "doodle-sketch", accent_type="kinetic-cards")
    assert d["chosen_by"] == "claude" and d["rotation_blocked"] == [] and brief.check(t1)["visual_type"] == "data-motion"
    assert json.loads((t1 / "brief.json").read_text(encoding="utf-8"))["visual_rationale"] == why                              # audit trail on disk
    brief.select(t1, "data-motion", "l1", why, "doodle-sketch")                                                                  # re-selecting its own topic is not a repeat

    t2 = topic("t2", ["concept-metaphor"] * 2)
    with pytest.raises(brief.BriefError, match="used in the last"): brief.init(t2, "Mind", "number-shock")                    # hook memory
    brief.init(t2, "Mind", "what-if")
    with pytest.raises(brief.BriefError, match="not allowed"): brief.select(t2, "data-motion", "l2", why, "doodle-sketch")        # rotation fires on a repeat
    with pytest.raises(brief.BriefError, match="look"): brief.select(t2, "doodle-sketch", "l1", why, "data-motion")               # look repeat
    brief.select(t2, "doodle-sketch", "l2", why, "data-motion", chosen_by="user")
    t3 = topic("t3", ["quantity-growth", "bad-need"]); brief.init(t3, "Math", "paradox")
    with pytest.raises(brief.BriefError, match="visual_need"): brief.select(t3, "kinetic-cards", "l3", why, "data-motion")
    assert brief.main(["check", str(t3)]) == 1


def test_contact_sheet_frame_warnings_and_brief_sameness(tmp_path, monkeypatch):
    import subprocess
    from PIL import Image
    flat = tmp_path / "flat.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x0b0f1a:s=1080x1920:r=10:d=6", "-pix_fmt", "yuv420p", str(flat)], check=True)
    sheet = qa.contact_sheet(flat, tmp_path / "sheet.png", every=2.0, cols=3)
    im = Image.open(sheet); assert im.size[0] > 3 * 270 and im.size[1] > 400                       # 3 frames in a row, a real picture
    w = qa.frame_warnings(flat); assert any("flat colour" in x for x in w)                         # 6 s of one colour is flagged
    busy = tmp_path / "busy.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=10:d=4", "-pix_fmt", "yuv420p", str(busy)], check=True)
    assert not any("flat colour" in x for x in qa.frame_warnings(busy))
    monkeypatch.setattr(state, "DB", tmp_path / "s.sqlite")
    t = tmp_path / "topics" / "new"; t.mkdir(parents=True)
    assert "no brief.json" in qa.brief_sameness(t)[0]
    state.set_brief("old1", visual_type="data-motion", look="l1", hook_type="what-if", category="Math")
    (t / "brief.json").write_text(json.dumps({"visual_type": "data-motion", "look": "l2", "hook_type": "paradox", "category": "Math"}), encoding="utf-8")
    msgs = qa.brief_sameness(t)
    assert any(m.startswith("visual_type") for m in msgs) and any(m.startswith("category") for m in msgs) and not any(m.startswith("look") for m in msgs)


def test_duration_in_the_brief_is_measured_never_typed(tmp_path, monkeypatch):
    import json, pytest
    from pipeline import brief, state
    monkeypatch.setattr(state, "DB", tmp_path / "s.sqlite")
    t = tmp_path / "t"
    assert brief.record_duration(t) is None                                  # never creates a brief
    assert "duration_s" not in brief.init(t, "Math", "number-shock")
    with pytest.raises(SystemExit): brief.main(["init", str(t), "--category", "Math", "--hook-type", "what-if", "--duration", "45"])
    assert brief.record_duration(t) is None                                  # no voice yet: no number
    (t / "words.json").write_text(json.dumps({"duration": 60.86}), encoding="utf-8")
    assert brief.record_duration(t) == 60.86 and brief.load(t)["duration_s"] == 60.86
