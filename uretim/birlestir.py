"""Deneme videosu kontrollerden geçen yeni bölümü ana dala alır ve denemede yapılan videoyu yayın sırasına gönderir.
Yalnızca yeni bölüm klasörü ekleyen değişiklik istekleri kendiliğinden birleşir. Başka bir dosyaya dokunan istek sahibini bekler.
Ortam: KOSU (deneme çalışmasının numarası), BAS (denenen kayıt). Kullanım: birlestir.py [--dene]"""
import json, os, re, subprocess, sys

import yaml

depo, bas, kosu = os.environ["GITHUB_REPOSITORY"], os.environ["BAS"], os.environ["KOSU"]
DENE = "--dene" in sys.argv


def gh(*a):
    s = subprocess.run(["gh", *a], capture_output=True, text=True)
    if s.returncode:
        raise SystemExit(f"gh {' '.join(a[:4])}: {s.stderr}")
    return s.stdout.strip()


def api(yol, *a):
    return json.loads(gh("api", f"repos/{depo}/{yol}", *a) or "null")


def sahibini_bekler(neden):
    print("Kendiliğinden birleştirilmedi:", neden)
    raise SystemExit(0)


def yeni_bolumler(dosyalar):
    """Hepsi yeni bölüm klasörlerinin içindeyse klasörleri, değilse boş liste verir."""
    klasor = {d["filename"].rsplit("/", 1)[0] for d in dosyalar
              if d["status"] == "added" and re.fullmatch(r"kanallar/[\w-]+/(?!kit/)[\w-]+/[\w-]+/bolum\.yml", d["filename"])}
    icinde = all(d["status"] == "added" and any(d["filename"].startswith(k + "/") for k in klasor) for d in dosyalar)
    return sorted(klasor) if icinde else []


def dosya_listesi(no):
    hepsi = []
    for sayfa in range(1, 31):
        s = api(f"pulls/{no}/files?per_page=100&page={sayfa}")
        hepsi += s
        if len(s) < 100:
            return hepsi
    sahibini_bekler("çok fazla dosya var")


def taslak(id_, surumler):
    """Bu denemenin, videosu yüklenmiş en son taslağı."""
    uygun = [(int(m[1]), r["tag_name"]) for r in surumler if r["draft"]
             and (m := re.fullmatch(rf"deneme-{re.escape(id_)}-{kosu}-(\d+)", r["tag_name"]))
             and {f"{id_}.mp4", f"{id_}-kapak.jpg"} <= {x["name"] for x in r["assets"]} and "✅" in (r["body"] or "")]
    return max(uygun)[1] if uygun else None


def main():
    # istek kapanmışsa da bulunur: yarıda kalan iş yeniden çalıştırılınca kaldığı yerden sürer
    istek = next((p for p in api(f"commits/{bas}/pulls") if p["head"]["sha"] == bas and p["base"]["ref"] == "main"), None)
    if not istek:
        sahibini_bekler("denenen kayıt artık isteğin son hali değil")
    p = api(f"pulls/{istek['number']}")
    no, sahip = p["number"], depo.split("/")[0]
    if (p["head"]["repo"] or {}).get("full_name") != depo or p["user"]["login"] != sahip:
        sahibini_bekler("istek sahibin hesabından gelmiyor")
    if p["merged"] and p["merged_by"]["login"] != "github-actions[bot]":
        sahibini_bekler("elle birleştirilmiş, video ana dalda üretiliyor")
    if not p["merged"] and p["state"] != "open":
        sahibini_bekler("istek kapatılmış")
    if p["draft"]:
        sahibini_bekler("istek taslak durumunda")
    klasorler = yeni_bolumler(dosya_listesi(no))
    if not klasorler:
        sahibini_bekler("yeni bölüm dışında bir şey de değişiyor")
    surumler, isler = api("releases?per_page=100"), []
    for k in klasorler:
        b = yaml.safe_load(gh("api", f"repos/{depo}/contents/{k}/bolum.yml?ref={bas}", "-H", "Accept: application/vnd.github.raw"))
        if b.get("kuyrukta"):
            sahibini_bekler(f"{k} sıraya elle eklenecek")
        etiket = taslak(b["id"], surumler)
        if not etiket:
            raise SystemExit(f"{k} için kontrollerden geçmiş deneme videosu bulunamadı.")
        isler.append((k, etiket))
    print(f"İstek {no}:", isler)
    if DENE:
        return
    if not p["merged"]:                       # sha: denemeden sonra yeni bir şey eklendiyse GitHub birleştirmeyi reddeder
        gh("api", "-X", "PUT", f"repos/{depo}/pulls/{no}/merge", "-f", f"sha={bas}", "-f", "merge_method=merge")
    for k, etiket in isler:
        gh("workflow", "run", "onay.yml", "--repo", depo, "--ref", "main", "-f", f"bolum={k}", "-f", f"etiket={etiket}")


if __name__ == "__main__":
    main()
