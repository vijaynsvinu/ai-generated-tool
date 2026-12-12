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
GAP = 0.3            # seconds of silence between beats (after trimming Piper's own edge silence)
LENGTH_SCALE = 1.2   # >1 = slower. Piper's default (1.0) sounded rushed for narration
SENTENCE_SILENCE = 0.25  # pause between sentences inside a beat
SILENCE_RMS = 0.03   # speech sits around 0.15+; Piper's noise floor is ~0.01, so 0.01 treated hiss as speech
MAX_PAUSE = 0.3      # any silence inside a beat longer than this is shortened (removes the 'laggy' dead air)
NOISE_W = 0.9        # a little more rhythm variation = less robotic


def synth_beat(voice, text, speaker, length_scale=LENGTH_SCALE):
    import io
    from piper_tts.config import SynthesisConfig
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        voice.synthesize_wav(text.replace("-", " "), w, SynthesisConfig(speaker_id=speaker, length_scale=length_scale,
                                                      noise_w_scale=NOISE_W, sentence_silence=SENTENCE_SILENCE))
    buf.seek(0)
    with wave.open(buf, "rb") as r:
        sr = r.getframerate()
        pcm = np.frombuffer(r.readframes(r.getnframes()), dtype=np.int16)
    return sr, pcm


def tidy(pcm, sr):
    """Trim Piper's leading/trailing silence and shorten over-long internal pauses."""
    f = 0.01                                   # 10 ms frames
    n = int(sr * f)
    frames = pcm[: len(pcm) // n * n].reshape(-1, n).astype(np.float32) / 32768.0
    loud = np.sqrt((frames ** 2).mean(axis=1)) > SILENCE_RMS
    if not loud.any():
        return pcm
    first, last = np.argmax(loud), len(loud) - 1 - np.argmax(loud[::-1])
    keep_pad = 4                               # 40 ms of room at each edge
    lo, hi = max(0, first - keep_pad), min(len(loud), last + 1 + keep_pad + 4)
    out, i, max_frames = [], lo, int(MAX_PAUSE / f)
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--speaker", type=int, default=0)
    ap.add_argument("--out", default=None, help="folder for words.json (default: script's folder)")
    ap.add_argument("--audio-out", default=None, help="folder for voice.wav (default: <out>/video_out/audio, which is gitignored)")
    ap.add_argument("--length-scale", type=float, default=LENGTH_SCALE, help="speaking pace: 1.0 fast, 1.2 default, 1.3 slow")
    ap.add_argument("--whisper", default="base.en")
    a = ap.parse_args()

    from piper_tts import PiperVoice
    from faster_whisper import WhisperModel
    script = json.loads(Path(a.script).read_text(encoding="utf-8"))
    out = Path(a.out or Path(a.script).parent)
    voice = PiperVoice.load(str(MODEL_DIR / f"{VOICE}.onnx"))
    asr = WhisperModel(a.whisper, device="cpu", compute_type="int8")

    chunks, words, beats, t0 = [], [], [], 0.0
    for b in script["beats"]:
        sr, pcm = synth_beat(voice, b["text"], a.speaker, a.length_scale)
        pcm = tidy(pcm, sr)
        dur = len(pcm) / sr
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
        beats.append({"id": b["id"], "start": round(t0, 3), "end": round(t0 + dur, 3)})
        chunks.append(pcm)
        gap = np.zeros(int(GAP * sr), dtype=np.int16)
        chunks.append(gap)
        t0 += dur + GAP

    audio = np.concatenate(chunks[:-1])  # no trailing silence
    out.mkdir(parents=True, exist_ok=True)
    audio_dir = Path(a.audio_out) if a.audio_out else out / "video_out" / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    with wave.open(str(audio_dir / "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(audio.tobytes())
    total = len(audio) / sr
    (out / "words.json").write_text(json.dumps({"voice": VOICE, "speaker": a.speaker, "length_scale": a.length_scale, "sample_rate": sr,
                                               "duration": round(total, 3), "beats": beats, "words": words}, indent=1), encoding="utf-8")
    print(f"wrote {audio_dir/'voice.wav'} ({total:.1f}s) and words.json ({len(words)} words, {len(beats)} beats)")


if __name__ == "__main__":
    main()
