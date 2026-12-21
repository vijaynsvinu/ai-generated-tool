// b13: hero. A sky of many drops: the inner glow lights, then the outer; the strip between stays dark.
import { rng } from "./core";
import { Film } from "./film";
import { makeFilm, at, sec, span, stroke, arrow, arcPts, label, ground, rainDrop, INK, GOLD, SPECTRUM, P_VIOLET, P_RED, S_RED, S_VIOLET } from "./darkBandKit";

const AX = 540, AY = 1340, K = 16;
const DROPS = (() => {                                                   // one per jittered grid cell, so the sky is evenly full
  const r = rng(801), out: [number, number, number, number][] = [];
  for (let y = 250; y < AY - 20; y += 52) for (let x = -40; x < 1140; x += 52) {
    const px = x + (r() - 0.5) * 34, py = y + (r() - 0.5) * 34;
    out.push([px, py, Math.hypot(px - AX, py - AY) / K, r()]);
  }
  return out;
})();

export const dbBand: Film = makeFilm("dbBand", (c, f) => {
  const alex = at("alexander", 2.2), band = at("band", 3.9);
  const inner = span(f, 0, sec(0.9)), outer = span(f, sec(0.7), sec(1.7));
  for (const [x, y, d, q] of DROPS) {
    let colour = "#4a566e", a = 0.45;
    const wave = span(f, q * sec(0.4), q * sec(0.4) + sec(0.8));
    if (d < P_VIOLET) { colour = "#d8e8ff"; a = 0.3 + 0.55 * inner * wave; }
    else if (d < P_RED) { colour = SPECTRUM[Math.min(5, Math.floor((d - P_VIOLET) / (P_RED - P_VIOLET) * 6))]; a = 0.35 + 0.65 * inner; }
    else if (d < S_RED) { a = 0.45 - 0.35 * outer; }
    else if (d < S_VIOLET) { colour = SPECTRUM[Math.max(0, 5 - Math.floor((d - S_RED) / (S_VIOLET - S_RED) * 6))]; a = 0.3 + 0.5 * outer; }
    else { colour = "#b4c8ee"; a = 0.3 + 0.3 * outer * wave; }
    rainDrop(c, x, y + Math.sin(f / 19 + q * 6) * 4, 12, colour, a);
  }
  const edge = span(f, alex, band);
  stroke(c, arcPts(AX, AY, P_RED * K + 4, 180, 0), edge, GOLD, 8, f, 802);
  stroke(c, arcPts(AX, AY, S_RED * K - 4, 180, 0), edge, GOLD, 8, f, 803);
  ground(c, AY, f);
  label(c, "Alexander's", AX, 300, 84, INK, span(f, alex - sec(0.2), alex + sec(0.3)));
  label(c, "dark band", AX, 400, 96, GOLD, span(f, band - sec(0.6), band - sec(0.1)));
  const point = span(f, band - sec(0.3), band + sec(0.2));                // from the name down into the strip itself
  if (point > 0) arrow(c, [[AX, 462], [AX, AY - (P_RED + S_RED) / 2 * K]], point, GOLD, 9, f, 804);
});
