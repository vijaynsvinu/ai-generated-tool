"""Single source of truth for Alexander's dark band. Narration is built from these.
All sky angles are angular radii in degrees from the antisolar point (the point opposite the Sun)."""
import math

# Water. Used only to CHECK the observed radii below with ray optics.
N_WATER = 1.333                   # 589 nm, 20 C: en.wikipedia.org/wiki/List_of_refractive_indices (citing Hecht, Optics); hyperphysics.gsu.edu/hbase/Tables/indrf.html (1.33)

# Observed bow edges
PRIMARY_VIOLET_DEG = 40           # inner edge: cloudatlas.wmo.int/en/primary-rainbow.html
PRIMARY_RED_DEG = 42              # outer edge: cloudatlas.wmo.int/en/primary-rainbow.html
SECONDARY_RED_DEG = 51            # inner edge: cloudatlas.wmo.int/en/secondary-bow.html (animations.physics.unsw.edu.au says 50)
SECONDARY_VIOLET_DEG = 54         # outer edge: cloudatlas.wmo.int/en/secondary-bow.html (animations.physics.unsw.edu.au says 53)

# Reflections inside the drop
PRIMARY_REFLECTIONS = 1           # atoptics.co.uk/blog/alexanders-dark-band/
SECONDARY_REFLECTIONS = 2         # atoptics.co.uk/blog/secondary-rainbow/

# Comparisons
MOON_WIDTH_DEG = 0.5              # about half a degree: science.nasa.gov/image-article/apod/apod-2008-august-1-moon-games/ ; nightsky.jpl.nasa.gov/news/236/
FIST_WIDTH_DEG = 10               # clenched fist at arm's length, approximate: magnetograph.msfc.nasa.gov/outreach/girlscouts/moon_phases.html ; uky.edu/~jwi229/real/unit_one/lesson_four/student4_spring.pdf (astronomy.com says 8)

def ray_radius_deg(x: float, reflections: int, n: float = N_WATER) -> float:
    """Angle from the antisolar point of a ray hitting the drop at x (0 = centre, 1 = edge).
    Descartes' ray construction for a spherical drop; 1 or 2 internal reflections."""
    i = math.asin(x)
    r = math.asin(x / n)
    deviation = 2 * (i - r) + reflections * (math.pi - 2 * r)
    return abs(math.degrees(deviation) - 180)

def turning_x(reflections: int, n: float = N_WATER) -> float:
    """Entry point where the exit angle stops and turns back, so light piles up (the bow)."""
    k = reflections
    return math.sin(math.acos(math.sqrt((n * n - 1) / (k * (k + 2)))))

def facts() -> dict:
    x1 = turning_x(PRIMARY_REFLECTIONS)
    x2 = turning_x(SECONDARY_REFLECTIONS)
    band = SECONDARY_RED_DEG - PRIMARY_RED_DEG
    return {
        "n_water": N_WATER,
        "one_bounce": PRIMARY_REFLECTIONS,
        "two_bounces": SECONDARY_REFLECTIONS,
        "primary_violet_deg": PRIMARY_VIOLET_DEG,
        "primary_red_deg": PRIMARY_RED_DEG,
        "secondary_red_deg": SECONDARY_RED_DEG,
        "secondary_violet_deg": SECONDARY_VIOLET_DEG,
        "primary_width_deg": PRIMARY_RED_DEG - PRIMARY_VIOLET_DEG,
        "secondary_width_deg": SECONDARY_VIOLET_DEG - SECONDARY_RED_DEG,
        "band_inner_deg": PRIMARY_RED_DEG,
        "band_outer_deg": SECONDARY_RED_DEG,
        "band_width_deg": band,
        "moon_width_deg": MOON_WIDTH_DEG,
        "band_in_moons": band / MOON_WIDTH_DEG,
        "fist_width_deg": FIST_WIDTH_DEG,
        "band_in_fists": band / FIST_WIDTH_DEG,
        "primary_radius_in_fists": PRIMARY_RED_DEG / FIST_WIDTH_DEG,
        # ray-optics check and drawing values
        "calc_primary_deg": ray_radius_deg(x1, PRIMARY_REFLECTIONS),
        "calc_secondary_deg": ray_radius_deg(x2, SECONDARY_REFLECTIONS),
        "primary_entry_offcentre_pct": x1 * 100,
        "secondary_entry_offcentre_pct": x2 * 100,
        "primary_turnback_deg": 180 - PRIMARY_RED_DEG,
        "secondary_turnback_deg": 180 + SECONDARY_RED_DEG,
        # the primary's top is this high at most (Sun on the horizon); Sun higher than this = no primary above flat ground
        "sun_limit_primary_deg": PRIMARY_RED_DEG,
    }

if __name__ == "__main__":
    for k, v in facts().items(): print(f"{k}: {v:,.3f}")
