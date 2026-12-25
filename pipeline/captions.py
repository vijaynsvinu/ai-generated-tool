"""Animated, word-synced captions rendered to a transparent band video (PIL -> qtrle), overlaid by compose.
Styles (design specs after Daydream's free templates, rebuilt here; fonts are SIL OFL in assets/fonts/):
  bold      Bricolage 800, short phrase, spoken word turns yellow and pops (default)
  pill      Bricolage 800, sky-blue pill jumps word to word
  editorial Instrument Serif, words blur in, key words larger italic
Placement: centred at y=1345 (70 %), max 700 px wide - clear of the Shorts channel name/title (bottom ~480 px)
and the right-hand buttons (right ~190 px). Scenes must keep their content above y=1270."""
import json, pathlib, re, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS = pathlib.Path(__file__).resolve().parent.parent / "assets" / "fonts"
W, CENTER_Y, MAX_W = 1080, 1345, 700
BAND_TOP, BAND_H = 1180, 340
ACCENT, WHITE, INK = (245, 215, 110), (255, 255, 255), (11, 15, 26)

UNITS = dict(zip("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(), range(20)))
TENS = dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10)))
MULT = {"hundred": 100, "thousand": 1000, "million": 1_000_000}

def _bare(w): return re.sub(r"[^a-z]", "", w.lower())

def spread(words, tiny=0.06):
    """The speech aligner sometimes gives a run of words (almost) no time, and one neighbour all of it: captions then flash past.
    Such a run, together with the word after it, is shared out again by word length. Other words are untouched."""
    out = [dict(w) for w in words]; i = 0
    while i < len(out):
        if out[i]["end"] - out[i]["start"] >= tiny: i += 1; continue
        j = i
        while j < len(out) and out[j]["end"] - out[j]["start"] < tiny: j += 1
        hi = min(j, len(out) - 1)                                      # include the word after the run (it swallowed the time)
        t0 = out[i]["start"]
        while hi < len(out) - 1 and out[hi]["end"] - t0 < 0.2 * (hi - i + 1): hi += 1        # until there is time enough to share
        t1 = out[hi]["end"]
        if j - i >= 2 and t1 - t0 > 0:
            total = sum(len(w["word"]) + 1 for w in out[i:hi + 1]); t = t0
            for w in out[i:hi + 1]:
                d = (t1 - t0) * (len(w["word"]) + 1) / total; w["start"], w["end"] = round(t, 3), round(t + d, 3); t += d
        i = hi + 1
    return out

