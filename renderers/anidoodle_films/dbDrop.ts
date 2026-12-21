// b5: zoom out of the falling rain into one large drop.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, bigDrop, rainDrop, label, INK, WATER } from "./darkBandKit";

const X = 590, Y = 800, R = 330;

export const dbDrop: Film = makeFilm("dbDrop", (c, f) => {
  const zoom = at("zoom", 0.25), drop = at("raindrop", 1.4);
  const z = span(f, zoom, drop + sec(0.4));
  const rain: [number, number, number][] = [[170, 420, 20], [860, 350, 16], [310, 1190, 22], [900, 1080, 18], [130, 880, 14], [760, 1330, 15], [480, 300, 17], [990, 700, 13]];
  rain.forEach(([x, y, s], i) => rainDrop(c, lerp(x, X + (x - X) * 1.9, z), lerp(y, Y + (y - Y) * 1.9, z) + f * 0.2, s, WATER, (1 - z) * 0.9 + 0.08 * (i % 2)));
  if (z < 0.15) rainDrop(c, X, Y, 24, WATER, 1);
  else bigDrop(c, X, Y, lerp(30, R, z), f);
  label(c, "one raindrop", X, 330, 62, INK, span(f, drop, drop + sec(0.4)));
});
