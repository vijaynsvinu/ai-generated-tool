import json, pathlib, subprocess, sys
import pytest
ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from tests.test_three_scene import _chromium_ok


def test_depth_parallax_registered_but_not_ready():
    from renderers import REGISTRY
    from pipeline import state
    assert "depth-parallax" in REGISTRY and "depth-parallax" not in state.ready_types()


@pytest.mark.skipif(not _chromium_ok(), reason="Playwright Chromium with software WebGL is not available")
def test_depth_parallax_renders_exact_frame_count(tmp_path):
    from renderers import depth_parallax
    scene = {"id": "d", "renderer": "depth-parallax", "start": 0.0, "end": 1.0, "duration": 1.0, "params": {"kind": "diorama", "look": "dusk-diorama", "seed": 3}}
    out = depth_parallax.render(scene, tmp_path, 10, size=(270, 480), out=tmp_path / "d.mp4")
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames,width,height", "-of", "json", str(out)],
                       capture_output=True, text=True, check=True)
    s = json.loads(r.stdout)["streams"][0]
    assert (s["nb_read_frames"], s["width"], s["height"]) == ("10", 270, 480)
