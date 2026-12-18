"""doodle-sketch: Anidoodle films (renderers/anidoodle_films/*.ts). Hooks, metaphors, hand-drawn objects."""
from pipeline.render_anidoodle import render as _render


def render(scene, topic_dir, fps, **_):
    return _render(scene, scene["film"], fps, topic_dir)
