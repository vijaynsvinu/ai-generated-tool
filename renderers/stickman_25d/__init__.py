"""stickman-25d: a story told by our own flat, outlined characters standing inside 3D sets (three-scene engine, shots director, page/characters.js).

STATUS: experimental. Scene params are the three-scene "shots" params plus "person" blocks in the world. See skill visual-stickman-25d. Contract: renderers/base.py.
"""
import pathlib

from renderers import three_scene


def render(scene, topic_dir, fps, **kw):
    p = {"kind": "film", "film": "shots", "look": "cosmos", **scene["params"]}
    out = kw.pop("out", None) or pathlib.Path(topic_dir) / "video_out" / "stickman_25d" / f"{scene['id']}.mp4"
    return three_scene.render({**scene, "params": p}, topic_dir, fps, out=out, **kw)
