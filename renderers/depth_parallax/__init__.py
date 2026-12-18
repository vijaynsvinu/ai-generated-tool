"""depth-parallax: layered 2.5D scenes. Art is built in code as separate transparent layers (canvas, seeded), each at its own depth;
a perspective camera pushes and drifts through them, so the parallax is real (Route A of RESTRUCTURE.md: no depth-estimation model).

STATUS: experimental (phase 6). Reuses the three-scene machinery (local server, headless Chromium with software WebGL, ffmpeg).
Scene kinds ("params.kind"): diorama. Contract: renderers/base.py.
"""
import pathlib

from renderers import three_scene

PAGE = pathlib.Path(__file__).resolve().parent / "page"
LOOKS = {
    "dusk-diorama": dict(sky_top="#1b1740", sky_bottom="#e8825a", glow="#ffd08a", far="#5a4a7a", near="#120f22", mist="#f2a07a",
                         accent="#ffcf7a", fog="#2a2150", fov=40, subject_lift=0.10),
}


def render(scene, topic_dir, fps, **kw):
    return three_scene.render(scene, topic_dir, fps, page=PAGE, looks=LOOKS, **{**kw, "out": kw.get("out") or
                              pathlib.Path(topic_dir) / "video_out" / "depth_parallax" / f"{scene['id']}.mp4"})
