"""stickman-25d: its own visual type on the three-scene engine, experimental, with its character data checked before drawing."""
from pipeline import state, studio, stills3d, timing, brief
from renderers import REGISTRY


def scene(**person):
    return {"id": "s1", "renderer": "stickman-25d", "params": {"kind": "film", "film": "shots", "look": "cosmos", "setting": {"sky": "day", "ground": "field"},
            "world": [{"id": "a", "block": "person", "at": [0, 0, 0], **person}], "cam": [["start", [0, 1.5, 6], [0, 1, 0], 42], ["end", [0, 1.5, 5], [0, 1, 0], 42]],
            "anim": {"a.face": [["start", 0], ["end", 2]]}}}


def test_registered_routed_and_experimental():
    assert "stickman-25d" in REGISTRY and "stickman-25d" not in state.ready_types()
    assert "stickman-25d" in timing.CAMERA_TYPES and "stickman-25d" in stills3d.SHOTS_TYPES


def test_character_data_is_checked():
    assert studio.check_stickman(scene()) is None and studio.check_three_scene(scene(), None, ("person",)) is None
    assert "block must be one of" in studio.check_three_scene(scene())                 # persons only exist for this type
    assert "hat" in studio.check_stickman(scene(hat="fez"))
    assert "outfit" in studio.check_stickman(scene(outfit="armour"))


def test_other_scenes_never_load_the_characters():
    shots = (studio.ROOT / "renderers/three_scene/page/films/shots.js").read_text(encoding="utf-8")
    assert 'o.block === "person") ? (await import("/characters.js")).CAST : {}' in shots
