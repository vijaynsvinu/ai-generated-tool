"""Manim scenes for 'How Many Earths Fit Across the Sun?'. Run with `python -m pipeline.render_scene topics/how_many_earths_fit_across_t <scene id>`.

Scenes take no constructor args, so scenes.json params reach them through the resolved scene file named in SCENE_JSON (`scene_value()` below):
  params.marks     {name: seconds}   word-anchored milestones (from words.json via pipeline.timing), from scene start
  duration         scene length in seconds
  fps                   frames per second (default 30)
Every number comes from facts.py (all radii are volumetric mean radii, so diameter ratios equal radius ratios).
Unless stated, sizes are to true scale; where a thing would be sub-pixel it is drawn as a marked speck and labelled.
"""
import json, math, os, random
from manim import *
import numpy as np
from facts import (facts, NASA_SUN_EARTH_VOLUME_RATIO, ARCTURUS_RADIUS_SOLAR, BETELGEUSE_RADIUS_SOLAR,
                   BETELGEUSE_RADIUS_LOW_SOLAR, BETELGEUSE_RADIUS_HIGH_SOLAR)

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

SUN, SUN_EDGE = "#ffb52e", "#ffd98a"
EARTH, JUP, ARC, BET = "#3fa2ff", "#d9a066", "#e8743b", "#d9402b"

F = facts()
RATIO = F["earths_across_sun"]                 # 109.2 (Sun diameter / Earth diameter)
WHOLE = F["earths_across_sun_whole"]           # 109
JUP_ACROSS = F["jupiters_across_sun"]          # 9.95
BET_EARTHS = F["betelgeuse_in_earths"]         # ~83,400

def snap(t):
    """Nearest whole frame, so marks and the clock live on the frame grid."""
    return round(t * config.frame_rate) / config.frame_rate

def load_marks():
    return {k: snap(v) for k, v in (scene_value("marks") or {}).items()}

def drive(scene, tt, times, hold=0.0, check=None, total=None):
    """Run the time tracker `tt` linearly through each time in `times`, then stay still for `hold`.
    Stopping at every milestone lets us assert the layout there."""
    t = 0.0
    end = snap(total if total is not None else max(times) + hold) if hold > 1e-6 else None
    for k in sorted({snap(x) for x in times} | ({end} if end else set())):
        if k > t + 1e-6:
            # half a frame short: Manim renders ceil(run_time*fps) frames, and float noise otherwise adds one per segment
            scene.play(tt.animate.set_value(k), run_time=k - t - 0.5 / config.frame_rate, rate_func=linear)
            t = k
            if check: check()

def check_safe(mobs):
    """Fail loudly if visible text leaves the safe zone or gets near the frame sides."""
    for t in mobs:
        for sub in (t.submobjects if isinstance(t, VGroup) and not isinstance(t, Text) else [t]):
            if sub.get_fill_opacity() < 0.05 and sub.get_stroke_opacity() < 0.05: continue   # not visible
            top, bot, l, r = sub.get_top()[1], sub.get_bottom()[1], sub.get_left()[0], sub.get_right()[0]
            assert bot >= SAFE_BOT and top <= SAFE_TOP, f"text outside safe zone: y {bot:.2f}..{top:.2f}"
            assert l >= -4.3 and r <= 4.3, f"text near frame edge: x {l:.2f}..{r:.2f}"

def ramp(t, a, b):
    """0 before a, 1 after b, smooth in between."""
    if b <= a: return 1.0 if t >= b else 0.0
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)

def txt(s, x, y, size, color=WHITE, op=1.0):
    return Text(s, font_size=size, color=color).set_opacity(op).move_to([x, y, 0])

