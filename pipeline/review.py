"""One review round of a rendered Short: measure, extract frames for review, write round_N/review.json.

    python -m pipeline.review topics/paper42 --video path.mp4 [--round 1] [--caption-style bold]
    python -m pipeline.review topics/paper42 --merge 1        # after the frame scores are written to round_1/judged.json

A script cannot look at pictures. This writes the measurements, the contact sheets and the key frames; Claude reads the
images and writes judged.json (rubric scores + issues); --merge joins both into review.json. Nobody here can watch the
video move or hear it: "measured" means a number from a file, "judged" means someone looked at still frames.
"""
import argparse, difflib, hashlib, json, pathlib, re, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pipeline import captions, qa, sfx_check, music_check
from pipeline import progress
from pipeline.progress import say

RUBRIC = ("visual_clarity", "readability", "motion", "hierarchy", "consistency", "safe_zones")
EXTRA = ("explanation", "ending", "hook", "variety", "depth")      # optional story scores (skill shorts-review-story): counted in the mean when the reviewer gives them
SEVERITY = ("blocker", "major", "minor")
PENALTY = {"blocker": 20, "major": 5, "minor": 1}      # measured issues only; judged ones are already inside the rubric scores
SAFE_TOP, SAFE_BOTTOM = 0.12 * 1920, 0.78 * 1920
PACE_WPM = (130, 190)      # above 190 = minor, above 200 = major: Kokoro at natural speed with full pauses runs about 188 wpm, which the user picked (2026-12-23)
PACE_MAJOR = 200
BEAT_SPREAD = 1.25        # a beat reading 25% faster than the median beat sounds rushed
BEAT_SLOW = 0.85          # a beat reading 15% slower than the median beat sounds like the voice slows down
MAX_PAUSE = 0.8
HUMAN_GATE = ["Is every word clear?", "Does the music help or fight the voice?", "Do the effects feel right?",
              "Are the captions easy to read?", "Would you stop scrolling?"]
NOT_VERIFIED = ["How it sounds: nobody listened (voice naturalness, music mood, whether effects feel right).",
                "How it moves: only still frames were looked at, not playback (smoothness, easing, flicker).",
                "Transcript comes from a small local model (base.en); a mismatch can be its mistake, a match is not proof a person understands it.",
                "Contrast is measured against the background behind the caption; the dark outline and shadow are not counted.",
                "How it looks on a phone with the real YouTube Shorts buttons over it."]
SR = 16000


def issue(time, severity, what, knob, source="measured", fix=None, check=None):
    assert severity in SEVERITY, severity
    return {"time": round(float(time), 2), "severity": severity, "what": what, "knob": knob, "source": source,
            "fix": fix, "check": check}


def sha(path):
    return hashlib.sha1(pathlib.Path(path).read_bytes()).hexdigest()[:12]


def decode(path, sr=SR):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32)


# ---------------------------------------------------------------- speech

def tokens(words):
    """[(token, time)] with number words and digits made comparable: 'forty-two' == '42', '440,000' == '440000'."""
    split = [{"start": w["start"], "end": w.get("end", w["start"]), "word": part} for w in words for part in w["word"].replace("-", " ").split()]
    out = [(re.sub(r"[^a-z0-9]", "", w["word"].lower()), w["start"]) for w in captions.digits(split)]
    return [t for t in out if t[0]]


def compare_words(script, heard):
    """-> (share of script tokens heard in order, [(time, expected, got)])."""
    a, b = tokens(script), tokens(heard)
    sm = difflib.SequenceMatcher(a=[t for t, _ in a], b=[t for t, _ in b], autojunk=False)
    matched, diffs = 0, []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal": matched += i2 - i1
        elif "".join(t for t, _ in a[i1:i2]) == "".join(t for t, _ in b[j1:j2]): matched += i2 - i1     # same letters, split differently
        else:
            t = a[i1][1] if i1 < len(a) else a[-1][1]
            diffs.append((t, " ".join(x for x, _ in a[i1:i2]), " ".join(x for x, _ in b[j1:j2])))
    return matched / max(1, len(a)), diffs


