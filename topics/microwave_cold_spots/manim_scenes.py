"""Manim scenes for microwave_cold_spots (Manim Community). Run: `python -m pipeline.render_scene topics/microwave_cold_spots <scene id>`.

Same contract as topics/paper42/manim_scenes.py:
  params.marks     {name: seconds}   word-anchored milestones from words.json via pipeline.timing (seconds from scene start)
  duration         scene length in seconds
  fps                   frames per second (default 30)
Every scene here is "marks only": build(t) draws the whole picture as a pure function of the clock t, so each object
appears exactly when its word is spoken and the last scene is static after its last mark (the silent tail just holds).
All numbers shown come from facts.py. Text is cached by (string, size, colour) and copied, so rendering stays fast.
"""
import json, math, os
from manim import *
import numpy as np
from facts import facts

config.pixel_width, config.pixel_height = 1080, 1920
config.frame_width, config.frame_height = 9, 16
_SCENE = json.load(open(os.environ["SCENE_JSON"], encoding="utf-8")) if os.environ.get("SCENE_JSON") else {}   # written by pipeline.render_scene (the resolved scene from scenes.json)

def scene_value(name, default=None):
    """'duration' / 'fps' of the scene, or one of its params (keys, marks, hold, run_time, upto, start, at)."""
    v = _SCENE.get(name) if name in ("duration", "fps") else _SCENE.get("params", {}).get(name)
    return default if v is None else v

config.frame_rate = int(scene_value("fps", 30))   # 60 for smoother motion; the -q flag does NOT change this
# LAYOUT: captions own the band below y=1270 px, so scenes are zoomed out to 0.84 and lifted 125 px.
_S, _LIFT = 0.84, 85   # lifted less than the template: this topic's art is landscape-shaped and sat too high
config.frame_width, config.frame_height = 9 / _S, 16 / _S
def _layout(self): self.camera.frame_center = np.array([0.0, -_LIFT / (_S * 120), 0.0])
Scene.setup = _layout
BG = "#f6efde"   # cream-lab look
# Safe zone: 12%..78% of frame height, measured from the top (frame is 16 units tall)
SAFE_TOP = 8 - 0.12 * 16     # +6.08
SAFE_BOT = 8 - 0.78 * 16     # -4.48

def snap(t):
    """Nearest whole frame, so marks and the clock live on the same grid."""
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

F = facts()
WL = F["wavelength_cm_rounded"]; HALF = F["half_wavelength_cm_rounded"]; GHZ = F["frequency_ghz"]

# ------------------------------------------------------------------ palette and small helpers
C_PANEL, C_EDGE, C_DIM = "#fffbf1", "#cfc3a4", "#e6dcc3"
C_CYAN, C_ORG, C_GRN, C_RED, C_YEL = "#2f7fd1", "#e8590c", "#2f9e44", "#d6354c", "#c98f00"
C_WHT, C_GREY, C_INK, C_RED2 = "#2e2a3a", "#8c8576", "#2e2a3a", "#d6354c"

def clamp01(x): return max(0.0, min(1.0, x))
def ease(u):
    u = clamp01(u)
    return u * u * (3 - 2 * u)
def ramp(t, a, b):
    """0 before a, 1 after b, smooth in between."""
    if b <= a: return 1.0 if t >= b else 0.0
    return ease((t - a) / (b - a))
def lin(t, a, b):
    if b <= a: return 1.0 if t >= b else 0.0
    return clamp01((t - a) / (b - a))
def bump(t, a, tau):
    """1 at a, then decays; 0 before a."""
    return math.exp(-(t - a) / tau) if t >= a else 0.0

def _rgb(c): return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
def _mix(c1, c2, a):
    a = clamp01(a)
    p, q = _rgb(c1), _rgb(c2)
    return "#%02x%02x%02x" % tuple(int(round(x + (y - x) * a)) for x, y in zip(p, q))

def _style(m, fill, op, stroke, sw, sop):
    if fill is not None and op > 0.01: m.set_fill(fill, opacity=min(op, 1.0))
    else: m.set_fill(BG, opacity=0)
    if stroke is not None and sop > 0.01: m.set_stroke(stroke, width=sw, opacity=min(sop, 1.0))
    else: m.set_stroke(BG, width=0, opacity=0)
    return m

