// b15: the whole double rainbow. The gap darkens, then an arrow marks where the one-bounce glow ends.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, bow, ring, ground, observer, arrow, label, INK, GOLD, PALE, P_RED, S_RED } from "./darkBandKit";

const AX = 540, AY = 1350, K = 16.5;

export const dbGap: Film = makeFilm("dbGap", (c, f) => {
  const stripe = at("stripe", 0.9), gap = at("gap", 1.7), one = at("one", 2.7), ends = at("ends", 4.2);
  const a = span(f, one - sec(0.2), ends);
  ring(c, AX, AY, K, 0, lerp(1, P_RED, a), "#cfe0ff", 0.12 + 0.1 * a);
  bow(c, AX, AY, K, false, span(f, 0, stripe - sec(0.1)), f);
  bow(c, AX, AY, K, true, span(f, sec(0.15), stripe), f);
  ring(c, AX, AY, K, P_RED, S_RED, "#050912", 0.6 * span(f, stripe, gap));
  ground(c, AY, f);
  observer(c, AX, 1440, 190, f);
  const edgeIn = AY - P_RED * K;
  arrow(c, [[AX, edgeIn + 230], [AX, edgeIn + 8]], a, GOLD, 12, f, 961);
  label(c, "gap", 250, 640, 76, PALE, span(f, gap - sec(0.3), gap + sec(0.1)));     // 46.5 degrees out: inside the band
  label(c, "1-bounce light ends", AX, edgeIn + 280, 56, INK, span(f, ends - sec(0.4), ends));
});
