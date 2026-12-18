"""Automated QA: technical checks with ffprobe/ffmpeg, script + visual sameness, a contact sheet to LOOK at, and frame warnings."""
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

def brief_sameness(topic_dir, db=None):
    """Visual/brief repeats for a topic against the recent videos in state.sqlite (RESTRUCTURE.md section 2). -> list of messages (empty = fine)."""
    from pipeline import state
    d = pathlib.Path(topic_dir); tid = d.name; bp = d / "brief.json"
    if not bp.exists(): return ["no brief.json: visual type, look and hook were not recorded (run shorts-brief / shorts-visual-select)"]
    b = json.loads(bp.read_text(encoding="utf-8")); rows = [r for r in state.recent(20) if r["topic_id"] != tid]
    out = []
    def seen(field, n):
        return [r["topic_id"] for r in [r for r in rows if r[field]][:n] if r[field] == b.get(field)]
    for field, n in (("visual_type", state.LAST_TYPES), ("look", state.LAST_LOOKS), ("hook_type", 5)):
        if b.get(field) and seen(field, n): out.append(f"{field} '{b[field]}' was already used in the last {n} videos: {seen(field, n)}")
    if rows and rows[0]["category"] and rows[0]["category"] == b.get("category"): out.append(f"category '{b['category']}' is the same as the previous video ({rows[0]['topic_id']})")
    return out

def contact_sheet(video, out=None, every=2.0, cols=4, width=270):
    """One PNG with a frame every `every` seconds (ffmpeg tile). Claude must Read it and answer the visual type's checklist before claiming 'looks good'."""
    video = pathlib.Path(video); dur = float(probe(video)["format"]["duration"]); n = max(1, int(dur / every)); rows = -(-n // cols)
    out = pathlib.Path(out) if out else video.with_name(video.stem + "_contact.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", f"fps=1/{every},scale={width}:-1,tile={cols}x{rows}:padding=4:color=black",
                    "-frames:v", "1", str(out)], check=True)
    return out

def frame_warnings(video, fps=2, flat_limit=3.0, band_from=1270 / 1920):
    """Advisory warnings from sampled frames (never a failure): (a) a near-flat background for more than `flat_limit` seconds,
    (b) strong detail below y=1270 (the caption band) on a clip WITHOUT captions: subject should sit above it, background may bleed."""
    import numpy as np
    w, h = 108, 192
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={fps},scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.int16); warns = []
    flat = []
    for f in fr:
        hist = np.bincount((f // 4).ravel(), minlength=64); flat.append(hist.max() / f.size > 0.85)      # one grey level holds 85% of the pixels
    run = best = 0
    for x in flat: run = run + 1 if x else 0; best = max(best, run)
    if best / fps > flat_limit: warns.append(f"background is almost one flat colour for {best / fps:.1f}s (more than {flat_limit:.0f}s)")
    row = int(h * band_from); gx = np.abs(np.diff(fr, axis=2)); gy = np.abs(np.diff(fr, axis=1))
    top = (gx[:, :row].mean() + gy[:, :row].mean()) / 2 + 1e-6; low = (gx[:, row:].mean() + gy[:, row:].mean()) / 2
    if low > 0.8 * top and low > 1.5: warns.append(f"detail below y=1270 is {low / top:.0%} of the detail above it: if this is a clip without captions, keep the subject above y=1270 (background may bleed)")
    return warns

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
    elif sys.argv[1] == "contact":                       # python -m pipeline.qa contact VIDEO [OUT.png]
        print(contact_sheet(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None))
    elif sys.argv[1] == "frames":                        # python -m pipeline.qa frames VIDEO  (advisory warnings)
        w = frame_warnings(sys.argv[2]); print("\n".join("WARN: " + x for x in w) if w else "no frame warnings")
    elif sys.argv[1] == "sameness":                      # python -m pipeline.qa sameness topics/<id>
        d = pathlib.Path(sys.argv[2]); root = d.parent
        others = [script_text(p) for p in sorted(root.glob("*/script.json")) if p.parent != d]
        sc = sameness(script_text(d / "script.json"), others) if (d / "script.json").exists() else None
        msgs = brief_sameness(d)
        print("script similarity vs other topics:", "n/a (no script.json)" if sc is None else f"{sc:.2f} ({'TOO SIMILAR, limit 0.25' if sc > 0.25 else 'ok'})")
        print("\n".join("REPEAT: " + m for m in msgs) if msgs else "brief/visual sameness: ok")
        sys.exit(1 if (sc is not None and sc > 0.25) or any(m.startswith(("visual_type", "look")) for m in msgs) else 0)
