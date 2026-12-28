"""Anlatımı seslendirir ve zaman çizelgesini (sahne kesimleri, altyazılar) çıkarır.
Metindeki | işareti altyazının bölüneceği yerdir, seslendirilmez. Videonun süresi sesten doğar."""
import json, re

import numpy as np
import pyloudnorm as pyln
import scipy.ndimage as nd
import sherpa_onnx as so
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfiltfilt

from ortak import FPS, MODEL, SR

K = MODEL / "kokoro-multi-lang-v1_0"
SESLER = ("af_alloy af_aoede af_bella af_heart af_jessica af_kore af_nicole af_nova af_river af_sarah af_sky am_adam am_echo am_eric "
          "am_fenrir am_liam am_michael am_onyx am_puck am_santa bf_alice bf_emma bf_isabella bf_lily").split()


def motor(kanal, bolum, gecici):
    """Kanalın ses karışımını ve özel okunuşları modele yazar."""
    havuz = np.fromfile(K / "voices.bin", np.float32).reshape(54, 510, 256)
    havuz[40] = sum(oran * havuz[SESLER.index(ad)] for ad, oran in kanal["ses"]["karisim"].items())
    havuz.tofile(gecici / "voices.bin")
    okunus = {**kanal["ses"].get("okunus", {}), **bolum.get("okunus", {})}
    semboller = {s.rsplit(" ", 1)[0] for s in (K / "tokens.txt").read_text(encoding="utf-8").splitlines()}
    for kelime, ses in okunus.items():
        if not set(ses.split()) <= semboller:
            raise SystemExit(f"'{kelime}' okunuşunda bilinmeyen sembol var: {ses}")
    satirlar = [s for s in (K / "lexicon-us-en.txt").read_text(encoding="utf-8").splitlines() if s.split(maxsplit=1)[0] not in okunus]
    (gecici / "sozluk.txt").write_text("\n".join(satirlar + [f"{k} {v}" for k, v in okunus.items()]) + "\n", encoding="utf-8")
    return so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(num_threads=4, kokoro=so.OfflineTtsKokoroModelConfig(
        model=str(K / "model.onnx"), voices=str(gecici / "voices.bin"), tokens=str(K / "tokens.txt"),
        data_dir=str(K / "espeak-ng-data"), lexicon=str(gecici / "sozluk.txt")))))


def eksik_kelimeler(kanal, bolum):
    """Sözlükte olmayan kelimeyi model sessizce atlar. Bunları metin aşamasında yakalamak için listeler."""
    bilinen = {s.split(maxsplit=1)[0].lower() for s in (K / "lexicon-us-en.txt").read_text(encoding="utf-8").splitlines() if s.strip()}
    bilinen |= set(kanal["ses"].get("okunus", {})) | set(bolum.get("okunus", {}))
    metin = " ".join(s.get("soyle", s["en"]) for q in bolum["sahneler"] for s in q.get("anlatim", []))
    kelimeler = re.findall(r"[^\W_]+(?:'[^\W_]+)*", metin.replace("’", "'").lower())
    return sorted({k for k in kelimeler if k not in bilinen})


def suz(x, lo=None, hi=None, o=2):
    if lo:
        x = sosfiltfilt(butter(o, lo, "high", fs=SR, output="sos"), x)
    if hi:
        x = sosfiltfilt(butter(o, hi, "low", fs=SR, output="sos"), x)
    return x


def zarf(x, ms):
    return np.sqrt(np.maximum(nd.uniform_filter1d(x ** 2, int(SR * ms / 1000)), 1e-12))


def esitle(x, db=-20):
    e = zarf(x, 50)
    return x * 10 ** (db / 20) / np.sqrt(np.mean(x[e > e.max() * .12] ** 2))


