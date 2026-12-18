"""kinetic-cards: huashu-art-motion parametric clips (charts, kinetic type). Accents only: it sits still between cues."""
from pipeline.render_huashu import render as _render


def render(scene, topic_dir, fps, **_):
    return _render(scene, topic_dir, scene["spec"], fps)
