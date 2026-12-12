"""Compose clips + voice (+ optional music, captions) into a 1080x1920 final.mp4 with ffmpeg."""
import pathlib, subprocess, sys, json, tempfile

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"ffmpeg failed ({r.returncode}): {r.stderr[-800:]}")

def compose(clips, voice, out, music=None, captions_ass=None, fps=30):
    out = pathlib.Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        norm = []
        for i, c in enumerate(clips):  # normalise every clip so concat is safe
            n = pathlib.Path(t) / f"n{i}.mp4"
            run(["ffmpeg", "-y", "-i", str(c), "-an", "-r", str(fps),
                 "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "20", str(n)])
            norm.append(n)
        lst = pathlib.Path(t) / "list.txt"
        lst.write_text("".join(f"file '{n}'\n" for n in norm))
        cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(voice)]
        if music: cmd += ["-stream_loop", "-1", "-i", str(music)]
        vf = f"subtitles={captions_ass}" if captions_ass else "null"
        if music:
            # music sits ~18 dB under the voice and ducks further while the voice speaks (sidechain)
            fc = ("[1:a]asplit=2[v][vs];[2:a]volume=0.45[m0];"
                  "[m0][vs]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=400[m];"
                  "[v][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                  "loudnorm=I=-14:TP=-1.5[a]")
        else:
            fc = "[1:a]loudnorm=I=-14:TP=-1.5[a]"
        cmd += ["-filter_complex", fc, "-vf", vf, "-map", "0:v", "-map", "[a]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "20",
                "-c:a", "aac", "-b:a", "160k", "-shortest", str(out)]
        run(cmd)
    return out

if __name__ == "__main__":
    spec = json.loads(pathlib.Path(sys.argv[1]).read_text())
    print(compose(**spec))
