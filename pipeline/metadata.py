"""metadata.json -> metadata.txt: a copy-paste sheet with real line breaks, checked against YouTube's limits.
python -m pipeline.metadata topics/<topic>"""
import json, pathlib, sys

def main(pilot):
    p = pathlib.Path(pilot); m = json.loads((p / "metadata.json").read_text(encoding="utf-8"))
    t, d, tags = m["title"], m["description"], ", ".join(m.get("tags", []))
    problems = [msg for bad, msg in ((len(t) > 70, f"title {len(t)} chars (max 70)"), (len(d.encode()) > 5000, "description over 5000 bytes"),
                                     (any(c in t + d for c in "<>"), "< and > are not allowed by YouTube"), (len(tags) > 500, "tags over 500 chars")) if bad]
    if problems: sys.exit("; ".join(problems))
    out = p / "metadata.txt"
    out.write_text(f"===== TITLE =====\n{t}\n\n===== DESCRIPTION =====\n{d}\n\n===== TAGS =====\n{tags}\n", encoding="utf-8")
    print(out)

main(sys.argv[1])
