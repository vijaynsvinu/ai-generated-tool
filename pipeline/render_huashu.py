"""Render a huashu-art-motion parametric clip (chart, kinetic type, ...). Spec: <pilot>/huashu/<scene>.json.
Cue "at" may be a mark name from scenes.json; series "value": "fact:<key>" is filled from facts.py (numbers never typed by hand)."""
import importlib.util, json, pathlib, subprocess, sys

ENGINE = pathlib.Path(__file__).resolve().parent.parent / ".claude" / "skills" / "huashu-art-motion" / "scripts" / "engine"

def facts(pilot):
    s = importlib.util.spec_from_file_location("facts", pathlib.Path(pilot) / "facts.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m.facts()

def render(scene, pilot, spec_path, fps):
    pilot = pathlib.Path(pilot).resolve()
    spec = json.loads((pilot / spec_path).read_text(encoding="utf-8"))
    spec.update(duration=round(scene["duration"] * fps) / fps, fps=fps)
    marks, f = scene["params"].get("marks", {}), facts(pilot)
    for c in spec["cues"]:
        if isinstance(c["at"], str): c["at"] = marks[c["at"]]
    for r in spec["data"].get("series", []):
        if isinstance(r["value"], str) and r["value"].startswith("fact:"): r["value"] = round(float(f[r["value"][5:]]))
    work = pilot / "video_out" / "huashu"; work.mkdir(parents=True, exist_ok=True)
    resolved = work / f"{scene['id']}.spec.json"; resolved.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    out = work / f"{scene['id']}.mp4"
    r = subprocess.run([sys.executable, str(ENGINE / "render.py"), "--spec", str(resolved), "--out", str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode or not out.exists(): raise RuntimeError(f"huashu render failed:\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return out
