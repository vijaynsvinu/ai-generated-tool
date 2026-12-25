"""Render several scenes at the same time, then let the caller assemble them in script order.

    from pipeline.parallel import render_scenes
    render_scenes(pilot, scenes, fps=60, jobs=4)

Scenes are independent (each reads only its own timing from scenes.json), so they can render side by side. Manim is mostly one
CPU core per process; each scene gets its own media folder (video_out/_media/<id>) so Tex/text caches never collide. Browser
renderers (anidoodle, huashu) run one at a time after the manim scenes. The final video still concatenates clips in scenes.json order.
"""
import concurrent.futures as cf, os, pathlib, subprocess, sys, time
from pipeline.progress import say


THREE_WORKERS = 3


def default_jobs():
    return max(1, min(6, (os.cpu_count() or 2) - 2))     # manim scenes use one core each: leave two cores for the system, the encoder and the browser scenes (was half the cores, at most 4)


def _one(pilot, s, fps, isolated):
    cmd = [sys.executable, "-W", "ignore", "-m", "pipeline.render_scene", str(pilot), s["id"], "--fps", str(fps)]
    if isolated: cmd += ["--media-dir", f"video_out/_media/{s['id']}"]
    say(f"START scene {s['id']} ({s['params'].get('scene') or s['renderer']}, {s['duration']:.1f}s of video)")
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    took = int(time.time() - t0)
    if r.returncode:
        say(f"FAILED scene {s['id']} after {took}s: " + (r.stderr or r.stdout).strip().splitlines()[-1][:200] if (r.stderr or r.stdout).strip() else f"FAILED scene {s['id']}")
        return s["id"], (r.stderr or r.stdout)[-1500:]
    say(f"DONE  scene {s['id']} in {took}s")
    return s["id"], None


def render_scenes(pilot, scenes, fps=60, jobs=None):
    """Render the given scene dicts. Raises SystemExit naming every scene that failed (not just the first)."""
    jobs = jobs or default_jobs(); t0 = time.time()
    from renderers import canonical                      # "manim" and "data-motion" are the same renderer: those run in parallel, browser-based ones (anidoodle, three.js types) one at a time
    manim = [s for s in scenes if canonical(s["renderer"]) == "data-motion"]; three = [s for s in scenes if canonical(s["renderer"]) in ("three-scene", "3d-cutaway", "stickman-25d")]
    other = [s for s in scenes if canonical(s["renderer"]) not in ("data-motion", "three-scene", "3d-cutaway", "stickman-25d")]
    n = max(1, min(jobs, len(manim))); n3 = max(1, min(jobs, THREE_WORKERS, len(three)))
    say(f"rendering {len(scenes)} scene(s): {len(manim)} manim on {n} worker(s) at once, {len(three)} 3D on {n3} worker(s) at once, {len(other)} browser-based one at a time")
    failed = {}
    if manim:
        with cf.ThreadPoolExecutor(max_workers=n) as ex:
            for sid, err in ex.map(lambda s: _one(pilot, s, fps, n > 1), manim):
                if err: failed[sid] = err
    if three:                                    # measured on this laptop: 1 worker 3.4 frames/s, 2 workers 7.6, 3 workers 8.6 (more only add memory)
        with cf.ThreadPoolExecutor(max_workers=n3) as ex:
            for sid, err in ex.map(lambda s: _one(pilot, s, fps, False), sorted(three, key=lambda s: -s["duration"])):
                if err: failed[sid] = err
    for s in other:
        sid, err = _one(pilot, s, fps, False)
        if err: failed[sid] = err
    say(f"all scenes finished in {int(time.time() - t0)}s" + (f"; FAILED: {', '.join(failed)}" if failed else ""))
    if failed:
        raise SystemExit("scene render failed: " + "; ".join(f"{k}: {v.strip().splitlines()[-1][:300]}" for k, v in failed.items()))
