"""Kendi çizim programı olan bölümler (uzun uyku videoları, hikâyeler). Bölümün film.py dosyası W, H, FPS ve frame(t) verir.
Kullanım: python uretim/film.py uc <bölüm> <sıra>         uc_boyut listesindeki bir 3D işini yapar
          python uretim/film.py ses <bölüm>               sesi ve zaman çizelgesini üretir
          python uretim/film.py parca <bölüm> <sıra>      filmin bir parçasını çizer (her parça ayrı bilgisayarda çalışabilir)
          python uretim/film.py birlestir <bölüm>         parçaları ve sesi birleştirir, kontrol eder"""
import argparse, importlib.util, json, os, re, shlex, subprocess, sys, tarfile
from concurrent.futures import ProcessPoolExecutor

from kusur import kosullar as kusur_kosullari
from ortak import MODEL, Bolum
from yayin_kontrol import kontrol

RENK = ["-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
CEVIR = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"


def ortam(b):
    """Bölüm programlarının gördüğü klasörler."""
    for ad in ("ses", "uc/k", "uc/t"):
        (b.cikti / ad).mkdir(parents=True, exist_ok=True)
    os.environ.update(BOLUM_YOLU=str(b.yol), SES_CIKTI=str(b.cikti / "ses"), UC_CIKTI=str(b.cikti / "uc"), KOKORO=str(MODEL / "kokoro-multi-lang-v1_0"))


def calistir(b, komut):
    print(komut, flush=True)
    subprocess.run([sys.executable, *shlex.split(komut)], check=True, cwd=b.yol)


def sozleri_dinle(b):
    """Ses programı lines/metin.json yazdıysa ([{"wav", "metin"}]) her cümle geri dinlenir. Kısa videoda bu dosya şarttır, konuşma yoksa bolum.yml'e anlatim: false yazılır."""
    liste = b.cikti / "ses/lines/metin.json"
    if not liste.is_file():
        if b.veri.get("yayin", "short") == "short" and b.veri.get("anlatim") is not False:
            raise SystemExit("Seslendirme denetlenemiyor: ses programı lines/metin.json yazmalı.")
        return
    import soundfile as sf
    from dinle import ESIK, dinle
    oran, farklar = dinle((*sf.read(liste.parent / k["wav"]), k["metin"]) for k in json.loads(liste.read_text(encoding="utf-8")))
    print(f"Anlaşılan söz: %{100 * oran:.0f}", farklar)
    (b.cikti / "ses/dinleme.json").write_text(json.dumps(dict(oran=oran, farklar=farklar), ensure_ascii=False), encoding="utf-8")
    if oran <= ESIK:
        raise SystemExit("Seslendirme anlaşılmıyor, video üretilmedi.")


def paketle(b):
    """Diğer bilgisayarlara yalnızca bitmiş ses ve zaman dosyaları gider."""
    ses = b.cikti / "ses"
    with tarfile.open(b.cikti / "ses.tar", "w") as t:
        for d in [ses / b.veri["ses"]["dosya"], *sorted(ses.glob("*.json"))]:
            t.add(d, f"ses/{d.name}")


def ciz(yol, dosya, bas, son, crf, kapak):
    """[bas, son) karelerini çizer. Kapak yalnızca filmin ilk üç karesinde görünür."""
    os.environ["OMP_NUM_THREADS"] = "1"
    import cv2
    cv2.setNumThreads(1)
    sys.path.insert(0, yol)
    tarif = importlib.util.spec_from_file_location("bolum_filmi", os.path.join(yol, dosya["film"]))
    f = importlib.util.module_from_spec(tarif)
    tarif.loader.exec_module(f)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{f.W}x{f.H}", "-r", str(f.FPS), "-i", "-",
                          "-vf", CEVIR, "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-g", str(2 * f.FPS), "-threads", "1", *RENK, dosya["cikti"]], stdin=subprocess.PIPE)
    for n in range(bas, son):
        if n < 3 and kapak:
            kare = cv2.imread(kapak)[..., ::-1]
            if kare.shape[:2] != (f.H, f.W):
                raise ValueError(f"Kapak {f.W}x{f.H} olmalı")
        else:
            kare = f.frame(n / f.FPS)
        p.stdin.write(kare.tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg durdu")
    return dosya["cikti"]


def kare_sayisi(b, fps):
    """Süre bolum.yml içinde yazılıdır ya da sesin ürettiği dosyadan okunur (sure_dosya: tl2.json:END)."""
    sure = b.veri.get("sure")
    if sure is None:
        dosya, alan = b.veri["sure_dosya"].split(":")
        sure = json.loads((b.cikti / "ses" / dosya).read_text(encoding="utf-8"))[alan]
    return round(sure * fps)


def parca(b, sira):
    v, fps = b.veri, b.veri.get("fps", 24)
    toplam = kare_sayisi(b, fps)
    bas, son = (round(toplam * k / v["parca"]) for k in (sira, sira + 1))
    is_ = os.cpu_count() or 2
    sinir = [bas + round((son - bas) * k / is_) for k in range(is_ + 1)]
    kapak = str(b.yol / v["kapak"]) if v.get("kapak") else None
    with ProcessPoolExecutor(is_) as h:
        isler = [h.submit(ciz, str(b.yol), dict(film=v["film"], cikti=str(b.cikti / f"dilim-{sira:03d}-{k}.mp4")), sinir[k], sinir[k + 1], v.get("crf", 19), kapak)
                 for k in range(is_)]
        dilimler = [i.result() for i in isler]
    ekle(b, dilimler, b.cikti / f"parca-{sira:03d}.mp4")


def ekle(b, dosyalar, hedef, *ek):
    liste = b.cikti / f"{hedef.stem}.txt"
    liste.write_text("".join(f"file '{d}'\n" for d in dosyalar), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(liste), *ek, "-c:v", "copy", str(hedef)], check=True)


