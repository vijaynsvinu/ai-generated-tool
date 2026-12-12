"""Renderer-neutral clip contract: every renderer ends in <pilot>/video_out/clips/<id>.mp4,
1080x1920, the target fps, exactly round(duration*fps) frames, no audio. Concat sync depends on it."""
import pathlib, subprocess

def frames_of(scene, fps):
    """Cut positions come from absolute times, so rounding never accumulates across scenes."""
    return round(scene["end"] * fps) - round(scene["start"] * fps)

def normalize(src, pilot, scene_id, n, fps):
    out = pathlib.Path(pilot) / "video_out" / "clips" / f"{scene_id}.mp4"; out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-an", "-vf",
                    f"scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},tpad=stop_mode=clone:stop=-1",
                    "-frames:v", str(n), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "18", str(out)], check=True)
    got = int(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(out)]).decode().strip().strip(","))
    assert got == n, f"{scene_id}: clip has {got} frames, wanted {n}"
    return out
