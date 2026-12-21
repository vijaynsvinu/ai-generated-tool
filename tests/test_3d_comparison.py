import json, pathlib, subprocess, sys
import pytest
ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from tests.test_three_scene import _chromium_ok


def test_3d_comparison_registered_but_not_ready():
    from renderers import REGISTRY
    from pipeline import state
    assert "3d-comparison" in REGISTRY and "3d-comparison" not in state.ready_types()


@pytest.mark.skipif(not _chromium_ok(), reason="Playwright Chromium with software WebGL is not available")
def test_3d_comparison_renders_exact_frame_count(tmp_path):
    from renderers import three_comparison
    objs = [{"name": "a", "kind": "earth", "radius": 1.0, "x": 3, "y": 0, "label": ["A", "1x"], "label_side": "right"},
            {"name": "b", "kind": "jupiter", "radius": 5.0, "x": -4, "y": 10, "label": ["B", "5x"]}]
    scene = {"id": "c", "renderer": "3d-comparison", "start": 0.0, "end": 1.0, "duration": 1.0,
             "params": {"objects": objs, "view_start": 20, "view_end": 60, "center_start_y": 3, "center_end_y": 10}}
    out = three_comparison.render(scene, tmp_path, 10, size=(270, 480), out=tmp_path / "c.mp4")
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames,width,height", "-of", "json", str(out)],
                       capture_output=True, text=True, check=True)
    s = json.loads(r.stdout)["streams"][0]
    assert (s["nb_read_frames"], s["width"], s["height"]) == ("10", 270, 480)


def test_huge_size_ratio_never_goes_blank(tmp_path):
    """A star 764x the Sun puts the camera past 4000 units (old far plane) and the old camera path left the middle of the move empty."""
    from renderers import three_comparison
    import pytest
    from PIL import Image
    from tests.test_three_scene import _chromium_ok
    if not _chromium_ok(): pytest.skip("Playwright Chromium not installed")
    objs = [{"name": "Sun", "kind": "sun", "radius": 1, "x": 0, "label": ["", ""]}, {"name": "Star", "kind": "sun", "radius": 764, "x": 0, "label": ["", ""]}]
    scene = {"id": "t", "duration": 1.0, "params": {"objects": objs, "view_start": 10.0, "center_start_y": 0.0}}
    shots = {i: str(tmp_path / f"{i}.png") for i in (0, 5, 9)}
    three_comparison.render(scene, tmp_path, 10, size=(270, 480), out=tmp_path / "t.mp4", stills=shots)
    for i, p in shots.items():
        im = Image.open(p).convert("RGB"); bg = im.getpixel((2, 470))
        seen = sum(1 for px in im.getdata() if sum(abs(a - b) for a, b in zip(px, bg)) > 40)
        assert seen > 10, f"frame {i} is empty"
