"""Anlatımı seslendirir ve zaman çizelgesini (sahne kesimleri, altyazılar) çıkarır.
Metindeki | işareti altyazının bölüneceği yerdir, seslendirilmez. Videonun süresi sesten doğar."""
import json, re

import numpy as np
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
    metin = " ".join(s.get("soyle", s["en"]) for s in bolum["anlatim"])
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


def bolme_yerleri(x, sr, parcalar):
    """Altyazı geçişlerini harf oranına göre tahmin edip en yakın sessiz ana oturtur."""
    sure = len(x) / sr
    e = np.convolve(np.abs(x), np.ones(int(.05 * sr)) / int(.05 * sr), "same")
    n = [len(p) for p in parcalar]
    yer = [0.0]
    for k in range(1, len(parcalar)):
        c = (.02 + .96 * sum(n[:k]) / sum(n)) * sure
        w = .75 if parcalar[k - 1][-1] in ",:." else .28
        a, b = int(max(yer[-1] + .4, c - w) * sr), int(min(sure - .3, c + w) * sr)
        if b <= a:
            raise SystemExit(f"Altyazı parçası çok kısa: {parcalar[k]}")
        i = np.arange(a, b)
        yer.append((a + int(np.argmin(e[a:b] / e.max() + .06 * np.abs(i / sr - c)))) / sr)
    return yer + [sure + .18]


def an(ifade, c):
    """"satir2+0.3", "metin: and walk-0.1" ya da "4.5" yazımını saniyeye çevirir."""
    m = re.fullmatch(r"(?:satir(\d+)|metin:\s*(.+?))?\s*([+-]?\d+(?:\.\d+)?)?", str(ifade).strip())
    if not m or not str(ifade).strip():
        raise SystemExit(f"Zaman yazımı anlaşılmadı: {ifade}")
    t = float(m[3] or 0)
    if m[1]:
        return t + c["lines"][int(m[1]) - 1]["b"]
    if m[2]:
        bas = [x["a"] for x in c["subs"] if x["en"].startswith(m[2])]
        if not bas:
            raise SystemExit(f"Bu sözle başlayan altyazı yok: {m[2]}")
        return t + bas[0]
    return t


def uret(b):
    """Anlatımı üretir. Dönen çizelgede satır (lines), altyazı (subs) ve sayfa zamanları vardır."""
    eksik = eksik_kelimeler(b.kanal, b.veri)
    if eksik:
        raise SystemExit("Okunuşu bilinmeyen kelimeler, bolum.yml içindeki okunus bölümüne ekle: " + ", ".join(eksik))
    tts = motor(b.kanal, b.veri, b.cikti)
    t, satirlar, altyazi, parcalar = b.veri.get("on_bosluk", .3), [], [], []
    for satir in b.veri["anlatim"]:
        en, tr = ([p.strip() for p in satir[d].split("|")] for d in ("en", "tr"))
        if len(en) != len(tr):
            raise SystemExit(f"İngilizce ve Türkçe altyazı parça sayısı aynı olmalı: {satir['en']}")
        a = tts.generate(satir.get("soyle", " ".join(en)), sid=40, speed=satir.get("hiz", b.kanal["ses"]["hiz"]))
        y, sr = np.array(a.samples, np.float32), a.sample_rate
        acik = np.where(abs(y) > .005)[0]
        y = y[max(0, acik[0] - 600):acik[-1] + 2400]
        yer, sure = bolme_yerleri(y, sr, en), len(y) / sr
        for k in range(len(en)):
            altyazi.append(dict(a=round(t + yer[k], 3), b=round(t + yer[k + 1], 3), en=en[k], tr=tr[k]))
        satirlar.append(dict(a=round(t, 3), b=round(t + sure, 3)))
        parcalar.append(isle(resample_poly(y, SR, sr)))
        t += sure + satir.get("ara", .3)
    son = round((satirlar[-1]["b"] + b.veri["son_kart"]) * FPS) / FPS
    c = dict(fps=FPS, end=son, lines=satirlar, subs=altyazi)
    bas = [0.0, *(an(x, c) for x in b.veri["sayfalar"])]
    c["sayfalar"] = [[x, y] for x, y in zip(bas, bas[1:] + [99.0])]
    if any(y <= x for x, y in c["sayfalar"]):
        raise SystemExit("Sayfa zamanları sırayla ilerlemiyor.")
    iz = np.zeros(int(son * SR))
    for s, y in zip(satirlar, parcalar):
        i = int(s["a"] * SR)
        iz[i:i + len(y)] += y[:len(iz) - i]
    sf.write(b.cikti / "anlatim.wav", iz, SR, subtype="FLOAT")
    (b.cikti / "cizelge.json").write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
    return c
