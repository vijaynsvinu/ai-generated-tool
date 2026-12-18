"""Single source of truth for the pilot numbers. Narration is built from these."""
# Radii are volumetric mean radii in km, so diameter ratios equal radius ratios.
SUN_RADIUS_KM = 695_700        # NASA Sun Fact Sheet, volumetric mean radius; equals IAU 2015 Res. B3 nominal solar radius (https://nssdc.gsfc.nasa.gov/planetary/factsheet/sunfact.html ; https://www.iau.org/common/Uploaded%20files/IAUGA2015-Resolution-B3-recommended-nominal-conversion.pdf)
EARTH_RADIUS_KM = 6_371.0      # NASA Earth Fact Sheet, volumetric mean radius (https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html)
JUPITER_RADIUS_KM = 69_911     # NASA Jupiter Fact Sheet, volumetric mean radius (https://nssdc.gsfc.nasa.gov/planetary/factsheet/jupiterfact.html)
NASA_SUN_EARTH_VOLUME_RATIO = 1_304_000  # NASA Sun Fact Sheet, volume ratio Sun/Earth (https://nssdc.gsfc.nasa.gov/planetary/factsheet/sunfact.html)
ARCTURUS_RADIUS_SOLAR = 25.4   # +/-0.2 Rsun, Ramirez & Allende Prieto 2011, ApJ 743, 135 (https://arxiv.org/abs/1109.4425)
BETELGEUSE_RADIUS_SOLAR = 764  # +116/-62 Rsun, Joyce et al. 2020, ApJ 902, 63 (https://arxiv.org/abs/2006.09837); a pulsating, model-dependent value, say "roughly"
BETELGEUSE_RADIUS_LOW_SOLAR = 764 - 62    # lower bound of the same paper
BETELGEUSE_RADIUS_HIGH_SOLAR = 764 + 116  # upper bound of the same paper

def facts() -> dict:
    ratio = SUN_RADIUS_KM / EARTH_RADIUS_KM  # diameter ratio == radius ratio
    return {
        "sun_radius_km": SUN_RADIUS_KM,
        "earth_radius_km": EARTH_RADIUS_KM,
        "sun_diameter_km": 2 * SUN_RADIUS_KM,
        "earth_diameter_km": 2 * EARTH_RADIUS_KM,
        "earths_across_sun": ratio,                 # 109.2
        "earths_across_sun_whole": int(ratio),      # 109 whole Earths fit in a row, with a sliver left over
        "sun_volume_in_earths": NASA_SUN_EARTH_VOLUME_RATIO,  # about 1.3 million
        "sun_volume_in_earths_millions": NASA_SUN_EARTH_VOLUME_RATIO / 1e6,
        "jupiter_radius_km": JUPITER_RADIUS_KM,
        "jupiters_across_sun": SUN_RADIUS_KM / JUPITER_RADIUS_KM,   # ~9.95
        "jupiter_in_earths": JUPITER_RADIUS_KM / EARTH_RADIUS_KM,   # ~10.97
        "arcturus_radius_solar": ARCTURUS_RADIUS_SOLAR,
        "arcturus_radius_km": ARCTURUS_RADIUS_SOLAR * SUN_RADIUS_KM,
        "arcturus_in_earths": ARCTURUS_RADIUS_SOLAR * ratio,        # ~2,770
        "betelgeuse_radius_solar": BETELGEUSE_RADIUS_SOLAR,
        "betelgeuse_radius_km": BETELGEUSE_RADIUS_SOLAR * SUN_RADIUS_KM,
        "betelgeuse_in_earths": BETELGEUSE_RADIUS_SOLAR * ratio,    # ~83,400
        "betelgeuse_low_solar": BETELGEUSE_RADIUS_LOW_SOLAR,
        "betelgeuse_high_solar": BETELGEUSE_RADIUS_HIGH_SOLAR,
    }

if __name__ == "__main__":
    for k, v in facts().items(): print(f"{k}: {v:,.2f}" if isinstance(v, float) else f"{k}: {v}")