def sun_disc(cx, cy, r, op=1.0, color=SUN):
    """Flat Sun: soft glow rings + disc."""
    g = VGroup()
    for s, a in ((1.25, 0.07), (1.13, 0.12)):
        g.add(Circle(radius=r * s, fill_color=color, fill_opacity=a * op, stroke_width=0).move_to([cx, cy, 0]))
    g.add(Circle(radius=r, fill_color=color, fill_opacity=op, stroke_color=SUN_EDGE, stroke_width=4, stroke_opacity=op).move_to([cx, cy, 0]))
    return g

def run(scene, build, m, dur, texts_only=True):
    """Shared driver: one always_redraw group built from time t, driven through every mark."""
    tt = ValueTracker(0)
    grp = always_redraw(lambda: build(tt.get_value()))
    scene.add(grp)
    texts = lambda: [x for x in grp.submobjects if isinstance(x, Text)]
    drive(scene, tt, sorted(set(m.values())) + [dur], hold=0.0, check=lambda: check_safe(texts()))


class EarthsAcrossSun(Scene):
    """s1 - b1 'Line up Earths across the Sun, and you'll need one hundred nine of them.' + b2 'Edge to edge. A whole row,
    with a sliver to spare.'  109 Earths (true scale, ~7 px each) march across the Sun's diameter, counter climbs to 109;
    then the two edges are marked and the leftover 0.2 Earth is pointed out.
    Marks: line, earths, nine (b1); edge, sliver, spare (b2)."""
    CX, CY, R = 0.0, 0.8, 3.5
    def construct(self):
        self.camera.background_color = BG
        m = load_marks() or {"line": 0.0, "earths": 0.28, "nine": 2.6, "edge": 3.39, "sliver": 5.35, "spare": 6.2}
        dur = float(scene_value("duration", 6.42))
        cx, cy, R = self.CX, self.CY, self.R
        e = 2 * R / RATIO                         # Earth diameter on screen (true scale vs the Sun disc)
        xl, xr = cx - R, cx + R
        xe = xl + e * WHOLE                       # where the row of whole Earths ends
        sliver = RATIO - WHOLE
        def build(t):
            g = VGroup()
            g.add(sun_disc(cx, cy, R * (1 + 0.012 * math.sin(2 * math.pi * t / 2.4)), ramp(t, 0, 0.5)))
            u = ramp(t, m["earths"], m["nine"])
            k = min(WHOLE, int(WHOLE * u + 1e-6))
            for i in range(k):
                g.add(Dot([xl + e * (i + 0.5), cy, 0], radius=e * 0.5, color=EARTH))
            if 0 < k < WHOLE:                      # the leading Earth glows while the row marches
                g.add(Dot([xl + e * (k - 0.5), cy, 0], radius=e * 1.8, color=WHITE).set_opacity(0.9))
            g.add(txt(f"{k}", 0, 5.3, 110, YELLOW, ramp(t, 0.1, 0.5)))
            E = ramp(t, m["edge"], m["edge"] + 0.5)
            if E > 0:                              # edge-to-edge ticks at both sides of the Sun
                for x in (xl, xr):
                    g.add(Line([x, cy - 1.0 * E, 0], [x, cy + 1.0 * E, 0], color=YELLOW, stroke_width=6))
            S = ramp(t, m["sliver"], m["sliver"] + 0.4)
            if S > 0:
                g.add(Line([xe, cy - 0.3, 0], [xr, cy - 0.3, 0], color=YELLOW, stroke_width=9).set_opacity(S))
                g.add(Arrow([xr - 1.2, cy - 1.7, 0], [xr - 0.03, cy - 0.35, 0], color=YELLOW, stroke_width=6, buff=0,
                            max_tip_length_to_length_ratio=0.25).set_opacity(S))
            S_out = ramp(t, m["sliver"] - 0.1, m["sliver"] + 0.15)      # old label gone before the new one appears: no ghosted overlap
            S_in = ramp(t, m["sliver"] + 0.2, m["sliver"] + 0.6)
            g.add(txt("Earths across the Sun", 0, -3.6, 42, WHITE, ramp(t, 0.3, 0.8) * (1 - S_out)))
            g.add(txt(f"+ {sliver:.1f} of an Earth to spare", 0, -3.6, 40, YELLOW, S_in))
            return g
        run(self, build, m, dur)


