"""Streamer-incident videos: an animated retelling of a PUBLIC, well-reported incident, only for streamers on our short list.

    list (docs/streamers.json, at most 12, chosen by the user)  ->  idea (incident + 2 independent sources)  ->  the normal pipeline

Guardrails that code can check live here; the judgement rules are in skill shorts-streamer-stories. The animation is an original
dramatization with original characters: no stream clips, no logos, no real footage, no licensed music."""
import json, re
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "docs" / "streamers.json"
MAX_STREAMERS = 12
CATEGORY = "Streamer incidents (animated)"
DISCLOSURE = "animated dramatization"     # must appear in the description
# Topics we never retell, however viral: crime, abuse, sexual conduct, minors, death, self-harm, illness, legal cases, politics, hate.
SENSITIVE = re.compile(r"\b(arrest\w*|assault\w*|abus\w*|rape\w*|sexual\w*|harass\w*|grooming|pedo\w*|minor|underage|child\w*|kid\w*|suicid\w*|self[- ]harm|die[sd]?|death|dead|kill\w*|murder\w*|overdose|cancer|illness|disease|lawsuit|sued|court|trial|convict\w*|prison|jail|fraud|scam\w*|racis\w*|slur|nazi|terror\w*|shoot\w*|politic\w*|election|diagnos\w*|rehab|addict\w*|divorce|affair|cheat\w*)\b", re.I)


def load():
    try: d = json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError): return []
    return [s for s in d.get("streamers", []) if s.get("name")][:MAX_STREAMERS]


def names(): return [s["name"] for s in load()]


def is_streamer_category(cat):
    return CATEGORY.lower().split(" (")[0] in str(cat).lower()


def category_entry(done_count=0):
    return {"name": CATEGORY, "description": "Animated, original-character dramatizations of well-reported public incidents of the streamers on our list (the format of the viral 'toon' retellings), as long as the story needs, a twist and a punchline",
            "why_now": "short animated streamer-story retellings are drawing hundreds of thousands of views per Short (reference: a 34 s toon retelling with 357K views)", "made_so_far": done_count,
            "risk": "real people: only documented public incidents, 2+ independent sources, no sensitive topics, clearly labelled dramatization; wrong or unfair portrayal harms a real person and the channel"}


def brief():
    n = names()
    if not n: return None
    return (f"This category is STREAMER INCIDENTS. Only these streamers may be used (one per idea, exactly as spelled): {', '.join(n)}.\n"
            f"Use WebSearch for each streamer's recent PUBLIC, light-hearted, widely reported incidents (a stunt that went wrong, a funny misunderstanding, a surprising purchase or bet, an unexpected result, a viral moment). "
            f"Each idea needs: streamer (from the list), incident_date, sources (at least TWO URLs from DIFFERENT reputable outlets or the streamer's own public post), and a story with a setup, an escalation, a twist and a punchline. "
            f"A line is only a quote if a source prints it; otherwise it is dramatized dialogue and the video says so. NEVER choose: crime, abuse, sexual conduct, minors, death, self-harm, illness, lawsuits or court cases, politics, hate, "
            f"private individuals, the streamer's family or relationships, anything a source calls an allegation or rumour, or anything where the streamer is mocked for a private matter. If you cannot find 10 safe incidents, return fewer "
            f"and say so in the idea's trend_evidence. kind is 'trending' for all of them; novelty_evidence = 'n/a'.")


def problems(idea):
    """Checks for an idea of the streamer category. -> list of strings (empty = fine)."""
    out = []; ok = {n.lower() for n in names()}
    if str(idea.get("streamer", "")).lower() not in ok: out.append(f"streamer {idea.get('streamer')!r} is not on docs/streamers.json")
    src = idea.get("sources") or []
    hosts = {urlparse(u).netloc.lower().removeprefix("www.") for u in src if isinstance(u, str) and u.startswith("http")}
    if len(hosts) < 2: out.append("needs sources from at least 2 different sites (URLs)")
    if not idea.get("incident_date"): out.append("needs incident_date")
    text = " ".join(str(idea.get(k, "")) for k in ("title", "hook", "key_number", "visual_plan", "why_viral"))
    hit = SENSITIVE.search(text)
    if hit: out.append(f"mentions a topic we never retell ('{hit.group(0)}'): choose another incident")
    return out


def script_problems(script):
    """script.json of a streamer video must carry the incident block and mark itself as a dramatization."""
    inc = script.get("incident") or {}; out = []
    if inc.get("streamer") not in names(): out.append("incident.streamer must be a streamer on docs/streamers.json")
    hosts = {urlparse(u).netloc.lower().removeprefix("www.") for u in inc.get("sources", []) if isinstance(u, str) and u.startswith("http")}
    if len(hosts) < 2: out.append("incident.sources: at least 2 URLs from different sites")
    if inc.get("dramatized") is not True: out.append("incident.dramatized must be true (the video is an original animated dramatization, not real footage)")
    text = " ".join(b["text"] for b in script.get("beats", []))
    hit = SENSITIVE.search(text)
    if hit: out.append(f"the narration contains '{hit.group(0)}': a topic we never retell. Rewrite or choose another incident")
    return out
