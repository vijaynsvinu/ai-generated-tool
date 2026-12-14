// Shared hand-drawn kit for the paper Shorts. Pure in (frame): all randomness is rng(seed).
import { Ctx, rng } from "./core";

export const INK = "#f1e9d2", BG = "#0b0f1a";
export const clamp = (x: number) => Math.max(0, Math.min(1, x));
export const ease = (x: number) => { const t = clamp(x); return t * t * (3 - 2 * t); };
export const span = (f: number, a: number, b: number) => ease((f - a) / Math.max(1, b - a));
export const boil = (f: number) => Math.floor(f / 6);          // lines redraw 10x a second: a drawn, living edge

// captions own the band below y=1270 px: art is scaled to 0.84 and lifted 125 px (the backdrop stays full frame)
export function stage(c: Ctx) { c.translate(540, 960 - 125); c.scale(0.84, 0.84); c.translate(-540, -960); }

export function backdrop(c: Ctx, W: number, H: number, f: number) {
  const g = c.createRadialGradient(W * 0.5, H * 0.3, 60, W * 0.5, H * 0.45, H * 0.75);
  g.addColorStop(0, "#1a2338"); g.addColorStop(1, BG);
  c.fillStyle = g; c.fillRect(0, 0, W, H);
  const r = rng(11);
  for (let i = 0; i < 90; i++) {                                // twinkling, slowly drifting stars
    const x = r() * W, y = (r() * H * 0.8 + f * (0.15 + r() * 0.35)) % (H * 0.8), s = 1 + r() * 3, ph = r() * 6.3;
    c.globalAlpha = 0.25 + 0.55 * Math.abs(Math.sin(ph + f / 23));
    c.fillStyle = "#cfd8ff"; c.beginPath(); c.arc(x, y, s, 0, Math.PI * 2); c.fill();
  }
  c.globalAlpha = 1;
  const gr = rng(boil(f) + 5);                                  // paper grain
  c.fillStyle = "rgba(255,255,255,0.045)";
  for (let i = 0; i < 1400; i++) c.fillRect(gr() * W, gr() * H, 2, 2);
}

export function wobblyPath(c: Ctx, pts: [number, number][], seed: number, amp = 3, close = true) {
  const r = rng(seed);
  const all = close ? [...pts, pts[0]] : pts;
  c.beginPath();
  c.moveTo(all[0][0] + (r() - 0.5) * amp, all[0][1] + (r() - 0.5) * amp);
  for (let i = 1; i < all.length; i++) {
    const [x0, y0] = all[i - 1], [x1, y1] = all[i];
    for (let k = 1; k <= 6; k++) c.lineTo(x0 + (x1 - x0) * k / 6 + (r() - 0.5) * amp * 2, y0 + (y1 - y0) * k / 6 + (r() - 0.5) * amp * 2);
  }
}

export function sketch(c: Ctx, pts: [number, number][], f: number, seed: number, fill: string, stroke = INK, lw = 5) {
  wobblyPath(c, pts, seed, 1.5); c.fillStyle = fill; c.fill();
  c.lineCap = "round"; c.lineJoin = "round"; c.strokeStyle = stroke;
  for (const [w, a, s] of [[lw, 1, 0], [lw * 0.55, 0.55, 97]] as const) {   // two passes, like a crayon
    c.globalAlpha = a; c.lineWidth = w; wobblyPath(c, pts, seed + boil(f) * 31 + s, 3.5); c.stroke();
  }
  c.globalAlpha = 1;
}

export function hatch(c: Ctx, x: number, y: number, w: number, h: number, seed: number, colour: string, gap = 22) {
  const r = rng(seed);
  c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip();
  c.strokeStyle = colour; c.lineWidth = 2.5; c.globalAlpha = 0.5;
  for (let k = -h; k < w; k += gap) { c.beginPath(); c.moveTo(x + k + r() * 6, y + h); c.lineTo(x + k + h + r() * 6, y); c.stroke(); }
  c.restore();
}

export function moon(c: Ctx, x: number, y: number, rad: number, f: number) {
  const g = c.createRadialGradient(x, y, rad * 0.9, x, y, rad * 1.9);
  g.addColorStop(0, "rgba(255,244,200,0.28)"); g.addColorStop(1, "rgba(255,244,200,0)");
  c.fillStyle = g; c.beginPath(); c.arc(x, y, rad * 1.9, 0, Math.PI * 2); c.fill();
  const pts: [number, number][] = [];
  for (let i = 0; i < 28; i++) { const a = i / 28 * Math.PI * 2; pts.push([x + Math.cos(a) * rad, y + Math.sin(a) * rad]); }
  sketch(c, pts, f, 41, "#e9e2c4", "#fff7dd", 6);
  c.save(); c.beginPath(); c.arc(x, y, rad * 0.97, 0, Math.PI * 2); c.clip();
  hatch(c, x + rad * 0.15, y - rad, rad, rad * 2, 43, "#9d9676", 18);        // shaded side
  for (const [dx, dy, cr] of [[-0.38, -0.25, 0.22], [0.25, -0.05, 0.14], [-0.1, 0.42, 0.19], [0.42, 0.38, 0.09]]) {
    const cp: [number, number][] = [];
    for (let i = 0; i < 14; i++) { const a = i / 14 * Math.PI * 2; cp.push([x + dx * rad + Math.cos(a) * cr * rad, y + dy * rad + Math.sin(a) * cr * rad]); }
    sketch(c, cp, f, 47 + Math.round(cr * 100), "#cbc3a2", "#8f876a", 3);
  }
  c.restore();
}