class SunFlood(Scene):
    """s2 - b3 'But a row hides the real size.' + b4 'Fill the Sun with Earths instead, and you'd need about one point three
    million.'  The row of Earths fades while the Sun pulses; then Earth dots flood the disc and the counter spins up to the
    NASA volume ratio (a dot stands for many Earths: the label says so).
    Marks: row, size (b3); fill, earths, million (b4)."""
    CX, CY, R = 0.0, 0.8, 3.5
    def construct(self):
        self.camera.background_color = BG
        m = load_marks() or {"row": 0.32, "size": 1.85, "fill": 2.15, "earths": 2.83, "million": 5.7}
        dur = float(scene_value("duration", 6.43))
        cx, cy, R = self.CX, self.CY, self.R
        e = 2 * R / RATIO
        xl = cx - R
        # hex lattice of flood dots inside the disc, in a fixed random order
        pts = []
        for j in range(-15, 16):
            for i in range(-17, 18):
                x, y = i * 0.26 + (j % 2) * 0.13, j * 0.2252
                if math.hypot(x, y) < R - 0.12: pts.append((cx + x, cy + y))
        random.Random(11).shuffle(pts)
        N = len(pts)
        per_dot = NASA_SUN_EARTH_VOLUME_RATIO / N
        dots = [Dot([x, y, 0], radius=0.085, color=EARTH) for x, y in pts]
        def build(t):
            g = VGroup()
            P = ramp(t, m["row"], m["row"] + 0.4) * (1 - ramp(t, m["size"], m["size"] + 0.3))
            breath = 1 + 0.012 * math.sin(2 * math.pi * t / 2.4) + 0.045 * P * math.sin(2 * math.pi * (t - m["row"]) / 0.8)
            g.add(sun_disc(cx, cy, R * breath))
            row = 1 - ramp(t, m["row"], m["size"])
            if row > 0.01:
                for i in range(WHOLE):
                    g.add(Dot([xl + e * (i + 0.5), cy, 0], radius=e * 0.5, color=EARTH).set_opacity(row))
            u = ramp(t, m["fill"], m["million"])
            k = int(N * u)
            if k > 0: g.add(*dots[:k])
            if u > 0:
                g.add(txt(f"{NASA_SUN_EARTH_VOLUME_RATIO * u:,.0f}", 0, 5.35, 96, YELLOW, min(1.0, u * 8)))
                g.add(txt(f"Earths to fill the Sun  ·  1 dot ≈ {round(per_dot, -2):,.0f} Earths", 0, -3.55, 34, WHITE, min(1.0, u * 8)))
            return g
        run(self, build, m, dur)


