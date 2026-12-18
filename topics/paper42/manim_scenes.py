"""Pilot Manim scenes (Manim Community). Run them with `python -m pipeline.render_scene topics/paper42 <scene id>`.

Scenes take no constructor args, so scenes.json params reach them through the resolved scene file named in SCENE_JSON (`scene_value()` below):
  params.keys      [[seconds, fold], ...]  milestone keyframes (from words.json via pipeline.timing)
  params.marks     {name: seconds}         named word times (DoublingBars)
  params.hold      seconds to stay still after the last milestone
  duration         scene length in seconds
  fps                   frames per second (default 30)
  (ZoomRuler also: params.upto, params.start, params.at)
All times are seconds from the start of the scene.
"""
import json, math, os
from types import SimpleNamespace
from manim import *
import numpy as np
from facts import height_m, facts, EVEREST_M, KARMAN_KM, MOON_KM

config.pixel_width, config.pixel_height = 1080, 1920
config.frame_width, config.frame_height = 9, 16
_SCENE = json.load(open(os.environ["SCENE_JSON"], encoding="utf-8")) if os.environ.get("SCENE_JSON") else {}   # written by pipeline.render_scene (the resolved scene from scenes.json)

def scene_value(name, default=None):
    """'duration' / 'fps' of the scene, or one of its params (keys, marks, hold, run_time, upto, start, at)."""
    v = _SCENE.get(name) if name in ("duration", "fps") else _SCENE.get("params", {}).get(name)
    return default if v is None else v

config.frame_rate = int(scene_value("fps", 30))   # 60 for smoother motion; the -q flag does NOT change this
# LAYOUT: captions own the band below y=1270 px, so scenes are zoomed out to 0.84 and lifted 125 px.
_S, _LIFT = 0.84, 125
config.frame_width, config.frame_height = 9 / _S, 16 / _S
def _layout(self): self.camera.frame_center = np.array([0.0, -_LIFT / (_S * 120), 0.0])
Scene.setup = _layout
BG = "#0b0f1a"
# Safe zone: 12%..78% of frame height, measured from the top (frame is 16 units tall)
SAFE_TOP = 8 - 0.12 * 16     # +6.08
SAFE_BOT = 8 - 0.78 * 16     # -4.48

def fmt(m: float) -> str:
    if m < 0.01: return f"{m*1000:.1f} mm"
    if m < 1: return f"{m*100:.0f} cm"
    if m < 1000: return f"{m:,.0f} m"
    return f"{m/1000:,.0f} km"

def snap(t):
    """Nearest whole frame. Keys, marks and the clock all live on the frame grid so a fold key can never be
    missed by a rounding hair (fold 42 stuck at 41.99)."""
    return round(t * config.frame_rate) / config.frame_rate

def load_keys(default):
    keys = scene_value("keys") or default
    return [[snap(t), f] for t, f in keys]

def load_marks():
    return {k: snap(v) for k, v in (scene_value("marks") or {}).items()}

def fold_fn(keys):
    """Piecewise-linear fold(t) through [[t, fold], ...]; flat before the first and after the last key."""
    def f(t):
        if t <= keys[0][0]: return keys[0][1]
        for (t0, f0), (t1, f1) in zip(keys, keys[1:]):
            if t <= t1: return round(f0 + (f1 - f0) * (t - t0) / (t1 - t0), 6) if t1 > t0 else f1
        return keys[-1][1]
    return f

def drive(scene, tt, times, hold=0.0, check=None, total=None):
    """Run the time tracker `tt` linearly through each time in `times`, then stay still for `hold`.
    Stopping at every milestone lets us assert the layout there."""
    t = 0.0
    # every milestone is snapped to a whole frame: Manim rounds each play() to frames, so unsnapped segments
    # would drift the video behind the audio by a few frames
    end = snap(total if total is not None else max(times) + hold) if hold > 1e-6 else None   # total = scene length
    for k in sorted({snap(x) for x in times} | ({end} if end else set())):
        if k > t + 1e-6:
            # half a frame short: Manim renders ceil(run_time*fps) frames, and float noise otherwise adds one per segment
            scene.play(tt.animate.set_value(k), run_time=k - t - 0.5 / config.frame_rate, rate_func=linear)   # the clock keeps running through the hold,
            t = k                                                                    # so marks after the last key still fire
            if check: check()

