"""SQLite state: topics, status, script hashes, YouTube ids. Prevents duplicate uploads."""
import hashlib, sqlite3, sys, pathlib

DB = pathlib.Path("state.sqlite")

def conn():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS videos(
        topic_id TEXT PRIMARY KEY, title TEXT, script_hash TEXT UNIQUE,
        status TEXT DEFAULT 'draft', youtube_id TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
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

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        for r in conn().execute("SELECT topic_id,title,status,youtube_id FROM videos ORDER BY created"):
            print(*r, sep=" | ")
    elif cmd == "check":
        print("DUPLICATE" if exists(sys.argv[2]) else "new")
    elif cmd == "mark":
        mark(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
