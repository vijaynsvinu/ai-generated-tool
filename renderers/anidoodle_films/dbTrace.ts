// b5b: trace one ray through the drop: enter, bend, reflect, bend out. The pen arrives on each word.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, bigDrop, rayPath, upTo, stroke, arrow, arcPts, label, glow, GOLD, INK, Pt } from "./darkBandKit";

const X = 590, Y = 800, R = 330;
const PATH = rayPath(X, Y, R, 0.86, 1, 1, 260, 420);

export const dbTrace: Film = makeFilm("dbTrace", (c, f) => {
  const enter = at("enters", 0.3), bend = at("bends", 1.25), refl = at("reflects", 2.2), again = at("again", 4.4), out = at("out", 5.05);
  const e = span(f, 0, sec(0.6)), k = 1 - 0.16 * e;                       // eases back from the previous close-up
  c.translate(X - 40 * e, Y - 60 * e); c.scale(k, k); c.translate(-X, -Y);
  bigDrop(c, X, Y, R, f);
  // vertex arrival times along the path: entry, back of the drop, exit, end
  const stops: [number, number][] = [[0, 0], [enter, upTo(PATH, 1)], [bend, upTo(PATH, 1)], [refl, upTo(PATH, 2)], [refl + sec(0.7), upTo(PATH, 2)], [again, upTo(PATH, 3)], [out + sec(0.6), 1]];
  let t = 0;
  for (let i = 1; i < stops.length; i++) if (f > stops[i - 1][0]) t = lerp(stops[i - 1][1], stops[i][1], span(f, stops[i - 1][0], stops[i][0]));
  if (f > 0) {
    const tip: Pt = stroke(c, PATH, t, GOLD, 12, f, 61);
    glow(c, tip[0], tip[1], 55, "255,225,130", 0.8);
  }
  const ping = (p: Pt, start: number) => { const u = span(f, start, start + sec(0.7)); if (u > 0 && u < 1) stroke(c, arcPts(p[0], p[1], 20 + 60 * u, 0, 360, 24), 1, INK, 6, f, 62, 1 - u); };
  ping(PATH[1], enter); ping(PATH[2], refl); ping(PATH[3], again);
  if (span(f, bend, bend + sec(0.4)) > 0) stroke(c, [[PATH[1][0] - 40, PATH[1][1]], [PATH[1][0] + 190, PATH[1][1]]], span(f, bend, bend + sec(0.4)), INK, 3, f, 63, 0.5);
  label(c, "sunlight", 150, PATH[1][1] - 55, 50, GOLD, span(f, 0, sec(0.3)));
  label(c, "bends", 470, 440,54, INK, span(f, bend - sec(0.2), bend + sec(0.2)));
  label(c, "reflects", 930, 640, 54, INK, span(f, refl, refl + sec(0.4)));
  label(c, "bends again", 790, 1210, 54, INK, span(f, again - sec(0.2), again + sec(0.2)));
  if (span(f, out, out + sec(0.5)) > 0) arrow(c, [PATH[3], PATH[4]], span(f, out - sec(0.2), out + sec(0.6)), GOLD, 12, f, 64);
});