class WidthToVolume(Scene):
    """s3 - b5 'Width is a line. Volume is that line cubed.'  A line of 109 becomes a square, then a cube; the equation
    w x w x w and 109 x 109 x 109 = about 1.3 million appear. Marks: width, volume, cubed (start), cubed_end."""
    X0, Y0, S, D = -2.7, -1.2, 4.0, 1.3
    def construct(self):
        self.camera.background_color = BG
        m = load_marks() or {"width": 0.3, "volume": 1.4, "cubed": 2.25, "cubed_end": 2.78}
        dur = float(scene_value("duration", 3.15))
        x0, y0, s, d = self.X0, self.Y0, self.S, self.D
        bn = NASA_SUN_EARTH_VOLUME_RATIO / 1e6
        def build(t):
            g = VGroup()
            L = ramp(t, m["width"], m["width"] + 0.5)
            Q = ramp(t, m["volume"], m["volume"] + 0.6)
            C = ramp(t, m["cubed"], m["cubed_end"])
            if Q > 0:
                g.add(Rectangle(width=s, height=s * Q, fill_color=EARTH, fill_opacity=0.35, stroke_color=WHITE, stroke_width=4)
                      .move_to([x0 + s / 2, y0 + s * Q / 2, 0]))
            if C > 0:
                a, b = d * C, d * C
                g.add(Polygon([x0, y0 + s, 0], [x0 + s, y0 + s, 0], [x0 + s + a, y0 + s + b, 0], [x0 + a, y0 + s + b, 0],
                              fill_color=EARTH, fill_opacity=0.55, stroke_color=WHITE, stroke_width=3))
                g.add(Polygon([x0 + s, y0, 0], [x0 + s + a, y0 + b, 0], [x0 + s + a, y0 + s + b, 0], [x0 + s, y0 + s, 0],
                              fill_color="#1f6fc7", fill_opacity=0.65, stroke_color=WHITE, stroke_width=3))
            if L > 0:
                g.add(Line([x0, y0, 0], [x0 + s * L, y0, 0], color=YELLOW, stroke_width=14))
            phase = f"{WHOLE} × {WHOLE} × {WHOLE}" if C >= 1 else (f"{WHOLE} × {WHOLE}" if Q > 0.5 else f"{WHOLE} Earths")
            g.add(txt(phase, 0, y0 - 0.9, 52, WHITE, L))
            g.add(txt("w × w × w", 0, 5.0, 76, YELLOW, ramp(t, m["cubed"], m["cubed"] + 0.4)))
            g.add(txt(f"≈ {bn:.1f} million Earths", 0, y0 - 1.65, 46, YELLOW, ramp(t, m["cubed_end"] - 0.2, m["cubed_end"] + 0.25)))
            return g
        run(self, build, m, dur)


class JupiterRow(Scene):
    """s4 - b6 'Now zoom out. Jupiter, the giant of our system, fits across the Sun about ten times.'  The Sun disc zooms
    out, then ten Jupiters (true scale, 9.95 fit) line up across it. Marks: zoom, out (b6 'out' end), jupiter, fits, ten, times."""
    CX, CY, R = 0.0, 0.8, 3.5
    def construct(self):
        self.camera.background_color = BG
        m = load_marks() or {"zoom": 0.3, "out": 0.92, "jupiter": 1.22, "fits": 3.2, "ten": 4.64, "times": 5.0}
        dur = float(scene_value("duration", 5.6))
        cx, cy, R = self.CX, self.CY, self.R
        dj = 2 * R / JUP_ACROSS                       # Jupiter diameter on screen
        def jupiter(x, y, r, op):
            g = VGroup(Circle(radius=r, fill_color=JUP, fill_opacity=op, stroke_color="#8a5a2b", stroke_width=3, stroke_opacity=op).move_to([x, y, 0]))
            for dy, w in ((-0.45, 3), (-0.1, 4), (0.3, 3)):
                half = math.sqrt(max(0.0, 1 - (dy) ** 2)) * r
                g.add(Line([x - half, y + dy * r, 0], [x + half, y + dy * r, 0], color="#b9763c", stroke_width=w).set_opacity(op))
            return g
        def build(t):
            g = VGroup()
            z = 1.2 - 0.2 * ramp(t, m["zoom"], m["out"])
            g.add(sun_disc(cx, cy, R * z * (1 + 0.01 * math.sin(2 * math.pi * t / 2.4))))
            u = ramp(t, m["fits"], m["ten"])
            for i in range(10):
                a = ramp(u * 10, i, i + 1)
                if a > 0:
                    g.add(jupiter(cx + (i - 4.5) * dj, cy, dj / 2 * (0.4 + 0.6 * a), a))
            k = min(10, int(10 * u + 1e-6))
            g.add(txt(f"{k}", 0, 5.3, 110, YELLOW, ramp(t, m["fits"] - 0.2, m["fits"] + 0.3)))
            g.add(txt("Jupiters across the Sun", 0, -3.3, 42, WHITE, ramp(t, m["jupiter"], m["jupiter"] + 0.5)))
            g.add(txt(f"({JUP_ACROSS:.2f} to be precise)", 0, -3.85, 34, GREY_B, ramp(t, m["ten"], m["ten"] + 0.4)))
            return g
        run(self, build, m, dur)


