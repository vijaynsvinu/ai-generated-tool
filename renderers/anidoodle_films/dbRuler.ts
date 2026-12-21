// b4b: an upright degree ruler. 42 is already marked; the marker climbs to 51, where the fainter bow starts.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, stroke, arrow, label, INK, GOLD, DIM, RED, SPECTRUM, P_RED, S_RED, S_VIOLET } from "./darkBandKit";

const X = 360, BASE = 1230, K = 17;
const y = (d: number) => BASE - d * K;

export const dbRuler: Film = makeFilm("dbRuler", (c, f) => {
  const outer = at("outer", 0.45), a0 = at("fiftyStart", 2.2), a1 = at("fifty", 3.0);
  stroke(c, [[X, BASE], [X, y(60)]], span(f, 0, sec(0.5)), DIM, 8, f, 1001);
  for (let d = 0; d <= 60; d += 3) stroke(c, [[X - (d % 15 === 0 ? 46 : 24), y(d)], [X, y(d)]], span(f, sec(0.1) + d, sec(0.3) + d), DIM, 5, f, 1010 + d);
  stroke(c, [[X, y(P_RED)], [1000, y(P_RED)]], span(f, sec(0.1), sec(0.5)), RED, 14, f, 1002);
  label(c, `${P_RED}°  inner bow`, 720, y(P_RED) + 70, 58, RED, span(f, sec(0.2), sec(0.6)));
  const up = span(f, a0, a1), d = lerp(P_RED, S_RED, up);
  if (up > 0) arrow(c, [[X + 130, y(P_RED) - 8], [X + 130, y(d)]], 1, GOLD, 10, f, 1003);
  const t = span(f, outer - sec(0.2), outer + sec(0.7));
  for (let i = 0; i < 6; i++) stroke(c, [[X, y(S_RED + (S_VIOLET - S_RED) * (i + 0.5) / 6)], [1000, y(S_RED + (S_VIOLET - S_RED) * (i + 0.5) / 6)]], t, SPECTRUM[5 - i], 11, f, 1100 + i, 0.6);
  label(c, "fainter outer bow", 680, y(S_VIOLET) - 70, 58, INK, span(f, outer, outer + sec(0.4)));
  label(c, `${Math.round(d)}°`, 760, y(S_RED) + 88, 76, GOLD, span(f, a0, a0 + sec(0.2)));
  label(c, "0°", X - 110, BASE, 46, DIM, span(f, sec(0.2), sec(0.6)));
});
