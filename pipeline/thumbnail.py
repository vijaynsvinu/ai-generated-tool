"""A designed thumbnail for a finished Short: the most striking frame, a big number or word, a short phrase.

    python -m pipeline.thumbnail topics/<topic> --video video_out/final/<x>_CANDIDATE.mp4 [--time T]

Text comes from metadata.json  "thumbnail": {"big": "109x", "small": "EARTHS FIT ACROSS THE SUN"}  (big <= 10 chars, small <= 34).
Writes video_out/final/thumbnail.png (1080x1920, the Shorts shape) and thumbnail_169.png (1280x720, for search and sharing).
Design rules (skill shorts-visual-design): one subject, one big number, high contrast, readable at phone size, kept clear of the
Shorts UI (bottom 22 % and the top 8 %). Frame choice is measured (colour + contrast + detail), the design is checked by looking."""
import argparse, json, re, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

FONTS = Path("C:/Windows/Fonts")
BIG_FONT = [FONTS / "impact.ttf", FONTS / "bahnschrift.ttf", FONTS / "arialbd.ttf"]
SMALL_FONT = [FONTS / "bahnschrift.ttf", FONTS / "arialbd.ttf", FONTS / "segoeuib.ttf"]


def font(cands, size):
    for c in cands:
        try: return ImageFont.truetype(str(c), size)
        except OSError: pass
    return ImageFont.load_default()


def duration(video):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)]).decode().strip())


def grab(video, t, size=(1080, 1920)):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "f.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", str(f)], check=True)
        return Image.open(f).convert("RGB").resize(size, Image.LANCZOS)


def interest(img):
    """Colourfulness + contrast + edge detail of the picture area above the caption band: higher = a better thumbnail frame."""
    a = np.asarray(img.resize((270, 480)).crop((0, 0, 270, 330))).astype(float)
    mx, mn = a.max(2), a.min(2)
    sat = float(((mx - mn) / (mx + 1)).mean()); con = float(a.mean(2).std() / 128)
    edges = float(np.abs(np.diff(a.mean(2), axis=1)).mean() / 20)
    return sat * 1.0 + con * 0.7 + min(edges, 1.0) * 0.5


def best_frame(video, t=None):
    if t is not None: return grab(video, t), t
    d = duration(video); cands = [round(d * f, 2) for f in (0.05, 0.12, 0.2, 0.3, 0.42, 0.55, 0.68, 0.8)]
    scored = [(interest(im), tt, im) for tt in cands for im in [grab(video, tt)]]
    s, tt, im = max(scored, key=lambda x: x[0]); return im, tt


def accent(img):
    """The most saturated, bright hue in the frame, pushed to full strength, so the text belongs to the picture; gold when the frame has none."""
    a = np.asarray(img.resize((90, 160))).reshape(-1, 3).astype(float)
    mx, mn = a.max(1), a.min(1); sat = (mx - mn) / (mx + 1); score = sat * (mx / 255)
    top = a[score > np.quantile(score, 0.97)]
    if len(top) == 0 or score.max() < 0.35: return (255, 210, 63)
    c = top.mean(0); c = c / c.max() * 255
    return tuple(int(v) for v in np.clip(c * 1.0 + 20, 0, 255))


def outlined(d, xy, text, f, fill, stroke=14, anchor="mm"):
    d.text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(8, 8, 14))


def fit(text, cands, width, start, minimum=60):
    size = start
    while size > minimum:
        f = font(cands, size)
        if ImageDraw.Draw(Image.new("RGB", (4, 4))).textlength(text, font=f) <= width: return f
        size -= 6
    return font(cands, minimum)


def wrap(text, f, width):
    d = ImageDraw.Draw(Image.new("RGB", (4, 4))); lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width or not cur: cur = t
        else: lines.append(cur); cur = w
    return lines + [cur]


