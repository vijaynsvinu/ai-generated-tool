"""Look before the long render: one still at every key word of every three-scene scene, plus the gates, in minutes instead of hours.

    python -m pipeline.stills3d topics/<id> [--out DIR]

Writes <topic>/video_out/stills3d/sheet_<n>.png (one row per scene: each key word, then the last frame) and report.json {"problems": [...], "sheets": [...]}.
Gates (the same ones the real render enforces, but found now): a word that starts an event but changes nothing on screen, anything resting below y=1270
(behind the captions), and any page error. Exit code 0 even with problems: the caller reads report.json.
"""
import argparse, http.server, json, pathlib, sys, threading

STEP_S = 0.25            # sweep step for the caption gate; two hits in a row = at least 0.25 s, three = resting (the render's rule is 0.4 s)
COLS, ROWS = 6, 4
SHOTS_TYPES = ("three-scene", "3d-cutaway", "stickman-25d")      # visual types drawn by the shots director


def three_scenes(pilot):
    from renderers import canonical
    return [s for s in json.loads((pilot / "scenes.json").read_text(encoding="utf-8")) if canonical(s.get("renderer", "")) in SHOTS_TYPES]


def check(pilot, out=None):
    from playwright.sync_api import sync_playwright
    from PIL import Image, ImageDraw
    from renderers import three_scene as T
    from renderers.base import resolve_facts
    pilot = pathlib.Path(pilot).resolve(); out = pathlib.Path(out) if out else pilot / "video_out" / "stills3d"; out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("sheet_*.png"): old.unlink()
    scenes = three_scenes(pilot); problems = []; rows = []
    if not scenes: return {"problems": [], "sheets": []}
    with sync_playwright() as pw:
        b = T.launch(pw, True)
        for s in scenes:
            p = resolve_facts({"kind": "film", "film": "shots", "look": "cosmos", **s["params"]}, pilot); fps = 30; dur = s["duration"]
            T._Handler.scene_bytes = json.dumps({**s, "params": p, "fps": fps, "width": 540, "height": 960, "duration_s": dur, "look": T.LOOKS[p.get("look", "cosmos")]}).encode(); T._Handler.page = T.PAGE; T._Handler.topic = pilot
            srv = T.serve()
            pg = b.new_page(viewport={"width": 540, "height": 960}); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            try:
                pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/")
                try: pg.wait_for_function("window.__ready === true", timeout=60000)
                except Exception: problems.append(f"{s['id']}: the page did not start: {errs[:2]}"); continue
                quiet = pg.evaluate("window.quietWords()")
                if quiet: problems.append(f"{s['id']}: nothing changes on the word(s) {', '.join(quiet)}: the camera, animation and text are the same before and after it")
                hits = {}; n = int(dur / STEP_S)
                for k in range(n + 1):
                    t = min(dur - 0.04, k * STEP_S)
                    for h in pg.evaluate("(i) => window.renderFrame(i)", round(t * fps)) or []: hits.setdefault(h["what"].split("\n")[0], []).append(k)
                for what, ks in hits.items():
                    if any(ks[i + 2] == ks[i] + 2 for i in range(len(ks) - 2)): problems.append(f"{s['id']}: {what} sits below y=1270 (behind the captions) for more than {2 * STEP_S:.1f} s")
                row = []; marks = sorted(set((s["params"].get("marks") or {}).values()))
                times = [min(dur - 0.04, m + 0.55) for m in marks][:COLS - 1] + [dur - 0.04]
                for t in times:
                    pg.evaluate("(i) => window.renderFrame(i)", round(t * fps)); f = out / "_tmp.png"; pg.screenshot(path=str(f)); row.append(Image.open(f).convert("RGB").resize((216, 384))); f.unlink()
                rows.append((s["id"], row))
                if errs: problems.append(f"{s['id']}: page error: {errs[0]}")
            finally:
                pg.close(); srv.shutdown()
        b.close()
    sheets = []
    for n in range(0, len(rows), ROWS):
        chunk = rows[n:n + ROWS]; im = Image.new("RGB", (COLS * 220, len(chunk) * 388), (60, 60, 60))
        for y, (sid, row) in enumerate(chunk):
            for x, cell in enumerate(row):
                if x == 0: ImageDraw.Draw(cell).text((6, 370), sid, fill=(0, 255, 0))
                im.paste(cell, (x * 220, y * 388))
        f = out / f"sheet_{n // ROWS + 1}.png"; im.save(f); sheets.append(str(f))
    report = {"problems": problems, "sheets": sheets}
    (out / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    return report


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); ap.add_argument("--out"); a = ap.parse_args()
    r = check(a.pilot, a.out)
    print(f"{len(r['sheets'])} sheet(s): " + ", ".join(r["sheets"]))
    print("PROBLEMS:" if r["problems"] else "no problems", *["\n - " + p for p in r["problems"]])


if __name__ == "__main__":
    main()