def transcribe(path, model="base.en"):
    """Local speech-to-text with no script prompt (a prompt would bias the check towards the script)."""
    from faster_whisper import WhisperModel
    pad = np.zeros(int(0.4 * SR), dtype=np.float32)
    x = np.concatenate([pad, decode(path), pad])
    segs, _ = WhisperModel(model, device="cpu", compute_type="int8").transcribe(x, language="en", word_timestamps=True, beam_size=5)
    return [{"word": w.word.strip(), "start": max(0.0, float(w.start) - 0.4), "end": max(0.0, float(w.end) - 0.4)}
            for s in segs for w in s.words]


def pauses(x, sr=SR, limit=MAX_PAUSE, frame=0.02, floor=0.01):
    """[(start, length)] of silences longer than limit inside the speech (not before the first or after the last word)."""
    n = int(sr * frame); k = len(x) // n
    loud = np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(1)) > floor
    if not loud.any(): return []
    out, i, last = [], int(np.argmax(loud)), k - 1 - int(np.argmax(loud[::-1]))
    while i <= last:
        if loud[i]: i += 1; continue
        j = i
        while not loud[j]: j += 1
        if (j - i) * frame > limit: out.append((i * frame, (j - i) * frame))
        i = j
    return out


def loudness(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    lufs = re.findall(r"\bI:\s+(-?[\d.]+) LUFS", r.stderr); peak = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    return (float(lufs[-1]) if lufs else None), (float(peak[-1]) if peak else None)


def speech_checks(pilot, video):
    p = pathlib.Path(pilot); script = json.loads((p / "script.json").read_text(encoding="utf-8"))
    words = json.loads((p / "words.json").read_text(encoding="utf-8"))
    spoken = [{"word": w, "start": next((q["start"] for q in words["words"] if q["beat"] == b["id"]), 0.0)}
              for b in script["beats"] for w in b["text"].split()]
    voice = p / "video_out" / "audio" / "voice.wav"
    out, m = [], {}
    say("  transcribing the final audio locally (Whisper base.en, about 1 minute)")
    heard = transcribe(video)
    m["word_match_final"], diffs = compare_words(spoken, heard)
    m["heard_final"] = " ".join(w["word"] for w in heard)
    m["mismatches"] = [{"time": round(t, 2), "script": e, "heard": g} for t, e, g in diffs]
    if voice.exists():
        say("  transcribing voice.wav alone as a baseline")
        m["word_match_voice_only"], _ = compare_words(spoken, transcribe(voice))
    if m["word_match_final"] < 0.95:
        sev = "blocker" if m["word_match_final"] < 0.80 else "major" if m["word_match_final"] < 0.90 else "minor"
        worst = diffs[0] if diffs else (0, "", "")
        base = m.get("word_match_voice_only")
        cause = "music or effects cover the voice" if base is not None and base - m["word_match_final"] > 0.04 else "the voice itself"
        out.append(issue(worst[0], sev, f"transcript of the final matches {m['word_match_final']:.0%} of the script (likely {cause}); "
                         f"first mismatch: script '{worst[1]}', heard '{worst[2]}'",
                         "music plan arc / sfx cue" if cause.startswith("music") else "voice speed"))
    n_words = len(" ".join(b["text"] for b in script["beats"]).replace("-", " ").split())
    span = (words["words"][-1]["end"] - words["words"][0]["start"]) if words["words"] else 1
    m["pace_wpm"] = round(n_words / span * 60)
    if m["pace_wpm"] > PACE_WPM[1] or m["pace_wpm"] < PACE_WPM[0]:
        out.append(issue(0, "major" if m["pace_wpm"] > PACE_MAJOR else "minor", f"speaking pace {m['pace_wpm']} wpm (target {PACE_WPM[0]}-{PACE_WPM[1]}): "
                         + ("it will sound rushed" if m["pace_wpm"] > PACE_WPM[1] else "it will sound slow"), "voice tone/pace (suggest-only)", check="pace"))
    per = []                                                      # pace beat by beat: smooth narration keeps one speed
    for b in words["beats"]:
        text = next((x["text"] for x in script["beats"] if x["id"] == b["id"]), "")
        per.append((b["id"], len(text.replace("-", " ").split()) / max(b["end"] - b["start"], 0.1) * 60, b["start"]))
    if per:
        med = float(np.median([w for _, w, _ in per])); m["beat_wpm"] = {i: round(w) for i, w, _ in per}
        for i, w, t in per:
            if w > med * BEAT_SPREAD and w > PACE_WPM[1]:
                out.append(issue(t, "major" if w > med * 1.5 else "minor", f"beat {i} is read at {w:.0f} wpm while the typical beat is {med:.0f}: it will sound rushed next to the others",
                                 "voice tone/pace (suggest-only)", check="beat_pace"))
            elif w < med * BEAT_SLOW and len(per) >= 4 and not words.get("kokoro_speed"):      # the narration must keep ONE steady pace: a beat that drags next to the others is the "audio slows down" bug
                out.append(issue(t, "major" if w < med * 0.75 else "minor", f"beat {i} is read at {w:.0f} wpm while the typical beat is {med:.0f}: the voice will sound like it slows down here",
                                 "voice (re-record the beat toward the steady pace; pipeline.voice searches every beat to one wpm goal)", check="beat_pace"))
    emos = [x.get("emotion") or "neutral" for x in words["beats"]]; m["emotions"] = emos
    if len(emos) >= 6 and len(set(emos)) < 3:
        out.append(issue(0, "minor", f"the narration is delivered in {len(set(emos))} manner(s) ({', '.join(sorted(set(emos)))}): give each beat an emotion (hook / wonder / awe / hush / excited ...) so it does not sound monotone",
                         "script beat emotion + re-voice (suggest-only)", check="emotion"))
    dur = float(json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_format", "-of", "json", str(video)], capture_output=True, text=True).stdout)["format"]["duration"])
    tail = dur - words["words"][-1]["end"] if words["words"] else 9.0
    m["tail_after_last_word_s"] = round(tail, 2)
    if tail < 0.6: out.append(issue(dur - 0.1, "blocker", f"the video ends {tail:.1f}s after the last spoken word: the viewer gets no time to take the ending in", "voice tail / scene hold", check="tail"))
    elif tail < 1.2: out.append(issue(dur - 0.1, "major", f"only {tail:.1f}s after the last spoken word before the video ends (want 1.2s or more)", "voice tail / scene hold", check="tail"))
    want, got = [t for t, _ in tokens(spoken)][-3:], [t for t, _ in tokens(heard)][-8:]
    m["ending_heard"] = all(t in got for t in want)
    if not m["ending_heard"]:
        out.append(issue(dur - 0.5, "blocker", f"the audio does not end with the script's last words ('{' '.join(want)}'); the ending is cut off or covered", "voice tail / sfx cue", check="ending"))
    gaps = pauses(decode(voice) if voice.exists() else decode(video))
    m["pauses_over_0.8s"] = [{"time": round(t, 2), "length": round(d, 2)} for t, d in gaps]
    for t, d in gaps: out.append(issue(t, "major" if d > 1.5 else "minor", f"{d:.1f}s pause in the narration", "voice speed"))
    m["integrated_lufs"], m["true_peak_dbfs"] = loudness(video)
    # each channel as it really is: a mono fold-down adds L and R at 0.707 each, so a voice centred at -2 dBFS reads as 1.12 (a false clip)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ar", "44100", "-f", "f32le", "-"], capture_output=True, check=True)
    x = np.abs(np.frombuffer(r.stdout, dtype=np.float32)).reshape(-1, 2).max(axis=1) if len(r.stdout) % 8 == 0 else np.abs(decode(video, 44100))
    m["samples_at_full_scale"] = int((x >= 0.999).sum())
    if m["true_peak_dbfs"] is not None and m["true_peak_dbfs"] > -0.1 or m["samples_at_full_scale"] > 20:
        out.append(issue(float(np.argmax(x)) / 44100, "major", f"audio clips (true peak {m['true_peak_dbfs']} dBFS, "
                         f"{m['samples_at_full_scale']} samples at full scale)", "sfx cue"))
    return out, m


# ---------------------------------------------------------------- captions and pictures

def frame(path, t, size=None):
    vf = ["-vf", f"scale={size[0]}:{size[1]}"] if size else []
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "f.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, t):.3f}", "-i", str(path), *vf, "-frames:v", "1", str(f)], check=True)
        return Image.open(f).convert("RGB")


