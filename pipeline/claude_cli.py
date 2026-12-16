"""Run Claude Code headless (`claude -p`) with your own login: no API key. Claude is the only brain of the studio.

    from pipeline.claude_cli import ask
    r = ask("prompt", tools=["WebSearch"], schema={...}, label="categories")   # r["data"] = structured answer, r["cost"] = USD

Every tool call Claude makes is printed as it happens ("claude -> WebSearch: ...") and a heartbeat line appears every 30 s,
so a long step never looks stuck. Set CLAUDE_BIN to use a different binary. Edits are limited to the tools you pass in.
"""
import glob, json, os, pathlib, queue, shutil, subprocess, threading, time
from pipeline.progress import say

ROOT = pathlib.Path(__file__).resolve().parent.parent
READ_ONLY = ["Read", "Glob", "Grep", "WebSearch", "WebFetch"]
WRITE = ["Read", "Glob", "Grep", "Write", "Edit", "WebSearch", "WebFetch", "Skill"]


class ClaudeError(RuntimeError):
    pass


def find_claude():
    if os.environ.get("CLAUDE_BIN"): return os.environ["CLAUDE_BIN"]
    found = shutil.which("claude")
    if found: return found
    ext = sorted(glob.glob(str(pathlib.Path.home() / ".vscode" / "extensions" / "anthropic.claude-code-*" / "resources" / "native-binary" / "claude*")))
    if ext: return ext[-1]
    raise ClaudeError("Claude Code CLI not found. Put `claude` on PATH or set CLAUDE_BIN to its full path.")


def brief(name, inp):
    inp = inp or {}
    for k in ("query", "url", "file_path", "path", "pattern", "skill", "command"):
        if inp.get(k): return str(inp[k]).replace(str(ROOT), "").strip("\\/")[:110]
    return ""


def ask(prompt, *, tools=None, schema=None, label="claude", timeout=1500, cwd=ROOT, max_turns=None, model=None):
    """-> {"data": structured answer or None, "text": final text, "cost": usd}. Raises ClaudeError on failure/timeout."""
    cmd = [find_claude(), "-p", prompt, "--output-format", "stream-json", "--verbose", "--no-session-persistence",
           "--permission-mode", "dontAsk" if not any(t in (tools or []) for t in ("Write", "Edit")) else "acceptEdits",
           "--tools", *(tools or READ_ONLY), "--strict-mcp-config",      # only the tools this step needs, no claude.ai connectors: ~8k instead of ~44k tokens of startup context per call
           "--allowedTools", *(tools or READ_ONLY), "--disallowedTools", "Bash", "PowerShell"]
    if "Skill" not in (tools or READ_ONLY): cmd.append("--disable-slash-commands")
    if schema: cmd += ["--json-schema", json.dumps(schema)]
    if max_turns: cmd += ["--max-turns", str(max_turns)]
    if model: cmd += ["--model", model]
    say(f"claude [{label}]: started (up to {timeout // 60} min)")
    t0 = time.time()
    p = subprocess.Popen(cmd, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    q = queue.Queue()
    def pump():
        for l in p.stdout: q.put(l)
        q.put(None)
    threading.Thread(target=pump, daemon=True).start()
    err = []
    threading.Thread(target=lambda: err.extend(p.stderr), daemon=True).start()
    data, text, cost, last, structured = None, "", 0.0, time.time(), None
    while True:
        if time.time() - t0 > timeout:
            p.kill(); raise ClaudeError(f"claude [{label}] timed out after {timeout // 60} min")
        try: line = q.get(timeout=30)
        except queue.Empty:
            say(f"claude [{label}]: still working ({int(time.time() - t0)}s)"); continue
        if line is None: break
        try: ev = json.loads(line)
        except ValueError: continue
        if ev.get("type") == "assistant":
            for b in ev["message"].get("content", []):
                if b.get("type") == "tool_use":
                    if b["name"] == "StructuredOutput": structured = b.get("input")
                    else: say(f"  claude -> {b['name']}: {brief(b['name'], b.get('input'))}")
        elif ev.get("type") == "result":
            text = ev.get("result") or ""; cost = float(ev.get("total_cost_usd") or 0)
            structured = ev.get("structured_output") or structured
            if ev.get("is_error") or ev.get("subtype", "success") != "success":
                raise ClaudeError(f"claude [{label}] failed: {ev.get('subtype')} {text[:300]}")
    p.wait()
    if p.returncode and not text and structured is None:
        raise ClaudeError(f"claude [{label}] exited {p.returncode}: {''.join(err)[-400:]}")
    if schema and structured is None:
        try: structured = json.loads(text)
        except ValueError: raise ClaudeError(f"claude [{label}] gave no structured answer: {text[:300]}")
    say(f"claude [{label}]: done in {int(time.time() - t0)}s (about ${cost:.2f} of usage)")
    return {"data": structured, "text": text, "cost": cost}
