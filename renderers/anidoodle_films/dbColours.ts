// b8: the white rim, seen close, fans apart into colours; each has its own limit and red reaches farthest.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, stroke, arrow, arcPts, label, INK, RED, VIOLET, SPECTRUM } from "./darkBandKit";

const AX = 540, AY = 1900;                                               // far below: we are looking at the top of the rim

export const dbColours: Film = makeFilm("dbColours", (c, f) => {
  const colour = at("colour", 0.6), limit = at("limit", 2.5), red = at("red", 3.6), far = at("farthest", 4.6), outside = at("outside", 6.2);
  const split = span(f, colour, limit);
  for (let i = 0; i < 6; i++) {
    const r = lerp(1110, 960 + i * 74, split);
    stroke(c, arcPts(AX, AY, r, 122, 58), span(f, 0, sec(0.6)), split < 0.05 ? "#fffbe8" : SPECTRUM[i], lerp(36, 58, split), f, 300 + i);
    const tick = span(f, limit - sec(0.4) + i * sec(0.12), limit + i * sec(0.12));
    stroke(c, [[AX + (i - 2.5) * 44, AY - r - 30], [AX + (i - 2.5) * 44, AY - r + 30]], tick, "#ffffff", 7, f, 310 + i);
  }
  const hi = span(f, red - sec(0.2), red + sec(0.4));
  stroke(c, arcPts(AX, AY, 960 + 5 * 74, 122, 58), hi, "#ff8a7f", 72, f, 320, 0.8);
  arrow(c, [[190, 1270], [190, 420]], span(f, far - sec(0.6), far + sec(0.3)), INK, 10, f, 321);
  label(c, "farther out", 215, 340, 50, INK, span(f, far, far + sec(0.4)));
  label(c, "violet: inside", 620, 1070, 60, VIOLET, span(f, limit, limit + sec(0.5)));
  label(c, "red: outside", 650, 390, 68, RED, span(f, outside - sec(0.5), outside - sec(0.1)));
  label(c, "each colour, its own limit", AX + 60, 1290, 52, INK, span(f, limit - sec(0.3), limit + sec(0.2)));
});