class ArcturusRung(Scene):
    """s5 - b7 'Then Arcturus. It's about twenty-five Suns wide.'  The Sun shrinks and slides to the edge of Arcturus
    (radius 25.4 solar radii, true scale), then Suns line up across it while the counter climbs to 25.4.
    Marks: then, arcturus (end), about, suns (end), wide (end)."""
    CX, CY, R = 0.0, 1.0, 3.5
    def construct(self):
        self.camera.background_color = BG
        m = load_marks() or {"then": 0.3, "arcturus": 1.25, "about": 2.9, "suns": 4.1, "wide": 4.5}
        dur = float(scene_value("duration", 4.52))
        cx, cy, R = self.CX, self.CY, self.R
        ds = 2 * R / ARCTURUS_RADIUS_SOLAR            # one Sun diameter on screen (0.28)
        r_end = ds / 2
        r0 = 3.5
        def build(t):
            g = VGroup()
            u = ramp(t, m["then"], m["arcturus"])
            arc_op = ramp(u, 0.3, 0.9)
            if arc_op > 0:
                g.add(Circle(radius=R, fill_color=ARC, fill_opacity=arc_op * 0.95, stroke_color="#ffb48a", stroke_width=4, stroke_opacity=arc_op)
                      .move_to([cx, cy, 0]))
            rs = math.exp(math.log(r0) + (math.log(r_end) - math.log(r0)) * u)
            sx = cx + (cx - R + ds / 2 - cx) * u          # slides from the centre to the left end of the diameter
            g.add(sun_disc(sx, cy, rs, color="#ffd23f"))
            v = ramp(t, m["about"], m["suns"])
            k = min(25, int(ARCTURUS_RADIUS_SOLAR * v + 1e-6))
            for i in range(1, k):
                a = ramp(ARCTURUS_RADIUS_SOLAR * v, i, i + 1)
                g.add(Circle(radius=r_end * (0.4 + 0.6 * a), fill_color="#ffd23f", fill_opacity=a, stroke_color=SUN_EDGE, stroke_width=1, stroke_opacity=a)
                      .move_to([cx - R + ds * (i + 0.5), cy, 0]))
            g.add(txt(f"{ARCTURUS_RADIUS_SOLAR * v:.1f}", 0, 5.3, 110, YELLOW, ramp(t, m["about"] - 0.1, m["about"] + 0.3)))
            g.add(txt("Suns across Arcturus", 0, -3.0, 42, WHITE, ramp(t, m["about"], m["about"] + 0.5)))
            g.add(txt("Arcturus", 0, 0.0 + cy - 1.9, 40, WHITE, ramp(t, m["arcturus"] - 0.3, m["arcturus"])) )
            return g
        run(self, build, m, dur)


