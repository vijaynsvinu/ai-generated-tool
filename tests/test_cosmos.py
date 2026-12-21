"""cosmos scenes (three-scene kind): the caption gate, and the picture changes on the spoken word."""
import io, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
import pytest
from PIL import Image
from renderers import three_scene

R = {"sun": 696340, "earth": 6371, "jupiter": 69911, "arcturus": 17700000, "betelgeuse": 532000000}


def scene(py=96, cam_y=0.0):
    return {"id": "t", "duration": 2.0, "renderer": "three-scene", "params": {
        "kind": "cosmos", "look": "cosmos", "r": R, "marks": {"word": 1.0},
        "cam": [["start", 0, cam_y, 0.0025], ["end", 0, cam_y, 0.0025]],
        "text": [{"at": "word", "text": "HELLO", "py": py, "size": 200}]}}


def test_brief_pass_through_is_allowed_but_resting_is_not():
    fps = 30
    assert three_scene.resting_in_captions({"sun": list(range(10))}, fps) == []                 # 0.33 s: the camera moving past
    assert three_scene.resting_in_captions({"sun": list(range(20))}, fps)                       # 0.67 s: resting there
    assert three_scene.resting_in_captions({"sun": list(range(10)) + list(range(20, 30))}, fps) == []


def test_picture_changes_on_the_word(tmp_path):
    a, b = tmp_path / "a.png", tmp_path / "b.png"
    three_scene.render(scene(), tmp_path, 10, size=(270, 480), out=tmp_path / "o.mp4", stills={8: a, 15: b})
    before, after = (np.asarray(Image.open(f).convert("L"), np.int16) for f in (a, b))
    assert before.mean() > 10                                                                   # the Sun is on screen
    assert (np.abs(after - before)[:80] > 60).sum() > 100                                       # the word appeared at the top


@pytest.mark.parametrize("bad", [scene(py=1300), scene(cam_y=1.6)], ids=["text", "subject"])
def test_render_fails_when_something_rests_under_the_captions(tmp_path, bad):
    with pytest.raises(RuntimeError, match="under the captions"):
        three_scene.render(bad, tmp_path, 10, size=(270, 480), out=tmp_path / "o.mp4")
    assert not (tmp_path / "o.mp4").exists()


def test_render_fails_when_a_word_changes_nothing(tmp_path):
    s = scene(); s["params"]["text"] = []; s["params"]["anim"] = {"dim": [["word", 0], ["end", 0]]}
    with pytest.raises(RuntimeError, match="nothing changes on the word"):
        three_scene.render(s, tmp_path, 10, size=(270, 480), out=tmp_path / "o.mp4")
    assert not (tmp_path / "o.mp4").exists()
