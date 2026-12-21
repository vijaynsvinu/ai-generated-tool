// b9: the same drop, a two-reflection path, ending in a second, fainter bow.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, bigDrop, rayPath, upTo, stroke, arcPts, label, glow, bow, GOLD, INK, DIM, Pt } from "./darkBandKit";

const X = 620, Y = 650, R = 270;
const PATH = rayPath(X, Y, R, 0.95, 2, -1, 300, 380);                    // enters the lower half

export const dbTwice: Film = makeFilm("dbTwice", (c, f) => {
  const bounces = at("bounces", 1.1), twice = at("twice", 1.6), esc = at("escaping", 2.7), second = at("second", 4.4), fbow = at("bow", 5.4);
  bigDrop(c, X, Y, R, f);
  const stops: [number, number][] = [[0, 0], [sec(0.5), upTo(PATH, 1)], [bounces, upTo(PATH, 2)], [twice, upTo(PATH, 3)], [esc - sec(0.3), upTo(PATH, 4)], [esc + sec(0.5), 1]];
  let t = 0;
  for (let i = 1; i < stops.length; i++) if (f > stops[i - 1][0]) t = lerp(stops[i - 1][1], stops[i][1], span(f, stops[i - 1][0], stops[i][0]));
  const tip: Pt = stroke(c, PATH, t, GOLD, 11, f, 401, lerp(1, 0.75, span(f, esc, second)));
  glow(c, tip[0], tip[1], 55, "255,225,130", 0.8);
  const bounce = (n: number, p: Pt, when: number, dx: number) => {
    const u = span(f, when - sec(0.15), when + sec(0.2));
    if (u <= 0) return;
    stroke(c, arcPts(p[0], p[1], 34, 0, 360, 20), u, INK, 7, f, 402 + n);
    label(c, `${n}`, p[0] + dx, p[1], 80, GOLD, u);
  };
  bounce(1, PATH[2], bounces, 85); bounce(2, PATH[3], twice, 85);
  label(c, "2 bounces", X, 275, 68, INK, span(f, twice, twice + sec(0.4)));
  bow(c, 540, 1470, 8.6, false, span(f, second - sec(0.9), second - sec(0.1)), f);
  bow(c, 540, 1470, 8.6, true, span(f, second, fbow), f);
  label(c, "second bow, fainter", 540, 1430, 52, DIM, span(f, fbow - sec(0.4), fbow));
});