class BetelgeuseRung(Scene):
    """s6 - b8 'Betelgeuse? Roughly seven hundred sixty-four Suns wide, though it pulses, so that's an estimate.' + b9 'In Earths,
    that's about eighty-three thousand across.'  Betelgeuse (true scale vs the Sun and Earth, which are marked specks) pulses
    inside the 702-880 range; counters climb to 764 Suns, then ~83,000 Earths.
    Marks: betelgeuse (b8 end of word), seven, four (end), pulses, estimate (end); b9, earths, across (end)."""
    CX, CY, R = 0.0, 1.1, 3.4                         # R = screen radius for 764 solar radii
    def construct(self):
        self.camera.background_color = BG
        m = load_marks() or {"betelgeuse": 0.8, "seven": 1.6, "four": 3.1, "pulses": 4.45, "estimate": 5.75,
                             "b9": 6.33, "earths": 6.45, "across": 9.0}
        dur = float(scene_value("duration", 9.4))
        cx, cy, R = self.CX, self.CY, self.R
        lo = R * BETELGEUSE_RADIUS_LOW_SOLAR / BETELGEUSE_RADIUS_SOLAR
        hi = R * BETELGEUSE_RADIUS_HIGH_SOLAR / BETELGEUSE_RADIUS_SOLAR
        specks = {"sun": (-3.2, -2.0, YELLOW), "earth": (3.2, -2.0, WHITE)}
        def build(t):
            g = VGroup()
            grow = ramp(t, 0.0, m["betelgeuse"])
            P = ramp(t, m["pulses"], m["pulses"] + 0.6)
            r = R * grow + P * 0.5 * (hi - lo) * 0.85 * math.sin(2 * math.pi * (t - m["pulses"]) / 1.6)
            r = max(r, 0.001)
            for s, a in ((1.18, 0.08), (1.08, 0.14)):
                g.add(Circle(radius=r * s, fill_color=BET, fill_opacity=a * grow, stroke_width=0).move_to([cx, cy, 0]))
            g.add(Circle(radius=r, fill_color=BET, fill_opacity=0.95 * grow, stroke_color="#ff9b88", stroke_width=4, stroke_opacity=grow)
                  .move_to([cx, cy, 0]))
            if P > 0:                                  # the 702..880 solar-radii range of the estimate
                for rr in (lo, hi):
                    g.add(Circle(radius=rr, stroke_color=WHITE, stroke_width=2, stroke_opacity=0.6 * P, fill_opacity=0).move_to([cx, cy, 0]))
            # Sun and Earth at TRUE scale are far below a pixel: shown as marked specks
            sx, sy, sc = specks["sun"]
            sa = ramp(t, m["betelgeuse"], m["betelgeuse"] + 0.4)
            g.add(Dot([sx, sy, 0], radius=0.015, color=SUN).set_opacity(sa))
            g.add(Circle(radius=0.16, stroke_color=sc, stroke_width=3, stroke_opacity=sa, fill_opacity=0).move_to([sx, sy, 0]))
            g.add(txt("Sun", sx, sy + 0.5, 32, YELLOW, sa))
            ex, ey, ec = specks["earth"]
            ea = ramp(t, m["b9"], m["earths"])
            g.add(Dot([ex, ey, 0], radius=0.015, color=EARTH).set_opacity(ea))
            g.add(Circle(radius=0.16, stroke_color=ec, stroke_width=3, stroke_opacity=ea, fill_opacity=0).move_to([ex, ey, 0]))
            g.add(txt("Earth", ex, ey + 0.5, 32, WHITE, ea))
            # counters
            n = BETELGEUSE_RADIUS_SOLAR * ramp(t, m["seven"], m["four"])
            a8 = ramp(t, m["seven"] - 0.1, m["seven"] + 0.3) * (1 - ramp(t, m["b9"], m["b9"] + 0.3))
            g.add(txt(f"{n:,.0f} Suns wide", 0, -3.1, 62, YELLOW, a8))
            note = f"an estimate: {BETELGEUSE_RADIUS_LOW_SOLAR}–{BETELGEUSE_RADIUS_HIGH_SOLAR} Suns"
            g.add(txt(note, 0, -3.8, 36, GREY_B, ramp(t, m["estimate"] - 0.4, m["estimate"]) * (1 - ramp(t, m["b9"], m["b9"] + 0.3))))
            v = round(BET_EARTHS, -3) * ramp(t, m["earths"], m["across"])
            a9 = ramp(t, m["earths"], m["earths"] + 0.3)
            g.add(txt(f"≈ {round(v, -3):,.0f} Earths", 0, -3.1, 62, YELLOW, a9))
            g.add(txt("Earth is under 1 pixel here", 0, -3.8, 36, GREY_B, ramp(t, m["across"] - 0.8, m["across"] - 0.3)))
            return g
        run(self, build, m, dur)


