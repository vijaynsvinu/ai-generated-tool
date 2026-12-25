"""Renderer registry: one renderer per visual type. See renderers/base.py for the contract.

    from renderers import get
    get("data-motion").render(scene, topic_dir, fps)      # -> path of the rendered mp4

A scene's "renderer" in scenes.json may be a visual-type id or one of the old names (ALIASES).
"""
import importlib

# visual-type id -> module. Imported on demand so a missing optional engine never breaks the others.
REGISTRY = {
    "data-motion": "renderers.data_motion",
    "doodle-sketch": "renderers.doodle_sketch",
    "kinetic-cards": "renderers.kinetic_cards",
    "depth-parallax": "renderers.depth_parallax",    # experimental (phase 6)
    "3d-comparison": "renderers.three_comparison",   # experimental (phase 8)
    "three-scene": "renderers.three_scene",
    "stickman-25d": "renderers.stickman_25d",        # experimental: flat characters inside three-scene sets
    "3d-cutaway": "renderers.three_cutaway",         # ready: cut planes, exploded views, part labels on the three-scene engine          # experimental: not chosen by shorts-visual-select until docs/visual-types.md says ready
}
ALIASES = {"manim": "data-motion", "anidoodle": "doodle-sketch", "huashu": "kinetic-cards"}


def canonical(name):
    return ALIASES.get(name, name)


def get(name):
    key = canonical(name)
    if key not in REGISTRY:
        raise KeyError(f"unknown renderer {name!r}; known: {sorted(REGISTRY)} (old names: {sorted(ALIASES)})")
    return importlib.import_module(REGISTRY[key])
