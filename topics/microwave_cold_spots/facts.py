"""Single source of truth for microwave_cold_spots. Narration is built from these."""
SPEED_OF_LIGHT_M_S = 299_792_458   # exact by SI definition of the metre (https://www.bipm.org/en/measurement-units/si-defining-constants)
OVEN_FREQUENCY_HZ = 2.45e9         # domestic ovens run at 2,450 MHz (Health Physics Society https://hps.org/hpspublications/articles/microwaveoven/ ; ISM band under ITU Radio Regulations footnote 5.150, ITU-R SM.1056 lists domestic ovens as ISM equipment https://www.itu.int/dms_pubrec/itu-r/rec/sm/R-REC-SM.1056-1-200704-I!!PDF-E.pdf)
# Marshmallow/chocolate method: melted spots sit about half a wavelength apart; real ovens vary a lot, so say "roughly"
# (Waterloo Chem 13 News https://uwaterloo.ca/centre-advanced-science-education/news/letter-editor-evaluate-and-validate-procedures-described ; Sci Am https://www.scientificamerican.com/article/create-a-marshmallow-map-of-your-microwave-oven/)
HEAT_DEPTH_INCHES = (1.0, 1.5)     # microwaves penetrate food about 1 to 1.5 in; USDA figure as quoted by TIME (https://time.com/3701846/microwave-myths-facts/). Secondary source: say "about".
# FDA: heat forms directly in the food; microwaves do not cook from the inside out (https://www.fda.gov/Radiation-EmittingProducts/ResourcesforYouRadiationEmittingProducts/ucm252762.htm)

def facts() -> dict:
    wl = SPEED_OF_LIGHT_M_S / OVEN_FREQUENCY_HZ
    return {
        "frequency_ghz": OVEN_FREQUENCY_HZ / 1e9,          # 2.45
        "wavelength_cm": wl * 100,                          # 12.24
        "wavelength_cm_rounded": round(wl * 100, 1),        # 12.2
        "half_wavelength_cm": wl * 50,                      # 6.12
        "half_wavelength_cm_rounded": round(wl * 50, 1),    # 6.1
        "speed_estimate_km_s": round(round(wl * 100, 1) / 100 * OVEN_FREQUENCY_HZ / 1000, -3),  # 12.2 cm x 2.45 GHz = 298,900 km/s -> 299,000
        "speed_true_km_s": SPEED_OF_LIGHT_M_S // 1000,       # 299,792 (exact SI value, truncated)
        "heat_depth_in_low": HEAT_DEPTH_INCHES[0],
        "heat_depth_in_high": HEAT_DEPTH_INCHES[1],
        "heat_depth_cm_low": HEAT_DEPTH_INCHES[0] * 2.54,   # 2.54
        "heat_depth_cm_high": HEAT_DEPTH_INCHES[1] * 2.54,  # 3.81
    }

if __name__ == "__main__":
    for k, v in facts().items(): print(f"{k}: {v:,.3f}" if isinstance(v, float) else f"{k}: {v}")
