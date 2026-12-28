"""Biten videoyu GitHub'da taslak sürüm olarak saklar (yalnızca depo sahibi görür) ve sahibe onay konusu açar. Hiçbir şey yayınlamaz.
Kullanım: taslak <bölüm> | klasor <bölüm> | yukle <bölüm> <etiket> | konu <bölüm> <etiket>"""
import json, os, subprocess, sys

from ortak import KOK, Bolum
from yayin_kontrol import kontrol

is_, b = sys.argv[1], Bolum(sys.argv[2])
v, depo = b.veri, os.environ.get("GITHUB_REPOSITORY", "")
kontrol(v)


def gh(*a):
    s = subprocess.run(["gh", *a, "--repo", depo], capture_output=True, text=True)
    if s.returncode:
        raise SystemExit(f"gh {a[0]} {a[1]}: {s.stderr}")
    return s.stdout.strip()


def taslak():
    etiket = f"{'deneme' if os.environ['DENEME'] == 'true' else 'onay'}-{b.id}-{os.environ['GITHUB_RUN_NUMBER']}-{os.environ['GITHUB_RUN_ATTEMPT']}"
    gh("release", "create", etiket, "--draft", "--title", f"{'Deneme' if etiket.startswith('deneme') else 'Onay bekliyor'}: {v['ad']}",
       "--notes", "Yayınlanmadı. Bu taslağı yalnızca depo sahibi görür.")
    print("etiket=" + etiket)
    print("siralar=" + json.dumps(list(range(v.get("parca", 1)))))
    print("uclar=" + json.dumps(list(range(len(v.get("uc_boyut", []))))))


def yukle(etiket):
    subprocess.run(["bash", str(KOK / "uretim/tasi.sh"), "koy", etiket, *(str(b.cikti / f"{b.id}{ek}") for ek in (".mp4", "-kapak.jpg", "-kareler.jpg"))], check=True, cwd=KOK)
    for ad in json.loads(gh("release", "view", etiket, "--json", "assets"))["assets"]:
        if ad["name"].startswith(("parca-", "uc-", "ses.")):
            gh("release", "delete-asset", etiket, ad["name"], "--yes")


def konu(etiket):
    adres = json.loads(gh("release", "view", etiket, "--json", "url"))["url"]
    kunye = json.dumps(dict(bolum=sys.argv[2].strip("/"), etiket=etiket))
    rapor = (b.cikti / "rapor.md").read_text(encoding="utf-8")
    print(gh("issue", "create", "--title", f"Onayını bekliyor: {v['ad']}", "--body", f"""@{depo.split('/')[0]}, **{v['ad']}** hazır.

▶️ [Videoyu, kapağı ve kareleri aç]({adres}) (sayfayı yalnızca sen görebilirsin, videoya dokununca iner)

**Başlık:** {v['baslik']}

**Beğendiysen** bu sayfaya `onay` yaz, video yayın sırasına girer. **Beğenmediysen** `ret` yaz.

{rapor}

<!-- uretim {kunye} -->"""))


if is_ == "taslak":
    taslak()
elif is_ == "klasor":
    print(b.cikti)
elif is_ == "yukle":
    yukle(sys.argv[3])
elif is_ == "konu":
    konu(sys.argv[3])
