"""Assemble a pilot's final video: scene clips + voice + captions.
python -m pipeline.final pilots/paper42 [--fps 60]"""
import argparse, json, pathlib, subprocess
from pipeline.compose import compose

def ass_time(t):
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"

def captions(words, maxw=4, gap=0.35):
    """Group words into short phrases (<=maxw words, break at sentence end / long gap)."""
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= maxw or w["start"] - cur[-1]["end"] > gap or cur[-1]["word"][-1:] in ".?!,"):
            groups.append(cur); cur = []
        cur.append(w)
    if cur: groups.append(cur)
    return groups

def write_ass(words, path, total):
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
            "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
            "Style: Cap,Arial,64,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,5,0,2,90,90,330,1\n\n"
            "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
    gs = captions(words); lines = []
    for i, g in enumerate(gs):
        a = g[0]["start"]; b = gs[i+1][0]["start"] if i+1 < len(gs) else total
        b = min(b, g[-1]["end"] + 0.4)
        lines.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{' '.join(w['word'] for w in g)}")
    pathlib.Path(path).write_text(head + "\n".join(lines) + "\n", encoding="utf-8")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); ap.add_argument("--fps", type=int, default=60); ap.add_argument("--name", default="final.mp4"); ap.add_argument("--music", default=None)
    a = ap.parse_args(); p = pathlib.Path(a.pilot)
    scenes = json.loads((p/"scenes.json").read_text(encoding="utf-8"))
    wj = json.loads((p/"words.json").read_text(encoding="utf-8"))
    vo = p/"video_out"; sfx = "_60fps" if a.fps == 60 else ""
    clips = []
    for s in scenes:
        f = list((vo/"videos"/"manim_scenes"/f"1920p{a.fps}").glob(f"{s['id']}_*{sfx}.mp4"))
        assert len(f) == 1, f"missing clip for {s['id']}: {f}"; clips.append(f[0])
    ass = vo/"captions.ass"; write_ass(wj["words"], ass, wj["duration"])
    out = vo/"final"/a.name
    # ffmpeg filter paths: use relative-safe form
    import os; cwd = os.getcwd()
    rel = os.path.relpath(ass, cwd).replace("\\", "/")
    music = pathlib.Path(a.music) if a.music else vo/"audio"/"music.wav"
    sfx = vo/"audio"/"sfx.wav"
    compose(clips, vo/"audio"/"voice.wav", out, sfx=sfx if sfx.exists() else None, music=music if music.exists() else None, captions_ass=rel, fps=a.fps)
    print(out)
main()
