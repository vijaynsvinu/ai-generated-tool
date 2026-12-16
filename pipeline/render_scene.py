"""Render one scene of a pilot (renderer: manim | anidoodle | huashu) with its params from scenes.json.
Every renderer ends in <pilot>/video_out/clips/<id>.mp4 (pipeline/clips.py). --look enhanced applies a scene's "enhanced" override.

    python -m pipeline.render_scene pilots/paper42 s3 [--stills] [-q l]

--stills also writes a PNG at every milestone (keys/marks) into <pilot>/stills/, cut from the rendered mp4.
"""
import argparse, json, os, subprocess, sys
from pathlib import Path

from pipeline import clips


def scene_env(s):
    p = s["params"]
    env = {"PAPER42_DURATION": str(s["duration"])}
    for k, name in (("upto", "PAPER42_UPTO"), ("start", "PAPER42_START"), ("run_time", "PAPER42_RUN"), ("hold", "PAPER42_HOLD")):
        if k in p: env[name] = str(p[k])
    if "keys" in p: env["PAPER42_KEYS"] = json.dumps(p["keys"])
    if "marks" in p: env["PAPER42_MARKS"] = json.dumps(p["marks"])
    return env


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pilot"); ap.add_argument("scene_id")
    ap.add_argument("-q", default="l", help="manim quality flag letter (l/m/h)")
    ap.add_argument("--fps", type=int, default=30, help="frames per second (60 = smoother). Output gets a _<fps>fps suffix when not 30")
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--stills-only", action="store_true", help="skip rendering; cut stills from the existing mp4")
    ap.add_argument("--look", default="classic", choices=["classic", "enhanced"])
    ap.add_argument("--media-dir", default="video_out", help="manim media folder, relative to the pilot (parallel renders give each scene its own)")
    a = ap.parse_args()
    pilot = Path(a.pilot).resolve()
    scenes = json.loads((pilot / "scenes.json").read_text(encoding="utf-8"))
    s = next(x for x in scenes if x["id"] == a.scene_id)
    if a.look == "enhanced": s = {**s, **s.get("enhanced", {})}
    if s["renderer"] != "manim":
        if s["renderer"] == "anidoodle": from pipeline.render_anidoodle import render; src = render(s, s["film"], a.fps, pilot)
        elif s["renderer"] == "huashu": from pipeline.render_huashu import render; src = render(s, pilot, s["spec"], a.fps)
        else: sys.exit(f"{a.scene_id}: unknown renderer {s['renderer']}")
        print(f"rendered {clips.normalize(src, pilot, s['id'], clips.frames_of(s, a.fps), a.fps)} ({s['renderer']})"); return
    name = f"{s['id']}_{s['params']['scene']}" + (f"_{a.fps}fps" if a.fps != 30 else "")
    env = {**os.environ, **scene_env(s), "PAPER42_FPS": str(a.fps)}
    cmd = [sys.executable, "-m", "manim", "render", f"-q{a.q}", "--media_dir", a.media_dir, "--progress_bar", "none", "-o", name, "manim_scenes.py", s["params"]["scene"]]
    if not a.stills_only:
        subprocess.run(cmd, cwd=pilot, env=env, check=True, stdout=subprocess.DEVNULL)
    mp4 = next((pilot / a.media_dir / "videos").rglob(f"{name}.mp4"))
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
