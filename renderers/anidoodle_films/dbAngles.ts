// b4: side-view protractor. The sight line lifts from the axis to 42, the inner bow.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, stroke, arrow, arcPts, label, observer, ground, sketch, GOLD, INK, DIM, RED, SPECTRUM, P_RED } from "./darkBandKit";

const EX = 200, EY = 1210, L = 900;
const pt = (d: number, r: number): [number, number] => [EX + r * Math.cos(d * Math.PI / 180), EY - r * Math.sin(d * Math.PI / 180)];

export const dbAngles: Film = makeFilm("dbAngles", (c, f) => {
  const inner = at("inner", 0.5), a0 = at("fortyStart", 2.5), a1 = at("forty", 3.5);
  ground(c, EY + 120, f);
  stroke(c, [[EX, EY], [EX + 860, EY]], span(f, 0, sec(0.7)), DIM, 6, f, 51);
  label(c, "opposite the Sun", 760, EY + 52, 46, DIM, span(f, sec(0.4), sec(0.9)));
  observer(c, EX - 40, EY + 190, 230, f);
  const up = span(f, inner, a1), d = lerp(0, P_RED, up);
  arrow(c, [[EX, EY], pt(d, L - 55)], span(f, sec(0.1), inner + sec(0.2)), GOLD, 10, f, 53);
  stroke(c, arcPts(EX, EY, 230, 0, d), up, GOLD, 7, f, 54);
  for (let i = 0; i < 6; i++) stroke(c, arcPts(EX, EY, L - 40 + i * 13, P_RED - 8, P_RED + 2, 12), span(f, inner - sec(0.2), inner + sec(0.6)), SPECTRUM[i], 15, f, 50 + i);
  const n = span(f, a0, a1);
  label(c, `${Math.round(P_RED * n)}°`, 560, 1000, 130, RED, span(f, a0, a0 + sec(0.2)));
  label(c, "brighter", 840, 800, 50, INK, span(f, inner, inner + sec(0.4)));
  if (n >= 1) sketch(c, arcPts(...pt(P_RED, L - 55), 16, 0, 330, 12), f, 55, RED, INK, 3);
});
