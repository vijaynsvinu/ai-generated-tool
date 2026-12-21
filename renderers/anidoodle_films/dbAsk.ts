// b12: three lines of sight from one observer. Two come back lit; the middle one ends in a question.
import { Film } from "./film";
import { makeFilm, at, sec, span, arrow, stroke, label, observer, ground, rainDrop, glow, GOLD, INK, PALE, DIM, Pt } from "./darkBandKit";

const EYE: Pt = [170, 1140];
const DROPS: [Pt, string, number][] = [[[880, 920], "#ffe9a8", 1], [[760, 620], "#56627c", 0], [[560, 380], "#cfe0ff", 1]];

export const dbAsk: Film = makeFilm("dbAsk", (c, f) => {
  const reaches = at("reaches", 0.6), strip = at("strip", 1.4), between = at("between", 2.3);
  ground(c, 1250, f);
  observer(c, 150, 1330, 230, f);
  DROPS.forEach(([p, colour, lit], i) => {
    if (lit) glow(c, p[0], p[1], 140, "255,240,190", 0.4);
    rainDrop(c, p[0], p[1], 58, colour, 1);
    const from: Pt = [p[0] - 60, p[1] + 34];
    if (lit) arrow(c, [from, EYE], span(f, i * sec(0.12), reaches + i * sec(0.12)), GOLD, 8, f, 701 + i);
    else stroke(c, [EYE, from], span(f, reaches, strip), DIM, 7, f, 704);
  });
  const q = span(f, between - sec(0.4), between + sec(0.1));
  label(c, "?", 890, 560, 230, INK, q);
  label(c, "the strip", 640, 760, 58, PALE, span(f, strip - sec(0.2), strip + sec(0.2)));
});
