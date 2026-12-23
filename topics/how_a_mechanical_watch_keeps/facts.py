"""Single source of truth for the mechanical watch numbers. Narration is built from these.

HOOK CORRECTION: 28,800 beats/h = 8 beats/s, and one beat is ONE swing (one direction).
So the wheel "swings eight times" a second, or goes "back and forth four times" a second.
Never say "back and forth eight times".
Example movement for the numbers: ETA 2824-2 (do not name or draw the brand; say "a common modern watch").
"""
# --- balance wheel
BEATS_PER_HOUR = 28_800       # common modern rate; ETA 2824-2 spec "28'800 vibrations per hour; 4 Hz" (https://portal.eta.ch/en/2824-2-2824-2-5.html); also https://en.wikipedia.org/wiki/Balance_wheel
BEATS_PER_CYCLE = 2           # a beat is one swing between reversals, two beats per full cycle (https://en.wikipedia.org/wiki/Balance_wheel)
OLD_BEATS_PER_HOUR = 18_000   # usual rate before the 1970s (https://en.wikipedia.org/wiki/Balance_wheel)
SWING_EACH_SIDE_DEG = 270     # "about 270 degrees to each side" of centre, approximate (https://en.wikipedia.org/wiki/Balance_wheel)

# --- mainspring and barrel
POWER_RESERVE_H = 42          # typical, same movement (https://portal.eta.ch/en/2824-2-2824-2-5.html)
MAINSPRING_LENGTH_MM = 420    # replacement spring sold for the 2824-2, a supplier listing, say "about 40 cm" (https://www.flume.de/en/index.php/detail/1ba6360f7c014500b45e8ea95cb0a287)
MAINSPRING_THICK_MM = 0.136   # same listing (https://www.flume.de/en/index.php/detail/1ba6360f7c014500b45e8ea95cb0a287)
MOVEMENT_DIAMETER_MM = 25.6   # movement without the case (https://portal.eta.ch/en/2824-2-2824-2-5.html)

# --- gear train: the TEXTBOOK layout, not this exact movement
BARREL_TURN_H = 8             # a going barrel turns roughly once in 8 hours (https://en.wikipedia.org/wiki/Mainspring)
CENTRE_WHEEL_TURN_MIN = 60    # centre wheel turns once per hour (https://en.wikipedia.org/wiki/Wheel_train)
FOURTH_WHEEL_TURN_MIN = 1     # fourth wheel turns once per minute, carries the seconds hand (https://en.wikipedia.org/wiki/Wheel_train)

# --- escapement
ESCAPE_TEETH = 15             # typical lever escapement, NOT claimed for the 2824-2 (https://en.wikipedia.org/wiki/Lever_escapement)
# One tooth passes per full back-and-forth (two ticks). Never say "one tooth per tick".

# --- accuracy
CHRONO_SLOW_S = 4             # certified chronometer: average daily rate from -4 (https://www.cosc.swiss/cosc-certifications)
CHRONO_FAST_S = 6             # ... to +6 seconds per day; certified watches only, not every watch (https://www.cosc.swiss/cosc-certifications)
HAIRSPRING_ERROR_UM = 1       # one micrometre of extra or missing hairspring thickness ... (https://monochrome-watches.com/technical-perspective-hairspring-technology-manufacturing-process-developments/)
HAIRSPRING_ERROR_MIN = 30     # ... can change the rate by 30 minutes a day (same Monochrome article)

# --- comparison: quartz (battery) watch
QUARTZ_HZ = 32_768            # nearly all quartz watches (https://en.wikipedia.org/wiki/Quartz_clock); later standard per https://museum.seiko.co.jp/en/knowledge/Quartz01/
QUARTZ_DRIFT_S_30D = 15       # typical gain or loss per 30 days (https://en.wikipedia.org/wiki/Quartz_clock)

SECONDS_PER_DAY = 86_400      # 24 * 60 * 60


def facts() -> dict:
    beats_s = BEATS_PER_HOUR / 3600
    return {
        "beats_per_hour": BEATS_PER_HOUR,
        "beats_per_second": beats_s,                                   # single swings (ticks)
        "full_swings_per_second": beats_s / BEATS_PER_CYCLE,           # back and forth
        "beats_per_day": beats_s * SECONDS_PER_DAY,
        "old_beats_per_second": OLD_BEATS_PER_HOUR / 3600,
        "swing_each_side_deg": SWING_EACH_SIDE_DEG,
        "turns_per_swing": 2 * SWING_EACH_SIDE_DEG / 360,
        "seconds_hand_step_deg": 360 / 60 / beats_s,                   # why the seconds hand looks smooth
        "power_reserve_h": POWER_RESERVE_H,
        "beats_per_full_wind": beats_s * 3600 * POWER_RESERVE_H,
        "mainspring_length_cm": MAINSPRING_LENGTH_MM / 10,
        "mainspring_thickness_mm": MAINSPRING_THICK_MM,
        "mainspring_vs_movement": MAINSPRING_LENGTH_MM / MOVEMENT_DIAMETER_MM,
        "movement_diameter_mm": MOVEMENT_DIAMETER_MM,
        "barrel_turn_h": BARREL_TURN_H,
        "centre_wheel_turn_min": CENTRE_WHEEL_TURN_MIN,
        "fourth_wheel_turn_min": FOURTH_WHEEL_TURN_MIN,
        "gear_speedup": BARREL_TURN_H * 60 / FOURTH_WHEEL_TURN_MIN,    # barrel to fourth wheel
        "escape_teeth": ESCAPE_TEETH,
        "ticks_per_tooth": BEATS_PER_CYCLE,
        "chrono_slow_s": CHRONO_SLOW_S,
        "chrono_fast_s": CHRONO_FAST_S,
        "seconds_per_day": SECONDS_PER_DAY,
        "chrono_accuracy_pct": 100 * (1 - CHRONO_FAST_S / SECONDS_PER_DAY),
        "hairspring_error_um": HAIRSPRING_ERROR_UM,
        "hairspring_error_min": HAIRSPRING_ERROR_MIN,
        "quartz_hz": QUARTZ_HZ,
        "quartz_vs_balance": QUARTZ_HZ / (beats_s / BEATS_PER_CYCLE),
        "quartz_drift_s_30d": QUARTZ_DRIFT_S_30D,
    }


if __name__ == "__main__":
    for k, v in facts().items(): print(f"{k}: {v:,.3f}")
