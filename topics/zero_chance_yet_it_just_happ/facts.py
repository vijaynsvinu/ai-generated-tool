"""Single source of truth for "Zero Chance, Yet It Just Happened". Narration is built from these.

THE MODEL (say it in the video): an idealised dart is a mathematical point, landing uniformly at random
inside the outer double wire, GIVEN that it lands there. A region's probability = its area / board area.
So a round dot of diameter d has probability (d / BOARD_D_MM) ** 2.
  chance of a region = its share of the total area: ocw.mit.edu 18.05 class 5, section 4.5 "Probability density as a dartboard" (URL MIT_CONTINUOUS)
  construction of the uniform measure (in 1D), countable additivity, null vs empty sets: ocw.mit.edu 6.436J lecture 2 (URL MIT_UNIFORM)
  continuous model, single value has probability 0 yet is still possible: ocw.mit.edu 18.05 class 5, section 4.2 (URL MIT_CONTINUOUS)
"""
MIT_CONTINUOUS = "https://ocw.mit.edu/courses/18-05-introduction-to-probability-and-statistics-spring-2022/mit18_05_s22_class05-prep-b.pdf"
MIT_UNIFORM = "https://ocw.mit.edu/courses/6-436j-fundamentals-of-probability-fall-2018/03cb805c752a7e89e52878e8e6270e34_MIT6_436JF18_lec02.pdf"

# World Darts Federation Playing and Tournament Rules rev 20, section 4.01:
# https://site.dartswdf.com/wp-content/uploads/2020/05/2018-02-28_WDF_Playing_and_Tournament_Rules_rev20.pdf
# same figures: https://cits.wa.gov.au/sport-and-recreation/sports-dimensions-guide/darts
BOARD_R_MM = 170.0        # centre of bull to outside edge of double wire (WDF 4.01)
BOARD_D_MM = 340.0        # outside edge to outside edge of double wire (WDF 4.01)
BULL_D_MM = 12.7          # "Bull" inside diameter, the 50-point centre (WDF 4.01)

# Human hair is about 80,000-100,000 nm wide; upper end used: https://www.nano.gov/about-nanotechnology/just-how-small-is-nano
HAIR_D_MM = 0.1

DOT_D_MM = 1.0            # chosen illustration, not a measured object
NM_PER_METRE = 1_000_000_000  # a nanometre is a billionth of a metre: https://www.nano.gov/about-nanotechnology/just-how-small-is-nano
NM_PER_MM = NM_PER_METRE // 1000

SECONDS_PER_DAY = 24 * 60 * 60               # by definition, no source needed
SECONDS_PER_YEAR = 365.25 * SECONDS_PER_DAY  # 365.25-day year, a convention
ONE_IN_NM_DOT = (int(BOARD_D_MM) * NM_PER_MM) ** 2  # integers, so the value is exact


def one_in(d_mm: float) -> float:
    """'1 in N' chance of landing inside a dot of diameter d_mm."""
    return (BOARD_D_MM / d_mm) ** 2


def facts() -> dict:
    return {
        # the board
        "board_radius_mm": BOARD_R_MM,
        "board_diameter_cm": BOARD_D_MM / 10,
        "bull_diameter_mm": BULL_D_MM,
        "hair_diameter_mm": HAIR_D_MM,
        "dot_diameter_mm": DOT_D_MM,
        # shrinking target, as "1 in N"
        "one_in_bull": round(one_in(BULL_D_MM)),
        "bull_percent": round(100 / one_in(BULL_D_MM), 2),
        "one_in_dot_1mm": round(one_in(DOT_D_MM)),
        "one_in_hair_dot": round(one_in(HAIR_D_MM)),
        "one_in_hair_dot_millions": round(one_in(HAIR_D_MM) / 1e6, 1),  # derived, for on-screen "1 in N million"
        "nm_per_metre": NM_PER_METRE,
        "one_in_nm_dot": ONE_IN_NM_DOT,
        # something to compare the big numbers with: pick one particular second out of this long
        "dot_1mm_as_hours": round(one_in(DOT_D_MM) / 3600, 1),
        "hair_dot_as_days": round(one_in(HAIR_D_MM) / SECONDS_PER_DAY),
        "nm_dot_as_billion_years": round(ONE_IN_NM_DOT / SECONDS_PER_YEAR / 1e9, 1),
        # the rule of shrinking
        "halve_width_divides_chance_by": round(one_in(0.5) / one_in(1.0)),
        "tenth_width_divides_chance_by": round(one_in(0.1) / one_in(1.0)),
        # the limit and the logic (exact values in the idealised model)
        "point_probability": 0,          # area of a point is 0 (MIT_CONTINUOUS 4.2)
        "board_probability": 1,          # the dart lands somewhere on the model board (total probability 1)
        "countable_points_probability": 0,  # any list 1st, 2nd, 3rd ... of points, even endless: 0+0+... = 0 (MIT_UNIFORM, countable additivity)
        "line_probability": 0,           # a drawn mathematical line has no area, although it holds infinitely many points
        "empty_event_probability": 0,    # "no outcome at all": impossible, and also 0; so 0 alone cannot tell the two apart
    }


if __name__ == "__main__":
    for k, v in facts().items(): print(f"{k}: {v:,}")
