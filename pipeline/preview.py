"""Attach each rendered scene's slice of the narration, for checking sync by ear.

    python -m pipeline.preview topics/paper42

For every manim scene whose mp4 exists in <pilot>/video_out/videos/**, writes <pilot>/video_out/preview/<id>_<scene>_with_voice.mp4:
the scene video plus voice.wav cut from the scene's start time for the scene's duration. Re-encodes audio only.
"""
import argparse, json, subprocess
from renderers import canonical
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); ap.add_argument("--fps", type=int, default=30); a = ap.parse_args()
    pilot = Path(a.pilot).resolve()
    voice = pilot / "video_out" / "audio" / "voice.wav"
    out = pilot / "video_out" / "preview"; out.mkdir(parents=True, exist_ok=True)
    for s in json.loads((pilot / "scenes.json").read_text(encoding="utf-8")):
        if canonical(s["renderer"]) != "data-motion": continue
        name = f"{s['id']}_{s['params']['scene']}" + (f"_{a.fps}fps" if a.fps != 30 else "")
        mp4 = next((pilot / "video_out" / "videos").rglob(f"{name}.mp4"), None)
        if mp4 is None: print(f"skip {name}: not rendered"); continue
        dst = out / f"{name}_with_voice.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-ss", f"{s['start']}", "-t", f"{s['duration']}", "-i", str(voice),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", str(dst)], check=True)
        print(f"{dst.name}  (voice {s['start']:.2f}s -> {s['end']:.2f}s)")


if __name__ == "__main__":
    main()
