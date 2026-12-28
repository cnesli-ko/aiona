"""Bir bölümü baştan sona üretir: ses, müzik, kareler, video, kapak, kontrol.
Kullanım: python uretim/uret.py kanallar/aiona/rehber/paris [--metin]
--metin yalnızca metni, okunuşları ve yayın bilgilerini denetler, video yapmaz."""
import argparse, shutil, subprocess, time

import denetim, kareler, muzik, ses
from ortak import FPS, Bolum
from yayin_kontrol import kontrol


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bolum")
    ap.add_argument("--metin", action="store_true")
    a = ap.parse_args()
    b = Bolum(a.bolum)
    kontrol(b.veri)
    t = time.time()
    c = ses.uret(b)
    print(f"Anlatım hazır, video {c['end']:.1f} sn olacak. ({time.time() - t:.0f} sn)", flush=True)
    if a.metin:
        return
    muzik.karistir(b, c)
    print(f"Müzik ve sesler hazır. ({time.time() - t:.0f} sn)", flush=True)
    sayfa, klasor = kareler.sayfa_yaz(b, c), b.cikti / "kareler"
    shutil.rmtree(klasor, ignore_errors=True)
    kareler.cek(sayfa, klasor, [(f"{i:05d}", i / FPS) for i in range(round(c["end"] * FPS))])
    print(f"Kareler hazır. ({time.time() - t:.0f} sn)", flush=True)
    video = b.cikti / f"{b.id}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(klasor / "%05d.jpg"), "-i", str(b.cikti / "karisim.wav"),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k",
                    "-movflags", "+faststart", str(video)], check=True)
    shutil.copy(klasor / "00000.jpg", b.cikti / f"{b.id}-kapak.jpg")
    denetim.denetle(b, c, video)
    orta = [min(x + .72 * (min(y, c["end"]) - x), c["end"] - .1) for x, y in c["sayfalar"]]
    girdi = [p for s in orta for p in ("-i", str(klasor / f"{int(s * FPS):05d}.jpg"))]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *girdi, "-filter_complex", "".join(f"[{i}]scale=360:-1[k{i}];" for i in range(len(orta)))
                    + "".join(f"[k{i}]" for i in range(len(orta))) + f"hstack={len(orta)}", str(b.cikti / f"{b.id}-kareler.jpg")], check=True)
    print(f"Bitti: {video} ({time.time() - t:.0f} sn)")


if __name__ == "__main__":
    main()
