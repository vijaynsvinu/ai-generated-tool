// Shared kit for "Why the Sky Is Darker Between Two Rainbows". Pure in (frame): all randomness is rng(seed).
import { Ctx, Env, rng } from "./core";
import { Film } from "./film";
import { sketch, span, stage, boil, clamp, INK } from "./paperKit";
import { DATA } from "./paperData";

export { span, clamp, sketch, boil, INK };
export type Pt = [number, number];

// Numbers: topics/why_the_sky_is_darker_betwee/facts.py (sources are listed there). Degrees from the point opposite the Sun.
export const P_VIOLET = 40, P_RED = 42;          // PRIMARY_VIOLET_DEG, PRIMARY_RED_DEG (cloudatlas.wmo.int, primary rainbow)
export const S_RED = 51, S_VIOLET = 54;          // SECONDARY_RED_DEG, SECONDARY_VIOLET_DEG (cloudatlas.wmo.int, secondary bow)
export const BAND = S_RED - P_RED;               // band_width_deg
export const N_WATER = 1.333;                    // N_WATER

export const GOLD = "#f5d76e", RED = "#ff6b5e", VIOLET = "#b58cff", WATER = "#8fd3ff", DIM = "#8d9ab5", PALE = "#dbe4f7";
export const SPECTRUM = ["#b58cff", "#6f9bff", "#5fdc9a", "#ffe45c", "#ffab4a", "#ff5a4f"];   // violet -> red

const { fps: FPS, frames: N, marks: M } = DATA;
export const at = (k: string, d: number) => Math.round((M[k] ?? d) * FPS);
export const sec = (s: number) => Math.round(s * FPS);
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

// ---------------------------------------------------------------- frame
function sky(c: Ctx, W: number, H: number, f: number) {
  const g = c.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, "#0d1526"); g.addColorStop(0.6, "#22324d"); g.addColorStop(1, "#0f1724");
  c.fillStyle = g; c.fillRect(0, 0, W, H);
  const r = rng(71);
  c.lineCap = "round";
  for (let i = 0; i < 150; i++) {                               // broad crayon strokes in the sky
    const x = r() * W, y = r() * H, len = W * (0.04 + r() * 0.12);
    c.strokeStyle = `rgba(150,175,215,${0.025 + r() * 0.035})`; c.lineWidth = W * (0.004 + r() * 0.012);
    c.beginPath(); c.moveTo(x, y); c.lineTo(x + len, y - len * 0.25); c.stroke();
  }
  c.strokeStyle = "rgba(180,205,240,0.16)"; c.lineWidth = Math.max(1, W * 0.0022);
  for (let i = 0; i < 46; i++) {                                // thin rain, always falling
    const x = r() * W * 1.2, y = (r() * H + f * (H / 260) * (0.7 + r() * 0.6)) % H, len = H * 0.022;
    c.beginPath(); c.moveTo(x, y); c.lineTo(x - len * 0.18, y + len); c.stroke();
  }
  const gr = rng(boil(f) + 9);
  c.fillStyle = "rgba(255,255,255,0.04)";
  for (let i = 0; i < 1200; i++) c.fillRect(gr() * W, gr() * H, 2, 2);
}

/** A film on the stage. `holdAt` freezes every motion (rain and boil too) from that frame on. */
export function makeFilm(title: string, draw: (c: Ctx, f: number) => void, holdAt?: number): Film {
  const frame = (c: Ctx, raw: number, env: Env) => {
    const f = holdAt === undefined ? raw : Math.min(raw, holdAt);
    const W = env.W * env.scale, H = env.H * env.scale;
    c.save(); sky(c, W, H, f); c.scale(env.scale, env.scale); stage(c);
    draw(c, f);
    c.restore();
  };
  return { meta: { title, W: 1080, H: 1920, fps: FPS, bpm: 60, durationFrames: N, kind: "story" },
    assets: { images: {} }, shots: [{ id: title, start: 0, end: N, draw: frame }] };
}

