import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "pilots" / "paper42"))
from facts import facts, height_m

def test_numbers_match_script():
    f = facts()
    assert round(f["h10_cm"]) == 10
    assert round(f["h20_m"]) == 105
    assert f["everest_fold"] == 27
    assert f["space_fold"] == 30
    assert round(f["fold42_adds_km"], -3) == 220_000
    assert round(f["h42_km"], -4) == 440_000
    assert f["moon_fold"] == 42
    assert abs(f["fold42_adds_km"] - f["h41_km"]) < 1e-6   # fold 42 adds exactly what 41 folds built
