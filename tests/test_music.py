import json, pathlib, subprocess, sys, tempfile, shutil, wave
import numpy as np
ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import music_plan, music_arc, music_check

PILOT = ROOT / "pilots" / "paper42"
SR = 44100

def fake_voice(words, path, rms_db=-18.0):
    """Stand-in narration: speech-shaped bursts at the real word times, scaled to a realistic speech level."""
    n = int(words["duration"] * SR); x = np.zeros(n); r = np.random.default_rng(0)
    for q in words["words"]:
        a, b = int(q["start"] * SR), int(q["end"] * SR); t = np.arange(b - a) / SR
        x[a:b] += (np.sin(2 * np.pi * 140 * t) * .5 + np.sin(2 * np.pi * 280 * t) * .3 + r.standard_normal(b - a) * .05) * np.hanning(b - a)
    sp = x != 0; x *= 10 ** (rms_db / 20) / np.sqrt((x[sp] ** 2).mean())
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())

def test_drop_is_on_a_bar_line():
    plan = music_plan.build(PILOT)
    d = next(c for c in plan["cues"] if c["kind"] == "drop")
    assert d["grid_err_ms"] < 5
    assert 100 <= plan["bpm"] <= 150

def test_music_is_deterministic_and_loud_enough_not_clipping():
    plan = music_plan.build(PILOT)
    a, b = music_arc.render(plan), music_arc.render(plan)
    assert np.array_equal(a, b) and np.abs(a).max() < 0.95
    plan["seed"] = 2
    assert not np.array_equal(a, music_arc.render(plan))       # a different seed gives a different track (variety)

def test_full_check_passes_on_pilot():
    with tempfile.TemporaryDirectory() as t:
        p = pathlib.Path(t) / "pilot"; shutil.copytree(PILOT, p, ignore=shutil.ignore_patterns("video_out", "stills"))
        aud = p / "video_out" / "audio"; aud.mkdir(parents=True)
        plan = music_plan.build(p); (aud / "music_plan.json").write_text(json.dumps(plan))
        music_arc.write_wav(aud / "music.wav", music_arc.render(plan))
        fake_voice(json.loads((p / "words.json").read_text(encoding="utf-8")), aud / "voice.wav")
        assert music_check.check(p)
