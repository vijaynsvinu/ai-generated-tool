"""What we have already made, so new ideas never repeat it.

    python -m pipeline.catalog           # list
Sources: pilots/*/script.json (+ idea.json for the category, metadata.json for the title) and state.sqlite."""
import json, pathlib, re, sqlite3

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(path):
    try: return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError): return {}


def done_videos(root=ROOT):
    """[{id, title, category, status}] for every pilot that has a script, then titles only in state.sqlite."""
    root = pathlib.Path(root); out, seen = [], set()
    for d in sorted((root / "pilots").glob("*/")):
        s = read(d / "script.json")
        if not s: continue
        idea, meta = read(d / "idea.json"), read(d / "metadata.json")
        finals = [f for f in (d / "video_out" / "final").glob("*.mp4")] if (d / "video_out" / "final").exists() else []
        out.append({"id": d.name, "title": idea.get("title") or s.get("title") or meta.get("title", d.name),
                    "category": idea.get("category", "uncategorised"), "status": "video made" if finals else "script only"})
        seen.add(d.name)
    db = root / "state.sqlite"
    if db.exists():
        try:
            for tid, title, status in sqlite3.connect(db).execute("SELECT topic_id,title,status FROM videos"):
                if tid not in seen: out.append({"id": tid, "title": title, "category": "uncategorised", "status": status})
        except sqlite3.Error: pass
    return out


def words(t): return set(re.findall(r"[a-z0-9]+", t.lower())) - {"the", "a", "an", "of", "to", "in", "and", "you", "if", "what", "how", "is", "your"}


def too_similar(title, done, limit=0.6):
    """a new idea whose title shares most of its words with a finished one is a repeat."""
    a = words(title)
    return next((d["title"] for d in done if a and words(d["title"]) and len(a & words(d["title"])) / len(a | words(d["title"])) >= limit), None)


def slug(title, taken=()):
    s = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:28].strip("_") or "video"
    n, out = 1, s
    while out in taken: n += 1; out = f"{s}_{n}"
    return out


if __name__ == "__main__":
    for v in done_videos(): print(f"{v['id']:24} {v['category']:20} {v['status']:12} {v['title']}")
