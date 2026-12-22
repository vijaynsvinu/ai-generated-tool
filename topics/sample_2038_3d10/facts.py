"""Single source of truth for the_date_computers_break_19. Narration is built from these.

NOTE (refutation pass): the idea hook says "at 03:14:07 ... computers will think it is 1901".
03:14:07 UTC is the LAST second a signed 32-bit counter can hold; the wrap to 1901 happens one
second later, at 03:14:08 UTC. Narration must say "one second after 03:14:07".
"""
from datetime import datetime, timedelta, timezone

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)  # Unix epoch 00:00:00 UTC 1 Jan 1970 (en.wikipedia.org/wiki/Unix_time; POSIX baseline year 1970: pubs.opengroup.org/onlinepubs/9699919799/basedefs/V1_chap04.html#tag_04_16)
BITS_32 = 32                      # width of the classic time_t (en.wikipedia.org/wiki/Year_2038_problem)
BITS_64 = 64                      # width of the modern time_t (en.wikipedia.org/wiki/Year_2038_problem)
SECONDS_PER_DAY = 86_400          # POSIX: every day is exactly 86400 s of the counter (pubs.opengroup.org/onlinepubs/9699919799/basedefs/V1_chap04.html#tag_04_16)
SECONDS_PER_YEAR = 31_556_952     # mean Gregorian year 365.2425 d x 86400 s (definition; en.wikipedia.org/wiki/Gregorian_calendar)
UNIVERSE_AGE_BYR = 13.8           # age of the universe, billion years (science.nasa.gov/universe/overview/; Wikipedia article uses 13.79)
REFERENCE_TODAY = datetime(2026, 12, 17, tzinfo=timezone.utc)  # date this research was done (project clock), for "years left"
AOL_BILLION_S = 1_000_000_000     # AOLserver May 2006 timeout of one billion seconds triggered the bug (en.wikipedia.org/wiki/Year_2038_problem)
AOL_DATE = "13 May 2006"          # same source: 1e9 s before the cutoff is 01:27:28 UTC on 13 May 2006

MAX_S32 = 2 ** (BITS_32 - 1) - 1  # 2,147,483,647: largest signed 32-bit integer (en.wikipedia.org/wiki/2,147,483,647 ; Year_2038_problem)
MIN_S32 = -(2 ** (BITS_32 - 1))   # -2,147,483,648: the value the counter wraps to (two's complement)
MAX_S64 = 2 ** (BITS_64 - 1) - 1  # 9,223,372,036,854,775,807

def at(seconds: int) -> datetime:
    return EPOCH + timedelta(seconds=seconds)

def facts() -> dict:
    last = at(MAX_S32)
    wrap = at(MIN_S32)
    years_s32 = (MAX_S32 + 1) / SECONDS_PER_YEAR
    years_s64_bn = (MAX_S64 + 1) / SECONDS_PER_YEAR / 1e9
    return {
        "bits_32": BITS_32,
        "value_bits_32": BITS_32 - 1,             # 31 value bits + 1 sign bit
        "sign_bits": 1,
        "max_s32": MAX_S32,
        "min_s32": MIN_S32,
        "last_second_utc": last.strftime("%H:%M:%S UTC, %d %B %Y"),   # 03:14:07 UTC, 19 January 2038
        "next_second_utc": (last + timedelta(seconds=1)).strftime("%H:%M:%S UTC, %d %B %Y"),
        "wrap_to_utc": wrap.strftime("%H:%M:%S UTC, %d %B %Y"),       # 20:45:52 UTC, 13 December 1901
        "wrap_year": wrap.year,
        "max_year": last.year,
        # the same two moments, cut into the lines a computer's clock shows (strings, so a year never gets a thousands comma)
        "clock_minus_2": (last - timedelta(seconds=2)).strftime("%H:%M:%S"),  # 03:14:05
        "clock_minus_1": (last - timedelta(seconds=1)).strftime("%H:%M:%S"),  # 03:14:06
        "clock_last": last.strftime("%H:%M:%S"),                      # 03:14:07
        "clock_wrap": wrap.strftime("%H:%M:%S"),                      # 20:45:52
        "day_last": last.strftime("%d %b").upper(),                   # 19 JAN
        "day_wrap": wrap.strftime("%d %b").upper(),                   # 13 DEC
        "year_last_text": str(last.year),                             # 2038
        "year_wrap_text": str(wrap.year),                             # 1901
        "days_to_overflow": (MAX_S32 + 1) // SECONDS_PER_DAY,         # 24,855 whole days
        "years_to_overflow_from_1970": round(years_s32, 1),           # 68.05 exactly: say "about 68"
        "jump_back_years": round((last - wrap).total_seconds() / SECONDS_PER_YEAR, 1),  # ~136.1 years
        "years_left_from_today": round((last - REFERENCE_TODAY).days / 365.2425, 1),    # ~11.1
        "aol_years_before_2038": round((last - datetime(2006, 5, 13, 1, 27, 28, tzinfo=timezone.utc)).days / 365.2425, 1),  # ~31.7
        "billion_s_in_years": round(AOL_BILLION_S / SECONDS_PER_YEAR, 1),  # 31.7 years
        "bits_64": BITS_64,
        "max_s64": MAX_S64,
        "bits_64_value": BITS_64 - 1,
        "years_s64_billion": round(years_s64_bn, 1),                  # ~292.3
        "s64_vs_universe_x": round(years_s64_bn / UNIVERSE_AGE_BYR, 1),  # ~21.2 (Wikipedia: 21.19 with 13.79)
        "universe_age_billion_years": UNIVERSE_AGE_BYR,
    }

if __name__ == "__main__":
    for k, v in facts().items(): print(f"{k}: {v:,}" if isinstance(v, int) else f"{k}: {v}")
