"""Biten videoyu GitHub'da taslak sürüm olarak saklar (yalnızca depo sahibi görür) ve yayın sırasına gönderir.
Kullanım: taslak <bölüm> | klasor <bölüm> | yukle <bölüm> <etiket> | gonder <bölüm> <etiket>"""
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
    gh("release", "create", etiket, "--draft", "--title", f"{'Deneme' if etiket.startswith('deneme') else 'Üretiliyor'}: {v['ad']}",
       "--notes", "Yayınlanmadı. Bu taslağı yalnızca depo sahibi görür.")
    print("etiket=" + etiket)
    print("siralar=" + json.dumps(list(range(v.get("parca", 1)))))
    print("uclar=" + json.dumps(list(range(len(v.get("uc_boyut", []))))))


def yukle(etiket):
    subprocess.run(["bash", str(KOK / "uretim/tasi.sh"), "koy", etiket, *(str(b.cikti / f"{b.id}{ek}") for ek in (".mp4", "-kapak.jpg", "-kareler.jpg"))], check=True, cwd=KOK)
    for ad in json.loads(gh("release", "view", etiket, "--json", "assets"))["assets"]:
        if ad["name"].startswith(("parca-", "uc-", "ses.")):
            gh("release", "delete-asset", etiket, ad["name"], "--yes")


def gonder(etiket):
    """Kontrol raporunu taslağa yazar ve sıraya ekleme işini başlatır (onay.yml, yayınla aynı anda çalışmaz). Denemede bunu birlestir.py yapar."""
    gh("release", "edit", etiket, "--draft", "--title", v["ad"], "--notes-file", str(b.cikti / "rapor.md"))
    if os.environ["DENEME"] == "true":
        return
    gh("workflow", "run", "onay.yml", "--ref", "main", "-f", f"bolum={sys.argv[2].strip('/')}", "-f", f"etiket={etiket}")


if is_ == "taslak":
    taslak()
elif is_ == "klasor":
    print(b.cikti)
elif is_ == "yukle":
    yukle(sys.argv[3])
elif is_ == "gonder":
    gonder(sys.argv[3])
