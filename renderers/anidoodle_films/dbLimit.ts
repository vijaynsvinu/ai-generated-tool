// b6b: a graph of leaving angle against where the ray hits. The curve climbs to 42, then turns back down.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, exitDeg, stroke, arrow, label, glow, GOLD, INK, DIM, RED, P_RED, Pt } from "./darkBandKit";

const L = 190, RIGHT = 970, BASE = 1140, K = 17;
const TOP = 0.86;                                                        // the turning entry point (facts.py primary_entry_offcentre_pct)
const p = (x: number): Pt => [lerp(L, RIGHT, x), BASE - exitDeg(x, 1) * K];
const curve = (a: number, b: number) => Array.from({ length: 41 }, (_, i) => p(lerp(a, b, i / 40)));

export const dbLimit: Film = makeFilm("dbLimit", (c, f) => {
  const one = at("bounce", 1.2), beyond = at("beyond", 3.05), forty = at("forty", 3.4), deg = at("degrees", 4.5);
  stroke(c, [[L, 250], [L, BASE], [RIGHT + 30, BASE]], span(f, 0, sec(0.5)), DIM, 8, f, 1201);
  label(c, "where it hits: middle → edge", 570, BASE + 80, 44, DIM, span(f, sec(0.3), sec(0.7)));
  label(c, "leaving angle", L + 30, 200,48, GOLD, span(f, sec(0.4), sec(0.8)), "left");
  label(c, "1 bounce", 640, 1000, 72, INK, span(f, one - sec(0.4), one));
  const up = span(f, sec(0.3), beyond), over = span(f, beyond + sec(0.3), deg);
  if (up > 0) stroke(c, curve(0, TOP * up), 1, GOLD, 12, f, 1202);
  if (over > 0) stroke(c, curve(TOP, lerp(TOP, 0.998, over)), 1, GOLD, 12, f, 1203);
  const dot = p(over > 0 ? lerp(TOP, 0.998, over) : TOP * up);
  glow(c, dot[0], dot[1], 60, "255,225,130", 0.9);
  const wall = BASE - P_RED * K;
  const lim = span(f, beyond - sec(0.4), beyond + sec(0.2));
  for (let x = L; x < L + (RIGHT - L) * lim; x += 70) stroke(c, [[x, wall - 14], [Math.min(x + 42, RIGHT), wall - 14]], 1, RED, 9, f, 1210 + x);
  label(c, `${P_RED}°`, 420, wall - 100, 140, RED, span(f, forty, forty + sec(0.3)));
  label(c, "the limit", 740, wall - 80, 58, RED, span(f, deg - sec(0.3), deg + sec(0.1)));
  if (f > deg) arrow(c, [[930, wall + 30], [985, wall + 130]], span(f, deg, deg + sec(0.6)), INK, 7, f, 1204);   // turns back
});
