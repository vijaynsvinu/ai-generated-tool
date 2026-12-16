"""Offline voiceover + word timestamps for a script.json.

    python -m pipeline.voice pilots/paper42/script.json [--speaker 0] [--out pilots/paper42]

Piper (GPL-3 engine, CC BY 4.0 libritts_r voice) renders each beat separately, so beat boundaries are exact.
faster-whisper (MIT) then times the words of each beat (Piper gives no word timings for this voice).
Writes words.json next to the script and voice.wav into <out>/video_out/audio/ (gitignored: audio is never committed).
"""
import argparse, json, re, wave
from pathlib import Path
import numpy as np

MODEL_DIR = Path(__file__).resolve().parents[1] / "models" / "piper"
VOICE = "en_US-libritts_r-medium"
SILENCE_RMS = 0.03   # speech sits around 0.15+; Piper's noise floor is ~0.01, so 0.01 treated hiss as speech
MAX_SCALE = 1.4      # never slow the phonemes past this: a slow Piper voice sounds draggy; pauses carry the rest of the pace
# Narration profiles. Only pace, pauses and rhythm change; the speaker (timbre) is chosen separately (--speaker / --audition).
# The first video (paper42) used "legacy" and is pinned to it by its approved.json.
PROFILES = {
    "calm":      dict(length_scale=1.30, gap=0.60, sentence=0.50, noise_w=0.80, clause=0.36, target_wpm=145, tail=1.8),
    "curious":   dict(length_scale=1.25, gap=0.50, sentence=0.42, noise_w=0.90, clause=0.30, target_wpm=155, tail=1.6),
    "energetic": dict(length_scale=1.15, gap=0.40, sentence=0.32, noise_w=1.00, clause=0.22, target_wpm=165, tail=1.4),
    "serious":   dict(length_scale=1.35, gap=0.65, sentence=0.55, noise_w=0.70, clause=0.42, target_wpm=140, tail=1.8),
    "legacy":    dict(length_scale=1.20, gap=0.30, sentence=0.25, noise_w=0.90, clause=0.0, target_wpm=None, tail=0.0),
}
DEFAULT_TONE = "curious"
# Per-beat emotion (script.json beat "emotion"). libritts_r has no emotion control, so emotion is made from what Piper does expose:
# pace (pace < 1 = slower, more weight), noise (variation in intonation: higher = livelier, lower = flatter/graver), noise_w (rhythm
# variation) and a breath before the beat. Honest limit: this is a change of delivery, not acting; a human has to listen.
EMOTIONS = {
    "neutral": dict(pace=1.00, noise=0.667, noise_w=None, pause=0.00),
    "hook":    dict(pace=1.05, noise=0.85,  noise_w=1.00, pause=0.00),   # fast, lively opening line
    "awe":     dict(pace=0.90, noise=0.80,  noise_w=0.95, pause=0.30),   # slower with a breath before the big reveal
    "wonder":  dict(pace=0.95, noise=0.85,  noise_w=1.00, pause=0.20),
    "excited": dict(pace=1.08, noise=0.95,  noise_w=1.05, pause=0.05),
    "urgent":  dict(pace=1.10, noise=0.80,  noise_w=0.95, pause=0.00),
    "warm":    dict(pace=0.97, noise=0.70,  noise_w=0.85, pause=0.10),
    "serious": dict(pace=0.92, noise=0.50,  noise_w=0.70, pause=0.15),   # flatter and graver
    "playful": dict(pace=1.04, noise=0.95,  noise_w=1.05, pause=0.05),
    "hush":    dict(pace=0.85, noise=0.50,  noise_w=0.80, pause=0.35),   # slow, low variation: the quiet line before the payoff
}
AUDITION_SPEAKERS = (0, 130, 310, 520, 780)
AUDITION_TEXT = "A light year is the distance light travels in one year. That is nearly ten trillion kilometres, and it is still only a small step across space."


def synth_beat(voice, text, speaker, length_scale, noise_w, sentence, noise=None):
    import io
    from piper_tts.config import SynthesisConfig
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        voice.synthesize_wav(text.replace("-", " "), w, SynthesisConfig(speaker_id=speaker, length_scale=length_scale,
                                                      noise_w_scale=noise_w, sentence_silence=sentence, noise_scale=noise))
    buf.seek(0)
    with wave.open(buf, "rb") as r:
        sr = r.getframerate()
        pcm = np.frombuffer(r.readframes(r.getnframes()), dtype=np.int16)
    return sr, pcm


