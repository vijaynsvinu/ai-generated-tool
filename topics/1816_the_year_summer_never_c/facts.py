"""Single source of truth for 1816: The Year Summer Never Came. Narration is built from these.

Source tiers: P = primary/institutional (peer-reviewed review, agency), S = secondary (encyclopedia/news
that cites P). Conflicts found while trying to REFUTE claims are listed at the bottom (NOT USED).
"""
import math
from datetime import date

# ---- The eruption -------------------------------------------------------------------------
ERUPTION_CLIMAX = date(1815, 4, 10)      # climactic phase 10-11 April 1815 (P: Raible et al. 2016, WIREs Clim Change 7:569, https://pmc.ncbi.nlm.nih.gov/articles/PMC6686350 ; S: Sci. Am. https://www.scientificamerican.com/blog/history-of-geology/april-10-1815-the-eruption-that-shook-the-world/)
VEI = 7                                  # of a scale that ends at 8 (AAAS https://www.aaas.org/year-without-summer ; NatGeo https://www.nationalgeographic.com/science/article/160408-tambora-eruption-volcano-anniversary-indonesia-science)
DRE_KM3_LOW, DRE_KM3_HIGH = 30, 50      # erupted magma, dense-rock equivalent, "~30-50 km3" (P: Raible 2016, https://pmc.ncbi.nlm.nih.gov/articles/PMC6686350)
PLUME_KM_MAX = 40                        # "maximum plume height of more than 40 km" (overshoot; neutral buoyancy ~25 km) (P: Raible 2016, same URL). The stratosphere starts ~10-15 km up at these latitudes.
SUMMIT_BEFORE_M = 4_000                  # ~4,000 m estimated before (S: Sci. Am. history-of-geology URL above; Wikipedia says ~4,300) -> use only as "about 4,000"
SUMMIT_AFTER_M = 2_850                   # 2,850 m after (Smithsonian GVP data via https://decade.earthchem.org/d/264040)
CALDERA_KM_ACROSS = 6                    # ~6 km wide caldera (GVP data via https://decade.earthchem.org/d/264040)
SUMBAWA_LAT, SUMBAWA_LON = -8.25, 118.0  # Tambora, Smithsonian GVP volcano 264040 (https://volcano.si.edu/volcano.cfm?vn=264040; page blocked to our fetcher, value mirrored at EarthChem URL above)
SURVIVORS_TOMBORO, POP_TOMBORO = 26, 12_000   # Raffles's 1815-16 report, "of 12,000 in Tomboro province only 26 survived" (S: Sci. Am. URL above). Narrate as "one contemporary report".
DEATHS_DIRECT_MIN = 10_000               # "at least 10,000" killed on the island (S: NatGeo URL above)
DEATHS_TOTAL_MIN = 71_000                # "blamed for up to 71,000 deaths" (AAAS URL above; Oppenheimer 2003 is the cited low estimate). Estimates range 71,000-121,000: say "at least tens of thousands".

# ---- Sunlight and cooling -----------------------------------------------------------------
FORCING_WM2 = 5                          # peak net radiative forcing about -5 W/m2 (P: Raible 2016, https://pmc.ncbi.nlm.nih.gov/articles/PMC6686350)
SUN_ABSORBED_WM2 = 240                   # Earth system absorbs ~240 W/m2 of sunlight on average (NASA Earth Observatory https://science.nasa.gov/earth/earth-observatory/climate-and-earths-energy-budget)
COOL_C_LOW, COOL_C_HIGH = 0.4, 0.8       # tropics + extratropical N. Hemisphere cooled ~0.4-0.8 C vs preceding 30 yr (P: Raible 2016, same URL)
BOSTON_SUMMER_C = 3.0                    # Boston summer 1816 was 3.0 C below the 1961-1990 average (P: Raible 2016, same URL)
GENEVA_AFTERNOON_C = 3.8                 # Geneva summer 1816 afternoon temps shifted -3.8 C (P: Raible 2016, same URL)
LAND_COOL_MULTIMODEL_C = 1.05            # multimodel global LAND cooling peak -1.05 +/-0.38 C (P: Raible 2016, same URL)

