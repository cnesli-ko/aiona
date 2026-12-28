"""Yayın sırasını durduracak hataları önceden yakalar. Kurallar yayin/yayinla.py ile aynı."""


def kontrol(b):
    hata = []
    aciklama = b.get("aciklama", "").strip()
    if not b.get("baslik") or len(b["baslik"]) > 100:
        hata.append("Başlık boş ya da 100 karakterden uzun.")
    if not aciklama or len(aciklama.encode("utf-8")) > 5000:
        hata.append("Açıklama boş ya da 5000 bayttan uzun.")
    if "#" in aciklama:
        hata.append("Açıklamada etiket (#) olmamalı, etiketler başlıkta durur.")
    if b.get("yayin", "short") not in ("short", "long"):
        hata.append("yayin alanı short ya da long olmalı.")
    if hata:
        raise SystemExit("Yayın kontrolü: " + " ".join(hata))
