"""Arrow-key menus for the terminal (up/down + Enter), coloured, in the style of `npm create vite`.

    from pipeline.tui import select
    i = select("Select a category", [("Math and numbers", "details shown under the list ..."), ...])
    # -> index, None (q / Esc / Ctrl-C) or -1 (r = ask for a new list)

Keys: Up/Down (or k/j), Home/End, 1-9 jump, Enter = choose, r = new list, q or Esc = quit.
Only used when stdin and stdout are real terminals (interactive()); callers fall back to a numbered prompt otherwise.
Windows reads keys with msvcrt, other systems with termios. Written without being able to test a real terminal from the tool
that built it: the drawing and key handling are unit-tested with fake keys; check it once in your own terminal.
"""
import os, shutil, sys, textwrap

RESET, BOLD, DIM, UNDER = "\x1b[0m", "\x1b[1m", "\x1b[2m", "\x1b[4m"
CYAN, GREEN, YELLOW, MAGENTA, BLUE, RED, GREY = (f"\x1b[{n}m" for n in (36, 32, 33, 35, 34, 31, 90))
PALETTE = (YELLOW, GREEN, CYAN, MAGENTA, RED, BLUE)       # like vite's framework list: one colour per option


def interactive():
    return bool(sys.stdin and sys.stdout and sys.stdin.isatty() and sys.stdout.isatty())


def enable_ansi():
    """Windows consoles need virtual-terminal processing switched on before colour/cursor codes work."""
    if os.name != "nt": return
    try:
        import ctypes
        k = ctypes.windll.kernel32; h = k.GetStdHandle(-11); mode = ctypes.c_uint32()
        if k.GetConsoleMode(h, ctypes.byref(mode)): k.SetConsoleMode(h, mode.value | 0x0004)
    except Exception:
        os.system("")


def read_key():
    """-> 'up' 'down' 'home' 'end' 'enter' 'esc' 'ctrl-c' or the character typed."""
    if os.name == "nt":
        import msvcrt
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            return {"H": "up", "P": "down", "G": "home", "O": "end", "I": "up", "Q": "down"}.get(msvcrt.getwch(), "?")
    else:
        import termios, tty
        fd = sys.stdin.fileno(); old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd); ch = sys.stdin.read(1)
            if ch == "\x1b":
                import select as _s
                if _s.select([sys.stdin], [], [], 0.05)[0]:
                    seq = sys.stdin.read(2)
                    return {"[A": "up", "[B": "down", "[H": "home", "[F": "end"}.get(seq, "?")
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
    return {"\r": "enter", "\n": "enter", "\x1b": "esc", "\x03": "ctrl-c"}.get(ch, ch)


def _fit(text, width):
    return text if len(text) <= width else text[:max(0, width - 1)] + "…"


def frame(title, items, cur, width, hint, pointer="❯", panel_rows=9):
    """The lines of one screen. items: [(label, detail)]."""
    lines = [f"{CYAN}{BOLD}?{RESET} {BOLD}{_fit(title, width - 4)}{RESET} {GREY}› {hint}{RESET}"]
    for i, (label, _) in enumerate(items):
        n = f"{i + 1:>2}. " if len(items) > 1 else ""
        if i == cur: lines.append(f"{CYAN}{pointer}{RESET} {CYAN}{BOLD}{UNDER}{_fit(n + label, width - 4)}{RESET}")
        else: lines.append(f"  {PALETTE[i % len(PALETTE)]}{_fit(n + label, width - 4)}{RESET}")
    detail = items[cur][1] if items and items[cur][1] else ""
    if detail:
        lines.append(f"  {GREY}{'─' * min(width - 4, 60)}{RESET}")
        rows = []
        for para in str(detail).splitlines():
            rows += textwrap.wrap(para, max(20, width - 6)) or [""]
        for r in rows[:panel_rows]: lines.append(f"  {DIM}{r}{RESET}")
        if len(rows) > panel_rows: lines.append(f"  {DIM}…{RESET}")
    return lines


def select(title, items, hint="Use arrow-keys. Return to submit. (r = new list, q = quit)", key_fn=None, out=None, width=None, start=0):
    key_fn = key_fn or read_key; out = out or sys.stdout
    try: out.reconfigure(encoding="utf-8", errors="replace")           # a cp1252 console would crash on the arrows and box characters
    except (AttributeError, ValueError): pass
    if not items: return None
    width = width or max(40, shutil.get_terminal_size((100, 30)).columns - 1)
    try: "❯".encode(getattr(out, "encoding", None) or "utf-8"); pointer = "❯"
    except (UnicodeEncodeError, LookupError): pointer = ">"
    enable_ansi(); cur, drawn = start, 0
    out.write("\x1b[?25l"); out.flush()                                    # hide the cursor while choosing
    try:
        while True:
            lines = frame(title, items, cur, width, hint, pointer)
            if drawn: out.write(f"\x1b[{drawn}A")
            out.write("".join(f"\r\x1b[2K{l}\n" for l in lines))
            extra = drawn - len(lines)
            if extra > 0: out.write("".join("\r\x1b[2K\n" for _ in range(extra)) + f"\x1b[{extra}A")
            out.flush(); drawn = len(lines)
            k = key_fn()
            if k in ("up", "k"): cur = (cur - 1) % len(items)
            elif k in ("down", "j"): cur = (cur + 1) % len(items)
            elif k == "home": cur = 0
            elif k == "end": cur = len(items) - 1
            elif isinstance(k, str) and k.isdigit() and 1 <= int(k) <= len(items) and len(items) < 10: cur = int(k) - 1
            elif k == "enter": result = cur; break
            elif k == "r": result = -1; break
            elif k in ("q", "esc", "ctrl-c"): result = None; break
    finally:
        out.write("\x1b[?25h"); out.flush()
    chosen = items[result][0] if result is not None and result >= 0 else ("new list" if result == -1 else "quit")
    out.write(f"\x1b[{drawn}A" + "".join("\r\x1b[2K\n" for _ in range(drawn)) + f"\x1b[{drawn}A")      # replace the menu with the answer
    out.write(f"{GREEN}✔{RESET} {BOLD}{_fit(title, width - 4)}{RESET} {GREY}…{RESET} {CYAN}{_fit(chosen, width - 8)}{RESET}\n".replace("✔", "✔" if pointer == "❯" else "+")); out.flush()
    return result
