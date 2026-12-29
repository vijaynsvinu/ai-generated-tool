"""Single source of truth for "Why So Many Deserts Sit Near 30 Degrees". Narration is built from these.

Wording rules: say "around 30 degrees" (the belt is broad and shifts with the seasons) and "many deserts",
never "all" or "most". NASA Goddard (pwg.gsfc.nasa.gov/stargaze/Sweather2.htm) puts the descent nearer 20 degrees,
so do not credit the 30 degree figure to NASA.
"""
import math

BELT_LAT_DEG = 30                 # subtropical high-pressure band "about 30 N/S" with many deserts along it (noaa.gov/jetstream/global-circulations; courses.ems.psu.edu/meteo3/node/2048)
POLE_LAT_DEG = 90                 # definition of latitude
EARTH_RADIUS_KM = 6_371           # volumetric mean radius (nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html)
TROPOPAUSE_LOW_KM = 18            # troposphere top at the equator, "18-20 km" (noaa.gov/jetstream/atmosphere/layers-of-atmosphere)
TROPOPAUSE_HIGH_KM = 20           # same source
EVEREST_M = 8_849                 # 8,848.86 m, China/Nepal 2020 (https://www.npr.org, 2020-12-08; figure carried over from topics/paper42, not re-fetched)
DRY_LAPSE_C_PER_KM = 9.8          # dry adiabatic rate; unsaturated air warms by this as it sinks, if no heat is exchanged (courses.ems.psu.edu/learningweather/meteo101/book/export/html/36; en.wikipedia.org/wiki/Lapse_rate, g/cp)
DESERT_RAIN_MM = 250              # arid land: less than 250 mm a year (USGS, Walker, "Deserts: Geology and Resources", gutenberg.org/files/47108/47108-0.txt)
NEW_ORLEANS_LAT_DEG = 29.99       # station USW00012916 (ncei.noaa.gov/access/services/data/v1?dataset=normals-annualseasonal-1991-2020&stations=USW00012916)
NEW_ORLEANS_RAIN_MM = 1_609.1     # 1991-2020 annual precipitation normal, same NCEI record
SAHARA_KM2 = 9_200_000            # rounded; boundaries vary (science.nasa.gov/svs/gmao-africa-dust-aq)
US_TOTAL_KM2 = 9_833_517          # 50 states + DC (census.gov/geographies/reference-files/2010/geo/state-area.html)
ALASKA_KM2 = 1_723_337            # same Census table
HAWAII_KM2 = 28_313               # same Census table
GOBI_LAT_DEG = 42.59              # secondary source (en.wikipedia.org/wiki/Gobi_Desert)
GOBI_RAIN_MM = 194                # about 194 mm a year, secondary source (same page)
ATACAMA_LAT_LOW_DEG = 20          # "roughly between 20 and 30 S" (climate.gov, "Flooding in Chile's Atacama Desert..."; read via search excerpt, page returned 403)
ATACAMA_LAT_HIGH_DEG = 30         # same source
ATACAMA_RAIN_GAP_MIN_YR = 5       # 1 mm or more may come only once every 5-20 years (same USGS book)
ATACAMA_RAIN_GAP_MAX_YR = 20      # same


def equator_distance_km(lat_deg: float) -> float:
    """Distance along the surface from the equator, spherical Earth."""
    return EARTH_RADIUS_KM * math.radians(lat_deg)


def area_fraction_within(lat_deg: float) -> float:
    """Fraction of a sphere's surface lying between lat_deg south and lat_deg north."""
    return math.sin(math.radians(lat_deg))


def facts() -> dict:
    lower48_km2 = US_TOTAL_KM2 - ALASKA_KM2 - HAWAII_KM2
    return {
        "belt_lat_deg": BELT_LAT_DEG,
        "belt_distance_km": equator_distance_km(BELT_LAT_DEG),
        "belt_share_of_way_to_pole_pct": BELT_LAT_DEG / POLE_LAT_DEG * 100,
        "earth_area_between_belts_pct": area_fraction_within(BELT_LAT_DEG) * 100,
        "tropopause_low_km": TROPOPAUSE_LOW_KM,
        "tropopause_high_km": TROPOPAUSE_HIGH_KM,
        "everest_km": EVEREST_M / 1000,
        "tropopause_in_everests": TROPOPAUSE_LOW_KM / (EVEREST_M / 1000),
        "sink_warming_c_per_km": DRY_LAPSE_C_PER_KM,
        "desert_rain_mm": DESERT_RAIN_MM,
        "desert_rain_cm": DESERT_RAIN_MM / 10,
        "new_orleans_lat_deg": NEW_ORLEANS_LAT_DEG,
        "new_orleans_rain_mm": NEW_ORLEANS_RAIN_MM,
        "new_orleans_vs_desert_limit": NEW_ORLEANS_RAIN_MM / DESERT_RAIN_MM,
        "sahara_million_km2": SAHARA_KM2 / 1e6,
        "lower48_million_km2": lower48_km2 / 1e6,
        "sahara_vs_lower48": SAHARA_KM2 / lower48_km2,
        "gobi_lat_deg": GOBI_LAT_DEG,
        "gobi_beyond_belt_deg": GOBI_LAT_DEG - BELT_LAT_DEG,
        "gobi_rain_mm": GOBI_RAIN_MM,
        "atacama_lat_low_deg": ATACAMA_LAT_LOW_DEG,
        "atacama_lat_high_deg": ATACAMA_LAT_HIGH_DEG,
        "atacama_rain_gap_min_years": ATACAMA_RAIN_GAP_MIN_YR,
        "atacama_rain_gap_max_years": ATACAMA_RAIN_GAP_MAX_YR,
    }


if __name__ == "__main__":
    for k, v in facts().items(): print(f"{k}: {v:,.2f}")