def clauses(text, min_words=3):
    """Split a beat at commas, semicolons and colons so each clause can be followed by a breath. Tiny clauses stay joined to their neighbour."""
    parts = re.split(r"(?<=[,;:])\s+", text.strip()); out = []
    for p in parts:
        if out and (len(p.split()) < min_words or len(out[-1].split()) < min_words): out[-1] += " " + p
        else: out.append(p)
    return out


def synth_text(voice, text, speaker, scale, prof, emo=None):
    """One beat as speech: clauses synthesised separately and joined with a short breath (prof['clause'] seconds)."""
    pieces = clauses(text) if prof["clause"] else [text]; sr, chunks = None, []
    for i, piece in enumerate(pieces):
        e = emo or EMOTIONS["neutral"]
        sr, pcm = synth_beat(voice, piece, speaker, scale, e["noise_w"] or prof["noise_w"], prof["sentence"], e["noise"])
        if i: chunks.append(np.zeros(int(prof["clause"] * sr), dtype=np.int16))
        chunks.append(tidy(pcm, sr, max(0.3, prof["sentence"] + 0.08)) if prof["clause"] else pcm)
    return sr, np.concatenate(chunks)


def tidy(pcm, sr, max_pause=0.3):
    """Trim Piper's leading/trailing silence and shorten over-long internal pauses (longer than max_pause)."""
    f = 0.01                                   # 10 ms frames
    n = int(sr * f)
    frames = pcm[: len(pcm) // n * n].reshape(-1, n).astype(np.float32) / 32768.0
    loud = np.sqrt((frames ** 2).mean(axis=1)) > SILENCE_RMS
    if not loud.any():
        return pcm
    first, last = np.argmax(loud), len(loud) - 1 - np.argmax(loud[::-1])
    keep_pad = 4                               # 40 ms of room at each edge
    lo, hi = max(0, first - keep_pad), min(len(loud), last + 1 + keep_pad + 4)
    out, i, max_frames = [], lo, int(max_pause / f)
    while i < hi:
        if loud[i]:
            out.append(frames[i]); i += 1; continue
        j = i
        while j < hi and not loud[j]: j += 1
        run = frames[i:j]
        if len(run) > max_frames:              # keep the head and tail of the pause so it still fades naturally
            h = max_frames // 2
            run = np.concatenate([run[:h], run[-(max_frames - h):]])
        out.extend(run); i = j
    return (np.concatenate(out).reshape(-1) * 32768.0).astype(np.int16)


def resample_16k(pcm, sr):
    import subprocess
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", str(sr), "-ac", "1", "-i", "-",
                        "-f", "f32le", "-ar", "16000", "-ac", "1", "-"], input=pcm.tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32)


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def align_words(text, heard, dur):
    """Give each SCRIPT word a start/end. Whisper's own transcript is only used for timing: its words are
    matched to the script's (digits/split words are merged), unmatched script words get interpolated times."""
    import difflib
    script = text.replace("-", " ").split()
    s_n = [norm(x) for x in script]
    # collapse Whisper words into one string per script-word-sized unit is unreliable; match on normalized tokens
    h_n = [norm(h[0].replace("-", " ")) for h in heard]
    sm = difflib.SequenceMatcher(a=s_n, b=h_n, autojunk=False)
    start = [None] * len(script); end = [None] * len(script)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            start[blk.a + k], end[blk.a + k] = heard[blk.b + k][1], heard[blk.b + k][2]
    ok = [x is not None for x in start]
    # interpolate gaps between known anchors (or between 0/dur and the nearest anchor)
    i = 0
    while i < len(script):
        if ok[i]: i += 1; continue
        j = i
        while j < len(script) and not ok[j]: j += 1
        lo = end[i - 1] if i > 0 else 0.0
        hi = start[j] if j < len(script) else dur
        step = max(hi - lo, 0) / (j - i)
        for k in range(i, j):
            start[k], end[k] = lo + (k - i) * step, lo + (k - i + 1) * step
        i = j
    return [(script[k], start[k], min(end[k], dur)) for k in range(len(script))], ok


def locked(script_path):
    f = Path(script_path).parent / "approved.json"
    try: return "voice" in json.loads(f.read_text(encoding="utf-8")).get("locked", [])
    except (OSError, ValueError): return False


