"""Yayın sırası: onaylı bir sonraki videoyu GitHub Release'ten indirip YouTube'a herkese açık yükler.
Kullanım: python yayin/yayinla.py short|long [--dry-run]"""
import argparse, datetime, json, os, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
QUEUE = ROOT / "yayin" / "sira.json"
RELEASE = "videolar"


def load():
    return json.loads(QUEUE.read_text(encoding="utf-8"))


def save(items):
    QUEUE.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def next_item(items, kind):
    """Sıradaki ilk onaylı ve henüz yüklenmemiş video. 'uploading' kalan bir kayıt çift yüklemeyi önlemek için durdurur."""
    for i in items:
        if i["kind"] == kind and i.get("status") == "uploading":
            raise SystemExit(f"{i['id']} yarım kalmış. YouTube Studio'da var mı bak, sonra sira.json'da durumunu düzelt.")
    return next((i for i in items if i["kind"] == kind and i.get("approved") is True and not i.get("video_id")), None)


def check(item):
    title = item["title"]
    if len(title) > 100:
        raise SystemExit(f"Başlık 100 karakteri geçiyor: {title}")
    text = (ROOT / "yayin" / item["description"]).read_text(encoding="utf-8").strip()
    if "#" in text:
        raise SystemExit("Açıklamada etiket olmamalı, etiketler başlıkta durur.")
    if len(text.encode("utf-8")) > 5000:
        raise SystemExit("Açıklama 5000 baytı geçiyor.")
    return text


def fetch(name, out):
    subprocess.run(["gh", "release", "download", RELEASE, "--pattern", name, "--dir", str(out), "--clobber"], check=True)
    return out / name


def commit(message):
    subprocess.run(["git", "add", str(QUEUE)], check=True, cwd=ROOT)
    subprocess.run(["git", "commit", "-m", message], check=True, cwd=ROOT)
    subprocess.run(["git", "pull", "--rebase"], check=True, cwd=ROOT)
    subprocess.run(["git", "push"], check=True, cwd=ROOT)


def privacy_of(yt, vid):
    """Videonun YouTube'daki gerçek görünürlüğü. Okunamazsa None."""
    try:
        found = yt.videos().list(part="status", id=vid).execute().get("items", [])
        return found[0]["status"]["privacyStatus"] if found else None
    except Exception as e:
        print("  görünürlük okunamadı:", e)
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["short", "long"])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    items = load()
    item = next_item(items, a.kind)
    if not item:
        print(f"Sırada onaylı {a.kind} yok, bir şey yüklenmedi.")
        return
    text = check(item)
    print("Sıradaki:", item["id"], "|", item["title"])
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    video = fetch(item["video"], out)
    cover = fetch(item["cover"], out) if item.get("cover") else None
    if a.dry_run:
        print("Dosyalar yerinde, deneme bitti. Bir şey yüklenmedi.")
        return
    from google.auth.exceptions import RefreshError
    from googleapiclient.errors import HttpError
    from liminal import youtube
    yt = youtube.client()
    item["status"] = "uploading"
    save(items)
    commit(f"yayin: {item['id']} yükleniyor")
    try:
        vid = youtube.upload(yt, video, item["title"], text, item.get("tags", []), cover, privacy="public")
    except (HttpError, RefreshError) as e:
        # YouTube 4xx ile açıkça reddettiyse video oluşmadı: sıraya geri koy. Diğer hatalarda 'uploading' kalır.
        if isinstance(e, RefreshError) or 400 <= e.resp.status < 500:
            del item["status"]
            save(items)
            commit(f"yayin: {item['id']} yüklenemedi, sıraya geri döndü")
        raise
    item.update(status="published", video_id=vid, published_at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"))
    privacy = privacy_of(yt, vid)
    if privacy:
        item["privacy"] = privacy
    save(items)
    print(f"Yüklendi: https://youtu.be/{vid} (görünürlük: {privacy or 'bilinmiyor'})")
    commit(f"yayin: {item['id']} yayınlandı")
    if privacy not in (None, "public"):
        raise SystemExit(f"Video yüklendi ama herkese açık değil ({privacy}). YouTube Studio'dan kontrol et.")


if __name__ == "__main__":
    main()
