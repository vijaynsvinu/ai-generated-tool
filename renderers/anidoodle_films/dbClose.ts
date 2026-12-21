// b15b: a quarter of the sky. The two-bounce glow begins beyond the dark gap. Holds after "begins".
import { Film } from "./film";
import { makeFilm, at, sec, span, lerp, stroke, arrow, arcPts, label, INK, GOLD, PALE, DIM, SPECTRUM, P_VIOLET, P_RED, S_RED, S_VIOLET, Pt } from "./darkBandKit";
import { Ctx } from "./core";

const AX = 90, AY = 1250, K = 15.5;
const HOLD = at("begins", 1.65);
const pt = (d: number, a: number): Pt => [AX + d * K * Math.cos(a * Math.PI / 180), AY - d * K * Math.sin(a * Math.PI / 180)];
function quarter(c: Ctx, d0: number, d1: number, fill: string, alpha: number) {
  if (alpha <= 0 || d1 <= d0) return;
  c.save(); c.globalAlpha = alpha; c.fillStyle = fill; c.beginPath();
  c.arc(AX, AY, d1 * K, -Math.PI / 2, 0); c.arc(AX, AY, d0 * K, 0, -Math.PI / 2, true); c.closePath(); c.fill(); c.restore();
}

export const dbClose: Film = makeFilm("dbClose", (c, f) => {
  const two = at("two", 0.25);
  const b = span(f, two, HOLD - sec(0.1));
  quarter(c, 0, P_RED, "#cfe0ff", 0.22);
  quarter(c, P_RED, S_RED, "#050912", 0.65);
  quarter(c, S_RED, lerp(S_RED, 66, b), "#cfe0ff", 0.18);
  for (let i = 0; i < 6; i++) {
    stroke(c, arcPts(AX, AY, (P_VIOLET + (P_RED - P_VIOLET) * (i + 0.5) / 6) * K, 90, 0), 1, SPECTRUM[i], 7, f, 1500 + i);
    stroke(c, arcPts(AX, AY, (S_RED + (S_VIOLET - S_RED) * (i + 0.5) / 6) * K, 90, 0), span(f, 0, two + sec(0.4)), SPECTRUM[5 - i], 9, f, 1510 + i, 0.65);
  }
  arrow(c, [pt(S_RED + 13, 45), pt(S_RED + 0.6, 45)], b, GOLD, 12, f, 1520);
  label(c, "1-bounce light", 390, 1040, 54, INK, span(f, 0, sec(0.3)));
  label(c, "dark gap", ...pt((P_RED + S_RED) / 2, 62), 46, PALE, span(f, sec(0.1), sec(0.4)));
  label(c, "2-bounce light begins", 540, 290, 58, GOLD, span(f, two, HOLD - sec(0.2)));
  label(c, "opposite the Sun", AX + 10, AY - 30, 40, DIM, span(f, sec(0.1), sec(0.5)), "left");
}, HOLD);