def synth_all(voice, beats, speaker, prof, scale, fit=None):
    """-> [(sr, pcm)], every beat synthesised and tidied. With fit (a words-per-minute target) each beat is re-synthesised up to twice
    so that short or number-heavy beats do not race ahead of the rest: an even pace is what sounds smooth."""
    out = []
    for b in beats:
        n = len(b["text"].replace("-", " ").split()); sc = scale
        emo = EMOTIONS[b.get("emotion") or "neutral"]; sp = b.get("speaker", speaker)    # a beat may change speaker only for a quoted voice
        goal = fit * emo["pace"] if fit else None
        for attempt in range(3):
            sr, pcm = synth_text(voice, b["text"], sp, sc, prof, emo)
            pcm = tidy(pcm, sr, max(0.3, prof["sentence"] + 0.08))
            if not goal or attempt == 2: break
            beat_wpm = n / (len(pcm) / sr) * 60
            if goal * 0.9 <= beat_wpm <= goal * 1.1: break
            sc = round(min(MAX_SCALE, max(1.05, sc * beat_wpm / goal)), 3)       # slower when too fast, faster when too slow
        out.append((sr, pcm))
    return out


def gap_before(beats, i, gap):
    """Silence before beat i: the profile's gap plus the breath its emotion asks for (awe, hush: a pause before the reveal)."""
    return gap + EMOTIONS[beats[i].get("emotion") or "neutral"]["pause"]


def wpm_of(parts, beats, gap):
    words = sum(len(b["text"].replace("-", " ").split()) for b in beats)
    secs = sum(len(p) / sr for sr, p in parts) + sum(gap_before(beats, i, gap) for i in range(1, len(parts)))
    return words / secs * 60


