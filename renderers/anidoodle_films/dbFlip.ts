// b11: the sky again. Twice-bounced light draws the second bow, then fills the sky beyond it, from 51 outward.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, bow, ring, ground, label, INK, DIM, P_RED, S_RED } from "./darkBandKit";

const AX = 540, AY = 1330, K = 16;

export const dbFlip: Film = makeFilm("dbFlip", (c, f) => {
  const second = at("second", 0.8), skyT = at("sky", 2.05);
  ring(c, AX, AY, K, 0, P_RED - 2, "#cfe0ff", 0.12);
  bow(c, AX, AY, K, false, 1, f, 0.55);
  const out = span(f, skyT - sec(0.3), skyT + sec(1.4));
  ring(c, AX, AY, K, S_RED, lerp(S_RED, 80, out), "#cfe0ff", 0.17);
  bow(c, AX, AY, K, true, span(f, sec(0.1), second + sec(0.4)), f, 1.5);
  ground(c, AY, f);
  label(c, "second bow", AX, AY - S_RED * K + 80, 56, INK, span(f, second - sec(0.2), second + sec(0.2)));
  label(c, "+ the sky beyond", AX, 290, 58, DIM, span(f, skyT, skyT + sec(0.5)));
});
