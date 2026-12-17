"""Tests for: arrow menu, two-path studio (cli / claude-code), voice pace + closing tail, parallel render, music styles, review checks."""
import io, json, pathlib, shutil, subprocess, sys
import numpy as np
import pytest
ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import catalog, loop, music, parallel, qa, review, state, studio, tui, voice

PILOT = ROOT / "pilots" / "paper42"


@pytest.fixture
def pilot(tmp_path, monkeypatch):
    root = tmp_path / "pilots"; root.mkdir()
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
    with pytest.raises(SystemExit) as e: parallel.render_scenes(tmp_path, scenes, 30, "enhanced", jobs=3)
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
        d = tmp_path / "pilots" / name / "video_out" / "audio"; d.mkdir(parents=True); (d / "music.json").write_text(json.dumps({"style": style, "seed": 1}))
    new = tmp_path / "pilots" / "new"; new.mkdir()
    assert music.pick_style(new, "wonder") == "drift"                           # glass is used twice: next fitting style
    (new / "script.json").write_text(json.dumps({"music": {"style": "warm"}})); assert music.pick_style(new) == "warm"


def test_reused_music_is_flagged_with_a_fix_and_loop_applies_it_unless_locked(tmp_path):
    for name in ("a", "b"):
        d = tmp_path / "pilots" / name / "video_out" / "audio"; d.mkdir(parents=True)
        (d / "music.json").write_text(json.dumps({"style": "surreal", "seed": 1}))
    p = tmp_path / "pilots" / "b"; m = {}
    found = review.music_reuse(p, m)
    assert found[0]["severity"] == "major" and found[0]["fix"]["op"] == "music_style" and m["music_style"]["same_as"] == ["a"]
    state_ = {"settings": {"fps": 30, "look": "enhanced", "caption_style": "bold", "score": "bed"}}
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
