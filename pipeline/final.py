"""Assemble a pilot's final video: scene clips + voice + captions.
python -m pipeline.final pilots/paper42 [--fps 60]"""
import argparse, json, pathlib
from pipeline import captions, mixprep
from pipeline.compose import compose

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); ap.add_argument("--fps", type=int, default=60); ap.add_argument("--name", default="final.mp4"); ap.add_argument("--music", default=None); ap.add_argument("--caption-style", default="bold", choices=["bold", "pill", "editorial"])
    a = ap.parse_args(); p = pathlib.Path(a.pilot)
    scenes = json.loads((p/"scenes.json").read_text(encoding="utf-8"))
    wj = json.loads((p/"words.json").read_text(encoding="utf-8"))
    vo = p/"video_out"
    clips = []
    for s in scenes:
        f = vo/"clips"/f"{s['id']}.mp4"
        assert f.exists(), f"missing clip for {s['id']}: run pipeline.render_scene"; clips.append(f)
    cap = vo/"captions.mov"
    cap_y = captions.render(wj["words"], cap, wj["duration"], a.fps, a.caption_style)
    out = vo/"final"/a.name
    music = pathlib.Path(a.music) if a.music else vo/"audio"/"music.wav"
    sfx = vo/"audio"/"sfx.wav"
    if music.exists() and (p/"sfx_cues.json").exists():      # stereo bed with a breath before each big impact (pipeline.mixprep)
        wide = music.with_name(music.stem + "_stereo.wav"); mixprep.prepare(p, music, wide); music = wide
    compose(clips, vo/"audio"/"voice.wav", out, sfx=sfx if sfx.exists() else None, music=music if music.exists() else None, captions_video=cap, captions_y=cap_y, fps=a.fps)
    print(out)
main()
