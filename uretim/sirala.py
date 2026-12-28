"""Yayın sırasını (videolar dalındaki sira.json) değiştiren tek üretim programı. Yüklemeyi ve saatleri yayin.yml yapar.
- Üretim bitince (BOLUM ve ETIKET verilir): kontrollerden geçmiş videoyu sıraya ekler ve sahibe haber verir.
- Sahip yorum yazınca (YORUM ve METIN verilir): "dur" sıradaki videoyu durdurur, "devam" yeniden sıraya alır."""
import datetime, json, os, pathlib, re, subprocess, sys
from zoneinfo import ZoneInfo

import yaml

from yayin_kontrol import kontrol

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "yayin"))
from yayinla import zamani_geldi

BEKLEME = datetime.timedelta(hours=12)      # sahibin videoyu görüp durdurabilmesi için
V = KOK / "videolar"
SINIR = 95 * 1024 * 1024
depo, konu = os.environ["GITHUB_REPOSITORY"], os.environ.get("KONU", "")
GUN = "Pazartesi Salı Çarşamba Perşembe Cuma Cumartesi Pazar".split()
AY = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()


def gh(*a, zorunlu=True):
    s = subprocess.run(["gh", *a, "--repo", depo], capture_output=True, text=True)
    if s.returncode and zorunlu:
        raise SystemExit(f"gh {a[0]} {a[1]}: {s.stderr}")
    return s.stdout.strip()


def sira_oku():
    return json.loads((V / "sira.json").read_text(encoding="utf-8"))


