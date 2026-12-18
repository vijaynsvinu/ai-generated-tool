"""Render one scene of a topic through the renderer registry (renderers/: data-motion | doodle-sketch | kinetic-cards; old names manim | anidoodle | huashu still work) with its params from scenes.json.
Every renderer ends in <pilot>/video_out/clips/<id>.mp4 (pipeline/clips.py).

    python -m pipeline.render_scene topics/paper42 s3 [--stills] [-q l]

--stills also writes a PNG at every milestone (keys/marks) into <pilot>/stills/, cut from the rendered mp4.
"""
import argparse, json, os, subprocess, sys
from pathlib import Path

from pipeline import clips


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pilot"); ap.add_argument("scene_id")
    ap.add_argument("-q", default="l", help="manim quality flag letter (l/m/h)")
    ap.add_argument("--fps", type=int, default=30, help="frames per second (60 = smoother). Output gets a _<fps>fps suffix when not 30")
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--stills-only", action="store_true", help="skip rendering; cut stills from the existing mp4")
    ap.add_argument("--media-dir", default="video_out", help="manim media folder, relative to the pilot (parallel renders give each scene its own)")
    a = ap.parse_args()
    pilot = Path(a.pilot).resolve()
    scenes = json.loads((pilot / "scenes.json").read_text(encoding="utf-8"))
    s = next(x for x in scenes if x["id"] == a.scene_id)
    from renderers import get, canonical
    kind = canonical(s["renderer"])
    try: renderer = get(s["renderer"])
    except KeyError as e: sys.exit(f"{a.scene_id}: {e}")
    if kind != "data-motion":
        src = renderer.render(s, pilot, a.fps)
        print(f"rendered {clips.normalize(src, pilot, s['id'], clips.frames_of(s, a.fps), a.fps)} ({kind})"); return
    mp4 = renderer.render(s, pilot, a.fps, q=a.q, media_dir=a.media_dir, reuse=a.stills_only)
    print(f"rendered {mp4} (scene duration {s['duration']}s)")
    clips.normalize(mp4, pilot, s["id"], clips.frames_of(s, a.fps), a.fps)
    if a.media_dir != "video_out":                       # isolated parallel render: the partial movie pieces are not needed any more
        import shutil
        for d in (pilot / a.media_dir / "videos").rglob("partial_movie_files"): shutil.rmtree(d, ignore_errors=True)
    if a.stills or a.stills_only:
        out = pilot / "stills"; out.mkdir(exist_ok=True)
        for old in out.glob(f"{s['id']}_*.png"): old.unlink()        # only this scene's stills, so stale names don't pile up
        times = {}
        keyed = {t for t, _ in s["params"].get("keys", [])}
        for k, t in s["params"].get("marks", {}).items():
            if t not in keyed: times[k] = t                 # marks that are also fold keys get the fold<N> name below
        for i, (t, fold) in enumerate(s["params"].get("keys", [])): times[f"key{i}_fold{fold}"] = t   # unique even if two keys share a fold
        for label, t in sorted(times.items(), key=lambda kv: kv[1]):
            png = out / f"{s['id']}_{label}_t{t:.2f}.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{min(t + 0.04, s['duration'] - 0.05):.3f}", "-i", str(mp4), "-frames:v", "1", str(png)], check=True)
            print("  still", png.name)


if __name__ == "__main__":
    main()