// ---------------------------------------------------------------- marks on paper
/** Draws the first `t` (0..1, by length) of a polyline in crayon and returns the pen tip. */
export function stroke(c: Ctx, pts: Pt[], t: number, colour: string, lw: number, f: number, seed: number, alpha = 1): Pt {
  const lens = pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]));
  let left = lens.reduce((a, b) => a + b, 0) * clamp(t);
  const out: Pt[] = [pts[0]];
  for (let i = 0; i < lens.length && left > 0; i++) {
    const u = Math.min(1, left / Math.max(0.001, lens[i]));
    out.push([lerp(pts[i][0], pts[i + 1][0], u), lerp(pts[i][1], pts[i + 1][1], u)]);
    left -= lens[i];
  }
  if (out.length < 2 || alpha <= 0) return out[out.length - 1];
  c.save(); c.strokeStyle = colour; c.lineCap = "round"; c.lineJoin = "round";
  for (const [w, a, s] of [[lw, 0.95, 0], [lw * 0.5, 0.5, 57]] as const) {
    const r = rng(seed + boil(f) * 31 + s), j = () => (r() - 0.5) * 3;
    c.globalAlpha = a * alpha; c.lineWidth = w; c.beginPath(); c.moveTo(out[0][0] + j(), out[0][1] + j());
    for (let i = 1; i < out.length; i++) c.lineTo(out[i][0] + j(), out[i][1] + j());
    c.stroke();
  }
  c.restore();
  return out[out.length - 1];
}

/** A stroke with an arrow head that rides the pen tip. */
export function arrow(c: Ctx, pts: Pt[], t: number, colour: string, lw: number, f: number, seed: number) {
  if (t <= 0) return;
  const tip = stroke(c, pts, t, colour, lw, f, seed);
  const total = pts.slice(1).reduce((s, p, i) => s + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0);
  let left = total * clamp(t), i = 0;
  while (i < pts.length - 2) { const l = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]); if (left <= l) break; left -= l; i++; }
  const a = Math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]), h = lw * 3.2;
  stroke(c, [[tip[0] - h * Math.cos(a - 0.55), tip[1] - h * Math.sin(a - 0.55)], tip, [tip[0] - h * Math.cos(a + 0.55), tip[1] - h * Math.sin(a + 0.55)]], 1, colour, lw, f, seed + 3);
}

/** Points along a circle. Angles in degrees, counted anticlockwise from the right (screen y points down). */
export function arcPts(cx: number, cy: number, r: number, a0: number, a1: number, n = 60): Pt[] {
  return Array.from({ length: n + 1 }, (_, i) => { const a = lerp(a0, a1, i / n) * Math.PI / 180; return [cx + Math.cos(a) * r, cy - Math.sin(a) * r] as Pt; });
}

export function label(c: Ctx, text: string, x: number, y: number, size: number, colour: string, t = 1, align: CanvasTextAlign = "center") {
  if (t <= 0) return;
  c.save(); c.translate(x, y); const s = 0.82 + 0.18 * clamp(t); c.scale(s, s); c.globalAlpha = clamp(t);
  c.font = `bold ${size}px 'Segoe Print', 'Comic Sans MS', cursive`; c.textAlign = align; c.textBaseline = "middle";
  c.lineJoin = "round"; c.strokeStyle = "#0b101d"; c.lineWidth = size * 0.16; c.strokeText(text, 0, 0);
  c.fillStyle = colour; c.fillText(text, 0, 0); c.restore();
}

export function glow(c: Ctx, x: number, y: number, r: number, rgb: string, a: number) {
  if (a <= 0 || r <= 0) return;
  const g = c.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, `rgba(${rgb},${a})`); g.addColorStop(1, `rgba(${rgb},0)`);
  c.fillStyle = g; c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill();
}

export function sun(c: Ctx, x: number, y: number, r: number, f: number) {
  glow(c, x, y, r * 2.6, "255,215,110", 0.4);
  sketch(c, arcPts(x, y, r, 0, 345, 24), f, 61, "#ffd866", "#fff0b0", 5);
  for (let i = 0; i < 10; i++) {
    const a = i * 36 + f * 0.25;
    stroke(c, [arcPts(x, y, r * 1.3, a, a, 1)[0], arcPts(x, y, r * 1.75, a, a, 1)[0]], 1, GOLD, 7, f, 80 + i);
  }
}

/** An original simple observer: round head, long raincoat. (x, y) = feet, h = height. */
export function observer(c: Ctx, x: number, y: number, h: number, f: number) {
  stroke(c, [[x - h * 0.07, y - h * 0.3], [x - h * 0.1, y]], 1, INK, h * 0.05, f, 91);
  stroke(c, [[x + h * 0.07, y - h * 0.3], [x + h * 0.1, y]], 1, INK, h * 0.05, f, 92);
  sketch(c, [[x - h * 0.09, y - h * 0.72], [x + h * 0.09, y - h * 0.72], [x + h * 0.19, y - h * 0.27], [x - h * 0.19, y - h * 0.27]], f, 93, "#d98a4e", INK, 4);
  sketch(c, arcPts(x, y - h * 0.85, h * 0.12, 0, 340, 18), f, 94, "#e9d3b4", INK, 4);
}

export function ground(c: Ctx, y: number, f: number) {
  sketch(c, [[-200, y + 14], [180, y - 8], [520, y + 6], [860, y - 10], [1280, y + 8], [1280, 2300], [-200, 2300]], f, 97, "#14231f", "#6f8f7a", 5);
}

