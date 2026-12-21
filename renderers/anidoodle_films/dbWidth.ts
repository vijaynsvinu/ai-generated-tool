// b14b: the arched band. 9 degrees across, and an original crayon fist at arm's length spans it.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, bow, ring, stroke, arrow, label, sketch, INK, GOLD, PALE, P_RED, S_RED, BAND } from "./darkBandKit";

const AX = 540, AY = 2300, K = 40;

export const dbWidth: Film = makeFilm("dbWidth", (c, f) => {
  const n0 = at("nineStart", 0.9), wide = at("wide", 2.4), fist = at("fist", 3.95), arm = at("length", 5.15);
  ring(c, AX, AY, K, 30, P_RED, "#cfe0ff", 0.18);
  ring(c, AX, AY, K, S_RED, 62, "#cfe0ff", 0.13);
  ring(c, AX, AY, K, P_RED, S_RED, "#050912", 0.5);
  bow(c, AX, AY, K, false, span(f, 0, sec(0.6)), f);
  bow(c, AX, AY, K, true, span(f, sec(0.1), sec(0.7)), f);
  const u = span(f, fist - sec(1.0), fist);                              // the fist is raised into the gap
  if (u > 0) {
    c.save(); c.beginPath(); c.rect(-200, 0, 1480, 1470); c.clip();           // nothing enters the caption band
    c.translate(lerp(100, 220, u), lerp(700, -280, u));
    sketch(c, [[220, 1800], [320, 890], [500, 890], [470, 1800]], f, 940, "#c4703f", INK, 6);        // sleeve
    sketch(c, [[270, 900], [240, 750], [270, 570], [330, 535], [370, 565], [420, 530], [470, 565], [515, 535], [560, 580], [565, 760], [500, 900]], f, 941, "#e9bd94", INK, 6);
    for (const x of [370, 470]) stroke(c, [[x, 570], [x - 6, 690]], 1, "#8d5a3c", 6, f, 942 + x);
    stroke(c, [[560, 580], [515, 605], [515, 535]], 1, "#8d5a3c", 5, f, 944);
    sketch(c, [[250, 760], [420, 700], [480, 730], [470, 785], [330, 830]], f, 945, "#dcab82", INK, 5);   // thumb across
    c.restore();
  }
  const m = span(f, n0, wide);
  if (m > 0) {
    const mid = 470, h = 180 * m;                                          // between the two red edges at x = 880
    arrow(c, [[880, mid], [880, mid - h]], 1, GOLD, 9, f, 930);
    arrow(c, [[880, mid], [880, mid + h]], 1, GOLD, 9, f, 931);
    label(c, `${Math.round(BAND * m)}°`, 240, 460, 140, GOLD, span(f, n0, n0 + sec(0.2)));
  }
  label(c, "about one fist", 260, 900, 58, INK, span(f, fist - sec(0.2), fist + sec(0.2)));
  label(c, "at arm's length", 260, 1000, 52, PALE, span(f, arm - sec(0.5), arm));
});
