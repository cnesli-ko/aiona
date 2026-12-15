"""YouTube Data API ile yükleme. Kimlik bilgileri GitHub Secrets'tan ortam değişkeni olarak gelir."""
import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"]

def client():
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
                        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                        token_uri="https://oauth2.googleapis.com/token", scopes=SCOPES)
    return build("youtube", "v3", credentials=creds, cache_discovery=False)

def upload(yt, path, title, description, tags, thumbnail=None, privacy=None, synthetic=True) -> str:
    privacy = privacy or os.environ.get("YT_PRIVACY", "public")
    body = {
        "snippet": {"title": title[:100], "description": description[:4900], "tags": tags[:15],
                    "categoryId": "19", "defaultLanguage": "en", "defaultAudioLanguage": "en"},
        # containsSyntheticMedia: YouTube'un yapay zeka / sentetik içerik beyanı
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": synthetic},
    }
    media = MediaFileUpload(str(path), chunksize=16 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print(f"  yükleniyor %{int(status.progress() * 100)}")
    vid = resp["id"]
    if thumbnail:
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumbnail))).execute()
        except Exception as e:  # kanal telefonla doğrulanmadıysa kapak yüklenemez
            print("  kapak görseli yüklenemedi:", e)
    return vid
