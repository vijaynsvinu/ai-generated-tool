"""Learn what works on OUR channel: log the creative choices of every video, add its YouTube Studio numbers later, compare.

    python -m pipeline.abtest log pilots/<topic> [--video-id ID]      # features of the video (runs automatically after the publish kit)
    python -m pipeline.abtest stats <topic> --views N --retention PCT [--swipe-away PCT] [--likes N] [--subs N]   # numbers from Studio (Analytics > Content > the video)
    python -m pipeline.abtest report                                    # what differs between the better and worse videos

Studio shows "Viewed vs swiped away" and "Average percentage viewed" per Short: those are the numbers to enter.
The report refuses to draw conclusions from fewer than 6 videos with numbers, and it never claims cause: it only shows how
videos that used a choice performed on average. Treat it as a hint to try the next experiment, not as proof."""
import argparse, json, statistics, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "docs" / "ab_log.json"
MIN_VIDEOS = 6


def load():
    try: return json.loads(LOG.read_text(encoding="utf-8"))
    except (OSError, ValueError): return {}


def save(d):
    LOG.parent.mkdir(exist_ok=True); LOG.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")


def rj(p):
    try: return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError): return {}


def features(pilot):
    pilot = Path(pilot); s, w, sc, m = rj(pilot / "script.json"), rj(pilot / "words.json"), rj(pilot / "scenes.json"), rj(pilot / "metadata.json")
    beats = s.get("beats") or []; first = (beats[0]["text"] if beats else "")
    scenes = sc if isinstance(sc, list) else []
    three_d = any("3d" in json.dumps(x.get("enhanced", {})).lower() for x in scenes)
    music = (s.get("music") or {}).get("style")
    if not music:
        for f in (pilot / "video_out").rglob("music.json"): music = rj(f).get("style"); break
    return {
        "title": m.get("title") or s.get("title"),
        "length_s": round(w.get("duration", 0), 1),
        "words": len(" ".join(b["text"] for b in beats).split()),
        "hook_emotion": (beats[0].get("emotion") if beats else None) or "neutral",
        "hook_type": "question" if first.strip().endswith("?") else "number" if any(c.isdigit() for c in first) else "statement",
        "emotions_used": sorted({b.get("emotion") or "neutral" for b in beats}),
        "voice_tone": w.get("tone"), "voice_speaker": w.get("speaker"), "pace_wpm": w.get("pace_wpm"),
        "music_style": music, "scenes": len(scenes), "has_3d": three_d,
        "idea_kind": rj(pilot / "idea.json").get("kind", "trending"), "runtime_planned_s": (s.get("runtime") or {}).get("seconds"),
        "thumbnail_big": (m.get("thumbnail") or {}).get("big"),
    }


CHOICES = ("idea_kind", "hook_emotion", "hook_type", "voice_tone", "voice_speaker", "music_style", "has_3d")


def cmd_log(a):
    d = load(); name = Path(a.pilot).name; e = d.get(name, {}); e["features"] = features(a.pilot)
    if a.video_id: e["video_id"] = a.video_id
    d[name] = e; save(d); print(f"logged {name}: " + ", ".join(f"{k}={e['features'][k]}" for k in CHOICES))


def cmd_stats(a):
    d = load(); name = Path(a.topic).name
    if name not in d: sys.exit(f"{name} is not logged yet: run  python -m pipeline.abtest log pilots/{name}")
    d[name]["stats"] = {k: v for k, v in dict(views=a.views, retention=a.retention, swipe_away=a.swipe_away, likes=a.likes, subs=a.subs).items() if v is not None}
    save(d); print(f"saved numbers for {name}: {d[name]['stats']}")


def cmd_report(a):
    d = load(); rows = [(n, e["features"], e["stats"]) for n, e in d.items() if e.get("stats", {}).get("retention") is not None]
    print(f"{len(d)} video(s) logged, {len(rows)} with numbers")
    for n, f, s in rows: print(f"  {n[:34]:34} retention {s['retention']:>5}%  views {s.get('views','?'):>6}  hook={f['hook_type']}/{f['hook_emotion']} voice={f['voice_tone']}/{f['voice_speaker']} music={f['music_style']} 3d={f['has_3d']}")
    if len(rows) < MIN_VIDEOS: print(f"\nToo few videos with numbers to compare (need {MIN_VIDEOS}). Keep entering them from Studio; until then change ONE thing at a time between videos so the comparison later means something."); return
    print("\naverage retention by choice (a hint, not proof):")
    for k in CHOICES:
        groups = {}
        for _, f, s in rows: groups.setdefault(str(f.get(k)), []).append(s["retention"])
        if len(groups) < 2: continue
        print(f"  {k}: " + "; ".join(f"{g} = {statistics.mean(v):.0f}% (n={len(v)})" for g, v in sorted(groups.items(), key=lambda x: -statistics.mean(x[1]))))


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    l = sub.add_parser("log"); l.add_argument("pilot"); l.add_argument("--video-id")
    t = sub.add_parser("stats"); t.add_argument("topic"); t.add_argument("--views", type=int); t.add_argument("--retention", type=float, required=True)
    t.add_argument("--swipe-away", type=float); t.add_argument("--likes", type=int); t.add_argument("--subs", type=int)
    sub.add_parser("report")
    a = ap.parse_args(); {"log": cmd_log, "stats": cmd_stats, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