def digits(words):
    """'four hundred forty thousand' -> '440,000'. A lone 'one' stays a word ('one more fold')."""
    out, i = [], 0
    while i < len(words):
        # 'one point three million' -> '1.3 million' (never '3,000,000')
        if i + 3 < len(words) and _bare(words[i]["word"]) in UNITS and _bare(words[i + 1]["word"]) == "point" \
                and _bare(words[i + 2]["word"]) in UNITS and _bare(words[i + 3]["word"]) in ("thousand", "million"):
            tail = re.search(r"[.,:;?!]*$", words[i + 3]["word"]).group()
            out.append({**words[i], "word": f"{UNITS[_bare(words[i]['word'])]}.{UNITS[_bare(words[i + 2]['word'])]} "
                        f"{_bare(words[i + 3]['word'])}" + tail, "end": words[i + 3]["end"], "key": True})
            i += 4
            continue
        # a year read as two numbers: 'eighteen sixteen' -> '1816', 'nineteen eighty four' -> '1984' (never '34' or '102')
        b0 = _bare(words[i]["word"])
        if i + 1 < len(words) and (b0 in UNITS and 10 <= UNITS[b0] <= 19 or b0 == "twenty") \
                and not re.search(r"[.,:;?!]$", words[i]["word"]):
            b1 = _bare(words[i + 1]["word"]); n = 2; second = None
            if b1 in UNITS and 10 <= UNITS[b1] <= 19: second = UNITS[b1]
            elif b1 in TENS:
                second = TENS[b1]
                if i + 2 < len(words) and not re.search(r"[.,:;?!]$", words[i + 1]["word"]):
                    b2 = _bare(words[i + 2]["word"])
                    if b2 in UNITS and 1 <= UNITS[b2] <= 9: second += UNITS[b2]; n = 3
            if second is not None:
                year = (20 if b0 == "twenty" else UNITS[b0]) * 100 + second
                if 1000 <= year <= 2099:
                    tail = re.search(r"[.,:;?!]*$", words[i + n - 1]["word"]).group()
                    out.append({**words[i], "word": f"{year}" + tail, "end": words[i + n - 1]["end"], "key": True})
                    i += n
                    continue
        j, total, cur, used = i, 0, 0, 0
        while j < len(words):
            b = _bare(words[j]["word"])
            nxt = _bare(words[j + 1]["word"]) if j + 1 < len(words) else ""
            if b in UNITS: cur += UNITS[b]
            elif b in TENS: cur += TENS[b]
            elif b == "hundred" and (used or cur == 0): cur = (cur or 1) * 100
            elif b in ("thousand", "million") and used: total += (cur or 1) * MULT[b]; cur = 0
            elif b == "a" and not used and nxt in MULT: cur = 0
            elif b == "and" and used and (nxt in UNITS or nxt in TENS): pass
            else: break
            used += 1; j += 1
            if re.search(r"[.,:;?!]$", words[j - 1]["word"]):
                more = [_bare(w["word"]) for w in words[j:j + 2]]                # "... thousand, six hundred": the number goes on
                if not (b in ("thousand", "million") and words[j - 1]["word"].endswith(",") and len(more) == 2 and more[0] in UNITS and more[1] == "hundred"): break
        value = total + cur
        # 'two point four five' -> '2.45', 'twelve point two' -> '12.2' (digits spoken one by one after "point")
        if used and j + 1 < len(words) and _bare(words[j]["word"]) == "point" and not re.search(r"[.,:;?!]$", words[j - 1]["word"]):
            k = j + 1
            while k < len(words) and _bare(words[k]["word"]) in UNITS and UNITS[_bare(words[k]["word"])] < 10:
                k += 1
                if re.search(r"[.,:;?!]$", words[k - 1]["word"]): break
            if k > j + 1:
                frac = "".join(str(UNITS[_bare(w["word"])]) for w in words[j + 1:k])
                tail = re.search(r"[.,:;?!]*$", words[k - 1]["word"]).group()
                out.append({**words[i], "word": f"{value:,}.{frac}" + tail, "end": words[k - 1]["end"], "key": True})
                i = k
                continue
        if used and value and not (used == 1 and _bare(words[i]["word"]) == "one"):
            tail = re.search(r"[.,:;?!]*$", words[j - 1]["word"]).group()
            out.append({**words[i], "word": f"{value:,}" + tail, "end": words[j - 1]["end"], "key": True}); i = j
        else:
            out.append(dict(words[i])); i += 1
    return out

KEYWORDS = {"moon", "everest", "space", "doubling", "enormous", "impossible", "double", "trick"}

def chunk(words, maxw, maxchars=18, gap=0.35):
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= maxw or len(" ".join(x["word"] for x in cur)) + len(w["word"]) > maxchars
                    or w["start"] - cur[-1]["end"] > gap or cur[-1]["word"][-1:] in ".?!,:"):
            groups.append(cur); cur = []
        cur.append(w)
    if cur: groups.append(cur)
    return groups

