"""Rehberin müziği (kanalın ezgisi hafif bir vals olarak), mekân sesleri ve son karışım. Hepsi burada üretilir, hazır kayıt yoktur.
Çalgı bankası MuseScore General (MIT)."""
import subprocess

import mido
import numpy as np
import pyloudnorm as pyln
import scipy.ndimage as nd
import soundfile as sf
from scipy.signal import butter, fftconvolve, resample_poly, sosfiltfilt

from ortak import SR
from ses import an

BANKA = "/usr/share/sounds/sf3/MuseScore_General_Full.sf3"
AKOR = dict(D=("D2", "A3 D4 F#4"), Bm=("B1", "B3 D4 F#4"), G=("G1", "B3 D4 G4"), A=("A1", "C#4 E4 G4"), Fm=("F#1", "A3 C#4 F#4"), Em=("E2", "B3 E4 G4"))
YURUYUS = "D Bm G A D Fm G A Bm Fm G D Em A D Bm G A Fm Bm Em A D D".split()
NOTA = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def suz(x, lo=None, hi=None, o=1):
    if lo:
        x = sosfiltfilt(butter(o, lo, "high", fs=SR, output="sos"), x, axis=0)
    if hi:
        x = sosfiltfilt(butter(o, hi, "low", fs=SR, output="sos"), x, axis=0)
    return x


def oda(rt, tohum, sure=2.4, on=.015):
    t = np.arange(int(sure * SR)) / SR
    y = suz(np.random.default_rng(tohum).standard_normal((len(t), 2)), 120, 6500) * (np.exp(-6.91 * t / rt) * (1 - np.exp(-t / .01)))[:, None]
    y = np.vstack([np.zeros((int(on * SR), 2)), y])
    return y / np.sqrt((y ** 2).sum(0).mean())


def yanki(x, ir):
    return np.stack([fftconvolve(x[:, k], ir[:, k])[:len(x)] for k in (0, 1)], 1)


def egri(noktalar, n):
    t, g = zip(*noktalar)
    return (10 ** (nd.gaussian_filter1d(np.interp(np.arange(n) / SR, t, g), SR * .05) / 20))[:, None]