def _rect(cx, cy, w, h, fill=None, op=1.0, stroke=None, sw=3, sop=1.0, r=0.0):
    if w < 0.01 or h < 0.01: return VGroup()
    if op <= 0.01 and (stroke is None or sop <= 0.01): return VGroup()
    rr = min(r, w / 2 - 1e-3, h / 2 - 1e-3)
    m = RoundedRectangle(width=w, height=h, corner_radius=rr) if rr > 0.005 else Rectangle(width=w, height=h)
    return _style(m, fill, op, stroke, sw, sop).move_to([cx, cy, 0])

def _disc(cx, cy, r, fill=None, op=1.0, stroke=None, sw=3, sop=1.0):
    if r < 0.01: return VGroup()
    if op <= 0.01 and (stroke is None or sop <= 0.01): return VGroup()
    return _style(Circle(radius=r), fill, op, stroke, sw, sop).move_to([cx, cy, 0])

def _seg(x1, y1, x2, y2, color, w=4, op=1.0):
    if op <= 0.01 or abs(x2 - x1) + abs(y2 - y1) < 0.01: return VGroup()
    return Line([x1, y1, 0], [x2, y2, 0]).set_stroke(color, width=w, opacity=min(op, 1.0))

def _path(pts, color, w=5, op=1.0):
    if len(pts) < 2 or op <= 0.01: return VGroup()
    m = VMobject()
    m.set_points_as_corners([[x, y, 0] for x, y in pts])
    m.set_fill(opacity=0)
    m.set_stroke(color, width=w, opacity=min(op, 1.0))
    return m

def _tri(p1, p2, p3, color, op=1.0):
    if op <= 0.01: return VGroup()
    return Polygon([p1[0], p1[1], 0], [p2[0], p2[1], 0], [p3[0], p3[1], 0]).set_fill(color, opacity=min(op, 1.0)).set_stroke(BG, width=0, opacity=0)

def _head(x, y, ang, size, color, op=1.0):
    """Arrow head with its tip at (x, y), pointing along `ang`."""
    ca, sa = math.cos(ang), math.sin(ang)
    bx, by = x - size * ca, y - size * sa
    return _tri((x, y), (bx - 0.55 * size * sa, by + 0.55 * size * ca), (bx + 0.55 * size * sa, by - 0.55 * size * ca), color, op)

def _partial(pts, p):
    """First fraction p (0..1) of a polyline, by length."""
    if p >= 1: return list(pts)
    L = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    goal, out = p * sum(L), [pts[0]]
    for (a, b), seg in zip(zip(pts, pts[1:]), L):
        if goal >= seg: out.append(b); goal -= seg
        else:
            if seg > 0: out.append((a[0] + (b[0] - a[0]) * goal / seg, a[1] + (b[1] - a[1]) * goal / seg))
            break
    return out

def _plus(cx, cy, s, color, op=1.0):
    return VGroup(_rect(cx, cy, s, s * 0.18, color, op), _rect(cx, cy, s * 0.18, s, color, op))

# text cache: one Text per (string, size, colour); every frame uses a cheap copy
_TB = {}
def _tbase(s, size, color, maxw=8.0):
    key = (s, round(size, 2), color, maxw)
    b = _TB.get(key)
    if b is None:
        b = Text(s, font_size=size, color=color)
        if b.width > maxw: b.scale(maxw / b.width)
        _TB[key] = b
    return b

def fit_size(s, size, maxw):
    """Font size at which `s` fits `maxw` (one size for every prefix of s, so typed-in text lines up)."""
    return size * min(1.0, maxw / _tbase(s, size, C_WHT, 99.0).width)

def odo_xs(cx, n=10, cw=0.64, gap=0.3, groups=(1, 3, 3, 3), sign=False):
    """Centres of the n digit cells (grouped like 2 147 483 647), the sign cell centre, and each cell's group index."""
    sw = 0.76 if sign else 0.0
    total = n * cw + (len(groups) - 1) * gap + sw
    x = cx - total / 2
    sx = x + 0.31 if sign else None
    x += sw
    xs, grp = [], []
    for gi, size in enumerate(groups):
        for _ in range(size):
            xs.append(x + cw / 2); grp.append(gi); x += cw
        x += gap
    return xs, sx, grp

