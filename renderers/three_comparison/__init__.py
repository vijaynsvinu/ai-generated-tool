"""3d-comparison: objects at true relative size, camera pulling back from the smallest pair to the biggest (three-scene engine, kind scale_compare).

STATUS: experimental (phase 8). Defaults: kind scale_compare, look daylight-lab. Contract: renderers/base.py.
"""
import pathlib

from renderers import three_scene


def render(scene, topic_dir, fps, **kw):
    p = {"kind": "scale_compare", "look": "daylight-lab", **scene["params"]}
    out = kw.pop("out", None) or pathlib.Path(topic_dir) / "video_out" / "three_comparison" / f"{scene['id']}.mp4"
    return three_scene.render({**scene, "params": p}, topic_dir, fps, out=out, **kw)
