"""Manim scenes for the_date_computers_break_19 (Manim Community). Run: `python -m pipeline.render_scene topics/the_date_computers_break_19 <scene id>`.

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
from facts import facts, EPOCH, MAX_S32, MIN_S32, AOL_BILLION_S, AOL_DATE, UNIVERSE_AGE_BYR, at as _at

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

# ------------------------------------------------------------------ facts used on screen
F = facts()
MAXY, WRAPY, EPOCHY = F["max_year"], F["wrap_year"], EPOCH.year          # 2038, 1901, 1970
LAST_DM = _at(MAX_S32).strftime("%d %b").upper()                           # 19 JAN
WRAP_DM = _at(MIN_S32).strftime("%d %b").upper()                           # 13 DEC  (wrap_to_utc: 13 December 1901)
AOL_YEAR = int(AOL_DATE[-4:])                                              # 2006

# ------------------------------------------------------------------ palette and small helpers
C_PANEL, C_EDGE, C_DIM = "#141b30", "#2b3558", "#232b47"
C_CYAN, C_ORG, C_GRN, C_RED, C_YEL = "#4fd1ff", "#ff9f43", "#4ade80", "#ff5c6c", "#ffd84d"
C_WHT, C_GREY, C_INK, C_RED2 = "#f2f5ff", "#8a93b5", "#10152b", "#d6354c"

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


# ============================================================================ s1  b1  the hook
class HookClock(Timed):
    """b1 'One tick after 03:14:07 UTC, on the nineteenth of January 2038, many computers will think it is 1901.'
    The clock types 03 : 14 : 07 as each number is spoken, a calendar card appears (day, month, year), a computer
    'thinks', and the year glitches from 2038 to 1901. Marks: tick h m s utc day mon yr pc think flip flip_end."""
    DUR = 9.95
    DEFAULTS = dict(tick=0.18, h=0.72, m=1.1, s=1.88, utc=2.66, day=4.0, mon=4.56, yr=5.54, pc=6.92, think=7.74, flip=8.24, flip_end=9.16)

    def build(self, g, t, m):
        T = self.T
        a = ramp(t, 0.0, 0.5)
        glow = ramp(t, m["s"], m["s"] + 0.4)
        g.add(_rect(0, 4.6, 8.0, 2.1, C_PANEL, a, _mix(C_EDGE, C_CYAN, glow), 4, a, r=0.3))
        full = "03:14:07"
        size = fit_size(full, 112, 5.3)
        wfull = _tbase(full, size, C_CYAN).width
        wutc = _tbase("UTC", 52, C_GREY).width
        x0 = -(wfull + 0.35 + wutc) / 2
        for s_, ts in (("03", m["h"]), ("03:14", m["m"]), (full, m["s"])):
            g.add(T(s_, size, C_CYAN, a * ramp(t, ts, ts + 0.2), x0, 4.6, anchor="l"))
        g.add(T("UTC", 52, C_GREY, a * ramp(t, m["utc"], m["utc"] + 0.3), x0 + wfull + 0.35, 4.5, anchor="l"))
        led = 0.25 + 0.75 * max(0.0, 1 - ((t - m["tick"]) % 1.0) * 4) if t >= m["tick"] else 0.25      # one blink per second
        g.add(_disc(3.45, 5.3, 0.13, _mix(C_DIM, C_GRN, led), a))

        # calendar card
        ca = ramp(t, m["day"], m["day"] + 0.5)
        fl = ramp(t, m["flip"], m["flip"] + 0.5)
        u = t - m["flip"]
        cx = 0.12 * math.sin(t * 80) * bump(t, m["flip"], 0.35) if u >= 0 else 0.0
        g.add(_rect(cx, 0.9, 5.6, 4.6, "#f4f6ff", ca, _mix("#c9cfe8", C_RED, fl), 6, ca, r=0.3))
        g.add(_rect(cx, 2.72, 5.3, 0.8, C_RED2, ca, r=0.15))
        for sx in (-1.6, 1.6): g.add(_disc(cx + sx, 3.2, 0.14, C_INK, ca))
        g.add(T("JANUARY", 56, C_WHT, ca * ramp(t, m["mon"], m["mon"] + 0.4), cx, 2.72))
        g.add(T(LAST_DM.split()[0].lstrip("0"), 200, C_INK, ca, cx, 1.15))
        if u < 0: ys, yc = str(MAXY), C_INK
        elif u < 0.36: ys, yc = (str(WRAPY) if int(u * 16) % 2 else str(MAXY)), C_RED2
        else: ys, yc = str(WRAPY), C_RED2
        g.add(T(ys, 100, yc, ca * ramp(t, m["yr"], m["yr"] + 0.5), cx, -0.75))
        if 0 <= u < 0.5:                                           # glitch bars
            for k in range(3):
                g.add(_rect(cx + 0.35 * math.sin(t * 55 + k * 2), -0.45 - 0.3 * k, 4.6, 0.07, C_RED, 0.7 * bump(t, m["flip"], 0.2)))

        # the computer that "thinks"
        pa = ramp(t, m["pc"], m["pc"] + 0.5)
        g.add(_rect(0, -3.0, 2.6, 1.6, C_PANEL, pa, C_CYAN, 5, pa, r=0.18))
        g.add(_rect(0, -3.0, 2.25, 1.25, "#0e1830", pa, r=0.1))
        for k, w in enumerate((1.5, 1.0, 1.3)):
            g.add(_rect(-1.1 + w / 2 + 0.1, -2.65 - 0.3 * k, w, 0.1, C_CYAN, pa * 0.8, r=0.04))
        g.add(_rect(0, -3.98, 0.4, 0.3, C_EDGE, pa))
        g.add(_rect(0, -4.18, 1.5, 0.14, C_EDGE, pa, r=0.05))
        for k in range(3):                                         # thought dots rise toward the date
            ph = ramp(t, m["think"] + k * 0.15, m["think"] + k * 0.15 + 0.35)
            g.add(_disc(0, -2.05 + 0.27 * k, 0.05 + 0.03 * k, C_CYAN, ph * (1 - fl)))


# ============================================================================ s2  b2+b3  one number of seconds
class SecondsCounter(Timed):
    """b2 'Most computers keep time as one number: the seconds counted since midnight, 1 January 1970.'
    b3 'Every second that number grows by one, like a car's odometer.'
    A clock icon feeds a ten-digit odometer that starts at 0; the label types in; each second it ticks +1; a car drives in.
    Marks: keep one seconds since jan epoch epoch_end every grows car odo."""
    DUR = 12.52
    DEFAULTS = dict(keep=1.14, one=2.1, seconds=3.16, since=3.9, jan=5.1, epoch=5.84, epoch_end=7.27, every=7.87, grows=9.43, car=11.03, odo=11.49)

    def build(self, g, t, m):
        R, T = ramp, self.T
        # "Why?"  a question mark that gives way to the clock
        g.add(T("?", 260, C_YEL, R(t, 0.0, 0.3) * (1 - R(t, m["keep"] - 0.1, m["keep"] + 0.4)), 0, 2.4))
        # ticks of the counter
        tk = [m["every"] + 0.5 + k * 0.95 for k in range(4)]
        v = sum(R(t, a, a + 0.25) for a in tk)
        if t > m["odo"]:
            u = t - m["odo"]
            v = 4 + 2 * u + 10 * u * u
        # clock icon
        ac = R(t, m["keep"], m["keep"] + 0.5)
        g.add(_disc(0, 4.6, 0.95, C_PANEL, ac, C_CYAN, 6, ac))
        for k in range(12):
            an = k * math.pi / 6
            g.add(_seg(0.78 * math.cos(an), 4.6 + 0.78 * math.sin(an), 0.88 * math.cos(an), 4.6 + 0.88 * math.sin(an), C_GREY, 3, ac))
        g.add(_seg(0, 4.6, 0.0, 5.2, C_WHT, 6, ac))
        g.add(_seg(0, 4.6, 0.38, 4.6 + 0.0, C_WHT, 6, ac))
        sa = math.pi / 2 - (math.pi / 6) * v
        g.add(_seg(0, 4.6, 0.8 * math.cos(sa), 4.6 + 0.8 * math.sin(sa), C_YEL, 4, ac))
        g.add(_disc(0, 4.6, 0.07, C_YEL, ac))
        # arrow clock -> number
        aa = R(t, m["one"], m["one"] + 0.4)
        g.add(_seg(0, 3.55, 0, 3.0 + 0.5 * (1 - aa), C_GREY, 5, aa))
        g.add(_head(0, 2.95, -math.pi / 2, 0.3, C_GREY, aa))
        # the odometer
        oa = R(t, m["one"], m["one"] + 0.6)
        glow = 0.8 * R(t, m["epoch"], m["epoch"] + 0.3) * (1 - R(t, m["epoch_end"], m["epoch_end"] + 0.4))
        glow = max(glow, 0.9 * bump(t, m["odo"], 0.5))
        self.odo(g, v, 0, 1.9, oa, glows=[glow] * 4)
        # "+1" pops
        for a in tk:
            u = (t - a) / 0.7
            if 0 <= u <= 1: g.add(T("+1", 64, C_YEL, 1 - u, 3.3, 2.95 + 0.45 * u))
        # label, typed in word by word
        full = "seconds since 1 Jan 1970"
        size = fit_size(full, 46, 7.4)
        x0 = -_tbase(full, size, C_WHT).width / 2
        for s_, ts in (("seconds", m["seconds"]), ("seconds since", m["since"]), ("seconds since 1 Jan", m["jan"]), (full, m["epoch"])):
            g.add(T(s_, size, C_WHT, R(t, ts, ts + 0.25), x0, 0.55, anchor="l"))
        # the car
        cp = R(t, m["car"], m["odo"] + 0.9)
        x = -7.0 + 7.0 * cp
        ac2 = R(t, m["car"], m["car"] + 0.2)
        if ac2 > 0.01:
            g.add(_rect(x, -2.0, 3.0, 0.8, "#2b9fd6", ac2, r=0.25))
            g.add(_rect(x - 0.1, -1.4, 1.6, 0.6, "#2b9fd6", ac2, r=0.25))
            g.add(_rect(x - 0.1, -1.4, 1.3, 0.4, "#0e1830", ac2, r=0.15))
            for wx in (-0.95, 0.95): g.add(_disc(x + wx, -2.45, 0.38, BG, ac2, C_WHT, 5, ac2))
            sp = (1 - cp) * ac2
            for k in range(3): g.add(_seg(x - 2.0 - 0.5 * k, -1.8 - 0.25 * k, x - 3.0 - 0.5 * k, -1.8 - 0.25 * k, C_GREY, 4, sp))


# ============================================================================ s3  b4+b5  32 switches, one sign bit
class BitSwitches(Timed):
    """b4 'Older systems store it in 32 bits. A bit is one switch, on or off.'  b5 'One bit is the sign, plus or minus.
    That leaves 31 for the number itself.'  A 4x8 grid of switches appears and counts to 32, one switch flips on then off,
    the first switch becomes the sign (+ / -), and the other 31 are tinted as a bar fills.
    Marks: g0 c0 c1 bitis swend on off off_end sgn0 sgn1 plus minus lv0 lv1."""
    DUR = 13.07
    DEFAULTS = dict(g0=0.22, c0=1.94, c1=2.94, bitis=3.78, swend=4.8, on=5.36, off=5.78, off_end=6.04,
                    sgn0=6.65, sgn1=7.83, plus=8.23, minus=9.03, lv0=10.55, lv1=12.11)
    YS = [3.2, 2.1, 1.0, -0.1]

    def build(self, g, t, m):
        R, T = ramp, self.T
        pan = R(t, m["g0"], m["g0"] + 0.6)
        g.add(_rect(0, 1.55, 8.5, 4.9, C_PANEL, pan, C_EDGE, 3, pan, r=0.3))
        hl = R(t, m["bitis"], m["bitis"] + 0.3) * (1 - R(t, m["off_end"] + 0.5, m["off_end"] + 0.8))
        for idx in range(32):
            r_, c_ = divmod(idx, 8)
            x, y = -3.5 + c_ * 1.0, self.YS[r_]
            a0 = m["g0"] + 0.1 + idx * 0.03
            ap = R(t, a0, a0 + 0.3)
            on = R(t, m["c0"] + idx / 31 * (m["c1"] - m["c0"]), m["c0"] + idx / 31 * (m["c1"] - m["c0"]) + 0.12)
            off = R(t, m["c1"] + 0.4 + idx * 0.015, m["c1"] + 0.65 + idx * 0.015)
            lit = on * (1 - off)
            onc, offc = C_CYAN, C_DIM
            if idx == 31:
                lit = max(lit, R(t, m["on"], m["on"] + 0.25) * (1 - R(t, m["off"], m["off"] + 0.25)))
                if hl > 0.01:
                    g.add(_rect(x, y, 1.0 + 0.04 * math.sin(t * 9), 0.7, None, 1.0, C_YEL, 5, hl, r=0.3))
            if idx == 0:
                sg = R(t, m["sgn0"], m["sgn0"] + 0.3)
                lit = max(lit, R(t, m["minus"], m["minus"] + 0.3) * (1 - R(t, m["lv0"] - 0.2, m["lv0"])))
                onc, offc = C_ORG, _mix(C_DIM, "#6b4520", sg)
                if sg > 0.01: g.add(_rect(x, y, 1.0, 0.7, None, 1.0, C_ORG, 5, sg, r=0.3))
            else:
                tint = R(t, m["lv0"] + (idx - 1) / 30 * (m["lv1"] - m["lv0"]), m["lv0"] + (idx - 1) / 30 * (m["lv1"] - m["lv0"]) + 0.25)
                offc = _mix(C_DIM, "#1c5f7a", tint)
            g.add(_rect(x, y, 0.74, 0.4, _mix(offc, onc, lit), ap, r=0.2))
            g.add(_disc(x - 0.17 + 0.34 * lit, y, 0.15, _mix("#9aa3c4", C_WHT, lit), ap))
        # top slot: "32 bits" counting, then ON / OFF, then the sign glyphs
        n = int(round(32 * lin(t, m["c0"], m["c1"])))
        g.add(T(f"{n} bits", 96, C_YEL, R(t, m["c0"], m["c0"] + 0.2) * (1 - R(t, m["bitis"], m["bitis"] + 0.3)), 0, 5.0))
        g.add(T("ON", 96, C_GRN, R(t, m["on"], m["on"] + 0.2) * (1 - R(t, m["off"], m["off"] + 0.15)), 0, 5.0))
        g.add(T("OFF", 96, C_GREY, R(t, m["off"], m["off"] + 0.2) * (1 - R(t, m["off_end"] + 0.4, m["off_end"] + 0.8)), 0, 5.0))
        fade = 1 - R(t, m["lv0"] - 0.3, m["lv0"])
        g.add(_plus(-1.3, 5.0, 0.9, C_GRN, R(t, m["plus"], m["plus"] + 0.25) * fade))
        g.add(_rect(1.3, 5.0, 0.9, 0.16, C_RED, R(t, m["minus"], m["minus"] + 0.25) * fade))
        # bottom bar: 1 sign bit | 31 value bits
        bw, bx0 = 7.8, -3.9
        wcell = bw / 32
        g.add(_rect(0, -1.9, bw, 0.5, C_DIM, R(t, m["sgn0"], m["sgn0"] + 0.3), r=0.1))
        ws = wcell * R(t, m["sgn0"], m["sgn1"])
        g.add(_rect(bx0 + ws / 2, -1.9, ws, 0.5, C_ORG))
        wv = (bw - wcell) * R(t, m["lv0"], m["lv1"])
        g.add(_rect(bx0 + wcell + wv / 2, -1.9, wv, 0.5, C_CYAN))
        g.add(T("sign", 44, C_ORG, R(t, m["sgn1"] - 0.5, m["sgn1"]), bx0, -2.75, anchor="l"))
        nv = int(round(31 * lin(t, m["lv0"], m["lv0"] + 0.7)))
        g.add(T(f"{nv} bits for the number", 44, C_CYAN, R(t, m["lv0"], m["lv0"] + 0.2), -2.4, -2.75, anchor="l", maxw=6.5))


# ============================================================================ s4  b6  the biggest number
class MaxNumber(Timed):
    """b6 'The biggest number they can hold is 2,147,483,647.'  The 31 value bits light up while the odometer assembles
    the number chunk by chunk (billion, million, thousand, units), and a bar fills to its maximum.
    Marks: big num hold bs be ms me ts te us ue."""
    DUR = 10.36
    DEFAULTS = dict(big=0.1, num=0.4, hold=1.28, bs=2.12, be=2.96, ms=3.58, me=5.44, ts=6.0, te=7.94, us=8.58, ue=9.84)

    def build(self, g, t, m):
        R, T = ramp, self.T
        bil = MAX_S32 // 10 ** 9 * 10 ** 9
        mil = MAX_S32 % 10 ** 9 // 10 ** 6 * 10 ** 6
        tho = MAX_S32 % 10 ** 6 // 10 ** 3 * 10 ** 3
        uni = MAX_S32 % 1000
        parts = [("bs", "be", bil), ("ms", "me", mil), ("ts", "te", tho), ("us", "ue", uni)]
        v = sum(val * R(t, m[a], m[b]) for a, b, val in parts)
        fin = R(t, m["ue"], m["ue"] + 0.3)
        glows = [max(R(t, m[a], m[a] + 0.2) * (1 - R(t, m[b], m[b] + 0.5)), 0.7 * fin) for a, b, _ in parts]
        # bit row: sign off, 31 value bits light up in step with the speech
        ba = R(t, m["big"], m["big"] + 0.4)
        q = lin(t, m["bs"], m["ue"])
        for i in range(32):
            x = -3.95 + i * 0.255
            if i == 0:
                g.add(_rect(x, 3.9, 0.2, 0.5, C_DIM, ba, C_ORG, 3, ba, r=0.04))
            else:
                lit = clamp01(q * 31 - (i - 1))
                g.add(_rect(x, 3.9, 0.2, 0.5, _mix(C_DIM, C_CYAN, lit), ba, r=0.04))
        # odometer + group labels
        oa = R(t, m["num"], m["num"] + 0.5)
        cy, ch = 1.7, 1.1
        xs, grp = self.odo(g, v, 0, cy, oa, ch=ch, glows=glows)
        for k, (name, key) in enumerate((("billion", "bs"), ("million", "ms"), ("thousand", "ts"))):
            cxk = sum(x for x, gi in zip(xs, grp) if gi == k) / sum(1 for gi in grp if gi == k)
            if k == 0:      # "billion" sits one line lower, left-aligned, so it never touches "million"
                g.add(T(name, 44, C_GREY, R(t, m[key], m[key] + 0.3), -4.0, cy - ch / 2 - 1.05, anchor="l"))
                g.add(_seg(cxk, cy - ch / 2 - 0.1, cxk, cy - ch / 2 - 0.75, C_GREY, 3, R(t, m[key], m[key] + 0.3) * 0.6))
            elif k == 2:    # "thousand" on the lower line, right-aligned, so it never touches "million"
                g.add(T(name, 44, C_GREY, R(t, m[key], m[key] + 0.3), 4.0, cy - ch / 2 - 1.05, anchor="r"))
                g.add(_seg(cxk, cy - ch / 2 - 0.1, cxk, cy - ch / 2 - 0.75, C_GREY, 3, R(t, m[key], m[key] + 0.3) * 0.6))
            else:
                g.add(T(name, 44, C_GREY, R(t, m[key], m[key] + 0.3), cxk, cy - ch / 2 - 0.45))
        g.add(T("biggest 32-bit number", 50, C_YEL, R(t, m["hold"], m["hold"] + 0.4), 0, -0.85))
        # bar: how full the counter is
        g.add(_rect(0, -2.2, 8.0, 0.5, C_DIM, oa, r=0.25))
        w = 8.0 * v / MAX_S32
        g.add(_rect(-4.0 + w / 2, -2.2, w, 0.5, _mix(C_CYAN, C_YEL, fin), 1.0, r=0.25))


# ============================================================================ s5  b7  68 years on a timeline
class SixtyEightYears(Timed):
    """b7 'Counting up from 1970, that takes about 68 years.'  A timeline from 1970 fills while the odometer races to its
    maximum and a '68 years' readout counts up.  Marks: y70 takes yrs."""
    DUR = 4.92
    DEFAULTS = dict(y70=0.66, takes=2.3, yrs=3.78)

    def build(self, g, t, m):
        R, T = ramp, self.T
        yrs = int(round(F["years_to_overflow_from_1970"]))                     # 68
        p = R(t, m["takes"], m["yrs"])
        a = R(t, 0.0, 0.5)
        self.odo(g, MAX_S32 * p, 0, 3.0, a)
        bx0, bw, by = -4.0, 8.0, -0.9
        ta = R(t, 0.0, 0.5)
        g.add(_rect(0, by, bw, 0.5, C_DIM, ta, r=0.25))
        w = bw * p
        g.add(_rect(bx0 + w / 2, by, w, 0.5, C_CYAN, 1.0, r=0.25))
        for yy in range(EPOCHY + 10, EPOCHY + yrs, 10):                        # decade ticks appear as the bar passes them
            xx = bx0 + bw * (yy - EPOCHY) / yrs
            g.add(_seg(xx, by - 0.4, xx, by + 0.4, C_WHT, 3, 0.6 * R(t, m["takes"], m["takes"] + 0.2) * (1 if xx <= bx0 + w else 0)))
        g.add(_disc(bx0 + w, by, 0.3, C_YEL, ta * (0.2 + 0.8 * R(t, m["y70"], m["y70"] + 0.3))))
        g.add(T(str(EPOCHY), 52, C_WHT, R(t, m["y70"], m["y70"] + 0.4), bx0, by - 1.0, anchor="l"))
        g.add(T(str(MAXY), 52, C_WHT, R(t, m["yrs"] - 0.5, m["yrs"] - 0.1), bx0 + bw, by - 1.0, anchor="r"))
        n = int(round(yrs * p))
        g.add(T(f"{n} years", 104, C_YEL, R(t, m["takes"], m["takes"] + 0.2), 0, 1.15))


# ============================================================================ s6  b8+b9  add one second: the rollover
class Rollover(Timed):
    """b8 'Now, add one more second.'  b9 'The sign bit turns on, the number turns negative, and negative means before 1970.
    The clock jumps back to December, 1901.'
    Full counter (all 31 value bits on) + 1: the carry ripples through every value bit, turning them OFF, the sign bit turns
    ON, the number becomes -2,147,483,648 and the date card jumps back.
    Marks: add sec rip0 rip1 son neg0 neg1 ann ann_end clock jumps dec yr1."""
    DUR = 14.12
    DEFAULTS = dict(add=0.78, sec=1.84, rip0=3.08, rip1=3.98, son=4.32, neg0=5.28, neg1=6.2, ann=7.08, ann_end=9.46,
                    clock=10.16, jumps=10.4, dec=11.48, yr1=13.36)

    def build(self, g, t, m):
        R, T = ramp, self.T
        ap = R(t, 0.0, 0.6)
        tension = R(t, m["sec"], m["sec"] + 0.3) * (1 - R(t, m["rip0"], m["rip0"] + 0.1))
        trem = 0.03 * math.sin(t * 50) * tension
        # 32 bit cells: sign first, bit 31 .. 16 on the top row, 15 .. 0 below
        for i in range(32):
            if i == 31:
                x, y = -3.75 + trem, 4.95
                lit = R(t, m["rip1"], m["son"])
                g.add(_rect(x, y, 0.42, 0.42, _mix(C_DIM, C_ORG, lit), ap, C_ORG, 3, ap, r=0.08))
                continue
            if i >= 16: x, y = -3.75 + (31 - i) * 0.5 + trem, 4.95      # bits 30..16 follow the sign cell on the top row
            else: x, y = -3.75 + (15 - i) * 0.5 + trem, 4.45            # bits 15..0 on the row below
            ts = m["rip0"] + (i / 30) * (m["rip1"] - m["rip0"])
            off = R(t, ts, ts + 0.12)
            flash = math.exp(-abs(t - ts) * 8) if m["rip0"] - 0.2 < t < m["rip1"] + 0.5 else 0.0
            g.add(_rect(x, y, 0.42, 0.42, _mix(_mix(C_CYAN, C_DIM, off), C_WHT, flash * 0.8), ap, r=0.08))
        # the number (sign cell + 10 digits)
        neg = R(t, m["neg0"], m["neg1"])
        shake = 0.12 * math.sin(t * 90) * bump(t, m["neg0"], 0.25) if t >= m["neg0"] else 0.0
        glow = 0.6 * tension * (0.5 + 0.5 * math.sin(t * 8))
        edge = _mix(_mix(C_EDGE, C_YEL, glow), C_RED, R(t, m["neg0"], m["neg0"] + 0.3))
        self.odo(g, MAX_S32 + neg, shake, 2.1, ap, cw=0.64, ch=1.1, sign=R(t, m["neg0"] + 0.2, m["neg1"]), edge=edge)
        # slot between number and date: "+1 second", later "negative = before 1970"
        pa = R(t, m["add"], m["add"] + 0.3) * (1 - R(t, m["rip0"] + 0.2, m["rip0"] + 0.6))
        g.add(T("+1 second", 70, C_YEL, pa, 0, 0.45))
        g.add(_head(0, 1.45, math.pi / 2, 0.28, C_YEL, pa))
        g.add(T("negative = before 1970", 48, C_RED, R(t, m["ann"], m["ann"] + 0.4), 0, 0.45))
        # date card
        clk = R(t, m["clock"], m["clock"] + 0.3)
        u = t - m["clock"]
        dx = 0.12 * math.sin(t * 70) * bump(t, m["clock"], 0.4) if u >= 0 else 0.0
        g.add(_rect(dx, -2.2, 6.6, 2.0, "#f4f6ff", ap, _mix("#c9cfe8", C_RED, clk), 6, ap, r=0.3))
        yp = R(t, m["jumps"], m["yr1"])
        year = int(round(MAXY + (WRAPY - MAXY) * yp))
        dm = WRAP_DM if t >= m["dec"] else LAST_DM
        g.add(T(f"{dm} {year}", 72, C_INK, ap, dx, -2.2, maxw=6.2))
        if 0 <= u < 0.4:
            g.add(_rect(dx + 0.3 * math.sin(t * 60), -2.2 + 0.25 * math.sin(t * 40), 5.6, 0.07, C_RED, 0.7 * bump(t, m["clock"], 0.2)))


# ============================================================================ s7  b10  136 years back, no room left
class JumpBack(Timed):
    """b10 'A jump back of a hundred thirty six years. The date did not break; the counter ran out of room.'
    An arrow sweeps from 2038 back to 1901 along a timeline with a '136 years' readout; a calendar gets a check mark
    (the date is fine); a full counter bounces a +1 away and shows FULL.
    Marks: back hund hund_e yrs date date_e counter ran out room room_e."""
    DUR = 8.23
    DEFAULTS = dict(back=0.12, hund=1.22, hund_e=2.5, yrs=2.88, date=3.78, date_e=5.02, counter=5.88, ran=6.2, out=6.7, room=7.12, room_e=7.4)

    def build(self, g, t, m):
        R, T = ramp, self.T
        X = lambda yr: -3.9 + (yr - WRAPY) / (MAXY - WRAPY) * 7.8
        ty = 3.4
        a = R(t, 0.0, 0.6)
        g.add(_rect(0, ty, 7.8, 0.12, C_EDGE, a, r=0.05))
        for yr, col in ((WRAPY, C_RED), (EPOCHY, C_WHT), (MAXY, C_CYAN)):
            g.add(_disc(X(yr), ty, 0.17, col, a))
        g.add(T(str(WRAPY), 48, C_RED, a, -4.0, 2.6, anchor="l"))
        g.add(T(str(EPOCHY), 48, C_WHT, a, X(EPOCHY), 2.6))
        g.add(T(str(MAXY), 48, C_CYAN, a, 4.0, 2.6, anchor="r"))
        # the jump back
        p = R(t, m["back"], m["yrs"])
        if p > 0.01:
            k = max(3, int(60 * p) + 2)
            pts = [(X(MAXY) + (X(WRAPY) - X(MAXY)) * (p * i / (k - 1)), ty + 1.4 * math.sin(math.pi * p * i / (k - 1))) for i in range(k)]
            g.add(_path(pts, C_ORG, 8))
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            g.add(_head(x2, y2, math.atan2(y2 - y1, x2 - x1), 0.4, C_ORG))
        n = int(round(F["jump_back_years"] * lin(t, m["hund"], m["hund_e"])))
        g.add(T(f"{n} years", 84, C_YEL, R(t, m["hund"], m["hund"] + 0.15), 0, 5.35))
        # the date is fine: calendar with a check
        ca = R(t, m["date"], m["date"] + 0.4) * (1 - R(t, m["counter"] - 0.2, m["counter"] + 0.2))
        g.add(_rect(0, 0.6, 2.4, 2.2, "#f4f6ff", ca, C_EDGE, 4, ca, r=0.2))
        g.add(_rect(0, 1.4, 2.2, 0.5, C_RED2, ca, r=0.1))
        for gx in (-0.7, 0.0, 0.7):
            g.add(_disc(gx, 0.1, 0.06, C_INK, ca * 0.5))
            g.add(_disc(gx, 0.95, 0.06, C_INK, ca * 0.5))
        cp = lin(t, m["date"], m["date_e"])
        if ca > 0.05 and cp > 0.01:
            g.add(_path(_partial([(-0.6, 0.35), (-0.2, -0.05), (0.65, 0.9)], cp), C_GRN, 14, ca))
        # the counter that ran out of room
        tk = R(t, m["counter"], m["counter"] + 0.4)
        hit = R(t, m["out"], m["out"] + 0.1)
        shk = 0.1 * math.sin(t * 90) * bump(t, m["out"], 0.2) if t >= m["out"] else 0.0
        g.add(_rect(shk, -2.0, 8.0, 1.1, C_PANEL, tk, _mix(C_CYAN, C_RED, hit), 5, tk, r=0.2))
        for i in range(32):
            lt = R(t, m["counter"] + 0.1 + i * 0.012, m["counter"] + 0.3 + i * 0.012)
            g.add(_rect(shk - 3.875 + i * 0.25, -2.0, 0.21, 0.8, _mix(C_DIM, _mix(C_CYAN, C_RED, hit * 0.6), lt), tk, r=0.03))
        if t >= m["ran"] - 0.3:
            if t < m["out"]: x = 6.5 - 2.15 * ease(lin(t, m["ran"], m["out"]))
            else: x = 4.35 + 1.0 * ease(lin(t, m["out"], m["out"] + 0.5))
            op = 1 - R(t, m["out"] + 0.3, m["out"] + 0.6)
            g.add(_disc(x, -2.0, 0.4, C_YEL, op))
            g.add(_plus(x, -2.0, 0.4, C_INK, op))
        g.add(T("FULL", 100, C_RED, R(t, m["room"], m["room"] + 0.25), 0, -0.6))


# ============================================================================ s8  b11  the billion-second timeout
class TimeoutHop(Timed):
    """b11 'This has happened before. A web server added a timeout of one billion seconds, about 31.7 years, and it failed.'
    A timeline with a red 2038 limit; a generic server box; a marker at 2006 hops forward 1,000,000,000 s (31.7 years)
    and lands on the limit, which flashes red.
    Marks: web timeout bill0 bill1 hop0 hop1 fail0 fail fail_e."""
    DUR = 8.22
    DEFAULTS = dict(web=1.52, timeout=2.44, bill0=3.02, bill1=4.14, hop0=4.76, hop1=6.52, fail0=7.02, fail=7.2, fail_e=7.46)

    def build(self, g, t, m):
        R, T = ramp, self.T
        X = lambda yr: -4.0 + (yr - EPOCHY) / (MAXY + 2 - EPOCHY) * 8.0
        by = 0.2
        # timeline grows from 1970 ("this has happened before")
        w = 8.0 * R(t, 0.0, 0.9)
        g.add(_rect(-4.0 + w / 2, by, w, 0.2, C_EDGE, 1.0, r=0.08))
        for yy in range(EPOCHY, MAXY + 1, 10):
            g.add(_seg(X(yy), by - 0.25, X(yy), by + 0.25, C_GREY, 3, 0.7 * R(t, 0.0, 0.9) * (1 if X(yy) <= -4.0 + w else 0)))
        # limit line
        bad = R(t, m["fail0"], m["fail"])
        la = R(t, 0.5, 0.9)
        g.add(_seg(X(MAXY), by - 0.6, X(MAXY), by + 1.0, _mix(C_WHT, C_RED, bad), 5 + 5 * bad, la))
        g.add(T(str(MAXY), 48, C_RED if bad > 0.5 else C_WHT, la, 4.2, by - 0.95, anchor="r"))
        # server (generic rack, drawn in code)
        sa = R(t, m["web"], m["web"] + 0.6)
        led = _mix(C_GRN, C_RED, R(t, m["fail0"], m["fail0"] + 0.2))
        for k in range(3):
            y = 5.0 - 0.65 * k
            g.add(_rect(0, y, 2.8, 0.55, C_PANEL, sa, C_EDGE, 3, sa, r=0.1))
            g.add(_disc(-1.0, y, 0.09, led, sa))
            g.add(_disc(-0.75, y, 0.09, led, sa * 0.6))
            g.add(_rect(0.5, y, 1.3, 0.08, C_EDGE, sa))
        # marker at 2006 and the hop
        x0, x1 = X(AOL_YEAR), X(MAXY)
        ma = R(t, m["timeout"], m["timeout"] + 0.4)
        g.add(_disc(x0, by, 0.22, C_YEL, ma))
        g.add(T(str(AOL_YEAR), 48, C_YEL, ma, x0, by - 0.95))
        gh = lin(t, m["bill0"], m["bill1"])                                  # dashed ghost of the hop draws in
        def arc(p, n=40):
            k = max(2, int(n * p) + 1)
            return [(x0 + (x1 - x0) * (p * i / (k - 1)), by + 1.9 * math.sin(math.pi * p * i / (k - 1))) for i in range(k)]
        if gh > 0.02: g.add(_path(arc(gh), C_GREY, 3, 0.45 * (1 - R(t, m["hop0"], m["hop0"] + 0.3))))
        g.add(T(f"+{AOL_BILLION_S:,} s", 46, C_WHT, R(t, m["bill0"], m["bill0"] + 0.4), (x0 + x1) / 2, 2.95, maxw=4.6))
        hp = R(t, m["hop0"], m["hop1"])
        if hp > 0.01:
            pts = arc(hp)
            g.add(_path(pts, C_YEL, 7))
            g.add(_disc(pts[-1][0], pts[-1][1], 0.26, C_YEL, 1.0))
        g.add(T(f"{F['billion_s_in_years'] * hp:.1f} years", 92, C_YEL, R(t, m["hop0"], m["hop0"] + 0.25), 0, -2.0))
        # failure
        if t >= m["fail0"]:
            g.add(_disc(x1, by, 0.9 * (1 - bump(t, m["fail"], 0.25) * 0.3), C_RED, 0.5 * bump(t, m["fail"], 0.5) * R(t, m["fail0"], m["fail"] + 0.05)))
        g.add(T("FAILED", 100, C_RED, R(t, m["fail"], m["fail"] + 0.25), 0.1 * math.sin(t * 80) * bump(t, m["fail"], 0.2) if t >= m["fail"] else 0.0, -3.6))


# ============================================================================ s9  b12  the 64-bit fix
class SixtyFour(Timed):
    """b12 'The fix is sixty-four bits: one sign bit, and sixty-three for the number.'
    The old 32-bit row turns red and slides away; a 64-cell counter (2 rows of 32) slides in; the sign cell lights orange,
    then the 63 value cells fill in cyan under a bracket.  Marks: fix b64 b64e sign sign_e sv sve."""
    DUR = 6.71
    DEFAULTS = dict(fix=0.18, b64=0.76, b64e=1.96, sign=2.68, sign_e=3.78, sv=4.32, sve=6.02)

    def build(self, g, t, m):
        R, T = ramp, self.T
        # old 32-bit counter
        oa = R(t, 0.0, 0.5) * (1 - R(t, m["b64"] + 0.1, m["b64"] + 0.6))
        slide = -9.0 * ease(lin(t, m["b64"] - 0.1, m["b64"] + 0.7))
        red = R(t, m["fix"], m["fix"] + 0.3)
        for i in range(32):
            g.add(_rect(slide - 3.875 + i * 0.25, 2.6, 0.21, 0.5, _mix("#5b6690", C_RED, red), oa, r=0.03))
        g.add(T("32 bits", 48, C_RED if red > 0.5 else C_GREY, oa, slide, 1.9))
        # new 64-bit counter
        na = R(t, m["b64"], m["b64"] + 0.5)
        dx = 9.0 * (1 - ease(lin(t, m["b64"], m["b64"] + 0.9)))
        sg = R(t, m["sign"], m["sign"] + 0.3)
        pulse = 1.0 + 0.15 * math.sin(t * 10) * R(t, m["sign"], m["sign"] + 0.3) * (1 - R(t, m["sign_e"], m["sign_e"] + 0.3))
        for idx in range(64):
            row, col = divmod(idx, 32)
            x, y = dx - 3.875 + col * 0.25, 1.2 - 0.6 * row
            if idx == 0:
                g.add(_rect(x, y, 0.21 * pulse, 0.5 * pulse, _mix(C_DIM, C_ORG, sg), na, r=0.03))
            else:
                a = m["sv"] + (idx - 1) / 62 * (m["sve"] - m["sv"])
                g.add(_rect(x, y, 0.21, 0.5, _mix(C_DIM, C_CYAN, R(t, a, a + 0.25)), na, r=0.03))
        n = int(round(64 * lin(t, m["b64"], m["b64e"])))
        g.add(T(f"{n} bits", 110, C_YEL, R(t, m["b64"], m["b64"] + 0.2), 0, 3.9))
        # sign label + leader
        g.add(T("1 sign bit", 48, C_ORG, sg, -3.9, 2.2, anchor="l", maxw=7.0))
        g.add(_seg(-3.875, 2.0, -3.875, 1.55, C_ORG, 4, sg))
        # bracket under the value cells and its label
        ba = R(t, m["sv"], m["sve"])
        bw = 7.75 * ba
        g.add(_seg(-3.875, 0.0, -3.875 + bw, 0.0, C_CYAN, 6, ba))
        g.add(_seg(-3.875, 0.0, -3.875, 0.25, C_CYAN, 6, R(t, m["sv"], m["sv"] + 0.2)))
        g.add(_seg(-3.875 + bw, 0.0, -3.875 + bw, 0.25, C_CYAN, 6, ba))
        nv = int(round(63 * lin(t, m["sv"], m["sv"] + 0.66)))
        g.add(T(f"{nv} bits for the number", 52, C_CYAN, R(t, m["sv"], m["sv"] + 0.2), 0, -0.7))


# ============================================================================ s10  b13  292 billion years
class UniverseAges(Timed):
    """b13 'That counter will not overflow for about 292 billion years, 21 times the age of the universe.'
    A bar stretches to 292 billion years from a tiny 2038 tick, a counter reads out the years, then 21 universe-age blocks
    tile out below it. Everything finishes by the last word; afterwards the picture just holds.
    Marks: tick bar0 cnt0 cnt1 bar1 tile0 tile1 age age_e."""
    DUR = 8.72
    DEFAULTS = dict(tick=0.4, bar0=1.3, cnt0=2.1, cnt1=3.7, bar1=4.16, tile0=4.7, tile1=5.58, age=5.88, age_e=6.8)

    def build(self, g, t, m):
        R, T = ramp, self.T
        by = 2.3
        ta = R(t, m["tick"], m["tick"] + 0.3)
        g.add(_rect(0, by, 8.0, 0.7, C_DIM, R(t, m["tick"], m["tick"] + 0.4) * 0.6, r=0.08))
        w = 8.0 * R(t, m["bar0"], m["bar1"])
        g.add(_rect(-4.0 + w / 2, by, w, 0.7, C_CYAN, 1.0, r=0.05))
        g.add(_rect(-3.98, by, 0.06, 1.3, C_RED, ta))                               # the tiny 2038 mark
        g.add(T(f"{MAXY} limit", 44, C_RED, ta, -4.0, 3.35, anchor="l"))
        n = int(round(F["years_s64_billion"] * lin(t, m["cnt0"], m["cnt1"])))
        g.add(T(f"{n} billion years", 76, C_YEL, R(t, m["cnt0"], m["cnt0"] + 0.2), 0, 4.65))
        # universe-age tiles
        tw = 8.0 * UNIVERSE_AGE_BYR / F["years_s64_billion"]
        total = 8.0 / tw
        prog = total * lin(t, m["tile0"], m["tile1"])
        gold = R(t, m["age"], m["age"] + 0.5)
        k = 0
        while k < int(total) + 1 and prog - k > 0.001:
            fr = clamp01(prog - k)
            ww = tw * fr
            col = _mix("#1d4e63", "#2f86a8", (k % 2))
            if k == 0: col = _mix(col, C_YEL, gold)
            g.add(_rect(-4.0 + k * tw + ww / 2, -1.2, max(ww - 0.02, 0.01), 0.9, col, 1.0))
            k += 1
        cnt = int(round(F["s64_vs_universe_x"] * lin(t, m["tile0"], m["tile1"])))
        g.add(T(f"{cnt}\u00d7", 140, C_YEL, R(t, m["tile0"], m["tile0"] + 0.2), 0, 0.45))
        g.add(T(f"universe age = {UNIVERSE_AGE_BYR} billion years", 42, C_WHT, gold, 0, -2.5))
