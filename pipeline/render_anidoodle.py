"""Render an Anidoodle scene. Film sources live in renderers/anidoodle_films/ (committed); the engine project
renderers/anidoodle/ is scaffolded from vendor/ on demand (gitignored)."""
import json, pathlib, shutil, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROJ = ROOT / "renderers" / "anidoodle"; FILMS = ROOT / "renderers" / "anidoodle_films"
SCAFFOLD = ROOT / "vendor" / "anidoodle" / "skills" / "anidoodle" / "engine" / "tools" / "scaffold.mjs"

def setup():
    if not (PROJ / "tools" / "render.mjs").exists():
        subprocess.run(["node", str(SCAFFOLD), str(PROJ), "--film", "paper", "--format", "9x16", "--duration", "5", "--fps", "60"], check=True)
    if not (PROJ / "node_modules").exists():
        npm = shutil.which("npm"); npx = shutil.which("npx")
        subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=PROJ, check=True)
        subprocess.run([npx, "playwright-core", "install", "chromium"], cwd=PROJ, check=True)

def render(scene, film, fps, pilot=None):
    """-> path of the rendered mp4. Timing (frames + marks) is injected from scenes.json."""
    setup()
    if pilot:
        from pipeline.render_huashu import facts
        try: scene = {**scene, "folds": int(facts(pilot)["moon_fold"])}
        except (KeyError, ValueError, TypeError): pass                      # only the paper-folding films need it
    core = PROJ / "src" / "canvas-core"
    for f in FILMS.glob("*.ts"): shutil.copy(f, core / f.name)
    data = {"fps": fps, "frames": round(scene["end"] * fps) - round(scene["start"] * fps), "folds": scene.get("folds", 42), "marks": scene["params"].get("marks", {})}
    (core / "paperData.ts").write_text(f"export const DATA: {{ fps: number; frames: number; folds: number; marks: Record<string, number> }} = {json.dumps(data)};\n", encoding="utf-8")
    out = PROJ / "out" / f"{film}.mp4"
    r = subprocess.run(["node", "tools/render.mjs", film, "--out", f"out/{film}.mp4"], cwd=PROJ, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode or not out.exists(): raise RuntimeError(f"anidoodle render failed for {film}:\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return out
