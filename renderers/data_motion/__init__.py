"""data-motion: Manim Community (2D) scenes from <topic>/manim_scenes.py. Numbers, growth, graphs, geometry.

The topic's manim_scenes.py reads the resolved scene from the file named in SCENE_JSON (see renderers/base.py).
"""
import os, pathlib, subprocess, sys

from renderers.base import write_scene_json

# Grammar: seconds a named scene stays still after its animation ends (used by pipeline.timing).
HOLD = {"FoldCounter": 0.5, "ZoomRuler": 2.0}


def output_name(scene, fps):
    return f"{scene['id']}_{scene['params']['scene']}" + (f"_{fps}fps" if fps != 30 else "")


def render(scene, topic_dir, fps, q="l", media_dir="video_out", reuse=False):
    topic = pathlib.Path(topic_dir).resolve()
    name = output_name(scene, fps)
    if not reuse:
        env = {**os.environ, "SCENE_JSON": str(write_scene_json(scene, topic, fps))}
        cmd = [sys.executable, "-m", "manim", "render", f"-q{q}", "--media_dir", media_dir, "--progress_bar", "none", "-o", name,
               "manim_scenes.py", scene["params"]["scene"]]
        subprocess.run(cmd, cwd=topic, env=env, check=True, stdout=subprocess.DEVNULL)
    return next((topic / media_dir / "videos").rglob(f"{name}.mp4"))
