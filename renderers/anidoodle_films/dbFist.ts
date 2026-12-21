// b14: the band close up. Not black: faint light still arrives from inside it.
import { Film } from "./film";
import { makeFilm, at, sec, span, stroke, arrow, label, INK, PALE, SPECTRUM } from "./darkBandKit";

const TOP = 520, BOT = 920;                                              // the band, straightened: red edge of each bow

export const dbFist: Film = makeFilm("dbFist", (c, f) => {
  const black = at("black", 0.9), other = at("other", 1.4);
  c.fillStyle = "rgba(190,210,245,0.20)"; c.fillRect(-200, 250, 1480, TOP - 250); c.fillRect(-200, BOT, 1480, 1380 - BOT);
  c.fillStyle = `rgba(52,66,98,${0.55 + 0.25 * span(f, black, other)})`; c.fillRect(-200, TOP, 1480, BOT - TOP);
  for (let i = 0; i < 6; i++) {
    stroke(c, [[-100, TOP - 8 - i * 13], [1180, TOP - 8 - i * 13]], span(f, 0, sec(0.6)), SPECTRUM[5 - i], 15, f, 900 + i, 0.65);
    stroke(c, [[-100, BOT + 8 + i * 13], [1180, BOT + 8 + i * 13]], span(f, 0, sec(0.6)), SPECTRUM[5 - i], 15, f, 910 + i);
  }
  for (let i = 0; i < 4; i++) {                                           // faint skylight still travelling out of the band
    const x = 180 + i * 240, t = span(f, other + i * sec(0.3), other + i * sec(0.3) + sec(0.9));
    const wav: [number, number][] = Array.from({ length: 17 }, (_, k) => [x + Math.sin(k * 1.1 - f * 0.12) * 18, TOP + 120 + k * 12]);
    arrow(c, wav, t, PALE, 5, f, 920 + i);
  }
  label(c, "not black", 540, TOP + 60, 70, INK, span(f, black - sec(0.2), black + sec(0.2)));   // both names sit inside the band
  label(c, "other light still arrives", 540, BOT - 45, 52, PALE, span(f, other + sec(0.5), other + sec(1.0)));
});