def steady(groups, maxw, maxchars=18, min_s=0.75, max_cps=18):
    """A caption that would flash by (shown under min_s, or faster than max_cps characters a second) takes words from the
    start of the next one, up to maxw+1 words and maxchars+6 characters, never across the end of a sentence.
    Fast speech gets a longer caption, not a blink."""
    gs = [list(g) for g in groups]; i = 0
    text = lambda ws: " ".join(w["word"] for w in ws)
    while i < len(gs) - 1:
        g, nxt = gs[i], gs[i + 1]
        def fast():
            span = nxt[0]["start"] - g[0]["start"]
            return span < min_s or len(text(g)) / max(span, 0.01) > max_cps
        while nxt and fast() and len(g) < maxw + 1 and len(text(g + nxt[:1])) <= maxchars + 6 and g[-1]["word"][-1:] not in ".?!":
            g.append(nxt.pop(0))
        if not nxt: gs.pop(i + 1); continue
        i += 1
    return gs

def font(name, size):
    if name == "bold":
        f = ImageFont.truetype(str(FONTS / "BricolageGrotesque.ttf"), size); f.set_variation_by_name("ExtraBold"); return f
    return ImageFont.truetype(str(FONTS / f"InstrumentSerif-{'Italic' if name == 'italic' else 'Regular'}.ttf"), size)