def isle(x):
    """New York ve Paris bölümlerindeki anlatıcı tınısı: sıcak alt, yumuşak tiz, hafif sıkıştırma."""
    x = suz(x, lo=75)
    x = x + (10 ** (2 / 20) - 1) * suz(x, hi=220, o=1)
    x = x + (10 ** (2 / 20) - 1) * suz(x, lo=3500, o=1)
    x = esitle(x)
    fazla = np.maximum(0, 20 * np.log10(zarf(x, 25)) + 19)
    x = esitle(x * 10 ** (nd.gaussian_filter1d(-fazla * (1 - 1 / 2.2), SR * .012) / 20))
    s = suz(x, lo=5500)
    x = esitle(x - s * np.clip(nd.uniform_filter1d(zarf(s, 6) / (zarf(x, 30) + 1e-4), 480) - .55, 0, .45))
    a, b = int(.008 * SR), int(.05 * SR)
    x[:a] *= np.linspace(0, 1, a) ** 2
    x[-b:] *= np.linspace(1, 0, b) ** 2
    return x


def bolme_yerleri(x, parcalar):
    """Altyazı geçişlerini harf oranına göre tahmin edip en yakın sessiz ana oturtur."""
    n = np.cumsum([len(re.sub(r"\W", "", p)) for p in parcalar])
    e = zarf(x, 30)
    yer = []
    for oran in n[:-1] / n[-1]:
        m = int(oran * len(x))
        a, b = max(0, m - int(.28 * SR)), min(len(x), m + int(.28 * SR))
        uzak = np.abs(np.arange(a, b) - m) / SR
        yer.append((a + int(np.argmin(e[a:b] / e.max() + .5 * uzak))) / SR)
    return yer


def uret(b):
    ses = b.kanal["ses"]
    eksik = eksik_kelimeler(b.kanal, b.veri)
    if eksik:
        raise SystemExit("Okunuşu bilinmeyen kelimeler, bolum.yml içindeki okunus bölümüne ekle: " + ", ".join(eksik))
    tts = motor(b.kanal, b.veri, b.cikti)
    parcalar, sahneler, altyazi, t = [], [], [], 0.0
    for i, sahne in enumerate(b.veri["sahneler"], 1):
        bas = t
        t += sahne.get("once", .25)
        for satir in sahne.get("anlatim", []):
            en = [p.strip() for p in satir["en"].split("|")]
            tr = [p.strip() for p in satir["tr"].split("|")]
            if len(en) != len(tr):
                raise SystemExit(f"Sahne {i}: İngilizce ve Türkçe altyazı parça sayısı aynı olmalı: {satir['en']}")
            a = tts.generate(satir.get("soyle", " ".join(en)), sid=40, speed=satir.get("hiz", ses["hiz"]))
            y = np.array(a.samples, np.float32)
            acik = np.where(abs(y) > .005)[0]
            y = isle(resample_poly(y[max(0, acik[0] - 600):acik[-1] + 2400], SR, a.sample_rate))
            sinir = [0, *bolme_yerleri(y, en), len(y) / SR]
            for k, (e, u) in enumerate(zip(en, tr)):
                altyazi.append(dict(bas=round(t + sinir[k], 3), son=round(t + sinir[k + 1], 3), en=e, tr=u))
            parcalar.append((t, y))
            t += len(y) / SR + satir.get("ara", .22)
        t = max(t + sahne.get("sonra", .15), bas + sahne.get("en_az", 0))
        t = round(t * FPS) / FPS
        sahneler.append(dict(bas=bas, son=t))
    for a, c in zip(altyazi, altyazi[1:]):
        a["son"] = round(min(a["son"] + .25, c["bas"]), 3)
    ses_izi = np.zeros(int(round(t * SR)))
    for bas, y in parcalar:
        i = int(round(bas * SR))
        ses_izi[i:i + len(y)] += y[:len(ses_izi) - i]
    sf.write(b.cikti / "anlatim.wav", ses_izi, SR, subtype="FLOAT")
    cizelge = dict(sure=t, sahneler=sahneler, altyazi=altyazi)
    (b.cikti / "cizelge.json").write_text(json.dumps(cizelge, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Anlatım {t:.1f} sn, seviye {pyln.Meter(SR).integrated_loudness(ses_izi):.1f} LUFS")
    return cizelge
