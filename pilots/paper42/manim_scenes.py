"""Pilot Manim scenes (Manim Community). UNTESTED outline: run `manim -s -ql manim_scenes.py ZoomRuler` first."""
import math, os
from manim import *
from facts import height_m, EVEREST_M, KARMAN_KM, MOON_KM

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
    """Log-scaled height ruler. The last fold is a parameter (scenes.json params["upto"]: s3=30, s6=42).

    Manim scenes take no constructor args, so it is read from the environment:
      PAPER42_UPTO  last fold animated (default 30)
      PAPER42_START fold to start the animation from (default 0); the scale still spans fold 0..upto,
                    so a 30->42 run matches the 0->42 ruler (s6 = START 30, UPTO 42)
      PAPER42_RUN   animation seconds (default 8 from fold 0, 5 when START is set)
      PAPER42_AT    optional: freeze at this fold and just draw one frame (for `manim -s` stills)
    """
    # Safe zone: 12%..78% of frame height, measured from the top (frame is 16 units tall)
    SAFE_TOP = 8 - 0.12 * 16     # +6.08
    SAFE_BOT = 8 - 0.78 * 16     # -4.48
    AXIS_X, BAR_X, BAR_W = -0.4, -1.6, 1.2
    Y_BOT, Y_TOP = -4.1, 4.5     # axis span; leaves room above for the readout

    def construct(self):
        self.camera.background_color = BG
        upto = int(os.environ.get("PAPER42_UPTO", 30))
        at = os.environ.get("PAPER42_AT")
        start = int(os.environ.get("PAPER42_START", 0))
        run_time = float(os.environ.get("PAPER42_RUN", 5 if start else 8))
        lo = math.log10(height_m(0))
        hi = math.log10(height_m(upto)) + 0.25      # headroom so the bar can overshoot the last line
        def y(m): return self.Y_BOT + (self.Y_TOP - self.Y_BOT) * (math.log10(m) - lo) / (hi - lo)

        # landmarks, all values from facts.py
        landmarks = [
            (height_m(10), fmt(height_m(10))),                 # 10 cm
            (height_m(20), fmt(height_m(20))),                 # 105 m
            (EVEREST_M, f"Everest {EVEREST_M/1000:.1f} km"),
            (KARMAN_KM * 1000, f"Edge of space {KARMAN_KM} km"),
            (MOON_KM * 1000, f"Moon {MOON_KM:,} km"),
        ]
        landmarks = [(m, t) for m, t in landmarks if math.log10(m) <= hi]

        n = ValueTracker(start)
        cur_m = lambda: height_m(int(n.get_value()))
        axis = Line([self.AXIS_X, self.Y_BOT, 0], [self.AXIS_X, self.Y_TOP, 0], stroke_width=3)
        self.add(axis)

        def bar_h(): return max(0.05, y(cur_m()) - self.Y_BOT)
        bar = always_redraw(lambda: Rectangle(width=self.BAR_W, height=bar_h(), fill_opacity=1, fill_color=BLUE, stroke_width=0)
                            .move_to([self.BAR_X, self.Y_BOT + bar_h() / 2, 0]))
        readout = always_redraw(lambda: VGroup(
            Text(f"Fold {int(n.get_value())}", font_size=30),
            Text(fmt(cur_m()), font_size=40, color=YELLOW),
        ).arrange(DOWN, buff=0.1).next_to([self.BAR_X, self.Y_BOT + bar_h(), 0], UP, buff=0.2))
        self.add(bar, readout)

        texts = [readout]
        for m, text in landmarks:
            ly = y(m)
            line = Line([self.AXIS_X - 2.7, ly, 0], [self.AXIS_X + 0.15, ly, 0], stroke_width=2, color=GREY_B)
            lab = Text(text, font_size=30, color=WHITE).move_to([self.AXIS_X + 0.3, ly, 0], aligned_edge=LEFT)
            g = VGroup(line, lab)
            lm = math.log10(m)
            # fade in over ~0.015 decades once the bar top passes the line
            g.add_updater(lambda mob, lm=lm: mob.set_opacity(min(1, max(0, (math.log10(cur_m()) - lm) / 0.015)) if cur_m() >= 10 ** lm else 0))
            self.add(g); texts.append(lab)
            self.landmark_groups = getattr(self, "landmark_groups", []) + [g]

        # Overshoot: recolour the part of the bar above the Moon line and add a callout (only when the bar gets past it)
        moon_m = MOON_KM * 1000
        if height_m(upto) > moon_m:
            over_km = round(height_m(upto) / 1000 - MOON_KM, -3)      # 439,805 - 384,400 -> ~55,000
            ymoon = y(moon_m)
            over = always_redraw(lambda: Rectangle(
                width=self.BAR_W, height=max(0.001, y(cur_m()) - ymoon) if cur_m() > moon_m else 0.001,
                fill_opacity=1 if cur_m() > moon_m else 0, fill_color=ORANGE, stroke_width=0
            ).move_to([self.BAR_X, ymoon + max(0.001, y(cur_m()) - ymoon) / 2 if cur_m() > moon_m else ymoon, 0]))
            callout = Text(f"+{over_km:,.0f} km\npast the Moon", font_size=34, color=ORANGE, line_spacing=0.8) \
                .move_to([self.AXIS_X + 0.3, ymoon - 1.1, 0], aligned_edge=LEFT)
            callout.add_updater(lambda mob: mob.set_opacity(1 if cur_m() > moon_m else 0))
            self.add(over, callout); texts.append(callout)

        if at is not None:                         # still mode
            n.set_value(int(at))
            self.update_mobjects(0)
            self._check_safe(texts)
        else:
            self.play(n.animate.set_value(upto), run_time=run_time, rate_func=linear)
            self.wait(2)                           # hold so the final callout can be read
            self._check_safe(texts)

    def _check_safe(self, mobs):
        """Fail loudly if any text leaves the safe zone or the frame sides."""
        for t in mobs:
            for sub in (t.submobjects if isinstance(t, VGroup) and not isinstance(t, Text) else [t]):
                if sub.get_fill_opacity() == 0 and sub.get_stroke_opacity() == 0: continue   # not yet visible
                top, bot, l, r = sub.get_top()[1], sub.get_bottom()[1], sub.get_left()[0], sub.get_right()[0]
                assert bot >= self.SAFE_BOT and top <= self.SAFE_TOP, f"text outside safe zone: y {bot:.2f}..{top:.2f}"
                assert l >= -4.3 and r <= 4.3, f"text near frame edge: x {l:.2f}..{r:.2f}"

class DoublingBars(Scene):
    def construct(self):
        self.camera.background_color = BG
        a = Rectangle(width=2, height=3, fill_opacity=1, fill_color=BLUE, stroke_width=0).shift(LEFT * 1.5)
        b = Rectangle(width=2, height=3, fill_opacity=1, fill_color=GREEN, stroke_width=0).shift(RIGHT * 1.5)
        ta = Text("stack\nso far", font_size=36).next_to(a, DOWN)
        tb = Text("next fold\nadds", font_size=36).next_to(b, DOWN)
        self.play(FadeIn(a), FadeIn(ta)); self.play(FadeIn(b), FadeIn(tb))
        self.play(Transform(a, a.copy().stretch_to_fit_height(6).align_to(a, DOWN)), Transform(b, b.copy().stretch_to_fit_height(6).align_to(b, DOWN)))
        self.wait(1)
