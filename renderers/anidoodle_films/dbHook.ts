// b1: double rainbow draws on, the strip between is outlined, then visibly darkens.
import { Film } from "./film";
import { makeFilm, at, sec, span, bow, ring, ground, observer, stroke, arcPts, label, P_RED, S_RED, GOLD } from "./darkBandKit";

const AX = 540, AY = 1350, K = 16.5;

export const dbHook: Film = makeFilm("dbHook", (c, f) => {
  const dbl = at("double", 1.1), look = at("between", 2.6), strip = at("strip", 4.1), dark = at("darker", 6.2);
  ring(c, AX, AY, K, 0, P_RED - 2, "#cfe0ff", 0.13 * span(f, dbl, dbl + sec(1)));
  ring(c, AX, AY, K, S_RED + 3, 70, "#cfe0ff", 0.08 * span(f, dbl + sec(0.3), dbl + sec(1.4)));
  bow(c, AX, AY, K, false, span(f, 0, dbl), f);                        // inner bow sweeps in under "next time you see"
  bow(c, AX, AY, K, true, span(f, dbl - sec(0.2), dbl + sec(0.9)), f);  // the second on "double"
  ring(c, AX, AY, K, P_RED, S_RED, "#050912", 0.55 * span(f, strip, dark));
  const t = span(f, look, look + sec(0.9));
  stroke(c, arcPts(AX, AY, P_RED * K + 6, 180, 0), t, GOLD, 8, f, 3);
  stroke(c, arcPts(AX, AY, S_RED * K - 6, 180, 0), t, GOLD, 8, f, 4);
  ground(c, AY, f);
  observer(c, AX, 1440, 210, f);
  label(c, "darker", AX, AY - 46.5 * K, 78, GOLD, span(f, dark - sec(0.3), dark + sec(0.1)));
});
