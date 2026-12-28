"""Sayfayı tarayıcıda açar, saatini kare kare ilerletip her kareyi JPEG olarak kaydeder."""
import json, os
from concurrent.futures import ProcessPoolExecutor

from ortak import KOK

SIRA = os.cpu_count() or 2


def sayfa_yaz(b, c):
    k, v, motor = b.kanal, b.veri, KOK / "uretim" / "rehber"
    tl = dict(c, renk=k["renk"], figur=(b.kanal_yolu / "figur").as_uri(), ozet=v["ozet"])
    html = (motor / "sablon.html").read_text(encoding="utf-8")
    yaz = dict(k["renk"], ad=v["ad"], KANAL=b.kanal_yolu.as_uri(), BOLUM=b.yol.as_uri(), MOTOR=motor.as_uri(), kapak_ust=v["kapak"][0], kapak_alt=v["kapak"][1],
               serit_sol=v["serit"][0], serit_sag=v["serit"][1], SAYFALAR=(b.yol / "sayfalar.html").read_text(encoding="utf-8"),
               TL=json.dumps(tl, ensure_ascii=False).replace("</", "<\\/"))
    for ad, deger in yaz.items():
        html = html.replace("{{" + ad + "}}", deger)
    yol = b.cikti / "sayfa.html"
    yol.write_text(html, encoding="utf-8")
    return yol


def _cek(adres, klasor, isler):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        s = tarayici.new_page(viewport={"width": 1080, "height": 1920})
        hatalar = []
        s.on("pageerror", lambda e: hatalar.append(str(e)))
        s.on("requestfailed", lambda r: hatalar.append("Dosya açılmadı: " + r.url))
        s.goto(adres)
        s.evaluate("""async()=>{for(const f of['20px A','500 20px I','600 20px I','700 20px I'])if(!(await document.fonts.load(f,'AĞş')).length)throw Error('Yazı tipi yok: '+f);
            for(const i of document.images)await i.decode()}""")
        for ad, t in isler:
            s.evaluate("t=>render(t)", t)
            if hatalar:
                raise RuntimeError(hatalar[0])
            s.screenshot(path=f"{klasor}/{ad}.jpg", type="jpeg", quality=95)
        tarayici.close()


def cek(yol, klasor, isler):
    """isler: (dosya adı, saniye) listesi. İşlemci sayısı kadar tarayıcı aynı anda çalışır."""
    klasor.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(SIRA) as h:
        for f in [h.submit(_cek, yol.as_uri(), str(klasor), isler[k::SIRA]) for k in range(min(SIRA, len(isler)))]:
            f.result()
