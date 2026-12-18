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
