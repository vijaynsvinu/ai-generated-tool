"""Compose clips + voice (+ optional music, captions) into a 1080x1920 final.mp4 with ffmpeg."""
import pathlib, subprocess, sys, json, tempfile

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"ffmpeg failed ({r.returncode}): {r.stderr[-800:]}")

VOICE_CHAIN = "anull"      # the approved narration is left exactly as synthesised: no EQ or compression
SFX_GAIN_DB = 6      # effects were buried under the mix at 0 dB; the user approved this level by ear (2026-12-21)
MUSIC_CARVE = "equalizer=f=2500:t=q:w=0.9:g=-3"      # leave the speech band to the voice so the music can stay audible without fighting it


def audio_parts(vi, mi, si):
    """ffmpeg filter-graph parts for the audio: voice input index vi, music mi (or None), sfx si (or None). Ends with label [a]: stereo, 48 kHz, -14 LUFS, TP -1.5."""
    parts = [f"[{vi}:a]{VOICE_CHAIN},asplit=2[v0][vs]", "[v0]pan=stereo|c0=c0|c1=c0[v]"]
    mix = ["[v]"]
    if mi is not None:    # music ~18 dB under the voice, carved in the speech band, ducking further while the voice speaks (sidechain)
        parts += [f"[{mi}:a]aformat=channel_layouts=stereo,volume=0.45,{MUSIC_CARVE}[m0]", "[m0][vs]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=400[m]"]; mix.append("[m]")
    else: parts += ["[vs]anullsink"]
    if si is not None: parts += [f"[{si}:a]aformat=channel_layouts=stereo,volume={SFX_GAIN_DB}dB,alimiter=limit=0.85:level=disabled[fx]"]; mix.append("[fx]")
    parts += ["".join(mix) + f"amix=inputs={len(mix)}:duration=first:dropout_transition=0:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=14,aresample=48000,alimiter=limit=0.79:attack=1:release=50:level=disabled[a]"]   # one-pass loudnorm can overshoot: a hard ceiling at -2 dBFS keeps the AAC encode under -1
    return parts


def mix_audio(voice, out, music=None, sfx=None):
    """Audio-only mix with exactly the chain the video uses (for measuring a mix without rendering any picture)."""
    cmd = ["ffmpeg", "-y", "-i", str(voice)]; mi = si = None
    if music: cmd += ["-stream_loop", "-1", "-i", str(music)]; mi = 1
    if sfx: cmd += ["-i", str(sfx)]; si = 2 if music else 1
    run(cmd + ["-filter_complex", ";".join(audio_parts(0, mi, si)), "-map", "[a]", "-t", "999", "-shortest", str(out)])
    return out


def compose(clips, voice, out, music=None, captions_ass=None, fps=30, sfx=None, captions_video=None, captions_y=0):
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
        if sfx: cmd += ["-i", str(sfx)]
        mi, si = (2 if music else None), (3 if (music and sfx) else (2 if sfx else None))
        vf = f"subtitles={captions_ass}" if captions_ass else "null"
        parts = []
        if captions_video:   # transparent word-animation band (pipeline/captions.py)
            ci = 2 + bool(music) + bool(sfx); cmd += ["-i", str(captions_video)]
            parts += [f"[0:v][{ci}:v]overlay=0:{captions_y}:eof_action=pass[vout]"]
        parts += audio_parts(1, mi, si)
        cmd += ["-filter_complex", ";".join(parts), *([] if captions_video else ["-vf", vf]), "-map", "[vout]" if captions_video else "0:v", "-map", "[a]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "20",
                "-c:a", "aac", "-b:a", "160k", "-shortest", str(out)]
        run(cmd)
    return out

if __name__ == "__main__":
    spec = json.loads(pathlib.Path(sys.argv[1]).read_text())
    print(compose(**spec))
