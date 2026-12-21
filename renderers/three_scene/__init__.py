"""three-scene: Three.js scenes rendered frame by frame in headless Chromium (software WebGL, no GPU) and encoded by ffmpeg.

STATUS: experimental (RESTRUCTURE.md phase 5). Pure function of the frame: the page sets everything from t = frame / fps.
Scene kinds ("params.kind"): scale_ladder, scale_compare. Contract: renderers/base.py. Look presets: LOOKS below (params.look names one).
"""
import hashlib, http.server, json, pathlib, shutil, subprocess, threading, time

PAGE = pathlib.Path(__file__).resolve().parent / "page"
VENDOR = pathlib.Path(__file__).resolve().parent / "lib"          # committed; served to the pages as /vendor/ (a folder named vendor/ is gitignored)
THREE_FILE = VENDOR / "three.module.min.js"                        # three.js 0.170.0, build/three.module.min.js from the npm package, MIT
THREE_SHA256 = "08fd7545d13d2c7fb65ab691530a802dafefd638596501854f267d0fb13c39e7"
LOOKS = {
    "blueprint-dark": dict(bg="#0a1020", fog="#0a1020", fog_density=0.022, sky="#8fb4ff", ground_light="#1a2238", key="#fff1d6", rim="#6fa8ff",
                           floor="#10182c", pillar="#2c4a86", accent="#f2c14e", landmark="#ff7a59", dust="#9fb7ff", occluder="#05070d",
                           fov=52, subject_lift=0.12),
    "daylight-lab": dict(bg="#dde5ee", fog="#dde5ee", fog_density=0.0, sky="#ffffff", ground_light="#9fb0c4", key="#ffffff", rim="#9ec5ff",
                         floor="#c9d3df", pillar="#5b7aa8", accent="#c2410c", landmark="#c2410c", dust="#ffffff", occluder="#111111", text="#1c2635",
                         fov=40, subject_lift=0.10),
}
SIZE = (1080, 1920)


def check_three(path=None):
    """Raise unless the three.js build is present and is byte-for-byte the pinned one."""
    f = pathlib.Path(path or THREE_FILE)
    if not f.is_file(): raise RuntimeError(f"three.js is missing: {f} (npm package three@0.170.0, build/three.module.min.js)")
    got = hashlib.sha256(f.read_bytes()).hexdigest()
    if got != THREE_SHA256: raise RuntimeError(f"three.js at {f} is not the pinned 0.170.0 build (sha256 {got})")
    return f


def frames_of(scene, fps):
    if "start" in scene and "end" in scene: return round(scene["end"] * fps) - round(scene["start"] * fps)
    return round(scene["duration"] * fps)


class _Handler(http.server.BaseHTTPRequestHandler):
    scene_bytes = b"{}"; page = PAGE                      # page: folder served at / (depth_parallax reuses this server with its own page)
    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/scene.json": body, ctype = self.scene_bytes, "application/json"
        else:
            f = (VENDOR / path[len("/vendor/"):]) if path.startswith("/vendor/") else (self.page / ("index.html" if path == "/" else path.lstrip("/")))
            if not f.is_file(): self.send_error(404); return
            body, ctype = f.read_bytes(), "text/html" if f.suffix == ".html" else "text/javascript"
        self.send_response(200); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass


def render(scene, topic_dir, fps, size=SIZE, out=None, frames=None, stills=None, timings=None, page=PAGE, looks=None, **_):
    """-> mp4 path. frames: render only the first N frames (proofs). stills: {frame_index: png path} extra PNGs. timings: list that receives seconds per frame."""
    from playwright.sync_api import sync_playwright
    from renderers.base import resolve_facts
    check_three()
    topic = pathlib.Path(topic_dir).resolve(); W, H = size
    scene = {**scene, "params": resolve_facts(scene["params"], topic)}
    n_all = frames_of(scene, fps); n = min(n_all, frames) if frames else n_all
    p = scene["params"]; look = (looks or LOOKS)[p.get("look", "blueprint-dark")]
    payload = {**scene, "fps": fps, "width": W, "height": H, "duration_s": n_all / fps, "look": look}
    _Handler.scene_bytes = json.dumps(payload).encode(); _Handler.page = pathlib.Path(page)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
    out = pathlib.Path(out) if out else topic / "video_out" / "three_scene" / f"{scene['id']}.mp4"; out.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "16",
                           "-pix_fmt", "yuv420p", "-r", str(fps), str(out)], stdin=subprocess.PIPE)
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/")
            try: pg.wait_for_function("window.__ready === true", timeout=60000)
            except Exception as e: raise RuntimeError(f"three-scene page did not start (WebGL?): {errs[-3:]}") from e
            for i in range(n):
                t0 = time.time(); pg.evaluate("(i) => window.renderFrame(i)", i)
                png = pg.screenshot(type="png"); ff.stdin.write(png)
                if stills and i in stills: pathlib.Path(stills[i]).write_bytes(png)
                if timings is not None: timings.append(time.time() - t0)
            b.close()
    finally:
        srv.shutdown()
        try: ff.stdin.close()
        except Exception: pass
        ff.wait()
    if ff.returncode or not out.exists(): raise RuntimeError("ffmpeg failed to encode the three-scene frames")
    return out
