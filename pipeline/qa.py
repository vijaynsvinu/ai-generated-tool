"""Automated QA: technical checks with ffprobe/ffmpeg and a script sameness score."""
import json, re, subprocess, sys, pathlib

def probe(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-print_format", "json",
                                   "-show_streams", "-show_format", str(path)])
    return json.loads(out)

def mean_volume(path):
    r = subprocess.run(["ffmpeg", "-i", str(path), "-af", "volumedetect", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"mean_volume: (-?[\d.]+) dB", r.stderr)
    return float(m.group(1)) if m else None

MAX_SHORT_S = 180      # YouTube Shorts allow up to 3 minutes (since late 2024, from memory - not re-checked today)

def technical(path):
    info, issues = probe(path), []
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    if not v: return ["no video stream"]
    if (v["width"], v["height"]) != (1080, 1920): issues.append(f"resolution {v['width']}x{v['height']} != 1080x1920")
    if dur > MAX_SHORT_S: issues.append(f"duration {dur:.1f}s > {MAX_SHORT_S}s (the longest a YouTube Short can be, as far as we know: re-check YouTube's current limit)")
    if dur < 15: issues.append(f"duration {dur:.1f}s < 15s")   # no upper target: length follows the content
    if not a: issues.append("no audio stream")
    else:
        mv = mean_volume(path)
        if mv is None or mv < -35: issues.append(f"audio too quiet or silent (mean {mv} dB)")
        if mv is not None and mv > -8: issues.append(f"audio very loud (mean {mv} dB)")
    return issues

def shingles(text, n=3):
    w = re.findall(r"[a-z0-9']+", text.lower())
    return {" ".join(w[i:i+n]) for i in range(max(0, len(w) - n + 1))}

def sameness(text, others):
    """Max Jaccard similarity of 3-word shingles vs previous scripts. >0.25 = too similar."""
    a = shingles(text)
    best = 0.0
    for o in others:
        b = shingles(o)
        if a and b: best = max(best, len(a & b) / len(a | b))
    return best

def script_text(script_path):
    return " ".join(b["text"] for b in json.loads(pathlib.Path(script_path).read_text())["beats"])

if __name__ == "__main__":
    if sys.argv[1] == "check":
        issues = technical(sys.argv[2])
        words = len(script_text(sys.argv[3]).split()) if len(sys.argv) > 3 else None
        if words:   # no fixed word target: length follows the content (Claude's planned runtime), hard cap 3 min
            rt = (json.loads(pathlib.Path(sys.argv[3]).read_text()).get("runtime") or {}).get("seconds")
            spoken = words / 2.5
            if spoken > 180: issues.append(f"script has {words} words (about {spoken:.0f}s spoken), over the 3 minute cap")
            elif rt and abs(spoken - rt) > 0.3 * rt: issues.append(f"script has {words} words (about {spoken:.0f}s spoken) but its planned runtime is {rt}s")
        print("PASS (technical)" if not issues else "FAIL:\n- " + "\n- ".join(issues))
        sys.exit(1 if issues else 0)