def check_safe(mobs):
    """Fail loudly if visible text leaves the safe zone or gets near the frame sides."""
    for t in mobs:
        for sub in (t.submobjects if isinstance(t, VGroup) and not isinstance(t, Text) else [t]):
            if sub.get_fill_opacity() < 0.05 and sub.get_stroke_opacity() < 0.05: continue   # not visible
            top, bot, l, r = sub.get_top()[1], sub.get_bottom()[1], sub.get_left()[0], sub.get_right()[0]
            assert bot >= SAFE_BOT and top <= SAFE_TOP, f"text outside safe zone: y {bot:.2f}..{top:.2f}"
            assert l >= -4.3 and r <= 4.3, f"text near frame edge: x {l:.2f}..{r:.2f}"

class FoldCounter(Scene):
    def construct(self):
        self.camera.background_color = BG
        keys = load_keys([[0, 0], [float(scene_value("run_time", 6)), int(scene_value("upto", 10))]])
        fold = fold_fn(keys)
        tt = ValueTracker(0)
        n = lambda: int(fold(tt.get_value()))
        count = always_redraw(lambda: Text(f"Fold {n()}", font_size=72).move_to(UP * 4))
        read = always_redraw(lambda: Text(fmt(height_m(n())), font_size=96, color=YELLOW).move_to(UP * 1.5))
        self.add(count, read)
        drive(self, tt, [k[0] for k in keys], hold=float(scene_value("hold", 0.5)), check=lambda: check_safe([count, read]))