def luminance(rgb):
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c @ np.array([0.2126, 0.7152, 0.0722])


def contrast(l1, l2):
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def caption_layout(words, style, total):
    """Where each caption really draws: rendered with the caption renderer itself. -> list of dicts."""
    out = []
    for start, end, group in captions.timeline(words, style, total):
        ph = captions.Phrase(group, style)
        a = np.asarray(ph.draw(end - 0.02, start, end))[..., 3] if style != "editorial" else np.asarray(ph.draw((start + end) / 2 + 0.1, start, end))[..., 3]
        ys, xs = np.nonzero(a > 200)
        box = (int(xs.min()), int(ys.min()) + captions.BAND_TOP, int(xs.max()) + 1, int(ys.max()) + 1 + captions.BAND_TOP) if len(xs) else None
        rows = {}
        for it in ph.items: rows[round(it["cy"])] = rows.get(round(it["cy"]), 0) + 1
        out.append({"start": round(start, 3), "end": round(end, 3), "text": " ".join(i["text"] for i in ph.items),
                    "box": box, "words_per_line": max(rows.values()), "lines": len(rows)})
    return out


def caption_checks(pilot, style):
    p = pathlib.Path(pilot); wj = json.loads((p / "words.json").read_text(encoding="utf-8"))
    scenes = json.loads((p / "scenes.json").read_text(encoding="utf-8"))
    caps = caption_layout(wj["words"], style, wj["duration"])
    out, worst_c, clips = [], 99.0, p / "video_out" / "clips"
    other = {"bold": "pill", "pill": "bold", "editorial": "bold"}[style]
    restyle = {"op": "caption_style", "style": other}
    for c in caps:
        t, box = c["start"], c["box"]
        if not box: continue
        x0, y0, x1, y1 = box
        if y0 < SAFE_TOP or y1 > SAFE_BOTTOM or x0 < 40 or x1 > 1040:
            out.append(issue(t, "major", f"caption '{c['text']}' is outside the safe zone (y {y0}-{y1}, x {x0}-{x1})", "caption style", fix=restyle, check="safe_zone"))
        if c["words_per_line"] > 4:
            out.append(issue(t, "minor", f"{c['words_per_line']} words on one line: '{c['text']}'", "caption style", check="words_per_line"))
        shown = c["end"] - c["start"]; cps = len(c["text"]) / max(shown, 0.01)
        if shown < 0.3 or cps > 34:                                      # a synced caption cannot be slower than natural speech (about 25-30 characters/s)
            out.append(issue(t, "major", f"'{c['text']}' is on screen {shown:.2f}s ({cps:.0f} characters/s)", "caption style", check="on_screen_time"))
        elif shown < 0.5 or cps > 27:
            out.append(issue(t, "minor", f"'{c['text']}' is on screen {shown:.2f}s ({cps:.0f} characters/s)", "caption style", check="on_screen_time"))
        mid = (c["start"] + c["end"]) / 2
        s = next((s for s in scenes if s["start"] <= mid < s["end"]), scenes[-1])
        clip = clips / f"{s['id']}.mp4"
        if not clip.exists(): continue
        bg = frame(clip, mid - s["start"]).crop(box)
        L = luminance(bg); ratio = contrast(1.0, float(np.percentile(L, 90))); worst_c = min(worst_c, ratio)
        if ratio < 4.5:
            out.append(issue(t, "major" if ratio < 3 else "minor", f"caption '{c['text']}' contrast {ratio:.1f}:1 against its background",
                             f"scene params ({s['id']})" if ratio < 3 else "caption style", check="contrast"))
        g = np.asarray(bg.convert("L"), dtype=np.int16)
        busy = float(((np.abs(np.diff(g, axis=1))[:-1, :] > 40) | (np.abs(np.diff(g, axis=0))[:, :-1] > 40)).mean())
        if busy > 0.02:
            out.append(issue(t, "major" if busy > 0.05 else "minor",
                             f"scene artwork sits behind caption '{c['text']}' ({busy:.1%} of the box has hard edges)", f"scene params ({s['id']})", check="overlap"))
    return out, {"captions": len(caps), "lowest_contrast": None if worst_c == 99.0 else round(worst_c, 1),
                 "max_words_per_line": max(c["words_per_line"] for c in caps),
                 "shortest_on_screen_s": round(min(c["end"] - c["start"] for c in caps), 2),
                 "lowest_caption_px": max(c["box"][3] for c in caps if c["box"])}, caps


