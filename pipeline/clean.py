"""Delete generated files of a pilot, keeping the approved final video(s) and the narration.
python -m pipeline.clean pilots/<topic> --keep NAME.mp4 [NAME2.mp4 ...] [--yes]
Without --yes it only lists. Never touches .venv, models/, tracked sources.
voice.wav is kept: TTS differs every run and words.json timings only match this file."""
import argparse, pathlib, shutil

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); ap.add_argument("--keep", nargs="+", required=True); ap.add_argument("--yes", action="store_true")
    a = ap.parse_args(); root = pathlib.Path(__file__).resolve().parent.parent; p = pathlib.Path(a.pilot).resolve(); vo = p / "video_out"
    assert p.parent == root / "pilots", f"refusing: {p} is not a pilot folder"
    keep = {vo / "final" / k for k in a.keep} | {vo / "audio" / "voice.wav"}
    if (vo / "final" / "thumbnail.png").exists(): keep.add(vo / "final" / "thumbnail.png")
    missing = [k for k in keep if not k.exists()]
    assert not missing, f"refusing: files to keep do not exist: {missing}"
    targets = [f for f in vo.rglob("*") if f.is_file() and f not in keep]
    dirs = [p / "stills", p / "media", root / "media", root / "assets" / "sfx_library", root / ".pytest_cache",
            root / "renderers" / "anidoodle" / "out", p / "__pycache__", root / "pipeline" / "__pycache__", root / "tests" / "__pycache__"]
    targets += [f for d in dirs if d.exists() for f in d.rglob("*") if f.is_file()]
    print(f"{len(targets)} generated files, {sum(f.stat().st_size for f in targets)/1e6:.0f} MB; keeping {sorted(str(k.relative_to(p)) for k in keep)}")
    if not a.yes: return
    locked = []
    for f in targets:
        try: f.unlink()
        except OSError: locked.append(f)
    for base in [vo, *dirs]:
        if base.exists():
            for d in sorted((x for x in base.rglob("*") if x.is_dir()), key=lambda x: len(x.parts), reverse=True):
                if not any(d.iterdir()): d.rmdir()
            if base != vo and not any(base.iterdir()): base.rmdir()
    print("deleted", len(targets) - len(locked), "| locked (open in another program):", [f.name for f in locked])

main()