def beste(b, son, n):
    """Üç zamanlı eşlik + kanalın soru/cevap ezgisi. Ton, ölçü ve ezgi çalgısı bölümden gelir."""
    m = b.veri["muzik"]
    rng = np.random.default_rng(m["tohum"])
    perde = lambda x: NOTA[x[0]] + (x[1] == "#") + 12 * (int(x[-1]) + 1) + m.get("ton", 0)
    j = lambda s=.010: rng.normal(0, s)
    nb = max(8, round(son / m["olcu"]))
    olcu, vurus = son / nb, son / nb / 3
    akorlar = (YURUYUS[:nb - 2] if nb < 24 else YURUYUS[:22] + ["G", "A"] * ((nb - 24) // 2) + ["A"] * ((nb - 24) % 2)) + ["D", "D"]
    iz = {k: [] for k in ("piyano", "ezgi", "pizz", "celesta", "yayli")}
    for i, ad in enumerate(akorlar):
        t = i * olcu
        bas, ust = AKOR[ad]
        iz["pizz"].append((t, vurus, perde(bas) + 12, 62))
        if i == nb - 1:
            iz["piyano"] += [(t + .02 * k, olcu * 1.2, perde(x), 46) for k, x in enumerate(["D3", "A3", "F#4", "A4"])]
            continue
        for k in (1, 2):
            iz["piyano"] += [(max(0, t + k * vurus + j()), vurus * .8, perde(x), 40 - 3 * k + j(2)) for x in ust.split()]
        iz["piyano"].append((max(0, t + j()), olcu * .95, perde(bas) + 12, 46))
        iz["yayli"] += [(max(0, t - .08), olcu + .25, perde(x), 46) for x in ust.split()]
    soru, cevap = (b.kanal["muzik"][k].split() for k in ("soru", "cevap"))
    for i in range(0, nb - 3, 4):
        for (o, v, d), x in zip([(0, 0, 1), (0, 1, 2), (1, 0, 1), (1, 1, 1), (1, 2, 2)], cevap if i % 8 == 4 else soru):
            t = (i + o) * olcu + v * vurus
            iz["ezgi"].append((t + j(.006), d * vurus * .96, perde(x) - (12 if i in (8, 16) else 0), 60))
            iz["piyano"].append((t + .004, d * vurus, perde(x), 44))
        for k, x in enumerate(("E6 D6 B5" if i % 8 == 0 else "G5 A5 B5").split()):
            iz["celesta"].append(((i + 2) * olcu + k * vurus, 1.0, perde(x), 40))
    muzik, islak = np.zeros((n, 2)), np.zeros((n, 2))
    for ad, calgi, lo, hi, g, s in (("piyano", 0, 50, 3200, .075, .4), ("ezgi", m["ezgi_calgisi"], 240, 4600, .034, .45), ("pizz", 45, 60, 4500, .030, .3),
                                    ("celesta", 8, 400, 6000, .018, .8), ("yayli", 49, 160, 4000, .034, .5)):
        x = suz(cal(b, ad, iz[ad], calgi, n), lo, hi)
        x *= g / np.sqrt((x ** 2)[(x ** 2).sum(1) > 1e-7].mean())
        muzik += x
        islak += x * s
    muzik += yanki(islak, oda(2.0, 11)) * .8
    return muzik * egri([(0, 0), (son - 1.3, 0), (son - .15, -14), (son, -50)], n)


def cal(b, ad, notalar, calgi, n):
    mid = mido.MidiFile(ticks_per_beat=960)
    iz = mido.MidiTrack()
    mid.tracks.append(iz)
    olay = [(0, 0, mido.Message("program_change", program=calgi))]
    for t, d, x, v in notalar:
        olay += [(max(0, t), 2, mido.Message("note_on", note=x, velocity=int(v))), (max(0, t) + d, 1, mido.Message("note_off", note=x))]
    son = 0
    for t, _, x in sorted(olay, key=lambda z: (z[0], z[1])):
        k = round(t * 1920)
        iz.append(x.copy(time=k - son))
        son = k
    f = b.cikti / f"m_{ad}"
    mid.save(f"{f}.mid")
    subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.6", "-r", str(SR), "-T", "wav", "-O", "float", "-F", f"{f}.wav", BANKA, f"{f}.mid"],
                   check=True, capture_output=True)
    x, _ = sf.read(f"{f}.wav")
    y = np.zeros((n, 2))
    k = min(n, len(x))
    y[:k] = x[:k]
    return y


def mekan(b, c, n):
    """bolum.yml içindeki 'sesler' listesini çalar: ortam, kus, adim, kalem, metro. Sayfa çevirme ve son kart sesleri kendiliğinden eklenir."""
    rng = np.random.default_rng(b.veri["muzik"]["tohum"] + 1)
    out = np.zeros((n + 6 * SR, 2))
    gurultu = lambda d, lo, hi: suz(rng.standard_normal(int(d * SR)), lo, hi, 2)

    def koy(x, t, g, yon=0):
        i = max(0, int(t * SR))
        x = x[:max(0, len(out) - i)]
        a = (yon + 1) * np.pi / 4
        out[i:i + len(x)] += np.outer(x * g, [np.cos(a) * 1.4, np.sin(a) * 1.4])

    def ortam(s):
        t0, t1 = an(s["bas"], c), an(s["son"], c)
        k = int((t1 - t0) * SR)
        t = np.arange(k) / SR
        e = np.clip(np.minimum(t, t[-1] - t) / .5, 0, 1)
        for kanal in (0, 1):
            w = nd.gaussian_filter1d(rng.standard_normal(k // 480 + 2), 40)
            w = np.interp(np.arange(k) / 480, np.arange(len(w)), w / w.std())
            out[int(t0 * SR):int(t0 * SR) + k, kanal] += gurultu(t1 - t0 + .01, s["alt"], s["ust"])[:k] * (1 + s.get("dalga", .3) * w) * e * s["ses"]

    def kus(s):
        for k in range(rng.integers(3, 6)):
            d = rng.uniform(.06, .12)
            x = np.arange(int(d * SR)) / SR
            zarf = np.sin(np.pi * x / d)
            koy(np.sin(2 * np.pi * np.cumsum(s["hz"] * (1 + .18 * zarf) * (1 - .10 * k)) / SR) * zarf ** 2, an(s["an"], c) + k * .14 + rng.normal(0, .01), .022, s["yon"])

    def adim(s):
        for i in range(s["sayi"]):
            x = np.zeros(int(.35 * SR))
            for u in np.sort(rng.beta(1.7, 2.6, 70)) * .26:
                y = gurultu(.018, 900, 6000)
                y = y * np.exp(-np.arange(len(y)) / (.003 * SR)) * rng.uniform(.2, 1)
                x[int(u * SR):int(u * SR) + len(y)] += y
            koy(x, an(s["an"], c) + i * .52, .10, (-.15, .15)[i % 2])

    def kalem(s):
        x = gurultu(s["sure"], 1800, 7000)
        i = np.arange(len(x))
        koy(x * (.5 + .5 * np.abs(np.sin(2 * np.pi * 5.5 * i / SR))) * np.sin(np.pi * i / len(x)) ** .6, an(s["an"], c), .032, .2)

    def metro(s):
        t0, t1 = an(s["bas"], c), an(s["son"], c)
        sure = t1 - t0 + 1.0
        for lo, hi, g in ((35, 260, .16), (1200, 3200, .012)):
            x = gurultu(sure, lo, hi)
            koy(x * np.sin(np.pi * np.arange(len(x)) / len(x)) ** 1.2, t0 - .15, g)
        y = np.arange(int(.12 * SR)) / SR
        for t in np.arange(t0 + .1, t1 + .4, .46):
            for dt in (0, .13):
                koy((np.sin(2 * np.pi * 150 * y) + .6 * np.sin(2 * np.pi * 410 * y)) * np.exp(-y / .022), t + dt, .075, .1)

    turler = dict(ortam=ortam, kus=kus, adim=adim, kalem=kalem, metro=metro)
    for s in b.veri.get("sesler", []):
        if s["tur"] not in turler:
            raise SystemExit(f"Bilinmeyen ses türü: {s['tur']}")
        turler[s["tur"]](s)
    for bas, _ in c["sayfalar"][1:]:
        x = gurultu(.42, 700, 5200)
        koy(x * np.sin(np.pi * (np.arange(len(x)) / len(x)) ** .6) ** 2, bas - .07, .075)
    y = np.arange(int(.05 * SR)) / SR
    for i in range(3):
        koy((np.sin(2 * np.pi * 1900 * y) + .5 * np.sin(2 * np.pi * 3100 * y)) * np.exp(-y / .007), c["sayfalar"][-1][0] + .9 + i * .22, .05)
    out = out[:n]
    return out + yanki(out, oda(1.1, 5)) * .10


def karistir(b, c):
    """Söz öne çıkar, müzik sözün altında kısılır, sonuç -14 LUFS ve en çok -1.3 dBTP olur."""
    ses, _ = sf.read(b.cikti / "anlatim.wav")
    n, son = len(ses), c["end"]
    muzik, efekt = beste(b, son, n), mekan(b, c, n)
    anahtar = nd.gaussian_filter1d(nd.maximum_filter1d((np.abs(ses) > 1e-5).astype(float), int(.3 * SR)), SR * .09)[:, None]
    ses = np.repeat(ses[:, None], 2, 1)
    ses = ses + suz(yanki(ses, oda(1.0, 21, 1.4)), 220, 7000) * .06
    muzik = (muzik - suz(muzik, 900, 4500) * anahtar * .45) * 10 ** (-10.5 * anahtar / 20) * 1.15
    karisim = ses + muzik + efekt * 10 ** (-3 * anahtar / 20)
    olcer = pyln.Meter(SR)
    tepe = lambda x: np.max([np.abs(resample_poly(x[:, k], 4, 1)).reshape(-1, 4).max(1) for k in (0, 1)], 0)
    g = 10 ** ((-14 - olcer.integrated_loudness(karisim)) / 20)
    for _ in range(4):
        r = nd.minimum_filter1d(np.minimum(1, 10 ** (-1.3 / 20) / np.maximum(tepe(karisim * g), 1e-9)), int(.03 * SR))
        r = nd.uniform_filter1d(r, int(.008 * SR))
        kazanc = (g * r)[:, None]
        g *= 10 ** ((-14 - olcer.integrated_loudness(karisim * kazanc)) / 20)
    sf.write(b.cikti / "karisim.wav", karisim * kazanc, SR, subtype="PCM_24")