// ---------------------------------------------------------------- the sky picture
/** Upper half of the ring between two angular radii around (ax, ay); k = pixels per degree. */
export function ring(c: Ctx, ax: number, ay: number, k: number, d0: number, d1: number, fill: string, alpha = 1) {
  if (alpha <= 0 || d1 <= d0) return;
  c.save(); c.globalAlpha = alpha; c.fillStyle = fill; c.beginPath();
  c.arc(ax, ay, d1 * k, Math.PI, Math.PI * 2); c.arc(ax, ay, d0 * k, Math.PI * 2, Math.PI, true); c.closePath(); c.fill(); c.restore();
}

/** A rainbow drawn from left to right. secondary = colours flipped (red inside) and fainter. */
export function bow(c: Ctx, ax: number, ay: number, k: number, secondary: boolean, t: number, f: number, alpha = 1) {
  if (t <= 0 || alpha <= 0) return;
  const d0 = secondary ? S_RED : P_VIOLET, d1 = secondary ? S_VIOLET : P_RED, w = (d1 - d0) * k / 6;
  for (let i = 0; i < 6; i++) {
    const colour = SPECTRUM[secondary ? 5 - i : i];
    stroke(c, arcPts(ax, ay, d0 * k + (i + 0.5) * w, 180, 0), t, colour, w * 1.25, f, 110 + i + (secondary ? 10 : 0), alpha * (secondary ? 0.6 : 1));
  }
}

/** A small falling raindrop shape, for skies made of many drops. */
export function rainDrop(c: Ctx, x: number, y: number, s: number, colour: string, alpha: number) {
  c.save(); c.translate(x, y); c.rotate(0.14); c.globalAlpha = clamp(alpha);
  c.fillStyle = colour; c.beginPath(); c.moveTo(0, -s * 1.9);
  c.bezierCurveTo(s * 0.35, -s, s, -s * 0.35, s, s * 0.15);
  c.arc(0, s * 0.15, s, 0, Math.PI);
  c.bezierCurveTo(-s, -s * 0.35, -s * 0.35, -s, 0, -s * 1.9); c.fill();
  c.strokeStyle = "rgba(255,255,255,0.7)"; c.lineWidth = s * 0.18; c.lineCap = "round";
  c.beginPath(); c.arc(0, s * 0.15, s * 0.58, Math.PI * 0.6, Math.PI * 0.95); c.stroke();
  c.restore();
}

// ---------------------------------------------------------------- one drop, ray optics
export function bigDrop(c: Ctx, x: number, y: number, R: number, f: number) {
  glow(c, x, y, R * 1.45, "143,211,255", 0.16);
  const pts = arcPts(x, y, R, 0, 350, 36);
  sketch(c, pts, f, 131, "rgba(110,180,235,0.22)", "#bfe6ff", 6);
  stroke(c, arcPts(x, y, R * 0.83, 105, 160), 1, "#ffffff", R * 0.035, f, 133, 0.55);
}

/** Angle from the point opposite the Sun of light leaving after `m` reflections (facts.py ray_radius_deg). x: 0 = centre line, 1 = edge. */
export function exitDeg(x: number, m: number) {
  const i = Math.asin(x), r = Math.asin(x / N_WATER);
  return Math.abs((2 * (i - r) + m * (Math.PI - 2 * r)) * 180 / Math.PI - 180);
}

/** Path of a sunbeam from the left through a drop: in, m reflections, out. side +1 enters the top half, -1 the bottom half. */
export function rayPath(cx: number, cy: number, R: number, x: number, m: number, side = 1, lead = 260, tail = 420): Pt[] {
  const i = Math.asin(x), r = Math.asin(x / N_WATER);
  const on = (a: number): Pt => [cx + R * Math.cos(a), cy - side * R * Math.sin(a)];
  const pts: Pt[] = [];
  const entry = on(Math.PI - i);
  pts.push([entry[0] - lead, entry[1]], entry);
  for (let k = 1; k <= m + 1; k++) pts.push(on(Math.PI - i - k * (Math.PI - 2 * r)));
  const dir = -(2 * (i - r) + m * (Math.PI - 2 * r)), last = pts[pts.length - 1];
  pts.push([last[0] + tail * Math.cos(dir), last[1] - side * tail * Math.sin(dir)]);
  return pts;
}

/** Fraction of a path's length reached at vertex n, so the pen can arrive there on a word. */
export function upTo(pts: Pt[], n: number) {
  const l = pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]));
  return l.slice(0, n).reduce((a, b) => a + b, 0) / l.reduce((a, b) => a + b, 0);
}
