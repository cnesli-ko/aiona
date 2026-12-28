"""Bitmiş videoda siyah kare, donan görüntü ve sessizlik arar. Videonun sonundaki kararma ve duran kapanış kartı kusur sayılmaz."""
import re, subprocess

SON = {"siyah": 3, "donma": 8, "sessizlik": 3}      # sondan kaç saniye serbest


def kusurlar(video, sure):
    s = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vf", "scale=480:-2,blackdetect=d=0.2:pix_th=0.04,freezedetect=n=-60dB:d=2",
                        "-af", "silencedetect=n=-50dB:d=2", "-f", "null", "-"], check=True, capture_output=True, text=True).stderr
    bas = {"siyah": r"black_start:(-?[\d.]+)", "donma": r"freeze_start: (-?[\d.]+)", "sessizlik": r"silence_start: (-?[\d.]+)"}
    return {ad: [float(t) for t in re.findall(d, s) if float(t) < sure - SON[ad]] for ad, d in bas.items()}


def kosullar(video, sure):
    ad = {"siyah": "Siyah kare", "donma": "Donan görüntü", "sessizlik": "Sessiz boşluk"}
    return [(f"{ad[k]} yok" if not v else f"{ad[k]} var: " + ", ".join(f"{t:.1f}. saniye" for t in v[:5]), not v) for k, v in kusurlar(video, sure).items()]
