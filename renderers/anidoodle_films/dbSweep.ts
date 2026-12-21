// b6: the entry point slides over the drop and the exit ray swings with it.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, bigDrop, rayPath, exitDeg, stroke, arcPts, label, glow, GOLD, INK, DIM, Pt } from "./darkBandKit";

const X = 640, Y = 660, R = 290;

export const dbSweep: Film = makeFilm("dbSweep", (c, f) => {
  const hits = at("hits", 0.4), changes = at("changes", 1.25);
  bigDrop(c, X, Y, R, f);
  let x = lerp(0.08, 0.7, span(f, hits, changes + sec(0.9)));
  x = lerp(x, 0.3, span(f, changes + sec(1.1), changes + sec(2.3)));
  const path = rayPath(X, Y, R, x, 1, 1, 330, 640);
  for (let u = 0.15; u <= (f > changes ? 0.6 : 0); u += 0.15) {          // ghosts of the angles already visited
    const g = rayPath(X, Y, R, u, 1, 1, 0, 560);
    stroke(c, [g[3], g[4]], 1, DIM, 4, f, 70 + Math.round(u * 100), 0.4 * span(f, changes, changes + sec(0.9)));
  }
  stroke(c, path, span(f, 0, hits), GOLD, 11, f, 71);
  const E: Pt = path[1];
  glow(c, E[0], E[1], 60, "255,225,130", 0.9);
  const O: Pt = path[3];
  stroke(c, [O, [O[0] - 600, O[1]]], span(f, changes - sec(0.4), changes), DIM, 5, f, 72);
  stroke(c, arcPts(O[0], O[1], 190, 180, 180 + exitDeg(x, 1)), span(f, changes, changes + sec(0.6)), GOLD, 7, f, 73);
  label(c, "where it hits", 270, E[1] - 100, 60, INK, span(f, hits, hits + sec(0.4)));
  label(c, "leaving angle", 760, 1180, 62, GOLD, span(f, changes, changes + sec(0.5)));
});