# ---- 1816 weather, dated (all from AAAS https://www.aaas.org/year-without-summer and NPS https://www.nps.gov/articles/000/1816-the-year-without-summer.htm; S: Wikipedia https://en.wikipedia.org/wiki/Year_Without_a_Summer) ----
SNOW_DATE = date(1816, 6, 6)             # snow in Albany NY and Dennysville ME (AAAS; Wikipedia)
SNOW_PLACES = ("Albany, New York", "Dennysville, Maine")
QUEBEC_SNOW = "nearly a foot"            # Quebec City (AAAS)
MAY_FROST_STATES = 4                     # NY, MA, NH, VT frost killed most crops at height in May 1816 (NPS; Wikipedia)
CAPE_MAY_FROST_NIGHTS = 5                # five nights in a row, late June, Cape May NJ (NPS; Wikipedia)
AUG_FROST_DATE = date(1816, 8, 23)       # frost again across New England / upstate NY (Wikipedia, citing diarists)
CORN_USABLE_FRACTION = 0.25              # "no more than a quarter" of New England corn usable as food (S: Wikipedia Year Without a Summer only; one secondary source -> narrate cautiously as "a quarter at best" or leave out)

# ---- Comparison volcano (for scale) -------------------------------------------------------
PINATUBO_YEAR = 1991
PINATUBO_COOL_C = 0.6                    # ~0.6 C (1 F) global cooling over ~15 months (NASA Earth Observatory https://science.nasa.gov/earth/earth-observatory/global-effects-of-mount-pinatubo-1510/)
PINATUBO_SO2_MT = 15                     # ~15 million tons SO2 reached the stratosphere (NASA https://earthobservatory.nasa.gov/images/1510)

# Dennysville, Maine ~44.9 N, 67.2 W (US Census gazetteer / Wikipedia; used only for a map distance)
DENNYSVILLE_LAT, DENNYSVILLE_LON = 44.9, -67.2
EARTH_R_KM = 6371.0                      # mean radius (IAU / NASA planetary fact sheet https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html)


def great_circle_km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R_KM * math.asin(math.sqrt(a))


def _base() -> dict:
    days = (SNOW_DATE - ERUPTION_CLIMAX).days
    return {
        "vei": VEI,
        "vei_scale_max": 8,
        "dre_km3_low": DRE_KM3_LOW,
        "dre_km3_high": DRE_KM3_HIGH,
        "plume_km": PLUME_KM_MAX,
        "summit_lost_m": SUMMIT_BEFORE_M - SUMMIT_AFTER_M,       # ~1,150 m: "more than a kilometre"
        "summit_before_m": SUMMIT_BEFORE_M,
        "summit_after_m": SUMMIT_AFTER_M,
        "caldera_km": CALDERA_KM_ACROSS,
        "survivors_tomboro": SURVIVORS_TOMBORO,
        "pop_tomboro": POP_TOMBORO,
        "deaths_direct_min": DEATHS_DIRECT_MIN,
        "deaths_total_min": DEATHS_TOTAL_MIN,
        "forcing_wm2": FORCING_WM2,
        "sun_absorbed_wm2": SUN_ABSORBED_WM2,
        "forcing_pct_of_absorbed_sun": FORCING_WM2 / SUN_ABSORBED_WM2 * 100,   # ~2.1 %
        "cool_c_low": COOL_C_LOW,
        "cool_c_high": COOL_C_HIGH,
        "boston_summer_c": BOSTON_SUMMER_C,
        "geneva_afternoon_c": GENEVA_AFTERNOON_C,
        "land_cool_c": LAND_COOL_MULTIMODEL_C,
        "days_eruption_to_snow": days,                                      # 423
        "months_eruption_to_snow": round(days / 30.44),                     # ~14
        "sumbawa_to_maine_km": round(great_circle_km(SUMBAWA_LAT, SUMBAWA_LON, DENNYSVILLE_LAT, DENNYSVILLE_LON), -2),
        "snow_date": SNOW_DATE.isoformat(),
        "may_frost_states": MAY_FROST_STATES,
        "cape_may_frost_nights": CAPE_MAY_FROST_NIGHTS,
        "pinatubo_cool_c": PINATUBO_COOL_C,
        "pinatubo_so2_mt": PINATUBO_SO2_MT,
        "pinatubo_year": PINATUBO_YEAR,
    }


# ---- Drawing scales for the 3D scenes (derived from the facts above; nothing new is claimed) ----
# 1 unit = 10 km up the eruption column; 0.3 units per degree C for every temperature dip, so 0.8, 3.0 and 3.8 C are drawn to one scale.
KM_PER_UNIT = 10
TEMP_U_PER_C = 0.3
STRATO_BASE_KM_DRAWN = 12          # drawing only: the stratosphere starts ~10-15 km up at these latitudes (P: Raible 2016, same URL as PLUME_KM_MAX); the narration gives no number for it
SUN_DISC_UNITS = 1.5               # radius of the disc that stands for the ~240 W/m2 Earth absorbs; the 5 W/m2 loss is drawn as a disc of equal-scale AREA
DIP_BASE_Y, DIP_LEN = 2.4, 2.6     # the "normal temperature" line, and the width of one dip (1815 to 1817)
VEI_BAR_UNITS = 3.2                # a scale bar of 8 steps, 0.4 units each
THERM_U_PER_C = 0.6                # thermometers: units per degree C, the same for all three, so 0.8, 3.0 and 3.8 C compare true to scale
SUMMIT_DRAW = 1.1                  # the volcano prop's crater rim sits at about 0.91 x its height parameter, so 1.1 x puts the rim at the real summit height