def sira_yaz(sira, mesaj):
    (V / "sira.json").write_text(json.dumps(sira, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for c in (["add", "-A"], ["commit", "-m", mesaj], ["pull", "--rebase"], ["push"]):
        subprocess.run(["git", *c], check=True, cwd=V)


def bekliyor(i):
    return i.get("approved") is True and not i.get("video_id") and not i.get("status")


def yayin_ani(sira, id_, simdi=None):
    """yayin.yml'deki saatlere ve sıradaki yerine göre tahmini yayın zamanı. Seçim kuralı yayinla.py ile aynıdır."""
    is_akisi = (KOK / ".github/workflows/yayin.yml").read_text(encoding="utf-8")
    program = yaml.safe_load(is_akisi)[True]["schedule"]            # yaml "on" sözcüğünü True okur
    uzun = re.findall(r"schedule == '([^']+)' && 'long'", is_akisi)
    kind = next(i["kind"] for i in sira if i["id"] == id_)
    saatler = [c for c in program if (c["cron"] in uzun) == (kind == "long")]
    kalan = [i for i in sira if i["kind"] == kind and bekliyor(i)]
    simdi = simdi or datetime.datetime.now(datetime.timezone.utc)
    for g in range(7 * (len(kalan) + 3)):
        for c in saatler:
            dk, sa, _, _, gunler = c["cron"].split()
            t = (simdi.astimezone(ZoneInfo(c.get("timezone", "UTC"))) + datetime.timedelta(days=g)).replace(hour=int(sa), minute=int(dk), second=0, microsecond=0)
            if t <= simdi or not (gunler == "*" or str(t.isoweekday() % 7) in gunler.split(",")):
                continue
            siradaki = next((i for i in kalan if zamani_geldi(i, t)), None)
            if siradaki and siradaki["id"] == id_:
                t = t.astimezone(ZoneInfo("Europe/Istanbul"))
                return f"{t.day} {AY[t.month - 1]} {GUN[t.weekday()]} {t:%H:%M}"
            if siradaki:
                kalan.remove(siradaki)
    return "belli değil"


def temizle(sira):
    """Yayınlanan videoların taslakları ve haber sayfaları artık gerekmez."""
    bitti = [i["id"] for i in sira if i.get("video_id")]
    for r in json.loads(gh("release", "list", "--limit", "100", "--json", "tagName,isDraft", zorunlu=False) or "[]"):
        if r["isDraft"] and any(re.fullmatch(rf"(onay|deneme)-{re.escape(x)}-\d+-\d+", r["tagName"]) for x in bitti):
            gh("release", "delete", r["tagName"], "--yes", zorunlu=False)
    for k in json.loads(gh("issue", "list", "--app", "github-actions", "--state", "open", "--json", "number,body", zorunlu=False) or "[]"):
        m = re.search(r"<!-- uretim (\{.*?\}) -->", k["body"])
        if m and any(re.fullmatch(rf"(onay|deneme)-{re.escape(x)}-\d+-\d+", json.loads(m[1])["etiket"]) for x in bitti):
            gh("issue", "close", str(k["number"]), "--comment", "Bu video yayınlandı.", zorunlu=False)


def kunye_kontrol(k):
    if not re.fullmatch(r"kanallar/[\w-]+/[\w-]+/[\w-]+", k["bolum"]) or not re.fullmatch(r"(onay|deneme)-[\w-]+", k["etiket"]):
        raise SystemExit("Künye bozuk.")
    return k["bolum"], k["etiket"], yaml.safe_load((KOK / k["bolum"] / "bolum.yml").read_text(encoding="utf-8"))


def ekle(bolum, etiket, b, bekleme=None):
    """Videoyu sıraya ekler. Aynı bölüm sırada ya da yayındaysa hiçbir şey yapmaz, bu yüzden iki kez yayınlanamaz."""
    sira = sira_oku()
    if any(i["id"] == b["id"] for i in sira):
        return None
    kontrol(b)
    video, kapak, metin = f"{b['id']}.mp4", f"{b['id']}-kapak.jpg", f"aciklamalar/{b['id']}.txt"
    subprocess.run(["bash", str(KOK / "uretim/tasi.sh"), "al", etiket, str(V), video, kapak], check=True, cwd=KOK)
    if not (V / video).is_file() or not (V / kapak).is_file():
        raise SystemExit("Video ya da kapak dosyası eksik, sıraya eklenmedi.")
    if (V / video).stat().st_size > SINIR:
        subprocess.run(["split", "-b", str(SINIR), "-d", video, video + ".part"], check=True, cwd=V)
        (V / video).unlink()
    (V / metin).write_text(b["aciklama"].strip() + "\n", encoding="utf-8")
    yeni = dict(id=b["id"], kind=b.get("yayin", "short"), title=b["baslik"], description=metin, tags=b["etiketler"], video=video, cover=kapak, approved=True)
    if bekleme:
        yeni["en_erken"] = (datetime.datetime.now(datetime.timezone.utc) + bekleme).isoformat(timespec="seconds")
    sira.append(yeni)
    sira_yaz(sira, f"sıra: {b['id']} eklendi")
    return sira


def uretim_bitti():
    bolum, etiket, b = kunye_kontrol(dict(bolum=os.environ["BOLUM"].strip("/"), etiket=os.environ["ETIKET"]))
    sira = ekle(bolum, etiket, b, BEKLEME)
    if sira is None:
        print("Bu bölüm zaten sırada ya da yayında, bir şey yapılmadı.")
        return
    s = json.loads(gh("release", "view", etiket, "--json", "url,body"))
    if konu:
        gh("issue", "comment", konu, "--body", f"Bu video yayın sırasına girdi. Tahmini yayın: **{yayin_ani(sira, b['id'])}** (İstanbul). Durdurmak için buraya `dur` yaz.")
    else:
        gh("issue", "create", "--title", f"Yayın sırasında: {b['ad']}", "--body", f"""@{depo.split('/')[0]}, **{b['ad']}** kontrollerden geçti ve yayın sırasına girdi. Bir şey yapmazsan kendiliğinden yayınlanır.

**Tahmini yayın:** {yayin_ani(sira, b['id'])} (İstanbul)

▶️ [Videoyu, kapağı ve kareleri aç]({s['url']}) (sayfayı yalnızca sen görebilirsin, videoya dokununca iner)

**Başlık:** {b['baslik']}

**Durdurmak için** bu sayfaya `dur` yaz. Sonra yeniden yayına almak için `devam` yaz.

{s['body']}

<!-- uretim {json.dumps(dict(bolum=bolum, etiket=etiket))} -->""")
    temizle(sira)


def yorum_geldi():
    yorum = os.environ["YORUM"].strip().strip(".!`").replace("İ", "i").replace("I", "ı").lower()
    dur, devam = yorum in ("dur", "durdur", "iptal", "ıptal", "ret"), yorum == "devam"
    onay = yorum in ("onay", "onaylıyorum", "onayladım")
    if not (dur or devam or onay):
        print("Komut değil, bir şey yapılmadı.")
        return
    bolum, etiket, b = kunye_kontrol(json.loads(re.search(r"<!-- uretim (\{.*?\}) -->", os.environ["METIN"]).group(1)))
    yaz = lambda m: gh("issue", "comment", konu, "--body", m)
    sira = sira_oku()
    i = next((x for x in sira if x["id"] == b["id"]), None)
    if i is None:
        if dur:
            yaz("Tamam, bu video yayın sırasına girmeyecek.")
        else:
            yaz(f"Video yayın sırasına girdi. Tahmini yayın: **{yayin_ani(ekle(bolum, etiket, b), b['id'])}** (İstanbul).")
    elif i.get("video_id"):
        yaz(f"Bu video zaten yayında: https://youtu.be/{i['video_id']}\n\nKaldırmak istersen YouTube Studio'da görünürlüğünü **Gizli** yap.")
    elif i.get("status"):
        yaz("Bu video şu anda YouTube'a yükleniyor, artık buradan durdurulamıyor. İstemiyorsan YouTube Studio'da görünürlüğünü **Gizli** yap.")
    elif dur and not i.get("durduruldu"):
        i.update(approved=False, durduruldu=True)
        sira_yaz(sira, f"sıra: {b['id']} durduruldu")
        yaz("Durdurdum, bu video yayınlanmayacak. Fikrini değiştirirsen `devam` yaz.")
    elif devam and i.get("durduruldu"):
        del i["durduruldu"]
        i["approved"] = True
        sira_yaz(sira, f"sıra: {b['id']} yeniden sırada")
        yaz(f"Video yeniden sırada. Tahmini yayın: **{yayin_ani(sira, b['id'])}** (İstanbul).")
    else:
        yaz("Bu video durdurulmuş. Yayına almak için `devam` yaz." if i.get("durduruldu") else "Bu video zaten yayın sırasında, bir şey değiştirmedim.")


if __name__ == "__main__":
    yorum_geldi() if os.environ.get("YORUM") else uretim_bitti()
