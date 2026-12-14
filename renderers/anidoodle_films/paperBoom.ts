// s7: "Doubling feels slow, then suddenly enormous."
import { Ctx, Env, rng } from "./core";
import { Film } from "./film";
import { backdrop, sketch, hatch, moon, span, clamp } from "./paperKit";
import { stage } from "./paperKit";
import { DATA } from "./paperData";

const { fps: FPS, frames: N, marks: M } = DATA;

const draw = (c: Ctx, f: number, env: Env) => {
  const W = env.W * env.scale, H = env.H * env.scale;
  c.save(); backdrop(c, W, H, f); c.scale(env.scale, env.scale); stage(c);
  const big = Math.round((M.enormous ?? 1.8) * FPS);
  const shake = f >= big && f < big + 30 ? (1 - (f - big) / 30) * 16 : 0;
  const r = rng(f + 3); c.translate((r() - 0.5) * shake, (r() - 0.5) * shake);
  moon(c, 700, 640, 300, f);
  const baseY = 1340, u = clamp(f / (N - 1));
  const h = Math.min(1500, 16 * Math.pow(2, u * 6.6));         // doubles at a steady rate: creeps, then explodes
  const x = 250, w = 130;
  sketch(c, [[x, baseY - h], [x + w, baseY - h], [x + w, baseY], [x, baseY]], f, 9, "#f3ecd6");
  hatch(c, x + w * 0.55, baseY - h, w * 0.45, h, 13, "#a89f82", 15);
  for (let y = baseY - 12; y > baseY - h + 6; y -= 22) { c.strokeStyle = "#8d8469"; c.lineWidth = 2; c.beginPath(); c.moveTo(x + 5, y); c.lineTo(x + w - 5, y); c.stroke(); }
  c.strokeStyle = "#f1e9d2"; c.lineWidth = 6; c.lineCap = "round"; c.beginPath(); c.moveTo(130, baseY + 4); c.lineTo(520, baseY + 2); c.stroke();
  const s = span(f, big - 4, big + 14);                         // the word lands on "enormous"
  if (s > 0) {
    c.save(); c.translate(540, 300); const sc = 1 + (1 - s) * 1.4; c.scale(sc, sc); c.rotate(-0.04); c.globalAlpha = s;
    c.font = "bold 150px 'Segoe Print', 'Comic Sans MS', cursive"; c.textAlign = "center"; c.fillStyle = "#f5d76e"; c.strokeStyle = "#3a2f10"; c.lineWidth = 12;
    c.strokeText("DOUBLING", 0, 0); c.fillText("DOUBLING", 0, 0); c.restore();
  }
  c.restore();
};

export const paperBoom: Film = { meta: { title: "paperBoom", W: 1080, H: 1920, fps: FPS, bpm: 60, durationFrames: N, kind: "story" },
  assets: { images: {} }, shots: [{ id: "boom", start: 0, end: N, draw }] };