def audition(a):
    """One short sample per speaker id, so the voice is chosen by ear once and then stored. Nobody can judge a voice from code."""
    from piper_tts import PiperVoice
    prof = PROFILES[DEFAULT_TONE]; voice = PiperVoice.load(str(MODEL_DIR / f"{VOICE}.onnx"))
    out = Path(a.audition); out.mkdir(parents=True, exist_ok=True)
    for sp in AUDITION_SPEAKERS:
        sr, pcm = synth_beat(voice, AUDITION_TEXT, sp, prof["length_scale"], prof["noise_w"], prof["sentence"])
        with wave.open(str(out / f"speaker_{sp}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(tidy(pcm, sr).tobytes())
        print(f"  wrote {out / f'speaker_{sp}.wav'}")
    # the same line in every emotion, in the first speaker: hear what "awe" or "hush" actually changes
    sp0 = a.speaker if a.speaker is not None else 0
    for name, e in EMOTIONS.items():
        sr, pcm = synth_beat(voice, AUDITION_TEXT, sp0, prof["length_scale"] / e["pace"], e["noise_w"] or prof["noise_w"], prof["sentence"], e["noise"])
        with wave.open(str(out / f"emotion_{name}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(tidy(pcm, sr).tobytes())
    print(f"  wrote {len(EMOTIONS)} emotion samples (emotion_<name>.wav) for speaker {sp0}")
    print(f"\nListen, then pick one:  python -m pipeline.voice <script.json> --speaker N   (or save it for all new videos: put {{\"speaker\": N}} in .studio/prefs.json)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script", nargs="?")
    ap.add_argument("--speaker", type=int, default=None, help="voice id (default: script.json voice.speaker, then .studio/prefs.json, then 0)")
    ap.add_argument("--tone", default=None, choices=sorted(PROFILES), help="pace/pause profile (default: script.json voice.tone, else curious)")
    ap.add_argument("--out", default=None, help="folder for words.json (default: script's folder)")
    ap.add_argument("--audio-out", default=None, help="folder for voice.wav (default: <out>/video_out/audio, which is gitignored)")
    ap.add_argument("--length-scale", type=float, default=None, help="fixed phoneme speed (1.0 fast ... 1.5 slow). Default: chosen so the narration lands near the tone's target pace")
    ap.add_argument("--target-wpm", type=float, default=None); ap.add_argument("--whisper", default="base.en")
    ap.add_argument("--audition", metavar="DIR", help="write a short sample for several speakers into DIR and stop")
    ap.add_argument("--force", action="store_true", help="re-synthesise even if approved.json locks the voice")
    a = ap.parse_args()
    if a.audition: return audition(a)
    if not a.script: ap.error("script.json is required")

    from piper_tts import PiperVoice
    from faster_whisper import WhisperModel
    script = json.loads(Path(a.script).read_text(encoding="utf-8"))
    out = Path(a.out or Path(a.script).parent)
    if locked(a.script) and (out / "words.json").exists() and not a.force:
        print("voice is locked by approved.json: not re-synthesising (use --force to override)"); return
    sv = script.get("voice") or {}
    tone = a.tone or sv.get("tone") or DEFAULT_TONE
    prefs = {}
    try: prefs = json.loads((Path(__file__).resolve().parents[1] / ".studio" / "prefs.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): pass
    speaker = a.speaker if a.speaker is not None else sv.get("speaker", prefs.get("speaker", 0))
    prof = dict(PROFILES[tone]); target = a.target_wpm or prof["target_wpm"]
    voice = PiperVoice.load(str(MODEL_DIR / f"{VOICE}.onnx"))
    asr = WhisperModel(a.whisper, device="cpu", compute_type="int8")

    scale = a.length_scale or prof["length_scale"]
    parts = synth_all(voice, script["beats"], speaker, prof, scale, fit=None if (a.length_scale or not target) else target)
    wpm = wpm_of(parts, script["beats"], prof["gap"])
    print(f"voice: tone={tone} speaker={speaker} base length_scale={scale} (each beat fitted to about {target or 'n/a'} wpm), overall pace about {wpm:.0f} wpm, {prof['gap']:.2f}s between beats, {prof['tail']:.1f}s of silence after the last word")

    chunks, words, beats, t0 = [], [], [], 0.0
    for bi, (b, (sr, pcm)) in enumerate(zip(script["beats"], parts)):
        dur = len(pcm) / sr
        if bi:
            gap_s = gap_before(script["beats"], bi, prof["gap"]); chunks.append(np.zeros(int(gap_s * sr), dtype=np.int16)); t0 += gap_s
        # Whisper needs 16 kHz mono float32. A raw array is assumed to already be 16 kHz, so feeding Piper's
        # 22.05 kHz audio directly would stretch every timestamp by 1.378x. Resample with ffmpeg.
        wav16 = resample_16k(pcm, sr)
        lead = np.zeros(int(0.4 * 16000), dtype=np.float32)   # Whisper drops words that start right at 0 s; timings shifted back below
        wav16 = np.concatenate([lead, wav16, lead])
        segs, _ = asr.transcribe(wav16, language="en", word_timestamps=True, beam_size=5,
                                 initial_prompt=b["text"])   # prompt biases Whisper to the script's spelling
        heard = [(w.word.strip(), max(0.0, float(w.start) - 0.4), max(0.0, float(w.end) - 0.4)) for s in segs for w in s.words]
        beat_words, ok = align_words(b["text"], heard, dur)
        beat_words = [{"beat": b["id"], "word": w, "start": round(t0 + st, 3), "end": round(t0 + en, 3), "matched": m}
                      for (w, st, en), m in zip(beat_words, ok)]
        if not all(ok):
            miss = [x["word"] for x in beat_words if not x["matched"]]
            print(f"  note: {b['id']}: {len(miss)} word(s) had no match in Whisper's transcript, timing interpolated: {miss}")
        words += beat_words
        beats.append({"id": b["id"], "start": round(t0, 3), "end": round(t0 + dur, 3), "emotion": b.get("emotion") or "neutral"})
        chunks.append(pcm)
        t0 += dur

    speech_end = t0
    audio = np.concatenate(chunks + [np.zeros(int(prof["tail"] * sr), dtype=np.int16)])   # the closing silence: the video must not end on the last word
    out.mkdir(parents=True, exist_ok=True)
    audio_dir = Path(a.audio_out) if a.audio_out else out / "video_out" / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    with wave.open(str(audio_dir / "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(audio.tobytes())
    total = len(audio) / sr
    (out / "words.json").write_text(json.dumps({"voice": VOICE, "speaker": speaker, "tone": tone, "length_scale": scale, "fitted_to_wpm": target, "pace_wpm": round(wpm),
                                               "sample_rate": sr, "speech_end": round(speech_end, 3), "tail": prof["tail"],
                                               "duration": round(total, 3), "beats": beats, "words": words}, indent=1), encoding="utf-8")
    print(f"wrote {audio_dir/'voice.wav'} ({total:.1f}s, speech ends at {speech_end:.1f}s) and words.json ({len(words)} words, {len(beats)} beats)")


if __name__ == "__main__":
    main()
