"""Listening kit: what a person must hear before a Short ships, with the exact times to jump to. Claude cannot hear; this makes the
human check short and specific.

    python -m pipeline.listening pilots/<topic> [--video FILE]      # writes video_out/final/listening.md

Two passes are always asked for: headphones (stereo, panning, the tails, the breath before the reveal) and a phone speaker
(is the music still there, can every word be understood, is anything thin or harsh)."""
import argparse, json
from pathlib import Path


def rj(p):
    try: return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError): return {}


def moments(pilot):
    pilot = Path(pilot); aud = pilot / "video_out" / "audio"; log = rj(aud / "sfx_log.json").get("cues", []); w = rj(pilot / "words.json")
    out = [("0:00", "opening: is there a rising sweep into a hit in the first second, and does it match the first picture?")]
    big = [c for c in log if any(k in c["sound"] for k in ("hit_big", "cut_hit", "impact"))]
    if big: c = max(big, key=lambda c: c.get("weight", 0)); out.append((fmt(c["t"] - 1.2), f"the biggest hit ({c['why'] or 'reveal'}, at {fmt(c['t'])}): does the music breathe out before it and does the hit land?"))
    ws = w.get("words", [])
    gaps = [(b["start"] - a["end"], a["end"]) for a, b in zip(ws, ws[1:]) if b["start"] - a["end"] > 0.45]
    if gaps: g, t = max(gaps); out.append((fmt(t - 0.5), f"the longest pause in the narration ({g:.1f}s): is the music alone there and pleasant?"))
    pan = [c for c in log if c.get("pan") == "sweep"]
    if pan: out.append((fmt(pan[0]["t"] - 0.3), "first whoosh: does it move across the ears, and is it smooth (not a click or a jump)?"))
    if w.get("speech_end") is not None: out.append((fmt(w["speech_end"] - 3), f"the ending (last word at {fmt(w['speech_end'])}): does the music resolve and the video end only after the explanation?"))
    return out


def fmt(t): t = max(0.0, t); return f"{int(t // 60)}:{t % 60:04.1f}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); ap.add_argument("--video"); a = ap.parse_args(); p = Path(a.pilot)
    mus = rj(p / "video_out" / "audio" / "music.json"); sc = rj(p / "script.json")
    lines = [f"# Listening check: {sc.get('title', p.name)}", "", f"Video: {a.video or 'video_out/final/*.mp4'}", f"Music: {sc.get('music', {}).get('style') or mus.get('style') or mus.get('mood')} | narrator: {sc.get('voice', {}).get('name') or sc.get('voice', {}).get('speaker')}", "",
             "Listen twice: **1) headphones**, **2) phone speaker**. Jump to these times:", ""]
    lines += [f"- **{t}**  {q}" for t, q in moments(p)]
    lines += ["", "Answer in a sentence each: can every word be understood on the phone speaker? is any effect annoying or repeated? does the music fit the topic? which one thing would you change?",
              "If a music style sounds bad, add it to `docs/music_blocklist.json` (\"styles\": [...]): the pipeline will never pick it again."]
    out = p / "video_out" / "final" / "listening.md"; out.parent.mkdir(parents=True, exist_ok=True); out.write_text("\n".join(lines) + "\n", encoding="utf-8"); print(out)


if __name__ == "__main__":
    main()