def birlestir(b):
    v = b.veri
    ses = b.cikti / "ses"
    parcalar = sorted(b.cikti.glob("parca-*.mp4"))
    if len(parcalar) != v["parca"]:
        raise SystemExit(f"{v['parca']} parça beklenirken {len(parcalar)} parça var.")
    video = b.cikti / f"{b.id}.mp4"
    ekle(b, parcalar, video, "-i", str(ses / v["ses"]["dosya"]), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart")
    fps = v.get("fps", 24)
    sure = kare_sayisi(b, fps) / fps
    if v.get("kapak"):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(b.yol / v["kapak"]), "-q:v", "2", str(b.cikti / f"{b.id}-kapak.jpg")], check=True)
    denetle(b, video, sure, fps)
    n = 6
    girdi = [x for k in range(n) for x in ("-ss", str(round(sure * (k + .5) / n, 2)), "-i", str(video))]
    subprocess.run(["ffmpeg", "-y", "-v", "error", *girdi, "-filter_complex", "".join(f"[{k}:v]scale=640:-2,setsar=1[k{k}];" for k in range(n))
                    + "[k0][k1][k2]hstack=3[a];[k3][k4][k5]hstack=3[b];[a][b]vstack", "-frames:v", "1", str(b.cikti / f"{b.id}-kareler.jpg")], check=True)


def denetle(b, video, sure, fps):
    bilgi = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-show_format", "-of", "json", str(video)],
                                      check=True, capture_output=True, text=True).stdout)
    g = next(s for s in bilgi["streams"] if s["codec_type"] == "video")
    s = next(s for s in bilgi["streams"] if s["codec_type"] == "audio")
    olcum = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                           check=True, capture_output=True, text=True).stderr
    ozet = olcum[olcum.rindex("Summary:"):]
    lufs, tepe = float(re.search(r"I:\s+(-?[\d.]+) LUFS", ozet)[1]), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", ozet)[1])
    boyut = int(bilgi["format"]["size"]) / 1e6
    kosullar = [
        (f"Görüntü {g['width']} x {g['height']}, {int(g['nb_read_packets'])} kare, eksik kare yok", int(g["nb_read_packets"]) == round(sure * fps)),
        (f"Süre {sure // 60:.0f} dakika {sure % 60:.0f} saniye, ses de aynı uzunlukta", abs(float(s["duration"]) - sure) < .2),
        (f"Ses düzeyi {lufs:.1f} LUFS, tepe {tepe:.1f} dB", -32 < lufs < -12 and tepe < -.5),
        (f"Dosya {boyut:.0f} MB", boyut < 1900),
        *kusur_kosullari(video, sure),
    ]
    dinleme = b.cikti / "ses/dinleme.json"
    farklar = []
    if dinleme.is_file():
        d = json.loads(dinleme.read_text(encoding="utf-8"))
        farklar = d["farklar"]
        kosullar.append((f"Anlatım geri dinlendi, sözlerin %{100 * d['oran']:.0f} kadarı aynen anlaşıldı", True))
    rapor = "**Kendiliğinden yapılan kontroller**\n" + "\n".join(f"- {'✅' if ok else '❌'} {ad}" for ad, ok in kosullar)
    if farklar:
        rapor += "\n- 👂 Dinlerken şu yerlere dikkat et: " + ", ".join(farklar)
    (b.cikti / "rapor.md").write_text(rapor + "\n", encoding="utf-8")
    print(rapor)
    if not all(ok for _, ok in kosullar):
        raise SystemExit("Kontrol geçmedi, video yayın sırasına girmedi.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("is_", choices=["uc", "ses", "parca", "birlestir"])
    ap.add_argument("bolum")
    ap.add_argument("sira", type=int, nargs="?")
    a = ap.parse_args()
    b = Bolum(a.bolum)
    kontrol(b.veri)
    ortam(b)
    if a.is_ == "uc":
        calistir(b, b.veri["uc_boyut"][a.sira])
    elif a.is_ == "ses":
        for komut in b.veri["ses"]["komutlar"]:
            calistir(b, komut)
        sozleri_dinle(b)
        paketle(b)
    elif a.is_ == "parca":
        parca(b, a.sira)
    else:
        birlestir(b)
