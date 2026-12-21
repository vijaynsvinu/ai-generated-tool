// b11b: the two bows' colours as strips side by side (up = outside). The second strip turns over: red ends up inside.
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, stroke, arrow, arcPts, label, INK, DIM, RED, SPECTRUM } from "./darkBandKit";

const MID = 720, STEP = 78;

export const dbOrder: Film = makeFilm("dbOrder", (c, f) => {
  const flipped = at("flipped", 0.8), red = at("red", 1.85), inside = at("inside", 3.0);
  const turn = span(f, flipped - sec(0.2), flipped + sec(0.8));
  for (let i = 0; i < 6; i++) {                                           // i = 0 violet ... 5 red
    const up = (i - 2.5) * STEP;                                           // first bow: red on top
    stroke(c, [[130, MID - up], [450, MID - up]], span(f, 0, sec(0.5)), SPECTRUM[i], 56, f, 1400 + i);
    const y = MID - up * lerp(1, -1, turn), bend = Math.sin(Math.PI * turn) * (i - 2.5) * 22;
    stroke(c, [[630 + bend, y], [950 + bend, y]], span(f, sec(0.1), sec(0.6)), SPECTRUM[i], 56, f, 1410 + i);
  }
  label(c, "first bow", 290, 390, 58, INK, span(f, sec(0.2), sec(0.5)));
  label(c, "second bow", 790, 390, 58, INK, span(f, sec(0.3), sec(0.6)));
  label(c, "colours flipped", 540, 290, 70, INK, span(f, flipped, flipped + sec(0.4)));
  const ringT = span(f, red - sec(0.1), red + sec(0.5));
  stroke(c, arcPts(790, MID + 2.5 * STEP, 215, 0, 360).map(([x, y]) => [x, MID + 2.5 * STEP + (y - MID - 2.5 * STEP) * 0.3] as [number, number]), ringT, "#ffffff", 8, f, 1420);
  label(c, "red inside", 790, 1070, 62, RED, span(f, red + sec(0.2), red + sec(0.6)));
  arrow(c, [[540, 700], [540, 1150]], span(f, inside - sec(0.8), inside), DIM, 10, f, 1421);
  label(c, "toward the centre", 540, 1210, 50, DIM, span(f, inside - sec(0.4), inside));
});
