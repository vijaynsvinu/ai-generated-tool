// b2: side view. Sun behind, a line through the head ends at the head's shadow: the opposite point.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, sun, observer, ground, stroke, arrow, label, glow, arcPts, sketch, GOLD, INK, Pt } from "./darkBandKit";

const SUN: Pt = [150, 430], HEAD: Pt = [470, 985], TIP: Pt = [698, 1380];   // collinear: TIP is the Sun-head line carried on

export const dbShadow: Film = makeFilm("dbShadow", (c, f) => {
  const back = at("back", 1.2), shadow = at("shadow", 3.3), head = at("head", 4.2), opp = at("opposite", 6.3);
  ground(c, 1290, f);
  sun(c, SUN[0], lerp(300, SUN[1], span(f, 0, back)), 80, f);
  const s = span(f, shadow - sec(0.3), shadow + sec(0.8));             // the shadow stretches away from the feet
  if (s > 0) {
    c.save(); c.globalAlpha = 0.75; c.fillStyle = "#03070a";
    c.beginPath(); c.ellipse(lerp(470, 584, s), lerp(1300, 1340, s), 120 * s + 10, 26, 0.34, 0, Math.PI * 2); c.fill();
    c.beginPath(); c.ellipse(lerp(480, TIP[0], s), lerp(1305, TIP[1], s), 54 * s, 40 * s, 0.2, 0, Math.PI * 2); c.fill(); c.restore();
  }
  observer(c, HEAD[0], 1300, 370, f);
  arrow(c, [[SUN[0] + 80, SUN[1] + 139], [HEAD[0] - 26, HEAD[1] - 45]],span(f, sec(0.2), back + sec(0.4)), GOLD, 8, f, 11);
  stroke(c, [HEAD, TIP], span(f, head, head + sec(1.1)), GOLD, 7, f, 12);
  const p = span(f, opp - sec(0.4), opp + sec(0.2));
  if (p > 0) {
    glow(c, TIP[0], TIP[1], 130 * p, "245,215,110", 0.55);
    stroke(c, arcPts(TIP[0], TIP[1], 62, 0, 360, 30), p, GOLD, 9, f, 13);
    sketch(c, arcPts(TIP[0], TIP[1], 14, 0, 330, 12), f, 14, GOLD, INK, 3);
  }
  label(c, "Sun behind you", 270, 245, 52, INK, span(f, back, back + sec(0.4)));
  label(c, "opposite point", 840, 1200, 58, GOLD, p);
  if (p > 0) arrow(c, [[800, 1240], [748, 1328]], p, GOLD, 6, f, 15);
});