def frozen_checks(pilot):
    """Stretches where a scene's own picture does not move (captions excluded, they are added later)."""
    p = pathlib.Path(pilot); scenes = json.loads((p / "scenes.json").read_text(encoding="utf-8"))
    out, m = [], []
    for s in scenes:
        clip = p / "video_out" / "clips" / f"{s['id']}.mp4"
        if not clip.exists(): continue
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(clip), "-vf", "freezedetect=n=-60dB:d=2.0", "-f", "null", "-"], capture_output=True, text=True)
        starts = [float(v) for v in re.findall(r"freeze_start: ([\d.]+)", r.stderr)]
        ends = [float(v) for v in re.findall(r"freeze_end: ([\d.]+)", r.stderr)]
        for i, a in enumerate(starts):
            d = (ends[i] if i < len(ends) else s["duration"]) - a
            m.append({"scene": s["id"], "time": round(s["start"] + a, 2), "length": round(d, 2)})
            out.append(issue(s["start"] + a, "major" if d > 4 else "minor", f"{s['id']}: picture is static for {d:.1f}s (only captions move)",
                             f"scene params ({s['id']})", check="static"))
    return out, {"static_stretches": m}


def sfx_density(p, m):
    """Enough effects, and one at every scene change. Returns issues; fills m['sfx_density']."""
    from pipeline import sfx
    scenes = json.loads((p / "scenes.json").read_text(encoding="utf-8")); cues = json.loads((p / "sfx_cues.json").read_text(encoding="utf-8"))
    total = json.loads((p / "words.json").read_text(encoding="utf-8"))["duration"]
    times = []
    for c in cues:
        try: times.append(sfx.resolve(scenes, c["at"]) + c.get("dt", 0.0))
        except (KeyError, StopIteration, ValueError): pass
    per10 = len(times) / max(total, 1) * 10
    bare = [x for x in scenes[1:] if all(abs(t - x["start"]) > 0.6 for t in times)]
    m["sfx_density"] = {"cues": len(times), "per_10s": round(per10, 1), "scene_cuts_without_sound": [x["id"] for x in bare]}
    out = []
    if per10 < 3: out.append(issue(0, "minor", f"only {len(times)} sound effects ({per10:.1f} per 10 s); this kind of short wants about 3-5 per 10 s", "sfx cue", check="sfx_density"))
    for x in bare[:6]: out.append(issue(x["start"], "minor", f"no sound effect at the cut to scene {x['id']}", "sfx cue", check="sfx_density"))
    return out


