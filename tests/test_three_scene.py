import json, pathlib, subprocess, sys
import pytest
ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))


def _chromium_ok():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]); b.close()
        return True
    except Exception:
        return False


def test_registry_knows_three_scene_and_it_is_the_ready_default():
    from renderers import REGISTRY, get
    from pipeline import state
    assert "three-scene" in REGISTRY and "three-scene" not in state.ready_types() and "depth-parallax" not in state.ready_types()      # three-scene is ready (user-approved sample 2026-12-21); the others stay experimental
    with pytest.raises(KeyError): get("no-such-type")


@pytest.mark.skipif(not _chromium_ok(), reason="Playwright Chromium with software WebGL is not available")
def test_three_scene_renders_exact_frame_count(tmp_path):
    from renderers import three_scene
    scene = {"id": "t", "renderer": "three-scene", "start": 0.0, "end": 1.0, "duration": 1.0,
             "params": {"kind": "scale_ladder", "look": "blueprint-dark", "seed": 1, "min_value": 1.0, "unit_per_decade": 1.5, "spacing": 5,
                        "levels": [{"label": ["a", "1"], "value": 1.0}, {"label": ["b", "100"], "value": 100.0}, {"label": ["c", "1e4"], "value": 1e4}]}}
    out = three_scene.render(scene, tmp_path, 10, size=(270, 480), out=tmp_path / "t.mp4")
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames,width,height", "-of", "json", str(out)],
                       capture_output=True, text=True, check=True)
    s = json.loads(r.stdout)["streams"][0]
    assert (s["nb_read_frames"], s["width"], s["height"]) == ("10", 270, 480)


def test_threejs_is_present_pinned_and_not_gitignored(tmp_path):
    import pytest, subprocess
    from renderers import three_scene
    f = three_scene.check_three()
    root = f.parents[3]
    assert subprocess.run(["git", "check-ignore", "-q", str(f)], cwd=root).returncode == 1     # 1 = not ignored, so it is pushed
    bad = tmp_path / "three.module.min.js"; bad.write_bytes(f.read_bytes() + b" ")
    with pytest.raises(RuntimeError, match="not the pinned"): three_scene.check_three(bad)
    with pytest.raises(RuntimeError, match="missing"): three_scene.check_three(tmp_path / "gone.js")
