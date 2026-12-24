"""3d-cutaway: open an object up to show how it works inside: a cutting plane, an exploded view, see-through shells and part labels
(three-scene engine, shots director, page/cutaway.js).

STATUS: ready (user, 2026-12-24). Scene params are the three-scene "shots" params (setting, props, world, cam, anim, text) plus the cutaway ones:
world entries take cut / explode / ghost, params.labels names the parts. See skill visual-3d-cutaway. Contract: renderers/base.py.
"""
import pathlib

from renderers import three_scene


def render(scene, topic_dir, fps, **kw):
    p = {"kind": "film", "film": "shots", "look": "cosmos", **scene["params"]}
    out = kw.pop("out", None) or pathlib.Path(topic_dir) / "video_out" / "three_cutaway" / f"{scene['id']}.mp4"
    return three_scene.render({**scene, "params": p}, topic_dir, fps, out=out, **kw)
