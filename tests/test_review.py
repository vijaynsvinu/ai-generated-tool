import json, pathlib, shutil, subprocess, sys, wave
import numpy as np
import pytest
ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import gemini_review, loop, review, sfx_check

PILOT = ROOT / "pilots" / "paper42"


@pytest.fixture
def pilot(tmp_path):
    p = tmp_path / "pilot"; shutil.copytree(PILOT, p, ignore=shutil.ignore_patterns("video_out", "stills", "approved.json"))
    return p


def state():
    return {"settings": {"fps": 60, "look": "classic", "caption_style": "bold", "score": "bed"}, "rounds": []}


def test_numbers_and_digits_count_as_the_same_words():
    w = lambda s: [{"word": x, "start": i, "end": i + 1} for i, x in enumerate(s.split())]
    share, diffs = review.compare_words(w("Twenty-seven folds, past the Moon."), w("27 folds past the Moon"))
    assert share == 1.0 and not diffs
    share, diffs = review.compare_words(w("Thirty past the edge of space"), w("Thirty past the hedge of space"))
    assert share < 1 and diffs[0][1:] == ("edge", "hedge")


def test_long_pause_is_found_but_not_leading_silence():
    sr = 16000; tone = 0.3 * np.sin(np.arange(sr) * 0.1)
    x = np.concatenate([np.zeros(2 * sr), tone, np.zeros(int(1.2 * sr)), tone, np.zeros(sr)])
    found = review.pauses(x, sr)
    assert len(found) == 1 and abs(found[0][0] - 3.0) < 0.05 and abs(found[0][1] - 1.2) < 0.05


def test_captions_of_the_pilot_sit_inside_the_safe_zone():
    wj = json.loads((PILOT / "words.json").read_text(encoding="utf-8"))
    caps = review.caption_layout(wj["words"], "bold", wj["duration"])
    assert caps and all(review.SAFE_TOP <= c["box"][1] and c["box"][3] <= review.SAFE_BOTTOM for c in caps)


def test_approved_scene_and_approved_sound_are_never_changed(pilot):
    scenes = json.loads((pilot / "scenes.json").read_text(encoding="utf-8")); scenes[0]["approved"] = True
    loop.write(pilot / "scenes.json", scenes)
    loop.write(pilot / "approved.json", {"locked": ["sfx", "voice"]})
    before = (pilot / "scenes.json").read_text(encoding="utf-8"), (pilot / "sfx_cues.json").read_text(encoding="utf-8")
    for fix in ({"op": "scene_param", "scene": "s1", "key": "x", "value": 1}, {"op": "rerender", "scene": "s1"},
                {"op": "sfx_cue", "index": 5, "set": {"weight": 0.1}}, {"op": "voice_speed", "value": 1.3},
                {"op": "scene_param", "scene": "s3", "key": "run_time", "value": 1}):
        with pytest.raises(loop.Refused):
            loop.apply_fix(pilot, fix, state())
    assert before == ((pilot / "scenes.json").read_text(encoding="utf-8"), (pilot / "sfx_cues.json").read_text(encoding="utf-8"))


def test_at_most_three_fixes_and_no_flip_flopping(pilot):
    st = state()
    issues = [{"severity": "major", "what": f"cue {i} loud", "source": "measured",
               "fix": {"op": "sfx_cue", "index": i, "set": {"weight": 0.2}}} for i in range(5)]
    stages, applied, _ = loop.pick_fixes(pilot, issues, st)
    assert len(applied) == 3 and stages == ["sfx", "final"]
    with pytest.raises(loop.Refused):                                   # putting the old value back is refused
        loop.apply_fix(pilot, {"op": "sfx_cue", "index": 0, "set": {"weight": 0.5}}, st)


def test_stop_rules():
    r = lambda score, b=0, m=0: {"score": score, "blockers": b, "majors": m}
    assert loop.stop_reason([r(90)])[0] == loop.READY
    assert loop.stop_reason([r(80)]) is None and loop.stop_reason([r(90, m=1)]) is None
    assert "no improvement" in loop.stop_reason([r(70, m=2), r(70, m=2)])[1]
    assert loop.stop_reason([r(70, m=3), r(70, m=2)]) is None
    assert "4 rounds" in loop.stop_reason([r(10, m=4), r(20, m=3), r(30, m=2), r(40, m=1)])[1]
    assert "2 rounds" in loop.stop_reason([r(10, m=4), r(20, m=3)], max_rounds=2)[1]
    assert "approved" not in loop.READY + loop.OPEN


def test_score_needs_a_frame_review_and_stale_scores_are_rejected(tmp_path):
    measured = [review.issue(1, "major", "x", "code")]
    data = {"round": 1, "video": "final.mp4", "video_sha": "abc", "settings": {}, "metrics": {}, "measured_issues": measured}
    assert review.write_review(tmp_path, data, None)["score"] is None
    (tmp_path / "judged.json").write_text(json.dumps({"video_sha": "abc", "scores": {k: 90 for k in review.RUBRIC},
                                                       "issues": [{"time": 2, "severity": "minor", "what": "y", "knob": "code"}]}))
    r = review.write_review(tmp_path, data, review.load_judged(tmp_path, "abc"))
    assert r["score"] == 85 and [i["source"] for i in r["issues"]] == ["measured", "judged"]
    with pytest.raises(SystemExit):
        review.load_judged(tmp_path, "other")


def wav(path, x, sr=44100):
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def test_sfx_check_finds_missing_stale_and_loud_effects(pilot):
    aud = pilot / "video_out" / "audio"; aud.mkdir(parents=True); sr = 44100
    loop.write(pilot / "sfx_cues.json", [{"at": "s1.start", "dt": 1.0, "sound": "a"}, {"at": "s1.start", "dt": 3.0, "sound": "b"}])
    loop.write(aud / "sfx_log.json", {"cues": [{"t": 1.0}, {"t": 2.0}]})            # second one is stale
    x = np.zeros(5 * sr); x[sr:sr + sr // 5] = 0.5; wav(aud / "sfx.wav", x)            # second one is silent
    v = np.zeros(5 * sr); v[sr // 2:2 * sr] = 0.1; wav(aud / "voice.wav", v)          # first one is louder than the voice
    said = " | ".join(i["what"] for i in sfx_check.check(pilot)[0])
    assert "louder than the voice" in said and "its mark is now 3.00s" in said and "inaudible" in said


def test_frozen_picture_is_reported(pilot):
    clips = pilot / "video_out" / "clips"; clips.mkdir(parents=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=navy:s=108x192:r=10:d=5", "-pix_fmt", "yuv420p", str(clips / "s1.mp4")], check=True)
    found, _ = review.frozen_checks(pilot)
    assert found and found[0]["severity"] == "major" and found[0]["source"] == "measured"


def test_gemini_is_off_without_a_key_and_sends_nothing(monkeypatch, tmp_path):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    (tmp_path / "v.mp4").write_bytes(b"x")
    def post(*a, **k): raise AssertionError("must not send")
    with pytest.raises(SystemExit):
        gemini_review.critique(tmp_path / "v.mp4", post=post)