class Timed(Scene):
    """Marks-only scene: build(g, t, m) adds everything visible at clock time t to the group g."""
    DUR = 10.0
    DEFAULTS = {}

    def construct(self):
        self.camera.background_color = BG
        m = {**self.DEFAULTS, **load_marks()}
        dur = float(scene_value("duration", self.DUR))
        self._texts = []
        tt = ValueTracker(0)
        def frame():
            self._texts = []
            g = VGroup()
            self.build(g, tt.get_value(), m)
            return g
        self.add(always_redraw(frame))
        drive(self, tt, list(m.values()) + [dur], hold=0.0, check=lambda: check_safe(self._texts))

    def T(self, s, size, color=C_WHT, op=1.0, x=0.0, y=0.0, anchor=None, maxw=8.0):
        if op < 0.03: return VGroup()
        t = _tbase(s, size, color, maxw).copy().set_opacity(min(op, 1.0))
        t.move_to([x, y, 0], aligned_edge=(LEFT if anchor == "l" else RIGHT if anchor == "r" else ORIGIN))
        if op >= 0.05: self._texts.append(t)
        return t

    def odo(self, g, v, cx, cy, op=1.0, cw=0.64, ch=1.1, size=64, glows=None, edge=C_EDGE, sign=None,
            n=10, groups=(1, 3, 3, 3), gap=0.3):
        """Odometer: n digit cells; v may be fractional (the digit that is about to change rolls smoothly).
        sign: None (no sign cell) or 0..1 (0 = '+', 1 = '-')."""
        xs, sx, grp = odo_xs(cx, n, cw, gap, groups, sign is not None)
        glows = glows or [0.0] * len(groups)
        iv = int(math.floor(v)); frac = v - iv
        mag = len(str(iv)) if iv > 0 else 1
        if sign is not None:
            sc = _mix(C_GRN, C_RED, sign)
            g.add(_rect(sx, cy, 0.62, ch, C_PANEL, op, sc, 4, op, r=0.12))
            g.add(_rect(sx, cy, 0.34, 0.08, sc, op))
            g.add(_rect(sx, cy, 0.08, 0.34, sc, op * (1 - sign)))
        for j in range(n):
            p = n - 1 - j
            d = (iv // 10 ** p) % 10
            roll = frac if (iv % 10 ** p) == 10 ** p - 1 else 0.0
            lead = 0.28 if (p >= mag and roll < 0.01) else 1.0
            ec = _mix(edge, C_YEL, glows[grp[j]])
            g.add(_rect(xs[j], cy, cw - 0.05, ch, C_PANEL, op, ec, 3, op, r=0.12))
            g.add(self.T(str(d), size, C_WHT, op * (1 - roll) * lead, xs[j], cy + roll * 0.35 * ch))
            if roll > 0.01:
                g.add(self.T(str((d + 1) % 10), size, C_WHT, op * roll, xs[j], cy - (1 - roll) * 0.35 * ch))
        return xs, grp

    def build(self, g, t, m):
        raise NotImplementedError


# ------------------------------------------------------------------ microwave helpers
HOT, COLD, GOLD = "#e8590c", "#2f7fd1", "#c98f00"
P = 1.5                                   # drawn spacing between neighbouring hot spots = half a wavelength ("6.1 cm")

def field(x, y):
    """Intensity 0..1 of the flat standing-wave pattern: hot at multiples of P, cold halfway between."""
    return (math.cos(math.pi * x / P) * math.cos(math.pi * y / P)) ** 2

def hcol(v): return _mix(COLD, HOT, clamp01(v) ** 0.8)

def wpts(fn, x0, x1, n=170):
    return [(float(x), float(fn(float(x)))) for x in np.linspace(x0, x1, n)]

def dim(g, x1, x2, y, color, op=1.0, w=5, tick=0.22):
    g.add(_seg(x1, y, x2, y, color, w, op))
    g.add(_seg(x1, y - tick, x1, y + tick, color, w, op))
    g.add(_seg(x2, y - tick, x2, y + tick, color, w, op))

def oven(g, cx, cy, w, h, op=1.0):
    g.add(_rect(cx, cy, w, h, C_PANEL, op, C_INK, 8, op, r=0.25))

def plate(g, cx, cy, r, op=1.0, fill=C_DIM):
    g.add(_disc(cx, cy, r, fill, op * 0.55, C_EDGE, 4, op))

def lattice(r, step):
    n = int(r / step) + 1
    return [(i * step, j * step) for i in range(-n, n + 1) for j in range(-n, n + 1) if math.hypot(i * step, j * step) <= r]


# ============================================================================ s1  b1  hook
class HookOven(Timed):
    """b1 'Inside your microwave, there are cold spots about six centimetres apart.'
    Top view of the oven: the hot/cold lattice fills in from the centre, then a dimension line between two cold spots
    and '6 cm'. Marks: inside cold six apart."""
    DUR = 5.2
    DEFAULTS = dict(inside=0.2, cold=1.6, six=3.0, apart=3.8)

    def build(self, g, t, m):
        T, R = self.T, ramp
        cx, cy = 0.0, 1.7
        a = R(t, 0.0, 0.4)
        oven(g, cx, cy, 8.0, 6.0, a)
        plate(g, cx, cy, 2.3, a)
        for (dx, dy) in lattice(2.1, P / 2):
            r = math.hypot(dx, dy)
            op = R(t, m["inside"] + 0.5 + 0.5 * r / 2.1, m["inside"] + 0.9 + 0.5 * r / 2.1)
            v = field(dx, dy)
            g.add(_disc(cx + dx, cy + dy, 0.27, hcol(v), op, C_INK, 2, op * 0.5))
        g.add(T("cold spots", 76, C_INK, R(t, m["cold"], m["cold"] + 0.3), 0, 5.35))
        s = R(t, m["six"] - 0.3, m["six"] + 0.3)
        dim(g, cx - P / 2, cx + P / 2, cy - 2.6, C_INK, s)
        g.add(_seg(cx - P / 2, cy - 0.3, cx - P / 2, cy - 2.6, C_INK, 2, s * 0.5))
        g.add(_seg(cx + P / 2, cy - 0.3, cx + P / 2, cy - 2.6, C_INK, 2, s * 0.5))
        g.add(T("6 cm", 140, C_ORG, s, 0, -2.3))


# ============================================================================ s2  b2  twelve point two centimetres
class WaveLength(Timed):
    """b2 'They are not random. The waves in there are twelve point two centimetres long.'
    A travelling wave freezes at 'twelve'; a bracket crest-to-crest and a cm ruler give its length. Marks: rand waves twelve long."""
    DUR = 4.82
    DEFAULTS = dict(rand=0.2, waves=1.4, twelve=2.7, long=4.2)

    def build(self, g, t, m):
        T, R = self.T, ramp
        W = 3.9
        cy, amp = 3.5, 0.95
        tw = min(t, m["twelve"])
        om = 2 * math.pi * 0.7
        reveal = R(t, m["waves"] - 0.2, m["waves"] + 1.0)
        f = lambda x: amp * math.sin(2 * math.pi * (x + W / 2) / W + math.pi / 2 - om * (tw - m["twelve"]))
        xs = -4.0 + 8.0 * reveal
        if xs > -3.95:
            g.add(_path([(x, cy + y) for x, y in wpts(f, -4.0, xs)], C_ORG, 8, 1.0))
        g.add(T("microwaves", 70, C_INK, R(t, m["waves"], m["waves"] + 0.3), 0, 5.4))
        b = R(t, m["twelve"] - 0.1, m["twelve"] + 0.35)
        by = 1.6
        for x in (-W / 2, W / 2):
            g.add(_disc(x, cy + amp, 0.12, C_ORG, b))
            g.add(_seg(x, cy + amp - 0.15, x, by + 0.2, C_GREY, 2, b * 0.6))
        dim(g, -W / 2, W / 2, by, C_INK, b)
        for i in range(0, 13):                                     # ruler: one tick per cm, 12.2 cm = W
            x = -W / 2 + W * i / WL
            if x > W / 2 + 0.01: break
            g.add(_seg(x, 1.0, x, 1.0 + (0.3 if i % 5 == 0 else 0.18), C_GREY, 3, b))
        g.add(_seg(-W / 2, 1.0, W / 2, 1.0, C_GREY, 3, b))
        g.add(T(f"{WL} cm", 150, C_ORG, b, 0, -0.7))


# ============================================================================ s3  b3  bounce
class Bounce(Timed):
    """b3 'The waves bounce off the metal walls, so waves going out meet waves coming back.'
    Side view: an outgoing wave hits the right wall and a returning wave travels back through it. Marks: bounce walls out back."""
    DUR = 5.7
    DEFAULTS = dict(bounce=0.6, walls=2.1, out=3.6, back=4.7)

    def build(self, g, t, m):
        T, R = self.T, ramp
        cy, amp, k = 3.2, 0.85, 2 * math.pi / 2.4
        L, Rw = -3.5, 3.5
        hit = max(m["walls"], 1.6)
        v = (Rw - L) / (hit - 0.1)
        om = k * v
        a = R(t, 0.0, 0.3)
        g.add(_rect(0, cy, 8.0, 3.4, C_PANEL, a, C_DIM, 3, a, r=0.1))
        for x in (-3.9, 3.9):                                     # metal walls
            g.add(_rect(x, cy, 0.4, 3.6, C_GREY, a, C_INK, 4, a))
            for j in range(-3, 4):
                g.add(_seg(x - 0.2, cy + j * 0.5 - 0.2, x + 0.2, cy + j * 0.5 + 0.2, C_INK, 2, a * 0.7))
        fA = min(Rw, L + v * max(0.0, t - 0.1))
        if fA > L + 0.05:
            g.add(_path([(x, cy + y) for x, y in wpts(lambda x: amp * math.sin(k * x - om * t), L, fA)], C_ORG, 7, 1.0))
        if t > hit:
            fB = max(L, Rw - v * (t - hit))
            if fB < Rw - 0.05:
                g.add(_path([(x, cy + y) for x, y in wpts(lambda x: 0.8 * amp * math.sin(k * x + om * t), fB, Rw)], C_CYAN, 7, 0.95))
        g.add(T("going out", 72, C_ORG, R(t, m["out"] - 0.2, m["out"] + 0.2), -1.9, 0.9))
        g.add(T("coming back", 72, C_CYAN, R(t, m["back"] - 0.2, m["back"] + 0.2), 1.0, -0.3))


# ============================================================================ s4  b4+b5  add and cancel
class AddCancel(Timed):
    """b4 'Where crest meets crest, they add up. That is a hot spot.' b5 'Where crest meets trough, they cancel. That is a cold spot.'
    Two waves and their sum; the second wave slides half a wavelength out of step. A disc below shows the heat.
    Marks: crest add hot trough cancel cold."""
    DUR = 7.95
    DEFAULTS = dict(crest=0.3, add=1.4, hot=2.6, trough=3.9, cancel=4.6, cold=6.2)

    def build(self, g, t, m):
        T, R = self.T, ramp
        k, om = 2 * math.pi / 3.0, 2 * math.pi * 0.7
        phi = math.pi * R(t, m["trough"] - 0.6, m["trough"] + 0.5)
        a = R(t, 0.0, 0.3)
        A = lambda x: 0.55 * math.sin(k * x - om * t)
        B = lambda x: 0.55 * math.sin(k * x - om * t + phi)
        g.add(_path([(x, 5.0 + y) for x, y in wpts(A, -4, 4)], C_ORG, 7, a))
        g.add(_path([(x, 3.7 + y) for x, y in wpts(B, -4, 4)], C_CYAN, 7, a))
        g.add(_seg(-4, 2.2, 4, 2.2, C_DIM, 3, a))
        g.add(_path([(x, 2.2 + A(x) + B(x)) for x in np.linspace(-4, 4, 170)], C_INK, 9, R(t, m["crest"] + 0.2, m["crest"] + 0.6)))
        heat = math.cos(phi / 2) ** 2
        s = R(t, m["add"] - 0.2, m["add"] + 0.4)
        g.add(_disc(0, -1.9, 0.3 + 0.95 * heat, hcol(heat), s, C_INK, 4, s))
        hot_op = R(t, m["hot"] - 0.1, m["hot"] + 0.3) * (1 - R(t, m["trough"] - 0.4, m["trough"]))
        g.add(T("hot spot", 110, C_ORG, hot_op, 0, 0.0))
        g.add(T("cold spot", 110, C_CYAN, R(t, m["cold"] - 0.1, m["cold"] + 0.3), 0, 0.0))


# ============================================================================ s5  b6  standing wave
class StandingWave(Timed):
    """b6 'The pattern never moves. Physicists call it a standing wave.'
    Wave between the walls with fixed nodes (blue) and bulges (orange); a heat strip shows hot and cold bands. Marks: never phys standing."""
    DUR = 4.2
    DEFAULTS = dict(never=0.6, phys=1.9, standing=2.5)

    def build(self, g, t, m):
        T, R = self.T, ramp
        cy, amp, kx = 3.4, 1.15, math.pi / 2.4
        om = 2 * math.pi * 0.7
        a = R(t, 0.0, 0.3)
        for x in (-3.9, 3.9):
            g.add(_rect(x, cy, 0.4, 3.6, C_GREY, a, C_INK, 4, a))
        env = lambda x: amp * abs(math.sin(kx * (x + 3.6)))
        g.add(_path([(x, cy + env(x)) for x in np.linspace(-3.6, 3.6, 120)], C_EDGE, 3, a * 0.8))
        g.add(_path([(x, cy - env(x)) for x in np.linspace(-3.6, 3.6, 120)], C_EDGE, 3, a * 0.8))
        wv = lambda x: amp * math.sin(kx * (x + 3.6)) * math.cos(om * t)
        g.add(_path([(x, cy + wv(x)) for x in np.linspace(-3.6, 3.6, 150)], C_INK, 8, a))
        n = R(t, m["never"], m["never"] + 0.4)
        for x in (-3.6, -1.2, 1.2, 3.6):
            g.add(_disc(x, cy, 0.17, C_CYAN, n, C_INK, 2, n))
        for x in (-2.4, 0.0, 2.4):
            g.add(_disc(x, cy, 0.22, C_ORG, n * 0.0 + R(t, m["never"] + 0.2, m["never"] + 0.6), C_INK, 2, 1.0))
        for i in range(48):                                         # heat strip: bright where the wave bulges
            x0 = -3.6 + 7.2 * i / 48
            xm = x0 + 0.075
            v = math.sin(kx * (xm + 3.6)) ** 2
            g.add(_rect(xm, 1.3, 0.16, 0.7, hcol(v), n, None, 0, 0))
        g.add(T("standing wave", 100, C_INK, R(t, m["standing"], m["standing"] + 0.3), 0, -0.3))


# ============================================================================ s6  b7  half a wavelength
class HalfWave(Timed):
    """b7 'Peaks sit half a wavelength apart, about six point one centimetres. Real ovens vary.'
    The standing wave with a full-wavelength bracket, then a half-wavelength bracket between two peaks; at 'vary' the peaks drift.
    Marks: peaks half six vary."""
    DUR = 6.4
    DEFAULTS = dict(peaks=0.2, half=1.4, six=3.0, vary=4.8)

    def build(self, g, t, m):
        T, R = self.T, ramp
        cy, amp, kx = 3.4, 1.1, math.pi / 2.4
        a = R(t, 0.0, 0.3)
        for x in (-3.9, 3.9):
            g.add(_rect(x, cy, 0.4, 3.6, C_GREY, a, C_INK, 4, a))
        wv = lambda x: amp * math.sin(kx * (x + 3.6))
        g.add(_path([(x, cy + wv(x)) for x in np.linspace(-3.6, 3.6, 150)], C_INK, 8, a))
        vary = R(t, m["vary"], m["vary"] + 0.5)
        jit = {-2.4: 0.28, 0.0: -0.18, 2.4: 0.12}
        pk = R(t, m["peaks"], m["peaks"] + 0.4)
        pos = {}
        for x0, y0 in ((-2.4, amp), (0.0, -amp), (2.4, amp)):
            x = x0 + jit[x0] * vary
            pos[x0] = x
            g.add(_disc(x, cy + y0, 0.22, C_ORG, pk, C_INK, 2, pk))
        h = R(t, m["half"], m["half"] + 0.4)
        dim(g, pos[-2.4], pos[0.0], 1.4, C_ORG, h, 7)
        g.add(T(f"{HALF} cm", 90, C_ORG, h * (1 - vary * 0.0), (pos[-2.4] + pos[0.0]) / 2 - 0.0, 0.6))
        g.add(T(f"{WL} \u00f7 2 = {HALF} cm", 90, C_INK, R(t, m["six"] - 0.1, m["six"] + 0.3), 0, -0.9))
        g.add(T("real ovens vary", 76, C_CYAN, vary, 0, -2.1))


# ============================================================================ s7  b8  marshmallow map
class Marshmallows(Timed):
    """b8 'Take out the turntable, lay down marshmallows, and they melt in separate dots.'
    The glass turntable slides out, marshmallows cover the tray, and only the ones on hot spots toast. Marks: take lay melt dots."""
    DUR = 5.83
    DEFAULTS = dict(take=0.2, lay=2.0, melt=3.6, dots=4.4)

    def build(self, g, t, m):
        T, R = self.T, ramp
        cx, cy = 0.0, 1.7
        oven(g, cx, cy, 8.0, 6.0)
        plate(g, cx, cy, 2.6, 1.0, "#efe6d0")
        out = R(t, m["take"] + 0.2, m["take"] + 1.4)
        if out < 0.98:                                              # the glass turntable slides out
            g.add(_disc(cx + 2.6 * out, cy - 1.6 * out, 2.35, "#cfe3ea", 0.7 * (1 - out), C_CYAN, 5, 0.9 * (1 - out)))
            g.add(_disc(cx + 2.6 * out, cy - 1.6 * out, 0.35, C_CYAN, 0.5 * (1 - out)))
        g.add(T("no turntable", 76, C_INK, R(t, m["take"] + 0.2, m["take"] + 0.6), 0, 5.35))
        pts = sorted(lattice(2.2, 0.5), key=lambda p: math.hypot(*p))
        for i, (dx, dy) in enumerate(pts):
            op = R(t, m["lay"] + 0.012 * i, m["lay"] + 0.012 * i + 0.25)
            v = field(dx, dy)
            melt = R(t, m["melt"], m["melt"] + 0.8) * (v ** 2)
            size = 0.36 * (1 + 0.55 * melt)
            col = _mix("#ffffff", "#a9641d", melt)
            g.add(_rect(cx + dx, cy + dy, size, size, col, op, C_EDGE if melt < 0.3 else "#6b3d12", 2, op, r=0.1))
        g.add(T("melted dots", 100, C_ORG, R(t, m["dots"], m["dots"] + 0.3), 0, -2.3))


# ============================================================================ s8  b9  speed of light
class SpeedOfLight(Timed):
    """b9 'Measure those dots and multiply by two point four five gigahertz, and you get a rough speed of light.'
    Dot spacing doubles to the wavelength, times the frequency gives about 299,000 km/s. Marks: measure mult ghz get light."""
    DUR = 6.88
    DEFAULTS = dict(measure=0.2, mult=2.0, ghz=3.0, get=4.6, light=5.4)

    def build(self, g, t, m):
        T, R = self.T, ramp
        a = R(t, m["measure"], m["measure"] + 0.4)
        xs = (-2.4, 0.0, 2.4)
        for x in xs:
            g.add(_disc(x, 5.0, 0.3, HOT, a, C_INK, 3, a))
        dim(g, xs[0], xs[1], 4.25, C_ORG, a, 6)
        dm = R(t, m["mult"] - 0.3, m["mult"] + 0.3)
        dim(g, xs[0], xs[2], 3.6, C_INK, dm, 6)
        g.add(T(f"{HALF} cm \u00d7 2 = {WL} cm", 72, C_INK, a, 0, 2.6))
        g.add(T(f"\u00d7 {GHZ} GHz", 110, C_ORG, R(t, m["ghz"] - 0.2, m["ghz"] + 0.3), 0, 1.0))
        gt = R(t, m["get"], m["get"] + 0.4)
        g.add(_rect(0, -1.0, 8.4, 1.5, C_PANEL, gt, C_GRN, 6, gt, r=0.2))
        g.add(T(f"\u2248 {F['speed_estimate_km_s']:,.0f} km/s", 84, C_GRN, gt, 0, -1.0))
        g.add(T(f"speed of light: {F['speed_true_km_s']:,} km/s", 56, C_GREY, R(t, m["light"], m["light"] + 0.4), 0, -2.2))


# ============================================================================ s9  b10+b11  turntable and stir
class TurntableStir(Timed):
    """b10 'The turntable does not remove the pattern. It just spins your food through it.' b11 'That is why stirring halfway helps.'
    The heat pattern stays put while the plate turns; each food piece takes the average of the spots it passed. Stirring evens them out.
    Marks: turn pattern spins stir halfway."""
    DUR = 7.7
    DEFAULTS = dict(turn=0.2, pattern=1.4, spins=3.6, stir=5.6, halfway=6.2)

    def build(self, g, t, m):
        T, R = self.T, ramp
        cx, cy = 0.0, 1.9
        oven(g, cx, cy, 8.0, 5.6)
        plate(g, cx, cy, 2.3)
        pat = 0.45 + 0.4 * R(t, m["pattern"], m["pattern"] + 0.5)
        for (dx, dy) in lattice(2.1, P / 2):
            g.add(_disc(cx + dx, cy + dy, 0.2, hcol(field(dx, dy)), pat * 0.7, None, 0, 0))
        w, t0 = 2 * math.pi / 6.5, 0.3
        angs = [i * 2 * math.pi / 7 for i in range(7)]
        rads = [1.5] * 7
        th = lambda s: w * max(0.0, s - t0)
        temps = []
        for a0, r0 in zip(angs, rads):
            tot, steps = 0.0, 36
            for q in range(steps):
                s = t * (q + 0.5) / steps
                tot += field(r0 * math.cos(a0 + th(s)), r0 * math.sin(a0 + th(s)))
            temps.append(tot / steps)
        mean = sum(temps) / len(temps)
        mix = R(t, m["stir"] + 0.2, m["stir"] + 1.4)
        g.add(_seg(cx, cy, cx + 2.2 * math.cos(th(t)), cy + 2.2 * math.sin(th(t)), C_GREY, 3, 0.7))
        for a0, r0, tmp in zip(angs, rads, temps):
            x, y = cx + r0 * math.cos(a0 + th(t)), cy + r0 * math.sin(a0 + th(t))
            v = (tmp * (1 - mix) + mean * mix)
            col = _mix(COLD, HOT, clamp01((v - 0.15) / 0.55) if t > t0 + 0.2 else 0.2)
            g.add(_disc(x, y, 0.34, col, 1.0, C_INK, 4, 1.0))
        if mix > 0.01 or t > m["stir"]:                              # spoon swirl
            sa = R(t, m["stir"] - 0.2, m["stir"] + 0.3) * (1 - R(t, m["halfway"] + 1.2, m["halfway"] + 1.5))
            s_ = t * 5.0
            sp = [(cx + (0.2 + 0.12 * q) * math.cos(0.5 * q + s_), cy + (0.2 + 0.12 * q) * math.sin(0.5 * q + s_)) for q in range(0, 16)]
            g.add(_path(sp, C_INK, 6, sa * 0.8))
            g.add(_disc(sp[-1][0], sp[-1][1], 0.22, C_GREY, sa, C_INK, 3, sa))
        before = R(t, m["pattern"], m["pattern"] + 0.4) * (1 - R(t, m["stir"] - 0.3, m["stir"]))
        g.add(T("pattern stays fixed", 70, C_INK, before, 0, -1.5))
        g.add(T("stir halfway", 100, C_GRN, R(t, m["stir"], m["stir"] + 0.3), 0, -1.5))


# ============================================================================ s10  b12  the payoff
class MapPayoff(Timed):
    """b12 'Your microwave is not broken. It is drawing a map of invisible waves.'
    The full hot/cold map fills the oven and faint rings of waves ripple over it. Marks: broken drawing map invisible."""
    DUR = 6.24
    DEFAULTS = dict(broken=0.4, drawing=2.2, map=3.0, invisible=3.8)

    def build(self, g, t, m):
        T, R = self.T, ramp
        cx, cy = 0.0, 2.0
        oven(g, cx, cy, 8.0, 6.0)
        plate(g, cx, cy, 2.6)
        for (dx, dy) in lattice(2.5, 0.375):
            r = math.hypot(dx, dy)
            op = 0.3 + 0.7 * R(t, m["drawing"] + 0.6 * r / 2.5, m["drawing"] + 0.6 * r / 2.5 + 0.5)
            g.add(_disc(cx + dx, cy + dy, 0.17, hcol(field(dx, dy)), op, None, 0, 0))
        wv = R(t, m["invisible"] - 0.2, m["invisible"] + 0.6)
        for q in range(4):
            ph = (t * 0.5 + q / 4.0) % 1.0
            g.add(_disc(cx, cy, 0.4 + 2.9 * ph, None, 0, C_CYAN, 5, 0.55 * (1 - ph) * wv))
        g.add(T("a map of", 90, C_INK, R(t, m["map"] - 0.2, m["map"] + 0.3), 0, -1.5))
        g.add(T("invisible waves", 100, C_CYAN, R(t, m["invisible"] - 0.1, m["invisible"] + 0.3), 0, -2.6))
