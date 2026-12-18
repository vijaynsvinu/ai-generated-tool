"""3d-comparison: objects at true relative size, camera pulling back from the smallest pair to the biggest (three-scene engine, kind scale_compare).

STATUS: experimental (phase 8). Defaults: kind scale_compare, look daylight-lab. Contract: renderers/base.py.

scenes.json needs only objects: [{"name": "Earth", "kind": "earth", "radius": "fact:earth_radius_km"}, ...] (radius in ONE unit; "fact:<key>" comes from
the topic's facts.py). Layout, labels ("11.0x Earth") and the camera range are computed here from the radii, so no number is typed by hand.
Any of x, y, label, label_side, label_inside, spin, view_start, view_end, center_start_y, center_end_y given explicitly wins over the computed value.
"""
import pathlib

from renderers import three_scene
from renderers.base import resolve_facts

FRAME_ASPECT = 9 / 16


def _fmt(r):
    return "1" if r == 1 else (f"{r:.0f}" if r >= 100 else f"{r:.1f}")


def layout(params):
    objs = sorted((dict(o) for o in params["objects"]), key=lambda o: o["radius"])
    if len(objs) < 2: raise ValueError("3d-comparison needs at least two objects")
    base = objs[0]; y = 0.0
    for i, o in enumerate(objs):
        r = o["radius"] / base["radius"]; o["_r"] = r                      # radius in units of the smallest object
    for i, o in enumerate(objs):
        o["radius"] = o["_r"]
        if i: y += objs[i - 1]["radius"] + o["radius"] + max(12.0, 0.4 * o["radius"])
        o.setdefault("y", y); o.setdefault("x", 0.0 if o["radius"] > 30 else (7.0 if i % 2 == 0 else -9.0))
        o.setdefault("label", [o["name"], "1\u00d7" if i == 0 else f"{_fmt(o['_r'])}\u00d7 {base['name']}"])
        if i == 0: o.setdefault("label_side", "right")
        if o["radius"] > 30: o.setdefault("label_inside", True)
        o.pop("_r")
    big = objs[-1]; top = big["y"] + big["radius"]
    p = {**params, "objects": objs}
    p.setdefault("view_start", max(24.0, 4.2 * objs[1]["radius"]))
    p.setdefault("view_end", 2 * big["radius"] / FRAME_ASPECT * 1.12)       # frame WIDTH is 0.5625 x the view height: the biggest object must fit across it
    p.setdefault("center_start_y", (objs[0]["y"] + objs[1]["y"]) / 2)
    p.setdefault("center_end_y", top * 0.47)
    return p


def render(scene, topic_dir, fps, **kw):
    params = resolve_facts(scene["params"], topic_dir)
    p = {"kind": "scale_compare", "look": "daylight-lab", **layout(params)}
    out = kw.pop("out", None) or pathlib.Path(topic_dir) / "video_out" / "three_comparison" / f"{scene['id']}.mp4"
    return three_scene.render({**scene, "params": p}, topic_dir, fps, out=out, **kw)
