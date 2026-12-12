"""Upload a video to YouTube as PRIVATE. Needs OAuth client (client_secret.json) from Google Cloud.
Refuses to upload unless the signed-in channel is CHANNEL_ID. Uploads are always PRIVATE."""
import json, os, sys, pathlib
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]
CHANNEL_ID = "UChgURSd_KjhgdC8jtNZRaPA"

def creds():
    tok, sec = pathlib.Path(os.getenv("YT_TOKEN", "token.json")), os.getenv("YT_CLIENT_SECRET", "client_secret.json")
    if tok.exists(): return Credentials.from_authorized_user_file(tok, SCOPES)
    c = InstalledAppFlow.from_client_secrets_file(sec, SCOPES).run_local_server(port=0)
    tok.write_text(c.to_json()); return c

def upload(video, meta):
    yt = build("youtube", "v3", credentials=creds())
    mine = [c["id"] for c in yt.channels().list(part="id", mine=True).execute().get("items", [])]
    if CHANNEL_ID not in mine:
        sys.exit(f"signed in to channel(s) {mine}, not {CHANNEL_ID}; delete token.json and choose the right channel")
    body = {"snippet": {"title": meta["title"], "description": meta["description"],
                        "tags": meta.get("tags", []), "categoryId": meta.get("categoryId", "27")},  # 27 = Education
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": bool(meta.get("ai_disclosure", False))}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(video, chunksize=-1, resumable=True))
    resp = None
    while resp is None: _, resp = req.next_chunk()
    return resp["id"]

if __name__ == "__main__":
    vid = upload(sys.argv[1], json.loads(pathlib.Path(sys.argv[2]).read_text()))
    print(vid)
