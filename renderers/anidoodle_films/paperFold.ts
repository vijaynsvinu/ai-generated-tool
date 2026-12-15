// s1: "If you could fold a sheet of paper forty-two times, the stack would reach past the Moon."
import { Ctx, Env, rng } from "./core";
import { Film } from "./film";
import { backdrop, sketch, hatch, moon, span, INK } from "./paperKit";
import { stage } from "./paperKit";
import { DATA } from "./paperData";

const { fps: FPS, frames: N, marks: M } = DATA;
const at = (k: string, d: number) => Math.round((M[k] ?? d) * FPS);

const draw = (c: Ctx, f: number, env: Env) => {
  const W = env.W * env.scale, H = env.H * env.scale;
  c.save(); backdrop(c, W, H, f); c.scale(env.scale, env.scale); stage(c);
  const fold = at("fold", 0.4), times = at("times", 2.4), past = at("moon", 4.2);
  const launch = span(f, times, past);
  const cam = launch * 130;                                      // the camera climbs with the stack; capped so the stack base stays above y=1270 (captions own the band below)
  moon(c, 540, 430 + cam * 0.55, 150, f);
  c.translate(0, cam);
  const baseY = 1330;
  const appear = span(f, 0, fold);
  const folds = Math.min(5, Math.max(0, (f - fold) / Math.max(1, (times - fold) / 5)));
  const k = Math.floor(folds), frac = folds - k;
  const halfW = 330 / Math.pow(1.55, k), thick = 14 * Math.pow(1.6, k);
  if (launch <= 0) {
    const s = appear;
    const top: [number, number][] = [[540 - halfW * s, baseY - thick - 90], [540 + halfW * s, baseY - thick - 90], [540 + halfW * s + 60, baseY - thick], [540 - halfW * s - 60, baseY - thick]];
    sketch(c, [[540 - halfW * s - 60, baseY - thick], [540 + halfW * s + 60, baseY - thick], [540 + halfW * s + 60, baseY], [540 - halfW * s - 60, baseY]], f, 3, "#cfc6aa");
    for (let y = baseY - thick + 8; y < baseY - 3; y += 9) { c.strokeStyle = "#8d8469"; c.lineWidth = 2; c.beginPath(); c.moveTo(540 - halfW * s - 56, y); c.lineTo(540 + halfW * s + 56, y); c.stroke(); }
    sketch(c, top, f, 5, "#f7f1df");
    if (folds < 5 && f >= fold) {                                // the flap swings over: one fold
      const a = frac * Math.PI, ex = 540 + halfW * Math.cos(a) * s, ly = Math.sin(a) * 190;
      sketch(c, [[540, baseY - thick - 90], [ex, baseY - thick - 90 - ly], [ex + 60 * Math.cos(a), baseY - thick - ly], [540, baseY - thick]], f, 7, a < Math.PI / 2 ? "#efe6ca" : "#d8cfb1");
    }
  } else {
    const h = 120 + Math.pow(launch, 2.2) * 1500, w = Math.max(46, 190 * (1 - launch * 0.75));
    const x0 = 540 - w / 2, y0 = baseY - h;
    sketch(c, [[x0, y0], [x0 + w, y0], [x0 + w, baseY], [x0, baseY]], f, 9, "#f3ecd6");
    hatch(c, x0 + w * 0.55, y0, w * 0.45, h, 13, "#a89f82", 16);
    for (let y = baseY - 14; y > y0 + 6; y -= 26) { c.strokeStyle = "#8d8469"; c.lineWidth = 2; c.beginPath(); c.moveTo(x0 + 5, y); c.lineTo(x0 + w - 5, y - 2); c.stroke(); }
    const r = rng(Math.floor(f / 3) + 2);                        // speed lines
    c.strokeStyle = "rgba(241,233,210,0.55)"; c.lineWidth = 4; c.lineCap = "round";
    for (let i = 0; i < 14; i++) { const side = i % 2 ? 1 : -1, x = 540 + side * (w / 2 + 24 + r() * 150), y = y0 + r() * h * 0.9, len = Math.min(40 + launch * 150 * r(), baseY - y); c.beginPath(); c.moveTo(x, y); c.lineTo(x, y + len); c.stroke(); }
  }
  c.translate(0, -cam);
  const stamp = span(f, times - 6, times + 10);                  // "x42" lands on "times"
  if (stamp > 0) {
    c.save(); c.translate(828, 800); c.rotate(-0.09); const sc = 1 + (1 - stamp) * 0.8; c.scale(sc, sc);
    c.globalAlpha = stamp * (1 - span(f, past - 8, past + 8) * 0.25);
    c.font = "bold 130px 'Segoe Print', 'Comic Sans MS', cursive"; c.textAlign = "center"; c.fillStyle = "#f5d76e"; c.strokeStyle = "#3a2f10"; c.lineWidth = 10;
    c.strokeText(`×${DATA.folds}`, 0, 0); c.fillText(`×${DATA.folds}`, 0, 0); c.restore();
  }
  c.restore();
};

export const paperFold: Film = { meta: { title: "paperFold", W: 1080, H: 1920, fps: FPS, bpm: 60, durationFrames: N, kind: "story" },
  assets: { images: {} }, shots: [{ id: "fold", start: 0, end: N, draw }] };