def word_image(text, f, fill, stroke=0, shadow=True, pad=40):
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    asc, desc = f.getmetrics()
    im = Image.new("RGBA", (r - l + pad * 2, asc + desc + pad * 2))
    if shadow:
        ImageDraw.Draw(im).text((pad - l, pad + 6), text, font=f, fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
        im = im.filter(ImageFilter.GaussianBlur(9))
    ImageDraw.Draw(im).text((pad - l, pad), text, font=f, fill=fill + (255,), stroke_width=stroke, stroke_fill=INK + (255,))
    return im

def ease(p): p = max(0.0, min(1.0, p)); return 1 - (1 - p) ** 3
def back(p): p = max(0.0, min(1.0, p)); return 1 + 2.70158 * (p - 1) ** 3 + 1.70158 * (p - 1) ** 2

def paste(band, im, cx, cy, scale=1.0, alpha=1.0, blur=0.0):
    if alpha <= 0.01: return
    if abs(scale - 1) > 0.004: im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    if blur > 0.3: im = im.filter(ImageFilter.GaussianBlur(blur))
    if alpha < 0.995: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    band.alpha_composite(im, (round(cx - im.width / 2), round(cy - im.height / 2 - BAND_TOP)))

class Phrase:
    """Layout of one caption: word images and centre positions, wrapped to MAX_W."""
    def __init__(self, words, style):
        self.words, self.style = words, style
        size = {"bold": 92, "pill": 74, "editorial": 92}[style]
        while True:
            self.items = []
            for w in words:
                key = w.get("key") or _bare(w["word"]) in KEYWORDS
                text = re.sub(r"[.,:;]$", "", w["word"])
                if style == "editorial":
                    text = text.lower(); f = font("italic", round(size * 1.4)) if key else font("serif", size)
                else:
                    f = font("bold", size)
                self.items.append(dict(text=text, f=f, key=key, w=f.getlength(text), start=w["start"]))
            space = size * (0.36 if style == "pill" else 0.28)
            rows, row, x = [], [], 0.0
            for it in self.items:
                if row and x + space + it["w"] > MAX_W: rows.append((row, x)); row, x = [], 0.0
                x += (space if row else 0) + it["w"]; row.append(it)
            rows.append((row, x))
            if len(rows) <= 2 and max(it["w"] for it in self.items) <= MAX_W: break
            size -= 6
        lh = size * 1.3; y0 = CENTER_Y - lh * (len(rows) - 1) / 2
        for r, (row, width) in enumerate(rows):
            x = (W - width) / 2
            for it in row:
                it["cx"], it["cy"] = x + it["w"] / 2, y0 + r * lh; x += it["w"] + space
        for it in self.items:
            if style == "bold":
                it["img"] = {c: word_image(it["text"], it["f"], c, stroke=7) for c in (WHITE, ACCENT)}
            elif style == "pill":
                it["img"] = {c: word_image(it["text"], it["f"], c, shadow=c == WHITE) for c in (WHITE, INK)}
            else:
                it["img"] = {WHITE: word_image(it["text"], it["f"], (250, 247, 242))}

    def draw(self, t, start, end):
        band = Image.new("RGBA", (W, BAND_H))
        k = ease((t - start) / 0.16); rise = (1 - k) * 36
        spoken = [i for i, it in enumerate(self.items) if it["start"] - 0.08 <= t]
        active = spoken[-1] if spoken else -1
        for i, it in enumerate(self.items):
            p = (t - (it["start"] - 0.08)) / 0.18
            if self.style == "bold":
                on = i == active
                colour = ACCENT if (on or (it["key"] and i < active)) else WHITE
                sc = 0.9 + 0.22 * back(p) - (0.08 * ease((p - 1) / 1.0)) if on else 1.0
                if sc > 1: sc = 1 + (sc - 1) * min(1.0, it["f"].size * 0.28 / max(1.0, it["w"] * 0.14))       # never into the neighbour
                paste(band, it["img"][colour], it["cx"], it["cy"] + rise, sc, k * (1.0 if i <= active else 0.6))
            elif self.style == "pill":
                on = i == active
                if on:
                    sc = 0.85 + 0.15 * back(p); h = it["f"].size * 1.3; w = it["w"] + 40
                    pill = Image.new("RGBA", (round(w) + 20, round(h) + 20))
                    ImageDraw.Draw(pill).rounded_rectangle((10, 10, 10 + w, 10 + h), radius=32, fill=(142, 197, 255, 255))
                    paste(band, pill.rotate(2, resample=Image.BICUBIC, expand=True), it["cx"], it["cy"] + rise, sc, k)
                    paste(band, it["img"][INK].rotate(2, resample=Image.BICUBIC, expand=True), it["cx"], it["cy"] + rise, sc, k)
                else:
                    paste(band, it["img"][WHITE], it["cx"], it["cy"] + rise, 1.0, k)
            else:
                q = ease((t - (it["start"] - 0.08)) / 0.25)
                out = max(0.0, min(1.0, (end - t) / 0.18))
                paste(band, it["img"][WHITE], it["cx"], it["cy"] + (1 - q) * 30, 1.0, q * out, (1 - q) * 14)
        return band

def timeline(words, style, total):
    mw = {"bold": 3, "pill": 4, "editorial": 4}[style]
    gs = steady(chunk(digits(spread(words)), maxw=mw), mw)
    out = []
    for i, g in enumerate(gs):
        start = g[0]["start"] - 0.08
        nxt = gs[i + 1][0]["start"] - 0.08 if i + 1 < len(gs) else total
        out.append((max(0.0, start), min(nxt, g[-1]["end"] + 0.5), g))
    return out

def render(words, out, total, fps=60, style="bold"):
    """Write the transparent caption band video. Returns BAND_TOP (overlay y)."""
    tl = timeline(words, style, total); phrases = [Phrase(g, style) for _, _, g in tl]
    pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{BAND_H}", "-r", str(fps), "-i", "-",
                           "-c:v", "qtrle", str(out)], stdin=subprocess.PIPE)
    empty = bytes(W * BAND_H * 4); i = 0
    for n in range(round(total * fps)):
        t = n / fps
        while i + 1 < len(tl) and t >= tl[i + 1][0]: i += 1
        start, end, _ = tl[i]
        ff.stdin.write(phrases[i].draw(t, start, end).tobytes() if start <= t < end else empty)
    ff.stdin.close()
    if ff.wait(): raise RuntimeError("caption encode failed")
    return BAND_TOP

def still(words, t, total, style):
    for p_start, p_end, g in timeline(words, style, total):
        if p_start <= t < p_end: return Phrase(g, style).draw(t, p_start, p_end)
    return Image.new("RGBA", (W, BAND_H))
