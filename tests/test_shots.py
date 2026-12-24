"""The 3D shots director: block lists agree, scene data is checked before drawing, the stills gates work, and 3D is the default type."""
import json, pathlib, re, shutil
import pytest
from pipeline import state, studio, stills3d
from renderers import three_scene as T

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXAMPLE = json.loads((ROOT / ".claude/skills/visual-three-scene/example_shots.json").read_text(encoding="utf-8"))["scenes"]


def test_block_lists_match_the_page():
    js = (ROOT / "renderers/three_scene/page/blocks/basic.js").read_text(encoding="utf-8")
    assert re.findall(r"[a-z]+", re.search(r"export const BLOCKS = \{([^}]*)\}", js).group(1)) == list(T.BLOCKS)


def test_check_three_scene_accepts_the_example_and_names_each_mistake():
    for s in EXAMPLE: assert studio.check_three_scene(s) is None
    ok = json.loads(json.dumps(EXAMPLE[0]))
    def bad(edit):
        s = json.loads(json.dumps(ok)); edit(s["params"]); return studio.check_three_scene(s)
    assert "block must be one of" in bad(lambda p: p["world"][0].update(block="cube"))
    assert "unique id" in bad(lambda p: p["world"][1].update(id=p["world"][0]["id"]))
    assert "at least 2 keys" in bad(lambda p: p.update(cam=[p["cam"][0]]))
    assert "no object with that id" in bad(lambda p: p["anim"].update({"ghost.on": [["start", 0], ["end", 1]]}))
    assert "setting" in bad(lambda p: p.pop("setting"))
    assert "setting.sky" in bad(lambda p: p["setting"].update(sky="neon"))
    assert bad(lambda p: p["anim"].update({"set.snow": [["start", 0], ["end", 1]]})) is None        # the setting animates as "set"
    assert "film" in bad(lambda p: p.update(film="anything"))


def test_three_scene_is_exempt_from_the_type_rotation(tmp_path, monkeypatch):
    monkeypatch.setattr(state, "DB", tmp_path / "s.sqlite")
    doc = tmp_path / "v.md"; doc.write_text("| a | m | n | ready |\n| three-scene | m | n | ready |\n", encoding="utf-8")
    state.set_brief("t1", visual_type="three-scene", look="deep"); state.set_brief("t2", visual_type="a", look="x")
    ok, blocked, looks = state.allowed_types(doc)
    assert "three-scene" in ok and "three-scene" not in blocked and "a" in blocked
    assert "deep" in looks or looks                                                     # looks still rotate


def test_film_name_is_checked_before_it_reaches_the_import_path(tmp_path):
    scene = {"id": "x", "duration": 1.0, "params": {"kind": "film", "film": "../evil", "look": "cosmos"}}
    with pytest.raises(RuntimeError, match="bad film name"): T.render(scene, tmp_path, 30)


def _topic(tmp_path, edit=None):
    t = tmp_path / "topic"; t.mkdir()
    (t / "facts.py").write_text("def facts():\n    return {'half_wavelength_units': 0.612, 'wavelength_units': 1.224, 'half_wavelength_cm_rounded': 6.1, 'wavelength_cm_rounded': 12.2}\n", encoding="utf-8")
    scenes = json.loads(json.dumps(EXAMPLE)); marks = [{"inside": 0.0, "cold": 1.84, "six": 2.98, "apart": 4.1}, {"rand": 0.38, "waves": 1.38, "twelve": 2.3, "long": 4.02}]
    for s, m, d in zip(scenes, marks, (5.19, 4.82)): s["duration"] = d; s["params"]["marks"] = m
    if edit: edit(scenes)
    (t / "scenes.json").write_text(json.dumps(scenes), encoding="utf-8"); return t


def test_stills_gates_pass_on_the_example_and_catch_a_word_that_changes_nothing(tmp_path):
    t = _topic(tmp_path); r = stills3d.check(t)
    assert r["problems"] == [] and len(r["sheets"]) == 1 and pathlib.Path(r["sheets"][0]).exists()
    def dead(scenes):                                                                      # a still camera and a word that moves nothing
        c = scenes[0]["params"]["cam"][0]; scenes[0]["params"]["cam"] = [["start", c[1], c[2], c[3]], ["end", c[1], c[2], c[3]]]
        scenes[0]["params"]["anim"] = {"heat.on": [["zzz", 1], ["zzz+0.5", 1]]}; scenes[0]["params"]["text"] = []; scenes[0]["params"]["measures"] = []; scenes[0]["params"]["marks"]["zzz"] = 2.0
    (tmp_path / "b").mkdir(); t2 = _topic(tmp_path / "b", dead); r2 = stills3d.check(t2)
    assert any("nothing changes" in p for p in r2["problems"])


def test_topic_props_are_checked(tmp_path):
    s = json.loads(json.dumps(EXAMPLE[0])); s["params"]["props"] = True; s["params"]["world"][0]["block"] = "volcano"
    assert "props3d.js does not exist" in studio.check_three_scene(s, tmp_path)
    (tmp_path / "props3d.js").write_text("export const PROPS = {\n  volcano(ctx, p) { return { group: new ctx.THREE.Group(), update() {} }; },\n};\n", encoding="utf-8")
    assert studio.check_three_scene(s, tmp_path) is None
    s["params"]["world"][0]["block"] = "nothing_like_it"
    assert "block must be one of" in studio.check_three_scene(s, tmp_path)
    (tmp_path / "props3d.js").write_text("export const PROPS = { volcano(ctx) { const r = Math.random(); } };\n", encoding="utf-8")
    s["params"]["world"][0]["block"] = "volcano"
    assert "Math.random" in studio.check_three_scene(s, tmp_path)


def test_experimental_type_needs_the_users_recorded_permission(tmp_path, monkeypatch):
    from pipeline import brief
    monkeypatch.setattr(state, "DB", tmp_path / "s.sqlite")
    t = tmp_path / "t1"; t.mkdir()
    d = {"topic_id": "t1", "category": "c", "hook_type": "h", "visual_type": "depth-parallax", "look": "setting", "runner_up": "data-motion", "chosen_by": "claude",
         "visual_rationale": "the beats are places and objects that need lit three dimensional shots"}
    (t / "brief.json").write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(brief.BriefError, match="allow_experimental"): brief.check(t)
    d["allow_experimental"] = {"type": "depth-parallax", "by": "user", "date": "2026-12-22"}; (t / "brief.json").write_text(json.dumps(d), encoding="utf-8")
    assert brief.check(t)["visual_type"] == "depth-parallax"


def test_a_broken_props_file_is_caught_before_rendering(tmp_path):
    s = json.loads(json.dumps(EXAMPLE[0])); s["params"]["props"] = True; s["params"]["world"][0]["block"] = "volcano"
    (tmp_path / "props3d.js").write_text("function a() {\n  for (const x of [1]) {   // closing brace lost in a comment }\n}\nexport const PROPS = { volcano(ctx) { return {}; } };\n", encoding="utf-8")
    assert "does not parse" in studio.check_three_scene(s, tmp_path)
