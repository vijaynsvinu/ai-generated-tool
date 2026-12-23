"""3d-cutaway: its own visual type on the three-scene engine. Experimental, so never chosen unless the user allows it; its data is checked before drawing."""
import json
from pipeline import state, studio, stills3d, timing
from renderers import REGISTRY, canonical

BASE = {"kind": "film", "film": "shots", "look": "cosmos", "setting": {"sky": "day", "ground": "none"},
        "world": [{"id": "obj", "block": "sphere", "kind": "glass", "cut": {"normal": [0, 0, 1], "cap": "#ff6a2a"}}],
        "cam": [["start", [0, 2, 6], [0, 1, 0], 40], ["end", [0, 2, 5], [0, 1, 0], 40]], "anim": {"obj.cut": [["start", 0], ["end", 1]]}}


def scene(**params):
    return {"id": "c1", "renderer": "3d-cutaway", "params": {**json.loads(json.dumps(BASE)), **params}}


def test_registered_routed_and_experimental():
    assert "3d-cutaway" in REGISTRY and canonical("3d-cutaway") == "3d-cutaway"
    assert "3d-cutaway" not in state.ready_types()                     # never picked automatically
    assert "3d-cutaway" in timing.CAMERA_TYPES and "3d-cutaway" in stills3d.SHOTS_TYPES


def test_check_cutaway_accepts_good_data_and_names_mistakes():
    assert studio.check_cutaway(scene()) is None
    plain = scene(); plain["params"]["world"][0].pop("cut")
    assert studio.check_cutaway(plain) is None                          # a close-up scene may show a part without opening anything
    bad = scene(); bad["params"]["world"][0]["cut"] = {"normal": [0, 1]}
    assert "normal" in studio.check_cutaway(bad)
    assert "id must name" in studio.check_cutaway(scene(labels=[{"at": "start", "id": "ghost", "text": "X"}]))
    assert "side" in studio.check_cutaway(scene(labels=[{"at": "start", "id": "obj", "text": "X", "side": "up"}]))
    assert studio.check_cutaway(scene(labels=[{"at": "start", "id": "obj", "text": "X", "side": "right"}])) is None


def test_three_scene_scenes_never_load_the_cutaway_tools():
    js = (studio.ROOT / "renderers/three_scene/page/cutaway.js").read_text(encoding="utf-8")
    assert "export const wanted" in js
    shots = (studio.ROOT / "renderers/three_scene/page/films/shots.js").read_text(encoding="utf-8")
    assert "if (cutawayWanted(P)) cut = makeCutaway" in shots          # switched on only by cut / explode / ghost / labels
