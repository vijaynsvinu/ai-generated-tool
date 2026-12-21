// b3: front view. Both bows are full circles around the point; an arm measures outward in degrees.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, stroke, arrow, arcPts, label, glow, ground, sketch, GOLD, INK, PALE, DIM, SPECTRUM, P_VIOLET, P_RED, S_RED, S_VIOLET } from "./darkBandKit";

const X = 540, Y = 830, K = 9.3;

export const dbCircles: Film = makeFilm("dbCircles", (c, f) => {
  const both = at("both", 0.3), circles = at("circles", 1.4), point = at("point", 2.5), measure = at("measure", 4.1), deg = at("degrees", 6.5);
  ground(c, 1270, f);
  for (const sec_ of [false, true]) {
    const d0 = sec_ ? S_RED : P_VIOLET, d1 = sec_ ? S_VIOLET : P_RED, w = (d1 - d0) * K / 6;
    const a = span(f, both + (sec_ ? sec(0.35) : 0), both + sec(sec_ ? 1 : 0.65));
    const full = span(f, circles + (sec_ ? sec(0.3) : 0), circles + sec(sec_ ? 1.4 : 1.1));
    for (let i = 0; i < 6; i++) {
      const col = SPECTRUM[sec_ ? 5 - i : i], r = d0 * K + (i + 0.5) * w;
      stroke(c, arcPts(X, Y, r, 180, 0), a, col, w * 1.3, f, 20 + i, sec_ ? 0.6 : 1);          // the part seen in the sky
      stroke(c, arcPts(X, Y, r, 0, -180), full, col, w * 1.3, f, 30 + i, sec_ ? 0.25 : 0.4);   // the rest of the circle
    }
  }
  const p = span(f, point - sec(0.3), point + sec(0.2));
  glow(c, X, Y, 90 * p, "245,215,110", 0.7);
  if (p > 0) sketch(c, arcPts(X, Y, 20 * p, 0, 330, 14), f, 41, GOLD, INK, 4);
  const arm = span(f, measure, deg);                                    // the measuring arm grows from the point outward
  if (arm > 0) {
    const r = lerp(20, 62 * K, arm);
    arrow(c, [[X, Y], [X + r * 0.819, Y + r * 0.574]], 1, GOLD, 9, f, 42);
    for (let d = 10; d <= 60; d += 10) {
      if (d * K > r) continue;
      const x = X + d * K * 0.819, y = Y + d * K * 0.574;
      stroke(c, [[x - 12, y + 17], [x + 12, y - 17]], 1, PALE, 6, f, 43 + d);
    }
  }
  stroke(c, arcPts(X, Y, 20 * K, -35, 325), span(f, deg - sec(0.5), deg + sec(0.6)), DIM, 4, f, 44);
  label(c, "same centre", X, 225, 60, INK, p);
  label(c, "degrees outward", 650, 1210, 62, GOLD, span(f, deg - sec(0.4), deg));
});