class SizeLadder(Scene):
    """s7 - b10 'Our Sun isn't huge. It's a small rung on a very tall ladder.'  Ladder of Earth, Jupiter, Sun, Arcturus,
    Betelgeuse (circle size on a LOG scale, labelled), values from facts.py. Sun highlighted, then dimmed.
    Marks: sun (word start), huge (end), small (start), tall (start), ladder (end)."""
    CX, LAB_X = -2.6, -1.3
    def construct(self):
        self.camera.background_color = BG
        m = load_marks() or {"sun": 0.4, "huge": 1.34, "small": 2.0, "tall": 2.9, "ladder": 3.4}
        dur = float(scene_value("duration", 3.7))
        rows = [  # (name, diameter in Earths, colour, label)
            ("Earth", 1.0, EARTH, "1 Earth"),
            ("Jupiter", F["jupiter_in_earths"], JUP, f"≈ {F['jupiter_in_earths']:.0f} Earths"),
            ("Sun", RATIO, SUN, f"≈ {RATIO:.0f} Earths"),
            ("Arcturus", F["arcturus_in_earths"], ARC, f"≈ {round(F['arcturus_in_earths'], -1):,.0f} Earths"),
            ("Betelgeuse", BET_EARTHS, BET, f"≈ {round(BET_EARTHS, -3):,.0f} Earths"),
        ]
        ys = [-3.2 + 2.0 * i for i in range(5)]
        step = m["small"] / 5.0
        def rad(v): return 0.1 + 0.17 * math.log10(v)
        def build(t):
            g = VGroup()
            ext = ramp(t, m["tall"], m["ladder"])
            top = 5.3 + 0.6 * ext
            for x in (-3.9, 3.9):
                g.add(Line([x, -3.5, 0], [x, top, 0], color=GREY_B, stroke_width=5))
            hl = ramp(t, m["sun"], m["sun"] + 0.3) * (1 - ramp(t, m["small"], m["small"] + 0.4))
            dim = ramp(t, m["small"], m["small"] + 0.4)
            for i, ((name, v, col, lab), y) in enumerate(zip(rows, ys)):
                a = ramp(t, i * step, i * step + 0.4)
                if a <= 0: continue
                is_sun = name == "Sun"
                op = a * (1 - 0.65 * dim if is_sun else 1.0)
                g.add(Line([-3.9, y, 0], [3.9, y, 0], color=GREY_B, stroke_width=3).set_opacity(0.5 * a))
                if is_sun and hl > 0:
                    g.add(Circle(radius=rad(v) + 0.25 * hl, stroke_color=YELLOW, stroke_width=6, stroke_opacity=hl * a, fill_opacity=0)
                          .move_to([self.CX, y, 0]))
                g.add(Circle(radius=rad(v), fill_color=col, fill_opacity=op, stroke_color=WHITE, stroke_width=2, stroke_opacity=op)
                      .move_to([self.CX, y, 0]))
                g.add(txt(name, self.LAB_X, y + 0.25, 40, WHITE, op).align_to([self.LAB_X, 0, 0], LEFT))
                g.add(txt(lab, self.LAB_X, y - 0.3, 30, YELLOW if is_sun else GREY_B, op).align_to([self.LAB_X, 0, 0], LEFT))
            g.add(txt("(circle size on a log scale)", 0, -3.95, 26, GREY_B, ramp(t, step * 4, step * 4 + 0.5)))
            if ext > 0:                                # Betelgeuse rung glows as the ladder is shown to be tall
                g.add(Circle(radius=rad(BET_EARTHS) + 0.2 * ext, stroke_color=BET, stroke_width=5, stroke_opacity=0.8 * ext, fill_opacity=0)
                      .move_to([self.CX, ys[4], 0]))
            return g
        run(self, build, m, dur)