def music_reuse(p, m, locked_music=False):
    """Same synthesised bed (style + seed) as another video in topics/? Viewers notice a repeated bed."""
    from pipeline import music
    mine = (json.loads((p / "video_out" / "audio" / "music.json").read_text(encoding="utf-8"))
            if (p / "video_out" / "audio" / "music.json").exists() else None)
    if not mine: return []
    key = (mine.get("style") or mine.get("mood"), mine.get("seed"))
    used, same = set(), []
    for f in sorted(p.parent.glob("*/video_out/audio/music.json")):
        if f.parent.parent.parent == p: continue
        try: o = json.loads(f.read_text(encoding="utf-8"))
        except ValueError: continue
        used.add(o.get("style") or o.get("mood"))
        if (o.get("style") or o.get("mood"), o.get("seed")) == key: same.append(f.parent.parent.parent.name)
    m["music_style"] = {"style": key[0], "seed": key[1], "same_as": same}
    if not same: return []
    free = [x for x in music.STYLES if x not in used and x != key[0]] or [x for x in music.STYLES if x != key[0]]
    return [issue(0, "major", f"the background music ({key[0]}, seed {key[1]}) is identical to the one in {', '.join(same)}: viewers will hear the same bed again", "music style",
                  fix={"op": "music_style", "style": free[0], "seed": (abs(hash(p.name)) % 900) + 2}, check="music_reuse")]


