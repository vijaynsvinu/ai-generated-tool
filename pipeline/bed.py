"""Prepare a music bed: trim, fade, and LEVEL it to a measured loudness (default -18 LUFS, the level the approved mix used).
python -m pipeline.bed SRC OUT --start 8 --dur 40.53 [--lufs -18] [--layer SRC2 --layer-db -6]
Single-pass ffmpeg loudnorm cannot lift quiet material (true-peak limit), which made real beds inaudible - so measure, apply gain, limit."""
import argparse, re, subprocess

def lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    return float(re.findall(r"\bI:\s+(-?[\d.]+) LUFS", r.stderr)[-1])

def prep(src, out, start=0, dur=40.53, target=-18.0, layer=None, layer_db=-6.0):
    fade = f"afade=t=in:d=1.5,afade=t=out:st={dur - 3:.2f}:d=3"
    tmp = str(out) + ".tmp.wav"
    ins = ["-ss", str(start), "-t", str(dur), "-i", str(src)]
    if layer:
        ins += ["-ss", str(start), "-t", str(dur), "-i", str(layer)]
        fc = f"[0:a]aresample=44100,aformat=channel_layouts=mono[a];[1:a]aresample=44100,aformat=channel_layouts=mono,volume={layer_db}dB[b];[a][b]amix=inputs=2:normalize=0,{fade}"
    else:
        fc = f"[0:a]aresample=44100,aformat=channel_layouts=mono,{fade}"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", fc, tmp], check=True)
    g = target - lufs(tmp)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", f"volume={g:.2f}dB,alimiter=limit=0.8:level=disabled", "-ar", "44100", "-ac", "1", str(out)], check=True)
    import os; os.remove(tmp)
    return lufs(out), g

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--dur", type=float, default=40.53); ap.add_argument("--lufs", type=float, default=-18.0)
    ap.add_argument("--layer"); ap.add_argument("--layer-db", type=float, default=-6.0); a = ap.parse_args()
    print(prep(a.src, a.out, a.start, a.dur, a.lufs, a.layer, a.layer_db))
