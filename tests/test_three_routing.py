"""The three.js types go through pipeline.render_scene + clips.normalize + parallel.render_scenes like every other renderer."""
import json, pathlib, subprocess, sys
import pytest
ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from tests.test_three_scene import _chromium_ok

FACTS = '''def facts():
    return {"earth_km": 6371.0, "jupiter_km": 69911.0, "sun_km": 695700.0, "h0": 1e-4, "h1": 1e-1, "h2": 1e2}
'''


def topic(tmp_path, fps):
    t = tmp_path / "topics" / "demo"; t.mkdir(parents=True); (t / "facts.py").write_text(FACTS, encoding="utf-8")
    def sc(i, renderer, params): return {"id": f"s{i}", "renderer": renderer, "beats": [f"b{i}"], "start": float(i - 1), "end": float(i), "duration": 1.0, "params": params}
    scenes = [
        sc(1, "three-scene", {"kind": "scale_ladder", "look": "blueprint-dark", "min_value": "fact:h0", "unit_per_decade": 1.5, "spacing": 5,
                              "levels": [{"label": ["a", "x"], "value": "fact:h0"}, {"label": ["b", "y"], "value": "fact:h1"}, {"label": ["c", "z"], "value": "fact:h2"}]}),
        sc(2, "3d-comparison", {"objects": [{"name": "Earth", "kind": "earth", "radius": "fact:earth_km"}, {"name": "Jupiter", "kind": "jupiter", "radius": "fact:jupiter_km"},
                                             {"name": "Sun", "kind": "sun", "radius": "fact:sun_km"}]}),
        sc(3, "depth-parallax", {"kind": "diorama", "look": "dusk-diorama", "seed": 2}),
    ]
    (t / "scenes.json").write_text(json.dumps(scenes), encoding="utf-8")
    return t, scenes


def frames(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames,width,height", "-of", "json", str(path)],
                       capture_output=True, text=True, check=True)
    s = json.loads(r.stdout)["streams"][0]; return int(s["nb_read_frames"]), s["width"], s["height"]


def test_fact_strings_are_resolved_and_comparison_layout_is_computed(tmp_path):
    from renderers.base import resolve_facts
    from renderers.three_comparison import layout
    t, scenes = topic(tmp_path, 5)
    p = resolve_facts(scenes[1]["params"], t)
    assert p["objects"][2]["radius"] == 695700.0
    L = layout(p); o = {x["name"]: x for x in L["objects"]}
    assert o["Earth"]["radius"] == 1.0 and abs(o["Sun"]["radius"] - 695700 / 6371) < 1e-9 and o["Jupiter"]["label"][1].startswith("11.0")
    assert L["view_end"] >= 2 * o["Sun"]["radius"] / 0.5625                       # the biggest object fits across the 9:16 frame
    with pytest.raises(KeyError): resolve_facts({"v": "fact:nope"}, t)


@pytest.mark.skipif(not _chromium_ok(), reason="Playwright Chromium with software WebGL is not available")
def test_three_types_render_through_render_scene_and_parallel(tmp_path):
    from pipeline import parallel
    t, scenes = topic(tmp_path, 5)
    for sid in ("s1", "s2"):                                                      # the real CLI, as pipeline.make runs it
        r = subprocess.run([sys.executable, "-m", "pipeline.render_scene", str(t), sid, "--fps", "5"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-800:]
        assert frames(t / "video_out" / "clips" / f"{sid}.mp4") == (5, 1080, 1920)   # normalize made exactly round(1 s x 5 fps) frames at 1080x1920
    parallel.render_scenes(t, [scenes[2]], 5, jobs=2)                             # the dispatcher path pipeline.make uses
    assert frames(t / "video_out" / "clips" / "s3.mp4") == (5, 1080, 1920)


def test_timing_does_not_flag_long_camera_scenes_but_still_flags_other_long_renderers(tmp_path):
    from pipeline.timing import build
    t = tmp_path / "t"; t.mkdir()
    (t / "script.json").write_text(json.dumps({"beats": [{"id": "b1", "text": "one two"}]}), encoding="utf-8")
    (t / "words.json").write_text(json.dumps({"duration": 12.0, "beats": [{"id": "b1", "start": 0.0, "end": 12.0, "words": []}]}), encoding="utf-8")
    def run(renderer, extra):
        (t / "scenes.json").write_text(json.dumps([{"id": "s1", "renderer": renderer, "beats": ["b1"], "params": extra}]), encoding="utf-8")
        return build(t)[3]
    assert run("three-scene", {"kind": "scale_ladder"}) == []                    # 12 s, camera moves the whole time
    assert run("3d-comparison", {}) == [] and run("depth-parallax", {}) == []
    assert any("cannot tell" in m for m in run("kinetic-cards", {}))               # a long scene of another type is still flagged