class ZoomRuler(Scene):
    """Log-scaled height ruler. The last fold is a parameter (scenes.json params["upto"]: s3=30, s6=42).

    Manim scenes take no constructor args, so it is read from SCENE_JSON:
      params.upto  last fold animated (default 30)
      params.start fold the animation starts from (default 0); the scale always spans fold 0..upto,
                    so a 30->42 run matches the 0->42 ruler
      params.keys  milestone keyframes [[t, fold], ...] (from words.json); without them it climbs START->UPTO
                    linearly over params.run_time seconds (default 8 from fold 0, 5 when START is set)
      params.marks {name: seconds}; reveal_<landmark> hides a ruler landmark until its word, `callout` times the Moon callout
      params.at    optional: freeze at this fold and draw one frame (for `manim -s` stills)
    """
    AXIS_X, BAR_X, BAR_W = -0.4, -1.6, 1.2
    Y_BOT, Y_TOP = -4.1, 4.5     # axis span; leaves room above for the readout

    def construct(self):
        self.camera.background_color = BG
        upto = int(scene_value("upto", 30))
        at = scene_value("at")
        start = int(scene_value("start", 0))
        run_time = float(scene_value("run_time", 5 if start else 8))
        lo = math.log10(height_m(0))
        hi = math.log10(height_m(upto)) + 0.25      # headroom so the bar can overshoot the last line
        def y(m): return self.Y_BOT + (self.Y_TOP - self.Y_BOT) * (math.log10(m) - lo) / (hi - lo)

        # landmarks, all values from facts.py
        # (id, metres, label). `id` links to a reveal mark in scenes.json: params.marks["reveal_<id>"] is the second
        # its word is spoken; before that the line and label stay hidden
        landmarks = [
            ("10cm", height_m(10), fmt(height_m(10))),                 # 10 cm
            ("105m", height_m(20), fmt(height_m(20))),                 # 105 m
            ("everest", EVEREST_M, f"Everest {EVEREST_M/1000:.1f} km"),
            ("space", KARMAN_KM * 1000, f"Edge of space {KARMAN_KM} km"),
            ("moon", MOON_KM * 1000, f"Moon {MOON_KM:,} km"),
        ]
        landmarks = [x for x in landmarks if math.log10(x[1]) <= hi]
        marks = load_marks()

        keys = load_keys([[0, start], [run_time, upto]])
        tt = ValueTracker(0)
        ff = fold_fn(keys)
        n = SimpleNamespace(get_value=(lambda: float(at)) if at is not None else (lambda: ff(tt.get_value())))
        cur_m = lambda: height_m(int(n.get_value()))            # whole folds: readout text
        cont_m = lambda: height_m(n.get_value())                # fractional folds: the bar glides instead of stepping
        axis = Line([self.AXIS_X, self.Y_BOT, 0], [self.AXIS_X, self.Y_TOP, 0], stroke_width=3)
        self.add(axis)

        def bar_h(): return max(0.05, y(cont_m()) - self.Y_BOT)
        bar = always_redraw(lambda: Rectangle(width=self.BAR_W, height=bar_h(), fill_opacity=1, fill_color=BLUE, stroke_width=0)
                            .move_to([self.BAR_X, self.Y_BOT + bar_h() / 2, 0]))
        readout = always_redraw(lambda: VGroup(
            Text(f"Fold {int(n.get_value())}", font_size=30),
            Text(fmt(cur_m()), font_size=40, color=YELLOW),
        ).arrange(DOWN, buff=0.1).next_to([self.BAR_X, self.Y_BOT + bar_h(), 0], UP, buff=0.2))
        self.add(bar, readout)

        texts = [readout]
        def revealed(name):
            """True once the word for `name` has been spoken (always true with no mark, or in still mode)."""
            r = marks.get("reveal_" + name)
            return r is None or at is not None or tt.get_value() >= r - 1e-6

        for lid, m, text in landmarks:
            ly = y(m)
            line = Line([self.AXIS_X - 2.7, ly, 0], [self.AXIS_X + 0.15, ly, 0], stroke_width=2, color=GREY_B)
            lab = Text(text, font_size=30, color=WHITE).move_to([self.AXIS_X + 0.3, ly, 0], aligned_edge=LEFT)
            g = VGroup(line, lab)
            lm = math.log10(m)
            # visible once the bar has reached the line (equal counts: fold 20 is exactly 105 m) and its word has been spoken
            g.add_updater(lambda mob, lm=lm, lid=lid: mob.set_opacity(
                1 if (cont_m() >= 10 ** lm * (1 - 1e-9) and revealed(lid)) else 0))
            self.add(g); texts.append(lab)
            self.landmark_groups = getattr(self, "landmark_groups", []) + [g]

        # Overshoot: recolour the part of the bar above the Moon line and add a callout (only when the bar gets past it)
        moon_m = MOON_KM * 1000
        if height_m(upto) > moon_m:
            over_km = round(height_m(upto) / 1000 - MOON_KM, -3)      # 439,805 - 384,400 -> ~55,000
            ymoon = y(moon_m)
            past = lambda: cont_m() > moon_m and revealed("moon")           # the orange cap shows once the Moon is mentioned
            over = always_redraw(lambda: Rectangle(
                width=self.BAR_W, height=max(0.001, y(cont_m()) - ymoon) if past() else 0.001,
                fill_opacity=1 if past() else 0, fill_color=ORANGE, stroke_width=0
            ).move_to([self.BAR_X, ymoon + max(0.001, y(cont_m()) - ymoon) / 2 if past() else ymoon, 0]))
            callout = Text(f"+{over_km:,.0f} km\npast the Moon", font_size=34, color=ORANGE, line_spacing=0.8) \
                .move_to([self.AXIS_X + 0.3, ymoon - 1.1, 0], aligned_edge=LEFT)
            callout_at = marks.get("callout")                              # the second the Moon figure has been spoken
            callout.add_updater(lambda mob: mob.set_opacity(
                1 if (cont_m() > moon_m and (callout_at is None or at is not None or tt.get_value() >= callout_at - 1e-6)) else 0))
            self.add(over, callout); texts.append(callout)

        if at is not None:                         # still mode
            self.update_mobjects(0)
            check_safe(texts)
        else:
            hold = float(scene_value("hold", 2))
            drive(self, tt, [k[0] for k in keys] + list(marks.values()), hold=hold, total=keys[-1][0] + hold,
                  check=lambda: check_safe(texts))


def ramp(t, a, b):
    """0 before a, 1 after b, smooth in between."""
    if b <= a: return 1.0 if t >= b else 0.0
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)

