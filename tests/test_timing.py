import json, pathlib, sys
ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from pipeline.timing import build

PILOT = ROOT / "pilots" / "paper42"


def test_scenes_json_is_current_and_consistent():
    script, words, scenes, problems = build(PILOT)       # re-derives from words.json
    assert problems == [], problems
    on_disk = json.loads((PILOT / "scenes.json").read_text(encoding="utf-8"))
    assert on_disk == scenes, "scenes.json is stale: run python -m pipeline.timing pilots/paper42"
    for s in scenes:
        p = s["params"]
        if "run_time" in p:
            assert abs(p["run_time"] + p["hold"] - s["duration"]) < 0.002          # animation + still tail == scene length
        keys = p.get("keys", [])
        assert [k[0] for k in keys] == sorted(k[0] for k in keys)                     # milestones in time order
        assert [k[1] for k in keys] == sorted(k[1] for k in keys)                     # and folds never go backwards


def test_milestones_land_on_the_spoken_numbers():
    _, _, scenes, _ = build(PILOT)
    by = {s["id"]: s for s in scenes}
    folds = lambda sid: list(dict.fromkeys(k[1] for k in by[sid]["params"]["keys"]))      # distinct folds, in order
    assert folds("s3") == [10, 20, 27, 30]
    assert folds("s2") == [0, 10]
    assert folds("s6") == [30, 42]                                                          # s6 still starts at fold 30
    # a fold is HELD until its ramp starts: no number on screen before it is spoken
    k = by["s3"]["params"]["keys"]
    assert any(a[1] == b[1] and b[0] > a[0] for a, b in zip(k, k[1:]))
    # the Moon line and callout come after the bar has reached fold 42 (they wait for their words)
    m = by["s6"]["params"]["marks"]
    assert m["forty_two"] < m["reveal_moon"] < m["callout"]