def mix_format(p, m, video=None):
    """Format and variety of the delivered audio: stereo, a normal sample rate, and effects that are not the same sound again and again."""
    out = []; aud = p / "video_out" / "audio"
    if video:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels,sample_rate", "-of", "json", str(video)], capture_output=True, text=True)
        try: st = json.loads(r.stdout)["streams"][0]; ch, sr = int(st["channels"]), int(st["sample_rate"])
        except (ValueError, KeyError, IndexError): ch = sr = None
        m["audio_format"] = {"channels": ch, "sample_rate": sr}
        if ch == 1: out.append(issue(0, "minor", "the audio is mono: headphones get no width or movement (the mix should be stereo)", "final mix (pipeline.mixprep / compose)", check="mix_format"))
        if sr and sr not in (44100, 48000): out.append(issue(0, "minor", f"audio sample rate is {sr} Hz (use 48000)", "final mix (compose aresample)", check="mix_format"))
    try: log = json.loads((aud / "sfx_log.json").read_text(encoding="utf-8"))["cues"]
    except (OSError, ValueError, KeyError): log = []
    seen = {}
    for c in log: key = (c["sound"], c.get("pitch_semitones", 0)); seen[key] = seen.get(key, 0) + 1
    worst = max(seen.items(), key=lambda kv: kv[1], default=(None, 0))
    m["sfx_variety"] = {"cues": len(log), "distinct_sounds_with_pitch": len(seen), "most_repeated": [worst[0][0], worst[1]] if worst[0] else None}
    if worst[1] >= 3: out.append(issue(0, "minor", f"the same effect '{worst[0][0]}' (same pitch) plays {worst[1]} times: vary the sound or pitch so it does not feel pasted on", "sfx cue sound / sfx.py variants", check="sfx_variety"))
    return out


def audio_checks(pilot, video=None):
    p = pathlib.Path(pilot); aud = p / "video_out" / "audio"; out, m = [], {}
    if (p / "sfx_cues.json").exists() and (aud / "sfx.wav").exists():
        found, m["sfx"] = sfx_check.check(p)
        for f in found:
            fix = None
            if f["cue"] is not None and "voice" in f["what"]:
                cues = json.loads((p / "sfx_cues.json").read_text(encoding="utf-8"))
                fix = {"op": "sfx_cue", "index": f["cue"], "set": {"weight": round(cues[f["cue"]].get("weight", 0.5) * 0.7, 3)}}
            out.append(issue(f["time"], f["severity"], f["what"], "sfx cue", fix=fix, check="sfx"))
        out += sfx_density(p, m)
        try:
            from pipeline import sfx as sfx_mod
            bad = sfx_mod.opening_problems(json.loads((p / "sfx_cues.json").read_text(encoding="utf-8")), json.loads((p / "scenes.json").read_text(encoding="utf-8")))
        except (OSError, ValueError): bad = []
        m["opening_sound"] = "ok" if not bad else bad
        for b in bad: out.append(issue(0, "minor", f"opening sound hook missing: {b}", "sfx cue (riser from 0 s into hit_sub at about 0.9 s)", check="opening_sound"))
    else:
        out.append(issue(0, "blocker", "no sound-effects track (every Short needs one)", "sfx cue", check="sfx"))
    music = aud / "bed.wav" if (aud / "bed.wav").exists() else aud / "music.wav"
    words = json.loads((p / "words.json").read_text(encoding="utf-8"))
    if music.exists() and (aud / "voice.wav").exists():
        lv = music_check.levels(words, aud / "voice.wav", music); m["music"] = {"file": music.name, **{k: None if v is None else round(v, 1) for k, v in lv.items()}}
        r = lv["voice_over_music_db"]
        if r < 12: out.append(issue(0, "major", f"music is only {r:.1f} dB under the voice (need 12 or more)", "music plan arc", check="music"))
        elif r > 24: out.append(issue(0, "minor", f"music is {r:.1f} dB under the voice: it may be close to inaudible", "music plan arc", check="music"))
        if lv["gap_dbfs"] is not None and lv["gap_dbfs"] <= -50:
            out.append(issue(0, "minor", f"music inaudible in the gaps ({lv['gap_dbfs']:.0f} dBFS)", "music plan arc", check="music"))
    else:
        out.append(issue(0, "blocker", "no music track (every Short needs one)", "music plan arc", check="music"))
    if (aud / "music_plan.json").exists() and music.name == "music.wav":
        m["music_cue_check"] = "pass" if music_check.check(p) else "fail"
        if m["music_cue_check"] == "fail": out.append(issue(0, "major", "music_check failed (run it for details)", "music plan arc", check="music"))
    else:
        m["music_cue_check"] = "n/a: approved bed path, no cue plan to check"
    out += music_reuse(p, m)
    out += mix_format(p, m, video)
    return out, m