class DoublingBars(Scene):
    """Two ideas, each timed to its beat (word times arrive in params.marks, seconds from scene start):
    b7  'Every fold adds as much height as the whole stack already has': a stack bar grows, a second bar grows
        to the SAME height, then slides on top, doubling the stack.
    b8  'fold forty-two alone adds 220,000 km, as much as the first forty-one combined': the first-41-folds bar
        and the fold-42 bar grow to equal height, the numbers count up, then an equals bracket closes.
    Marks: trick, height, has (b7) / b8, alone, km, combined (b8)."""
    BASE = -3.0                    # baseline y; labels sit below it (inside the safe zone)
    X1, X2, W = -1.9, 1.9, 1.7
    H0, H = 2.2, 6.4               # unit bar (b7) and tall bars (b8)

    def construct(self):
        self.camera.background_color = BG
        m = load_marks() or {"trick": 0.72, "height": 2.9, "has": 4.52, "b8": 5.2, "alone": 6.86, "km": 8.86, "combined": 11.56}
        dur = float(scene_value("duration", 12.2))
        f = facts()
        h41_km, add_km = f["h41_km"], f["fold42_adds_km"]            # equal by construction (see tests)
        BASE, X1, X2, W, H0, H = self.BASE, self.X1, self.X2, self.W, self.H0, self.H

        def bar(x, bottom, h, color, op=1.0):
            if h < 0.01: return VGroup()                    # empty bar: draw nothing (a 0-height rectangle leaves a hairline)
            return Rectangle(width=W, height=h, fill_opacity=op, fill_color=color, stroke_width=0).move_to([x, bottom + h / 2, 0])
        def label(txt, x, y, size, color=WHITE, op=1.0):
            return Text(txt, font_size=size, color=color).set_opacity(op).move_to([x, y, 0])

        def build(t):
            g = VGroup()
            # ---- b7: equal height, then stack doubles
            A, B, C = ramp(t, 0, m["trick"]), ramp(t, m["trick"], m["height"]), ramp(t, m["height"], m["has"])
            vis = 1 - ramp(t, m["has"] + 0.1, m["b8"])
            if vis > 0.01 and t < m["b8"]:
                g.add(bar(X1, BASE, H0 * A, BLUE, vis))
                gx, gb = X2 + (X1 - X2) * C, BASE + H0 * C                    # green slides onto the stack
                g.add(bar(gx, gb, H0 * B, GREEN, vis))
                g.add(label("stack so far", X1, BASE - 0.5, 34, op=vis * A))
                g.add(label("next fold adds", X2, BASE - 0.5, 34, op=vis * B * (1 - C)))
                g.add(label("=", 0, BASE + H0 * 0.5, 80, YELLOW, op=vis * ramp(t, m["height"] - 0.4, m["height"]) * (1 - C)))
                g.add(label("x2", X1, BASE + 2 * H0 + 0.6, 64, YELLOW, op=vis * C))
            # ---- b8: first 41 folds vs fold 42
            P, Q = ramp(t, m["b8"], m["alone"]), ramp(t, m["alone"], m["km"])
            if t >= m["b8"]:
                g.add(bar(X1, BASE, H * P, BLUE))
                g.add(bar(X2, BASE, H * Q, GREEN))
                g.add(label("first 41 folds", X1, BASE - 0.5, 34, op=ramp(t, m["b8"], m["b8"] + 0.5)))
                g.add(label("fold 42 adds", X2, BASE - 0.5, 34, op=ramp(t, m["alone"] - 0.3, m["alone"] + 0.3)))
                g.add(label(f"{h41_km * P:,.0f} km", X1, BASE + H * P + 0.55, 40, YELLOW, op=ramp(t, m["b8"], m["b8"] + 0.4)))
                g.add(label(f"{add_km * Q:,.0f} km", X2, BASE + H * Q + 0.55, 40, YELLOW, op=ramp(t, m["alone"], m["alone"] + 0.3)))
                E = ramp(t, m["km"], m["km"] + 1.0)                            # equals bracket draws across the tops
                if E > 0:
                    y = BASE + H
                    g.add(Line([X1 - W / 2, y, 0], [X1 - W / 2 + (X2 + W / 2 - (X1 - W / 2)) * E, y, 0], color=YELLOW, stroke_width=4))
                    g.add(label("=", 0, BASE + H * 0.5, 96, YELLOW, op=ramp(t, m["km"] + 0.6, m["km"] + 1.4)))
                    pulse = 1 + 0.04 * math.sin(2 * math.pi * (t - m["km"]) / 1.2) if t > m["km"] + 1.0 else 1  # gentle breathing
                    for x in (X1, X2):
                        g.add(Rectangle(width=W * pulse, height=0.12, fill_opacity=1, fill_color=YELLOW, stroke_width=0)
                              .move_to([x, BASE + H, 0]))
            return g

        tt = ValueTracker(0)
        scene_group = always_redraw(lambda: build(tt.get_value()))
        self.add(scene_group)
        texts = lambda: [x for x in scene_group.submobjects if isinstance(x, Text)]
        drive(self, tt, sorted(m.values()) + [dur], hold=0.0, check=lambda: check_safe(texts()))

