"""One command: everything after the script + scene spec exist.
   python -m pipeline.make pilots/<topic> [--fps 60] [--mood curious] [--skip-voice] [--name final.mp4]
Steps: voice+word timestamps -> scene timings -> render every manim scene -> music -> captions+mix -> QA.
Not automated (done by Claude beforehand): research, script.json, writing the topic's manim scenes + sync specs."""
import argparse, json, pathlib, subprocess, sys

def sh(*cmd):
    print("\n$", " ".join(cmd), flush=True)
    r = subprocess.run([sys.executable, "-W", "ignore", "-m", *cmd])
    if r.returncode: sys.exit(f"step failed: {' '.join(cmd)}")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--mood", default="curious"); ap.add_argument("--music", default="arc", choices=["arc", "calm"]); ap.add_argument("--skip-voice", action="store_true")
    ap.add_argument("--name", default="final.mp4"); a = ap.parse_args()
    p = pathlib.Path(a.pilot); vo = p / "video_out"
    if not a.skip_voice: sh("pipeline.voice", str(p / "script.json"))
    sh("pipeline.timing", str(p))
    scenes = json.loads((p / "scenes.json").read_text(encoding="utf-8"))
    bad = [s["id"] for s in scenes if s.get("renderer") != "manim"]
    if bad: sys.exit(f"scenes not renderable by make.py (renderer != manim): {bad}")
    for s in scenes: sh("pipeline.render_scene", str(p), s["id"], "--fps", str(a.fps))
    dur = json.loads((p / "words.json").read_text(encoding="utf-8"))["duration"]
    if a.music == "arc":      # energetic score planned from this video's own timings, then measured
        sh("pipeline.music_plan", str(p)); sh("pipeline.music_arc", str(p))
    else:
        sh("pipeline.music", str(vo / "audio" / "music.wav"), "--duration", f"{dur + 0.05:.2f}", "--mood", a.mood)
    sh("pipeline.final", str(p), "--fps", str(a.fps), "--name", a.name)
    if a.music == "arc": sh("pipeline.music_check", str(p))
    sh("pipeline.qa", "check", str(vo / "final" / a.name), str(p / "script.json"))
    print(f"\nDONE {vo / 'final' / a.name}\nNext (only on approval): shorts-publish -> private upload")

main()
