"""OPTIONAL second opinion on the picture and sound from Google's Gemini API. OFF by default. NEVER RUN OR TESTED.

    python -m pipeline.loop topics/<topic> --gemini        (needs GEMINI_API_KEY set in your own environment)

WARNING: this SENDS THE WHOLE VIDEO TO GOOGLE. On the free tier Google may use it to improve its products and human
reviewers may see it (Gemini API Additional Terms); on the paid tier it is not used for improvement. Read the terms.
Set the key yourself; never paste it into a chat or a file in this repo.
The answer is advice for a person: it is stored in review.json under "second_opinion" and the loop never acts on it.
Request shape from the Interactions API docs as read on 2026-12-14; GEMINI_MODEL overrides the model.
"""
import base64, json, os, pathlib

URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODEL = "gemini-3.8-flash"
MAX_BYTES = 14 * 1024 * 1024      # base64 keeps the request under the 20 MB inline limit
WARNING = "WARNING: sending the video to Google (Gemini). On the free tier it may be used for training and seen by human reviewers."
PROMPT = ("You are reviewing a 9:16 educational Short, picture and sound. List concrete problems with timestamps: words that are hard "
          "to understand, music fighting the voice, sound effects that feel wrong, captions hard to read, dull stretches. "
          "Say when you are unsure. Do not approve the video.")


def texts(node):
    """every 'text' string in the response, whatever its exact shape."""
    if isinstance(node, dict):
        return ([node["text"]] if isinstance(node.get("text"), str) else []) + [t for v in node.values() for t in texts(v)]
    if isinstance(node, list):
        return [t for v in node for t in texts(v)]
    return []


def critique(video, post=None):
    key = os.environ.get("GEMINI_API_KEY")
    if not key: raise SystemExit("--gemini needs GEMINI_API_KEY in your environment (set it yourself; do not paste it into chat). Nothing was sent.")
    data = pathlib.Path(video).read_bytes()
    if len(data) > MAX_BYTES: raise SystemExit(f"video is {len(data) / 1e6:.0f} MB, over the inline limit; nothing was sent")
    if post is None:
        import requests
        post = requests.post
    print(WARNING, flush=True)
    model = os.environ.get("GEMINI_MODEL", MODEL)
    r = post(URL, headers={"x-goog-api-key": key, "Content-Type": "application/json"}, timeout=300,
             json={"model": model, "input": [{"type": "text", "text": PROMPT},
                                             {"type": "video", "data": base64.b64encode(data).decode(), "mime_type": "video/mp4"}]})
    if r.status_code != 200: raise SystemExit(f"Gemini request failed: HTTP {r.status_code}")
    return {"model": model, "text": "\n".join(texts(r.json())) or "(no text in the reply)"}


def add_to_review(rdir):
    rdir = pathlib.Path(rdir); f = rdir / "review.json"
    review = json.loads(f.read_text(encoding="utf-8"))
    review["second_opinion"] = critique(rdir / "final.mp4")
    f.write_text(json.dumps(review, indent=1), encoding="utf-8")
