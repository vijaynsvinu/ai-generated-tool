"""Single source of truth for the pilot numbers. Narration is built from these."""
THICKNESS_M = 0.1e-3          # assumption: copy paper ~0.1 mm (verify)
MOON_KM = 384_400             # average Earth-Moon distance (verify)
KARMAN_KM = 100               # conventional edge of space (verify)
EVEREST_M = 8_849             # verify

def height_m(n: int) -> float:
    return THICKNESS_M * 2 ** n

def first_fold_reaching(target_m: float) -> int:
    n = 0
    while height_m(n) < target_m: n += 1
    return n

def facts() -> dict:
    return {
        "h10_cm": height_m(10) * 100,
        "h20_m": height_m(20),
        "everest_fold": first_fold_reaching(EVEREST_M),
        "space_fold": first_fold_reaching(KARMAN_KM * 1000),
        "h41_km": height_m(41) / 1000,
        "h42_km": height_m(42) / 1000,
        "fold42_adds_km": (height_m(42) - height_m(41)) / 1000,
        "moon_fold": first_fold_reaching(MOON_KM * 1000),
    }

if __name__ == "__main__":
    for k, v in facts().items(): print(f"{k}: {v:,.1f}")
