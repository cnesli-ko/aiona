"""Yayın sırası: onaylı bir sonraki videoyu YouTube'a herkese açık yükler.
Sıra (sira.json), açıklamalar ve videolar deponun `videolar` dalında durur, iş onu videolar/ klasörüne açar.
100 MB'tan büyük video ad.mp4.part00, ad.mp4.part01... diye bölünür, burada birleştirilir.
Kullanım: python yayin/yayinla.py short|long [--dry-run]"""
import argparse, datetime, json, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DATA = ROOT / "videolar"
QUEUE = DATA / "sira.json"


def load():
    return json.loads(QUEUE.read_text(encoding="utf-8"))


def save(items):
    QUEUE.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def zamani_geldi(item, an=None):
    """en_erken yazılmışsa video o andan önce yayınlanmaz."""
    return not item.get("en_erken") or datetime.datetime.fromisoformat(item["en_erken"]) <= (an or datetime.datetime.now(datetime.timezone.utc))


def next_item(items, kind):
    """Sıradaki ilk onaylı ve henüz yüklenmemiş video. 'uploading' kalan bir kayıt çift yüklemeyi önlemek için durdurur."""
    for i in items:
        if i["kind"] == kind and i.get("status") == "uploading":
            raise SystemExit(f"{i['id']} yarım kalmış. YouTube Studio'da var mı bak, sonra sira.json'da durumunu düzelt.")
    return next((i for i in items if i["kind"] == kind and i.get("approved") is True and not i.get("video_id") and zamani_geldi(i)), None)


def check(item):
    title = item["title"]
    if len(title) > 100:
        raise SystemExit(f"Başlık 100 karakteri geçiyor: {title}")
    text = (DATA / item["description"]).read_text(encoding="utf-8").strip()
    if "#" in text:
        raise SystemExit("Açıklamada etiket olmamalı, etiketler başlıkta durur.")
    if len(text.encode("utf-8")) > 5000:
        raise SystemExit("Açıklama 5000 baytı geçiyor.")
    return text


def fetch(name, out):
    if (DATA / name).is_file():
        return DATA / name
    parts = sorted(DATA.glob(name + ".part*"))
    if not parts:
        raise SystemExit(f"{name} videolar dalında yok.")
    with open(out / name, "wb") as f:
        for part in parts:
            with open(part, "rb") as p:
                shutil.copyfileobj(p, f)
    return out / name


def commit(message):
    for cmd in (["add", "sira.json"], ["commit", "-m", message], ["pull", "--rebase"], ["push"]):
        subprocess.run(["git", *cmd], check=True, cwd=DATA)


def privacy_of(yt, vid):
    """Videonun YouTube'daki gerçek görünürlüğü. Okunamazsa None."""
    try:
        found = yt.videos().list(part="status", id=vid).execute().get("items", [])
        return found[0]["status"]["privacyStatus"] if found else None
    except Exception as e:
        print("  görünürlük okunamadı:", e)
        return None


def altyazi_yukle(yt, vid, item):
    """altyazi: {"tr": "ad.srt"} yazılmışsa ekler. Video zaten yayında olduğu için hata işi durdurmaz."""
    from googleapiclient.http import MediaFileUpload
    for dil, ad in (item.get("altyazi") or {}).items():
        try:
            media = MediaFileUpload(str(DATA / ad), mimetype="application/octet-stream")
            yt.captions().insert(part="snippet", body={"snippet": {"videoId": vid, "language": dil, "name": ""}}, media_body=media).execute()
            print("  altyazı eklendi:", dil)
        except Exception as e:
            print(f"  altyazı eklenemedi ({dil}), Studio'dan elle eklenebilir:", e)


def show_channel(yt):
    """Anahtarın hangi kanala ait olduğunu yazar. longUploadsStatus 'allowed' ise kanal telefonla doğrulanmıştır."""
    try:
        for c in yt.channels().list(part="snippet,status", mine=True).execute().get("items", []):
            print("Kanal:", c["snippet"]["title"], "|", c["id"], "| longUploadsStatus:", c["status"].get("longUploadsStatus"))
    except Exception as e:
        print("Kanal okunamadı:", e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["short", "long"])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.dry_run:
        from liminal import youtube
        show_channel(youtube.client())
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
    altyazi_yukle(yt, vid, item)
    if privacy not in (None, "public"):
        raise SystemExit(f"Video yüklendi ama herkese açık değil ({privacy}). YouTube Studio'dan kontrol et.")


if __name__ == "__main__":
    main()