def design(frame, big, small, shape="portrait"):
    W, H = (1080, 1920) if shape == "portrait" else (1280, 720)
    img = frame.resize((W, H), Image.LANCZOS) if frame.size != (W, H) else frame.copy()
    if shape == "landscape":          # a 9:16 frame cropped to its middle for the wide version
        f0 = frame.resize((1280, int(1280 * frame.height / frame.width)), Image.LANCZOS); y = max(0, int(f0.height * 0.22)); img = f0.crop((0, y, 1280, y + 720))
    img = ImageEnhance.Contrast(ImageEnhance.Color(img).enhance(1.25)).enhance(1.12)
    ac = accent(img)
    g = np.linspace(0, 1, H)[:, None]                                   # darken the top (for the text) and the bottom (Shorts UI)
    top = np.clip(1 - g / 0.45, 0, 1) ** 1.2 * 0.78; bot = np.clip((g - 0.50) / 0.09, 0, 1) * 0.98 if shape == "portrait" else np.clip((g - 0.8) / 0.2, 0, 1) * 0.5   # hides the video's own caption band (y>1150) and the Shorts UI
    shade = np.asarray(img).astype(float) * (1 - np.maximum(top, bot))[:, :, None]
    img = Image.fromarray(shade.astype(np.uint8)); d = ImageDraw.Draw(img)
    pad = int(W * 0.07)
    if shape == "portrait":
        fb = fit(big, BIG_FONT, W - 2 * pad - 60, 520, 200); cy = 330
        outlined(d, (W // 2, cy), big, fb, ac, stroke=16)
        fs = fit(small, SMALL_FONT, W - 2 * pad, 104, 64); lines = wrap(small, fs, W - 2 * pad); y = cy + fb.size // 2 + 70
        for ln in lines: outlined(d, (W // 2, y), ln, fs, (255, 255, 255), stroke=9); y += int(fs.size * 1.15)
    else:
        fb = fit(big, BIG_FONT, int(W * 0.46), 340, 140); outlined(d, (pad + int(W * 0.23), 200), big, fb, ac, stroke=12)
        fs = fit(small, SMALL_FONT, int(W * 0.46), 70, 44); y = 200 + fb.size // 2 + 50
        for ln in wrap(small, fs, int(W * 0.46)): outlined(d, (pad + int(W * 0.23), y), ln, fs, (255, 255, 255), stroke=7); y += int(fs.size * 1.15)
    return img


def texts(pilot, m):
    t = m.get("thumbnail") or {}
    big, small = (t.get("big") or "").strip(), (t.get("small") or "").strip()
    if not big:
        mt = re.search(r"\d[\d,.]*\s*(?:[xX×]|%|million|billion|k)?", re.sub(r"[^\w\s,.%×]", " ", m.get("title", "")))
        big = mt.group(0).strip() if mt else ""
    if not small:
        s = re.sub(r"\(.*?\)", " ", m.get("title", "")); s = re.sub(r"[^\w\s?!']", "", s).strip()
        if big: s = re.sub(r"^\s*" + re.escape(big.rstrip()) + r"\s*", "", s, flags=re.I)
        small = re.sub(r"\s+", " ", s).strip()[:34]
    return big[:10].upper(), small[:34].upper()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pilot"); ap.add_argument("--video", required=True); ap.add_argument("--time", type=float)
    a = ap.parse_args(); pilot = Path(a.pilot)
    m = json.loads((pilot / "metadata.json").read_text(encoding="utf-8")); big, small = texts(pilot, m)
    frame, t = best_frame(a.video, a.time)
    out = pilot / "video_out" / "final"; out.mkdir(parents=True, exist_ok=True)
    design(frame, big, small).save(out / "thumbnail.png"); design(frame, big, small, "landscape").save(out / "thumbnail_169.png")
    print(f"thumbnail from the frame at {t:.1f}s: '{big}' / '{small}' -> {out / 'thumbnail.png'} and thumbnail_169.png")


if __name__ == "__main__":
    main()
