"""Biten videoyu ölçer. Bozuk video onaya gitmez, küçük kuşkular rapora yazılır."""
import difflib, json, re, subprocess

import numpy as np
import sherpa_onnx as so
import soundfile as sf
from scipy.signal import resample_poly

from ortak import FPS, MODEL, SR

W = MODEL / "sherpa-onnx-whisper-base.en"


def dinle(b, c):
    """Anlatımı Whisper ile geri yazdırıp metinle karşılaştırır: yutulan ya da yanlış okunan sözler burada çıkar."""
    t = so.OfflineRecognizer.from_whisper(encoder=str(W / "base.en-encoder.int8.onnx"), decoder=str(W / "base.en-decoder.int8.onnx"),
                                          tokens=str(W / "base.en-tokens.txt"), num_threads=4)
    ses, _ = sf.read(b.cikti / "anlatim.wav")
    kelime = lambda s: re.findall(r"[a-z0-9']+", s.lower().replace("-", " "))
    ayni = toplam = 0
    farklar = []
    for satir, l in zip(b.veri["anlatim"], c["lines"]):
        x = np.concatenate([np.zeros(5000), resample_poly(ses[int(l["a"] * SR):int(l["b"] * SR)], 16000, SR), np.zeros(8000)]).astype(np.float32)
        a = t.create_stream()
        a.accept_waveform(16000, x / abs(x).max() * .6)
        t.decode_stream(a)
        beklenen, duyulan = kelime(satir.get("soyle", satir["en"])), kelime(a.result.text)
        for tur, i, j, k, m in difflib.SequenceMatcher(None, beklenen, duyulan, autojunk=False).get_opcodes():
            if tur == "equal":
                ayni += j - i
            else:
                farklar.append(f"“{' '.join(beklenen[i:j])}” yerine “{' '.join(duyulan[k:m])}”")
        toplam += len(beklenen)
    return ayni / toplam, farklar


def denetle(b, c, video):
    bilgi = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-show_format", "-of", "json", str(video)],
                                      check=True, capture_output=True, text=True).stdout)
    g = next(s for s in bilgi["streams"] if s["codec_type"] == "video")
    olcum = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vf", "blackdetect=d=0.2:pix_th=0.04", "-af", "ebur128=peak=true", "-f", "null", "-"],
                           check=True, capture_output=True, text=True).stderr
    ozet = olcum[olcum.rindex("Summary:"):]
    lufs, tepe = float(re.search(r"I:\s+(-?[\d.]+) LUFS", ozet)[1]), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", ozet)[1])
    oran, farklar = dinle(b, c)
    kosullar = [
        ("Boyut 1080 x 1920", (g["width"], g["height"]) == (1080, 1920)),
        (f"Süre {c['end']:.1f} sn, eksik kare yok", int(g["nb_read_packets"]) == round(c["end"] * FPS)),
        ("Short sınırında (60 saniyenin altında)", c["end"] < 60),
        (f"Ses düzeyi {lufs:.1f} LUFS, tepe {tepe:.1f} dB", abs(lufs + 14) < 1 and tepe < -.5),
        ("Siyah kare yok", "black_start" not in olcum),
        (f"Anlatım geri dinlendi, sözlerin %{100 * oran:.0f} kadarı aynen anlaşıldı", oran > .85),
    ]
    rapor = "**Kendiliğinden yapılan kontroller**\n" + "\n".join(f"- {'✅' if ok else '❌'} {ad}" for ad, ok in kosullar)
    if farklar:
        rapor += "\n- 👂 Dinlerken şu yerlere dikkat et: " + ", ".join(farklar)
    (b.cikti / "rapor.md").write_text(rapor + "\n", encoding="utf-8")
    print(rapor)
    if not all(ok for _, ok in kosullar):
        raise SystemExit("Kontrol geçmedi, video onaya gönderilmedi.")