def _dip(c: float) -> dict:
    amp = c * TEMP_U_PER_C / 2     # a cosine dip is 2 x amplitude deep; its shoulders sit on the normal line
    return {"amp": amp, "yc": DIP_BASE_Y - amp, "bottom": DIP_BASE_Y - 2 * amp}


def facts() -> dict:
    f = _base()
    y = SNOW_DATE.year
    g, b, c = _dip(COOL_C_HIGH), _dip(BOSTON_SUMMER_C), _dip(GENEVA_AFTERNOON_C)
    return {
        **f,
        "label_june_1816": f"JUNE {y}",
        "label_april_1815": f"APRIL {ERUPTION_CLIMAX.year}",
        "label_years": f"{ERUPTION_CLIMAX.year} TO {y + 1}",
        "label_may_1816": f"MAY {y}",
        "label_6_june_1816": f"{SNOW_DATE.day} JUNE {y}",
        "label_august_1816": f"AUGUST {AUG_FROST_DATE.year}",
        "label_summer_1816": f"SUMMER {y}",
        "vei_grow": VEI / 8,
        "vei_bar_units": VEI_BAR_UNITS,
        "plume_units": PLUME_KM_MAX / KM_PER_UNIT,                    # 4.0: the 40 km column
        "plume_cap_y": PLUME_KM_MAX / KM_PER_UNIT - 0.5,              # centre of the top ball (radius 0.5), so its top is at 40 km
        "summit_units": SUMMIT_BEFORE_M / 1000 / KM_PER_UNIT * SUMMIT_DRAW,   # the mountain on the same km scale as the column
        "therm_u_per_c": THERM_U_PER_C,
        "sun_parts": round(SUN_ABSORBED_WM2 / FORCING_WM2),           # 48: the lost sunlight is 1 equal part in 48
        "strat_floor_y": STRATO_BASE_KM_DRAWN / KM_PER_UNIT,
        "sun_disc_units": SUN_DISC_UNITS,
        "bite_units": SUN_DISC_UNITS * math.sqrt(FORCING_WM2 / SUN_ABSORBED_WM2),
        "dip_len_units": DIP_LEN,
        "dip_base_y": DIP_BASE_Y,
        "dip_amp_global": g["amp"], "dip_yc_global": g["yc"], "dip_bot_global": g["bottom"],
        "dip_amp_boston": b["amp"], "dip_yc_boston": b["yc"], "dip_bot_boston": b["bottom"],
        "dip_amp_geneva": c["amp"], "dip_yc_geneva": c["yc"], "dip_bot_geneva": c["bottom"],
    }


# NOT USED (refuted or too shaky), kept so nobody re-adds them:
#  - UCAR SciEd short page says global cooling "three degrees Celsius": contradicts Raible 2016 (0.4-0.8 C annual; local summer anomalies of 3 C are regional). Dropped.
#  - NPS says "2-7 F" global change: not matched by the review literature. Dropped.
#  - Oats 12 -> 92 cents/bushel: only secondary blogs/Wikipedia; sources disagree on place (Virginia vs New England) and Maine sources say "tripled". Dropped.
#  - Europe grain price rise (e.g. "+400 %" Germany): single teaching-page source. Dropped.
#  - Sulfur mass: ~60 Tg SO2 (Raible), ~100 Mt aerosols (NatGeo), 10-120 Mt range (Wikipedia). Too uncertain; narrate "tens of millions of tonnes of sulphur gas" at most, with no figure.
#  - "Heard 2,600 km away": Wikipedia only; Raffles quoted in "geographical miles" with ambiguous conversion. Dropped.
#  - "Global cooling 0.53 C" (Robock, via Wikipedia) is consistent with the 0.4-0.8 range; not used separately.
#  - Frankenstein / Villa Diodati: wet summer in Switzerland (Wikipedia); no number, optional colour only.

if __name__ == "__main__":
    for k, v in facts().items():
        print(f"{k}: {v:,.2f}" if isinstance(v, float) else f"{k}: {v}")
