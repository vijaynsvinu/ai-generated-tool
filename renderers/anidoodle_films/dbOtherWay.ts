// b10: two degree lines. Once-bounced light stops at its limit from below; twice-bounced light stops from the other side.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, stroke, arrow, label, glow, INK, GOLD, DIM, RED, PALE } from "./darkBandKit";

const L = 110, R = 970, WALL = 570;

export const dbOtherWay: Film = makeFilm("dbOtherWay", (c, f) => {
  const limit = at("limit", 0.25), other = at("other", 1.3);
  for (const [y, seed] of [[520, 1301], [980, 1302]]) {
    stroke(c, [[L, y], [R, y]], span(f, 0, sec(0.4)), DIM, 8, f, seed);
    stroke(c, [[WALL, y - 110], [WALL, y + 60]], span(f, limit - sec(0.1), limit + sec(0.3)), RED, 16, f, seed + 5);
  }
  const a = span(f, sec(0.1), limit + sec(0.6));
  arrow(c, [[L + 20, 450], [WALL - 24, 450]], a, GOLD, 14, f, 1310);
  const b = span(f, other, other + sec(0.7));
  if (b > 0) {
    arrow(c, [[R - 20, 910], [WALL + 24, 910]], b, PALE, 14, f, 1311);
    glow(c, lerp(R, WALL + 30, b), 910, 90, "219,228,247", 0.5);
  }
  label(c, "1 bounce", 320, 340, 66, GOLD, span(f, sec(0.2), sec(0.6)));
  label(c, "limit", WALL, 660, 56, RED, span(f, limit, limit + sec(0.3)));
  label(c, "2 bounces", 760, 800, 66, PALE, span(f, other - sec(0.2), other + sec(0.2)));
  label(c, "the other way", 540, 1170, 72, INK, span(f, other, other + sec(0.4)));
});
