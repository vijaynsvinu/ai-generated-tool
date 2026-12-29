"""Single source of truth for the Deimos jump numbers. Narration is built from these.

Model and assumptions (say "idealised" on screen or in the description):
- Deimos is treated as a smooth, non-rotating ball of the mean radius. It is really lumpy.
- Straight-up jump with the SAME TAKE-OFF SPEED as a 0.5 m jump on Earth. This is not the same
  as "the same effort": legs that do not have to lift body weight might push off faster, and a
  spacesuit would slow them. Neither effect is modelled.
- 0.5 m = rise of the body's centre of mass after the feet leave the ground (not reach height).
- Mars's tides and Deimos's one-turn-per-orbit rotation are ignored. Rough estimate (not for
  narration): together they offset under 10% of Deimos's pull at the apex on the line to Mars.
- Because gravity weakens with height, h = v^2/(2g) is wrong here; the inverse-square formula is used.
"""
import math

G0 = 9.80665                 # m/s^2, standard gravity (physics.nist.gov/cgi-bin/cuu/Value?gn)
JUMP_M = 0.5                 # chosen example jump; call it neither "ordinary" nor "strong" (norms disagree)
# GM: JPL table 0.0000962 +/- 0.0000028 km^3/s^2, MAR097 (ssd.jpl.nasa.gov/sats/phys_par/);
# newer JPL file MAR099 gives 0.00009616 (naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/satellites/mar099.cmt).
# Older Jacobson 2010 value 0.000101 (iopscience.iop.org/article/10.1088/0004-6256/139/2/668) gives about 2.7 km.
# Do NOT use the mass on nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html (2.4e15 kg): over that page's
# own radii it implies about 2400 kg/m^3, but the same page lists 1750. It also disagrees with all of the above.
GM_M3S2 = 96_200.0
GM_ERR = 2_800.0             # same JPL table
# Mean radius 6.2 +/- 0.24 km (ssd.jpl.nasa.gov/sats/phys_par/, Archinal et al. 2018).
# Cross-check: 6.27 +/- 0.07 km, Ernst et al. 2023 (link.springer.com/article/10.1186/s40623-023-01814-7),
# read through a search excerpt only (the page itself refused the fetch).
RADIUS_M = 6_200.0
RADIUS_ERR_M = 240.0
# Full axes, rounded: radii 7.8/6.0/5.1 km (nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html); Ernst 2023
# 8.04/5.89/5.11 km agrees. NASA's overview page (science.nasa.gov/mars/moons/deimos/) says 15 x 12 x 11.
SIZE_KM = (16, 12, 10)
BURJ_M = 828                 # Burj Khalifa architectural height (skyscrapercenter.com/building/burj-khalifa/3)
PERSON_KG = 70               # example person


def takeoff_speed() -> float:
    return math.sqrt(2 * G0 * JUMP_M)


def peak_height_m(radius: float = RADIUS_M, gm: float = GM_M3S2) -> float:
    """Energy conservation in inverse-square gravity."""
    return 1 / (1 / radius - takeoff_speed() ** 2 / (2 * gm)) - radius


def seconds_to_height(h: float) -> float:
    """Time from take-off to height h on the way up (radial Kepler orbit)."""
    a = (RADIUS_M + peak_height_m()) / 2

    def t(r: float) -> float:
        e = math.acos(max(-1.0, 1 - r / a))
        return math.sqrt(a ** 3 / GM_M3S2) * (e - math.sin(e))

    return t(RADIUS_M + h) - t(RADIUS_M)


def facts() -> dict:
    v = takeoff_speed()
    g = GM_M3S2 / RADIUS_M ** 2
    v_esc = math.sqrt(2 * GM_M3S2 / RADIUS_M)
    peak = peak_height_m()
    up_s = seconds_to_height(peak)
    return {
        "earth_jump_m": JUMP_M,
        "earth_airtime_s": 2 * v / G0,
        "takeoff_ms": v,
        "takeoff_kmh": v * 3.6,
        "deimos_long_km": SIZE_KM[0],
        "deimos_mid_km": SIZE_KM[1],
        "deimos_short_km": SIZE_KM[2],
        "deimos_radius_km": RADIUS_M / 1000,
        "deimos_g_ms2": g,
        "earth_g_ms2": G0,
        "gravity_ratio": G0 / g,
        "person_kg": PERSON_KG,
        "person_weight_on_deimos_g": PERSON_KG * g / G0 * 1000,
        "peak_km": peak / 1000,
        "peak_low_km": peak_height_m(RADIUS_M - RADIUS_ERR_M, GM_M3S2 + GM_ERR) / 1000,
        "peak_high_km": peak_height_m(RADIUS_M + RADIUS_ERR_M, GM_M3S2 - GM_ERR) / 1000,
        "height_multiple_of_earth_jump": peak / JUMP_M,
        "burj_m": BURJ_M,
        "peak_in_burj": peak / BURJ_M,
        "peak_over_deimos_radius": peak / RADIUS_M,
        "constant_gravity_peak_km": v ** 2 / (2 * g) / 1000,
        "apex_gravity_fraction": (RADIUS_M / (RADIUS_M + peak)) ** 2,
        "mark_low_m": 100,
        "seconds_to_100m": seconds_to_height(100),
        "mark_high_km": 1,
        "minutes_to_1km": seconds_to_height(1000) / 60,
        "minutes_up": up_s / 60,
        "minutes_total": 2 * up_s / 60,
        "landing_ms": v,
        "escape_ms": v_esc,
        "escape_kmh": v_esc * 3.6,
        "takeoff_percent_of_escape": v / v_esc * 100,
        "earth_jump_to_escape_m": v_esc ** 2 / (2 * G0),
        # picture only (heights the drawn figure passes through between the narrated marks)
        "mark_low_km": 100 / 1000,
        "mark_still_km": 1.3,
        "minutes_to_still": seconds_to_height(1300) / 60,
        "mark_drift_km": 2.6,
    }


if __name__ == "__main__":
    for k, v in facts().items(): print(f"{k}: {v:,.4f}")
