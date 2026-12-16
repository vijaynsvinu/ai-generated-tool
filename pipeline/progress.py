"""Visible progress: every step prints '[clock +elapsed] message' at once, and is appended to a log file you can follow.
    Get-Content <pilot>/video_out/progress.log -Wait        (PowerShell)      tail -f <pilot>/video_out/progress.log   (bash)"""
import pathlib, sys, time

for _s in (sys.stdout, sys.stderr):          # Windows consoles default to cp1252 and crash on characters like the approx sign; never crash on output
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError): pass

_t0 = time.time(); _file = None

def to_file(path):
    global _file
    _file = pathlib.Path(path); _file.parent.mkdir(parents=True, exist_ok=True)

def say(msg):
    line = f"[{time.strftime('%H:%M:%S')} +{int(time.time() - _t0):4d}s] {msg}"
    print(line, flush=True)
    if _file:
        with _file.open("a", encoding="utf-8") as h: h.write(line + "\n")
