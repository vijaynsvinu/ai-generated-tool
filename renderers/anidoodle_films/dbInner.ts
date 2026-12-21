// b10b: a fan of twice-bounced exit angles. None lands closer than 51 degrees: the inner wedge stays empty.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, exitDeg, stroke, arrow, arcPts, label, rainDrop, GOLD, INK, DIM, RED, WATER, S_RED, Pt } from "./darkBandKit";

const OX = 180, OY = 1180, L = 830;                                      // 0 degrees = straight up: the point opposite the Sun
const pt = (d: number, r: number): Pt => [OX + r * Math.sin(d * Math.PI / 180), OY - r * Math.cos(d * Math.PI / 180)];

export const dbInner: Film = makeFilm("dbInner", (c, f) => {
  const twice = at("twice", 0), cant = at("cant", 1.2), closer = at("closer", 2.6), f0 = at("fiftyStart", 4.7), deg = at("degrees", 5.9);
  arrow(c, [[OX, OY], pt(0, L)], span(f, 0, sec(0.8)), DIM, 7, f, 501);
  label(c, "that point", OX + 40, OY - L - 60, 50, DIM, span(f, sec(0.5), sec(0.9)));
  const empty = span(f, cant, closer);
  if (empty > 0) {
    c.save(); c.globalAlpha = 0.6; c.fillStyle = "#050912"; c.beginPath(); c.moveTo(OX, OY);
    for (const p of [...Array(31).keys()].map((i) => pt(S_RED * empty * i / 30, L - 30))) c.lineTo(p[0], p[1]);
    c.closePath(); c.fill(); c.restore();
  }
  // entry points from the middle of the drop outward: the angle falls from 180, bottoms out near 51, then climbs again
  const n = 26;
  for (let i = 0; i < n; i++) {
    const x = 0.55 + 0.445 * i / (n - 1), d = exitDeg(x, 2), start = lerp(twice + sec(0.2), cant, i / (n - 1));
    stroke(c, [[OX, OY], pt(d, L - 40)], span(f, start, start + sec(0.7)), GOLD, 5, f, 510 + i, 0.55);
  }
  const lim = span(f, closer - sec(0.3), closer + sec(0.5));
  stroke(c, [[OX, OY], pt(S_RED, L + 30)], lim, RED, 11, f, 540);
  const push = span(f, closer, closer + sec(0.6)), back = span(f, closer + sec(0.7), closer + sec(1.5));   // a try that bounces off the limit
  if (push > 0 && back < 1) { const d = lerp(lerp(74, S_RED, push), 66, back); const p = pt(d, 520); rainDrop(c, p[0], p[1], 24, GOLD, 1 - back); }
  stroke(c, arcPts(OX, OY, 260, 90, 90 - S_RED), span(f, f0, deg), RED, 9, f, 541);
  rainDrop(c, OX, OY, 38, WATER, 1);
  label(c, "twice-bounced light", 620, 1250, 54, GOLD, span(f, twice + sec(0.1), twice + sec(0.6)));
  label(c, "nothing in here", 450, 470, 54, INK, span(f, closer - sec(0.4), closer));
  label(c, `${Math.round(S_RED * span(f, f0, deg - sec(0.3)))}°`, 360, 740, 140, RED, span(f, f0, f0 + sec(0.2)));
  label(c, "closest", ...pt(S_RED + 7, 800), 56, RED, span(f, deg - sec(0.2), deg + sec(0.3)));
});