def key_times(pilot, caps, total):
    """[(time, label)]: scene cuts, reveals (sync marks), caption changes; entries within 0.25 s are merged."""
    scenes = json.loads((pathlib.Path(pilot) / "scenes.json").read_text(encoding="utf-8"))
    raw = [(s["start"] + 0.08, 0, f"cut {s['id']}") for s in scenes]
    raw += [(s["start"] + t + 0.15, 1, f"{s['id']}.{k}") for s in scenes for k, t in s["params"].get("marks", {}).items()]
    raw += [(c["start"] + 0.3, 2, "caption") for c in caps]
    out = []
    for t, rank, label in sorted(raw, key=lambda r: (r[1], r[0])):
        t = min(max(t, 0.0), total - 0.05)
        if all(abs(t - u) > 0.25 for u, _ in out): out.append((t, label))
    return sorted(out)


def sheets(items, cell, cols, rows, out_dir, prefix):
    """items: [(PIL image, label)] -> labelled contact sheets. Returns file names."""
    out_dir = pathlib.Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    try: font = ImageFont.truetype(str(captions.FONTS / "BricolageGrotesque.ttf"), 20)
    except OSError: font = ImageFont.load_default()
    names, per = [], cols * rows
    for n in range(0, len(items), per):
        page = items[n:n + per]
        sheet = Image.new("RGB", (cols * (cell[0] + 6), ((len(page) - 1) // cols + 1) * (cell[1] + 30)), (60, 60, 60))
        d = ImageDraw.Draw(sheet)
        for i, (im, label) in enumerate(page):
            x, y = (i % cols) * (cell[0] + 6), (i // cols) * (cell[1] + 30)
            d.text((x + 4, y + 2), label, font=font, fill=(255, 255, 255)); sheet.paste(im.resize(cell), (x, y + 30))
        f = out_dir / f"{prefix}_{n // per + 1:02d}.jpg"; sheet.save(f, quality=88); names.append(f.name)
    return names


def extract_frames(pilot, video, caps, total, rdir):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "fps=2,scale=270:480", f"{d}/%04d.png"], check=True)
        two = [(Image.open(f).convert("RGB"), f"{i / 2:.1f}s") for i, f in enumerate(sorted(pathlib.Path(d).glob("*.png")))]
    a = sheets(two, (270, 480), 6, 4, rdir / "sheets", "2fps")
    keys = [(frame(video, t, (360, 640)), f"{t:.1f}s {label}") for t, label in key_times(pilot, caps, total)]
    b = sheets(keys, (360, 640), 5, 3, rdir / "keys", "key")
    return [f"sheets/{n}" for n in a] + [f"keys/{n}" for n in b]


# ---------------------------------------------------------------- the round

def score_of(judged, issues):
    """rubric mean minus penalties for measured issues; None until someone has looked at the frames."""
    if not judged: return None
    keys = list(RUBRIC) + [k for k in EXTRA if k in judged["scores"]]
    base = sum(judged["scores"][k] for k in keys) / len(keys)
    return max(0, round(base - sum(PENALTY[i["severity"]] for i in issues if i["source"] == "measured")))


def round_dir(pilot, n):
    return pathlib.Path(pilot) / "video_out" / "review" / f"round_{n}"


def measure(pilot, video, n, style="bold", settings=None):
    p = pathlib.Path(pilot); rdir = round_dir(p, n); rdir.mkdir(parents=True, exist_ok=True)
    progress.to_file(p / "video_out" / "progress.log"); say(f"=== review round {n}: measuring {video} ===")
    kept = rdir / "final.mp4"
    if pathlib.Path(video).resolve() != kept.resolve(): shutil.copyfile(video, kept)
    for f in ("scenes.json", "sfx_cues.json", "script.json"):            # snapshot, so rounds can be compared
        if (p / f).exists(): shutil.copyfile(p / f, rdir / f)
    total = json.loads((p / "words.json").read_text(encoding="utf-8"))["duration"]
    issues, metrics = [], {}
    say(f"[1/6] technical QA (resolution, length, volume) of {kept.name}")
    tech = qa.technical(kept)
    metrics["qa_technical"] = tech or "pass"
    issues += [issue(0, "blocker", t, "code", check="qa") for t in tech]
    for k, (name, label, fn) in enumerate((("speech", "speech: transcript vs script, pace, pauses, clipping", lambda: speech_checks(p, kept)),
                                          ("audio", "sound: effects vs cue sheet and voice, music level", lambda: audio_checks(p, kept)),
                                          ("picture", "picture: static stretches in each scene", lambda: frozen_checks(p))), 2):
        say(f"[{k}/6] {label}")
        found, metrics[name] = fn(); issues += found
        say(f"      -> {len(found)} issue(s)")
    say("[5/6] captions: safe zone, contrast, words per line, on-screen time, overlap with artwork")
    found, metrics["captions"], caps = caption_checks(p, style); issues += found
    say(f"      -> {len(found)} issue(s)")
    say("[6/6] extracting contact sheets (2 frames/s) and key frames")
    images = extract_frames(p, kept, caps, total, rdir)
    data = {"round": n, "video": kept.name, "video_sha": sha(kept), "settings": settings or {"caption_style": style},
            "metrics": metrics, "frames_to_review": images, "measured_issues": issues}
    (rdir / "measured.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    write_review(rdir, data, None)
    say(f"round {n} measured: {len(issues)} measured issue(s), {len(images)} image sheet(s) to read in {rdir}")
    return data


def load_judged(rdir, video_sha):
    """Frame scores written by the reviewer. Rejected if they were written for a different video."""
    f = rdir / "judged.json"
    if not f.exists(): return None
    j = json.loads(f.read_text(encoding="utf-8"))
    if j.get("video_sha") != video_sha: raise SystemExit(f"{f} was written for another video (video_sha {j.get('video_sha')} != {video_sha})")
    missing = [k for k in RUBRIC if k not in j.get("scores", {})]
    if missing: raise SystemExit(f"{f}: missing rubric scores {missing}")
    for i in j.get("issues", []):
        i["source"] = "judged"
        for k in ("time", "severity", "what", "knob"):
            if k not in i: raise SystemExit(f"{f}: issue without {k!r}: {i}")
        if i["severity"] not in SEVERITY: raise SystemExit(f"{f}: bad severity {i['severity']!r}")
        i.setdefault("fix", None)
    return j


def write_review(rdir, data, judged):
    issues = data["measured_issues"] + (judged.get("issues", []) if judged else [])
    issues = sorted(issues, key=lambda i: (SEVERITY.index(i["severity"]), i["time"]))
    review = {"round": data["round"], "video": data["video"], "video_sha": data["video_sha"], "settings": data["settings"],
              "status": "scored" if judged else "awaiting frame review", "score": score_of(judged, issues),
              "rubric": judged["scores"] if judged else None, "issues": issues,
              "counts": {s: sum(i["severity"] == s for i in issues) for s in SEVERITY},
              "metrics": data["metrics"], "human_gate": HUMAN_GATE, "not_verified": NOT_VERIFIED}
    (rdir / "review.json").write_text(json.dumps(review, indent=1), encoding="utf-8")
    return review


def merge(pilot, n):
    rdir = round_dir(pilot, n)
    data = json.loads((rdir / "measured.json").read_text(encoding="utf-8"))
    return write_review(rdir, data, load_judged(rdir, data["video_sha"]))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); ap.add_argument("--video"); ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--caption-style", default="bold", choices=["bold", "pill", "editorial"]); ap.add_argument("--merge", type=int)
    a = ap.parse_args()
    if a.merge:
        r = merge(a.pilot, a.merge); print(json.dumps({k: r[k] for k in ("status", "score", "counts")})); return
    if not a.video: ap.error("--video or --merge is required")
    d = measure(a.pilot, a.video, a.round, a.caption_style)
    for i in d["measured_issues"]: print(f"[{i['severity']:7}] {i['time']:6.2f}s {i['what']}  -> {i['knob']}")
    print(f"\nframes to read ({round_dir(a.pilot, a.round)}):", ", ".join(d["frames_to_review"]))
    print(f"video_sha {d['video_sha']}: write judged.json, then --merge {a.round}")

if __name__ == "__main__":
    main()