def _moon(x, y, r, color="#e9e4cf"):
    """Flat doodle moon: disc + three craters."""
    g = VGroup(Circle(radius=r, fill_color=color, fill_opacity=1, stroke_color="#b8b29a", stroke_width=6).move_to([x, y, 0]))
    for dx, dy, cr in ((-0.35, 0.25, 0.22), (0.3, 0.05, 0.15), (-0.05, -0.4, 0.18)):
        g.add(Circle(radius=cr * r / 1.0, fill_color="#cfc9b0", fill_opacity=1, stroke_width=0).move_to([x + dx * r, y + dy * r, 0]))
    return g

def _stars(seed=7):
    import random
    rnd = random.Random(seed)
    g = VGroup()
    for _ in range(14):
        g.add(Dot([rnd.uniform(-4.0, 4.0), rnd.uniform(-1.5, 5.8), 0], radius=rnd.uniform(0.02, 0.05), color="#8a93b5"))
    return g

class PaperToMoon(Scene):
    """s1 - b1 'If you could fold a sheet of paper forty-two times, the stack would reach past the Moon.'
    A sheet is folded in half again and again (marks fold -> times), then the thin stack shoots up past a moon doodle
    (times -> moon). Marks: fold, times, moon (seconds from scene start)."""
    BASE = -3.0
    def construct(self):
        self.camera.background_color = BG
        m = load_marks() or {"fold": 0.9, "times": 2.4, "moon": 3.7}
        dur = float(scene_value("duration", 4.76))
        W0, H0, WMIN = 2.6, 3.4, 0.28
        self.add(_stars())
        self.add(_moon(0, 3.9, 0.95))
        def build(t):
            g = VGroup()
            appear = ramp(t, 0.0, 0.5)
            folds = ramp(t, m["fold"], m["times"]) * 5.0            # five visible folds
            width = max(WMIN, W0 * 0.5 ** folds)
            rise = ramp(t, m["times"], m["moon"])                    # the stack climbs past the moon
            height = H0 + rise ** 2 * 5.2                            # accelerates, like doubling
            h = height * appear
            if h > 0.01:
                sheet = Rectangle(width=width, height=h, fill_color="#f4efe2", fill_opacity=1, stroke_color="#cfc7b0", stroke_width=4)
                sheet.move_to([0, self.BASE + h / 2, 0])
                g.add(sheet)
                for k in range(1, int(folds) + 1):                  # fold creases get darker as the stack thickens
                    g.add(Line([-width / 2, self.BASE + h * 0.5, 0], [width / 2, self.BASE + h * 0.5, 0], stroke_width=0))
                g.add(Rectangle(width=width, height=min(0.06 + 0.04 * folds, 0.3), fill_color="#d9d1b8", fill_opacity=1, stroke_width=0)
                      .move_to([0, self.BASE + min(0.06 + 0.04 * folds, 0.3) / 2, 0]))
            return g
        tt = ValueTracker(0)
        self.add(always_redraw(lambda: build(tt.get_value())))
        drive(self, tt, sorted(m.values()) + [dur], hold=0.0)

class DoublingBoom(Scene):
    """s7 - b10 'Doubling feels slow, then suddenly enormous.' A tiny paper stack beside a huge moon; its height
    doubles at a steady rate, so it creeps at first and then explodes. Marks: slow, enormous."""
    BASE = -3.0
    def construct(self):
        self.camera.background_color = BG
        m = load_marks() or {"slow": 1.2, "enormous": 1.9}
        dur = float(scene_value("duration", 2.94))
        self.add(_stars(3))
        self.add(_moon(1.7, 1.3, 1.9))
        self.add(Rectangle(width=1.2, height=0.03, fill_color="#f4efe2", fill_opacity=1, stroke_width=0).move_to([-1.6, self.BASE, 0]))  # ground line
        def build(t):
            u = ramp(t, 0.0, dur)
            h = 0.12 * 2 ** (6.3 * u)                                # doubling at a constant rate: slow, then enormous
            h = min(h, 9.0)
            return Rectangle(width=0.7, height=h, fill_color="#f4efe2", fill_opacity=1, stroke_color="#cfc7b0", stroke_width=4) \
                .move_to([-1.6, self.BASE + h / 2, 0])
        tt = ValueTracker(0)
        self.add(always_redraw(lambda: build(tt.get_value())))
        drive(self, tt, sorted(m.values()) + [dur], hold=0.0)
