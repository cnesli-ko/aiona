"""İzleyici seçimi: son PORTALS videosunun yorumlarında A mı B mi daha çok yazılmış, sayar."""
import re
from .idea import history

def winning_choice(yt) -> str:
    last = next((h for h in reversed(history()) if h.get("choice") and h.get("video_id")), None)
    if not last:
        return ""
    votes = {"A": 0, "B": 0}
    try:
        res = yt.commentThreads().list(part="snippet", videoId=last["video_id"], maxResults=100,
                                       textFormat="plainText").execute()
    except Exception:
        return ""
    for item in res.get("items", []):
        t = item["snippet"]["topLevelComment"]["snippet"]["textDisplay"].strip().upper()
        m = re.match(r"^(?:DOOR\s*)?([AB])\b", t)
        if m:
            votes[m.group(1)] += 1
    if not any(votes.values()):
        return ""
    return last["choice"]["A" if votes["A"] >= votes["B"] else "B"]
