// b7: many one-bounce exit angles crowd up at the limit; the fan becomes a wide glow with a bright rim.
import { Film } from "./film";
import { makeFilm, at, sec, span, clamp, lerp, exitDeg, stroke, arcPts, label, ring, ground, rainDrop, glow, GOLD, INK, WATER, P_RED } from "./darkBandKit";

const AX = 540, AY = 1300, K = 17, L = P_RED * K;

export const dbGlow: Film = makeFilm("dbGlow", (c, f) => {
  const lots = at("lots", 0.1), crowd = at("crowds", 1.1), so = at("so", 3.1), edge = at("edge", 5.4), wide = at("glow", 6.5);
  ground(c, AY, f);
  const open = span(f, so, so + sec(1.2));
  const n = 34;
  for (let i = 0; i < n; i++) {                                          // evenly spaced entry points -> uneven exit angles
    const x = (i + 0.5) / n, d = exitDeg(x, 1), t = span(f, lots + i * sec(0.035), lots + i * sec(0.035) + sec(0.7));
    for (const side of [1, -1]) {
      const a = (90 - side * d) * Math.PI / 180;
      stroke(c, [[AX, AY], [AX + Math.cos(a) * L, AY - Math.sin(a) * L]], t, GOLD, 4, f, 200 + i + (side > 0 ? 0 : 50), lerp(0.55, 0.12, open));
    }
  }
  const pile = span(f, crowd, crowd + sec(0.9)) * (1 - open);
  for (const side of [1, -1]) {
    const a = (90 - side * (P_RED - 1.5)) * Math.PI / 180;
    glow(c, AX + Math.cos(a) * L * 0.93, AY - Math.sin(a) * L * 0.93, 130, "255,235,150", 0.75 * pile);
  }
  if (open > 0) {
    const g = c.createRadialGradient(AX, AY, 0, AX, AY, L);
    g.addColorStop(0, "rgba(225,238,255,0.10)"); g.addColorStop(0.72, "rgba(225,238,255,0.24)"); g.addColorStop(1, "rgba(255,250,225,0.75)");
    c.save(); c.globalAlpha = open; c.fillStyle = g; c.beginPath(); c.arc(AX, AY, L, Math.PI, Math.PI * 2); c.fill(); c.restore();
  }
  const rim = span(f, edge - sec(0.6), edge + sec(0.2));
  stroke(c, arcPts(AX, AY, L, 180, 0), rim, "#fffbe8", 18, f, 260);
  ring(c, AX, AY, K, P_RED - 3, P_RED, "#fff6cf", 0.3 * rim);
  rainDrop(c, AX, AY - 10, 34, WATER, 1 - open * 0.6);
  label(c, "lots of light", AX, 330, 60, INK, span(f, lots, lots + sec(0.4)) * (1 - open));
  label(c, "crowded here", 840, 620, 52, GOLD, clamp(pile * 1.5));
  label(c, "bright edge = the bow", AX, 470, 62, INK, span(f, edge - sec(0.2), edge + sec(0.2)));
  label(c, "wide glow", AX, 1010, 68, GOLD, span(f, wide - sec(0.4), wide));
});
