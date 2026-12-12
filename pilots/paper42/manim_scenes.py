"""Pilot Manim scenes (Manim Community). UNTESTED outline: run `manim -s -ql manim_scenes.py ZoomRuler` first."""
import math
from manim import *
from facts import height_m

config.pixel_width, config.pixel_height = 1080, 1920
config.frame_width, config.frame_height = 9, 16
config.frame_rate = 30
BG = "#0b0f1a"

def fmt(m: float) -> str:
    if m < 0.01: return f"{m*1000:.1f} mm"
    if m < 1: return f"{m*100:.0f} cm"
    if m < 1000: return f"{m:,.0f} m"
    return f"{m/1000:,.0f} km"

class FoldCounter(Scene):
    def construct(self):
        self.camera.background_color = BG
        n = ValueTracker(0)
        count = always_redraw(lambda: Text(f"Fold {int(n.get_value())}", font_size=72).move_to(UP * 4))
        read = always_redraw(lambda: Text(fmt(height_m(int(n.get_value()))), font_size=96, color=YELLOW).move_to(UP * 1.5))
        self.add(count, read)
        self.play(n.animate.set_value(10), run_time=6, rate_func=linear)  # run_time from scenes.json timings
        self.wait(0.5)

class ZoomRuler(Scene):
    def construct(self):
        self.camera.background_color = BG
        top = 30  # set from scenes.json params["upto"]
        lo, hi = math.log10(height_m(0)), math.log10(height_m(top)) + 0.3
        axis = Line(DOWN * 6, UP * 6)
        def y(m): return -6 + 12 * (math.log10(m) - lo) / (hi - lo)
        n = ValueTracker(0)
        bar = always_redraw(lambda: Rectangle(width=1.2, height=max(0.05, y(height_m(int(n.get_value()))) + 6), fill_opacity=1, fill_color=BLUE, stroke_width=0).move_to(DOWN * 6 + UP * (max(0.05, y(height_m(int(n.get_value()))) + 6) / 2) + LEFT * 2, aligned_edge=ORIGIN))
        label = always_redraw(lambda: Text(fmt(height_m(int(n.get_value()))), font_size=64, color=YELLOW).move_to(RIGHT * 1.2 + UP * 6.5))
        self.add(axis, bar, label)
        self.play(n.animate.set_value(top), run_time=8, rate_func=linear)

class DoublingBars(Scene):
    def construct(self):
        self.camera.background_color = BG
        a = Rectangle(width=2, height=3, fill_opacity=1, fill_color=BLUE, stroke_width=0).shift(LEFT * 1.5)
        b = Rectangle(width=2, height=3, fill_opacity=1, fill_color=GREEN, stroke_width=0).shift(RIGHT * 1.5)
        ta = Text("stack so far", font_size=40).next_to(a, DOWN)
        tb = Text("next fold adds", font_size=40).next_to(b, DOWN)
        self.play(FadeIn(a), FadeIn(ta)); self.play(FadeIn(b), FadeIn(tb))
        self.play(Transform(a, a.copy().stretch_to_fit_height(6)), Transform(b, b.copy().stretch_to_fit_height(6)))
        self.wait(1)
