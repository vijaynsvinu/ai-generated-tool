"""Contract every renderer in renderers/ follows.

    render(scene: dict, topic_dir: pathlib.Path, fps: int, **opts) -> pathlib.Path

* scene = one entry of <topic>/scenes.json (already timed by pipeline.timing: start, end, duration, params, marks).
* Returns the path of a raw mp4 for that scene. The caller (pipeline.render_scene) then runs
  pipeline.clips.normalize, which makes it exactly round(duration * fps) frames.
* Must be a pure function of the scene + facts.py: no clock, no network, no randomness without a seed.
* Never write outside <topic_dir>/video_out (and the engine's own gitignored project folder).
"""
import json, pathlib


def write_scene_json(scene, topic_dir, fps):
    """Write the resolved scene to <topic>/video_out/scene_<id>.json and return its path (passed as SCENE_JSON)."""
    out = pathlib.Path(topic_dir) / "video_out"; out.mkdir(parents=True, exist_ok=True)
    path = out / f"scene_{scene['id']}.json"
    path.write_text(json.dumps({**scene, "fps": fps}, indent=1, ensure_ascii=False), encoding="utf-8")
    return path


def resolve_facts(obj, topic_dir):
    """Replace every string "fact:<key>" anywhere in obj with facts()[key] from <topic>/facts.py (numbers are never typed into scenes.json)."""
    state = {}
    def get(key):
        if "f" not in state:
            from pipeline.render_huashu import facts
            state["f"] = facts(topic_dir)
        if key not in state["f"]: raise KeyError(f"fact:{key} is not in {topic_dir}/facts.py facts()")
        return state["f"][key]
    def walk(x):
        if isinstance(x, str) and x.startswith("fact:"): return get(x[5:])
        if isinstance(x, list): return [walk(i) for i in x]
        if isinstance(x, dict): return {k: walk(v) for k, v in x.items()}
        return x
    return walk(obj)
