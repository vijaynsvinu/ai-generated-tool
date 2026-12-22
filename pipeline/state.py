"""SQLite state: topics, status, script hashes, YouTube ids. Prevents duplicate uploads."""
import hashlib, re, sqlite3, sys, pathlib

DB = pathlib.Path("state.sqlite")
VISUAL_DOC = pathlib.Path(__file__).resolve().parent.parent / "docs" / "visual-types.md"
BRIEF_FIELDS = ("category", "hook_type", "visual_type", "accent_type", "look")   # written by shorts-brief / shorts-visual-select
NO_ROTATION = ("three-scene",)                                                 # the default type: the rotation rule does not block it (videos differ by look and setting instead)
LAST_TYPES, LAST_LOOKS = 3, 2                                                     # rotation rule: no type in the last 3 videos, no look in the last 2

def conn():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS videos(
        topic_id TEXT PRIMARY KEY, title TEXT, script_hash TEXT UNIQUE,
        status TEXT DEFAULT 'draft', youtube_id TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    have = {r[1] for r in c.execute("PRAGMA table_info(videos)")}
    for f in BRIEF_FIELDS:                              # older databases get the new columns in place; no rows are lost
        if f not in have: c.execute(f"ALTER TABLE videos ADD COLUMN {f} TEXT")
    return c

def script_hash(text: str) -> str:
    return hashlib.sha256(" ".join(text.lower().split()).encode()).hexdigest()[:16]

def register(topic_id, title, text):
    h = script_hash(text)
    with conn() as c:
        c.execute("INSERT INTO videos(topic_id,title,script_hash) VALUES(?,?,?)", (topic_id, title, h))
    return h

def exists(h) -> bool:
    return conn().execute("SELECT 1 FROM videos WHERE script_hash=?", (h,)).fetchone() is not None

def mark(topic_id, status, youtube_id=None):
    with conn() as c:
        c.execute("UPDATE videos SET status=?, youtube_id=COALESCE(?,youtube_id) WHERE topic_id=?",
                  (status, youtube_id, topic_id))

def recent_titles(n=20):
    return [r[0] for r in conn().execute("SELECT title FROM videos ORDER BY created DESC LIMIT ?", (n,))]

def set_brief(topic_id, **fields):
    """Record category / hook_type / visual_type / accent_type / look for a topic (creates the row if it is new)."""
    bad = set(fields) - set(BRIEF_FIELDS)
    if bad: raise ValueError(f"unknown brief field(s): {sorted(bad)}; allowed: {BRIEF_FIELDS}")
    with conn() as c:
        c.execute("INSERT OR IGNORE INTO videos(topic_id) VALUES(?)", (topic_id,))
        for k, v in fields.items(): c.execute(f"UPDATE videos SET {k}=? WHERE topic_id=?", (v, topic_id))

def recent(n=20, fields=("topic_id",) + BRIEF_FIELDS):
    """Newest first. Only fields from the table are allowed."""
    ok = {"topic_id", "title", "status", "youtube_id", *BRIEF_FIELDS}
    if set(fields) - ok: raise ValueError(f"unknown field(s): {sorted(set(fields) - ok)}")
    q = f"SELECT {','.join(fields)} FROM videos ORDER BY created DESC, rowid DESC LIMIT ?"
    return [dict(zip(fields, r)) for r in conn().execute(q, (n,))]

def ready_types(doc=None):
    """Visual types whose status in docs/visual-types.md starts with 'ready' (proof still + clip exist)."""
    out = []
    for line in pathlib.Path(doc or VISUAL_DOC).read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 4 and re.fullmatch(r"[a-z0-9-]+", cells[0]) and cells[3].lower().startswith("ready"):
            out.append(cells[0])
    return out

def allowed_types(doc=None, exclude=None, as_of=None):
    """-> (allowed, blocked_types, blocked_looks). Rotation rule from RESTRUCTURE.md section 2, enforced here, not by memory."""
    every = recent(1000)
    if as_of:                                              # only what was made before this topic (re-checking an earlier video)
        at = next((i for i, r in enumerate(every) if r["topic_id"] == as_of), None)
        if at is not None: every = every[at + 1:]
    rows = [r for r in every if r["visual_type"] and r["topic_id"] != exclude]   # exclude = the topic being (re)selected
    blocked = []
    for r in rows[:LAST_TYPES]:
        if r["visual_type"] not in blocked and r["visual_type"] not in NO_ROTATION: blocked.append(r["visual_type"])
    looks = []
    for r in [r for r in rows if r["look"]][:LAST_LOOKS]:
        if r["look"] not in looks: looks.append(r["look"])
    ready = ready_types(doc)
    return [t for t in ready if t not in blocked], [t for t in blocked if t in ready], looks

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        for r in conn().execute("SELECT topic_id,title,status,youtube_id FROM videos ORDER BY created"):
            print(*r, sep=" | ")
    elif cmd == "check":
        print("DUPLICATE" if exists(sys.argv[2]) else "new")
    elif cmd == "mark":
        mark(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    elif cmd == "brief":                                  # python -m pipeline.state brief <topic> visual_type=data-motion look=blueprint ...
        set_brief(sys.argv[2], **dict(a.split("=", 1) for a in sys.argv[3:]))
    elif cmd == "recent":                                 # python -m pipeline.state recent [--fields visual_type,look] [--n 10]
        a = sys.argv[2:]; f = a[a.index("--fields") + 1].split(",") if "--fields" in a else ["topic_id", *BRIEF_FIELDS]
        for r in recent(int(a[a.index("--n") + 1]) if "--n" in a else 20, tuple(f)): print(*[r[k] for k in f], sep=" | ")
    elif cmd == "allowed-types":
        ok, blocked, looks = allowed_types()
        print("allowed:", ", ".join(ok) or "(none: nothing is ready, or the rotation rule blocks all of them)")
        print("blocked by rotation (last %d videos):" % LAST_TYPES, ", ".join(blocked) or "-")
        print("looks not to reuse (last %d videos):" % LAST_LOOKS, ", ".join(looks) or "-")
