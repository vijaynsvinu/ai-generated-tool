"""One command: everything after the script + scene spec exist.
   python -m pipeline.make pilots/<topic> [--fps 60] [--score bed|arc] [--mood surreal] [--skip-voice] [--name final.mp4]
Steps (sound design = skill shorts-sound-design; sfx_cues.json must exist): voice+word timestamps -> scene timings -> render every scene (manim / anidoodle / huashu; --look enhanced) -> music -> captions+mix -> QA.
--score bed (default) is the approved surreal bed; --score arc is the planned energetic score of the shorts-music skill, measured by music_check.
Not automated (done by Claude beforehand): research, script.json, writing the topic's manim scenes + sync specs."""
import argparse, json, pathlib, subprocess, sys, time
from pipeline import progress

def sh(*cmd):
    progress.say("START " + " ".join(cmd)); t0 = time.time()
    r = subprocess.run([sys.executable, "-W", "ignore", "-m", *cmd])
    if r.returncode: sys.exit(f"step failed: {' '.join(cmd)}")
    progress.say(f"DONE  {cmd[0]}{' ' + cmd[2] if cmd[0] == 'pipeline.render_scene' else ''} in {time.time() - t0:.0f}s")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--mood", default="surreal"); ap.add_argument("--skip-voice", action="store_true")
    ap.add_argument("--score", default="bed", choices=["bed", "arc"])
    ap.add_argument("--name", default="final.mp4"); ap.add_argument("--music-file", default=None); ap.add_argument("--caption-style", default="bold", choices=["bold", "pill", "editorial"]); ap.add_argument("--look", default="classic", choices=["classic", "enhanced"]); a = ap.parse_args()
    p = pathlib.Path(a.pilot); vo = p / "video_out"; progress.to_file(vo / "progress.log")
    if not a.skip_voice: sh("pipeline.voice", str(p / "script.json"))
    sh("pipeline.timing", str(p))
    scenes = json.loads((p / "scenes.json").read_text(encoding="utf-8"))
    for s in scenes: sh("pipeline.render_scene", str(p), s["id"], "--fps", str(a.fps), "--look", a.look)
    dur = json.loads((p / "words.json").read_text(encoding="utf-8"))["duration"]
    arc = a.score == "arc" and not a.music_file
    if arc:      # energetic score planned from this video's own timings
        sh("pipeline.music_plan", str(p)); sh("pipeline.music_arc", str(p))
    elif not a.music_file:
        sh("pipeline.music", str(vo / "audio" / "music.wav"), "--duration", f"{dur + 0.05:.2f}", "--mood", a.mood)
    if (p / "sfx_cues.json").exists(): sh("pipeline.sfx", str(p))
    else: sys.exit("missing sfx_cues.json - run the shorts-sound-design skill first (every Short gets sound effects)")
    raw = pathlib.Path(a.music_file) if a.music_file else vo / "audio" / "music.wav"
    music = vo / "audio" / "bed.wav"; sh("pipeline.bed", str(raw), str(music), "--dur", f"{dur + 0.05:.2f}")   # LEVEL RULE: bed at -18 LUFS
    sh("pipeline.final", str(p), "--fps", str(a.fps), "--name", a.name, "--music", str(music), "--caption-style", a.caption_style)
    if arc: sh("pipeline.music_check", str(p))
    sh("pipeline.qa", "check", str(vo / "final" / a.name), str(p / "script.json"))
    print(f"\nDONE {vo / 'final' / a.name}\nNext (only on approval): shorts-publish -> private upload")

main()
