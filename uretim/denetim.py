"""Biten videoyu ölçer. Bozuk video yayın sırasına girmez, küçük kuşkular rapora yazılır."""
import json, re, subprocess

import soundfile as sf

from dinle import ESIK, dinle
from kusur import kosullar as kusur_kosullari
from ortak import FPS, SR


def anlatim(b, c):
    ses, _ = sf.read(b.cikti / "anlatim.wav")
    return dinle((ses[int(l["a"] * SR):int(l["b"] * SR)], SR, satir.get("soyle", satir["en"])) for satir, l in zip(b.veri["anlatim"], c["lines"]))


def denetle(b, c, video):
    bilgi = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-show_format", "-of", "json", str(video)],
                                      check=True, capture_output=True, text=True).stdout)
    g = next(s for s in bilgi["streams"] if s["codec_type"] == "video")
    olcum = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                           check=True, capture_output=True, text=True).stderr
    ozet = olcum[olcum.rindex("Summary:"):]
    lufs, tepe = float(re.search(r"I:\s+(-?[\d.]+) LUFS", ozet)[1]), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", ozet)[1])
    oran, farklar = anlatim(b, c)
    kosullar = [
        ("Boyut 1080 x 1920", (g["width"], g["height"]) == (1080, 1920)),
        (f"Süre {c['end']:.1f} sn, eksik kare yok", int(g["nb_read_packets"]) == round(c["end"] * FPS)),
        ("Short sınırında (60 saniyenin altında)", c["end"] < 60),
        (f"Ses düzeyi {lufs:.1f} LUFS, tepe {tepe:.1f} dB", abs(lufs + 14) < 1 and tepe < -.5),
        *kusur_kosullari(video, c["end"]),
        (f"Anlatım geri dinlendi, sözlerin %{100 * oran:.0f} kadarı aynen anlaşıldı", oran > ESIK),
    ]
    rapor = "**Kendiliğinden yapılan kontroller**\n" + "\n".join(f"- {'✅' if ok else '❌'} {ad}" for ad, ok in kosullar)
    if farklar:
        rapor += "\n- 👂 Dinlerken şu yerlere dikkat et: " + ", ".join(farklar)
    (b.cikti / "rapor.md").write_text(rapor + "\n", encoding="utf-8")
    print(rapor)
    if not all(ok for _, ok in kosullar):
        raise SystemExit("Kontrol geçmedi, video yayın sırasına girmedi.")
