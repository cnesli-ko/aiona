"""Biten videoyu GitHub'da ön sürüm olarak saklar ve depo sahibine onay konusu açar. Hiçbir şey yayınlamaz."""
import json, os, subprocess, sys

from ortak import Bolum
from yayin_kontrol import kontrol

b = Bolum(sys.argv[1])
depo, kosu = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_RUN_NUMBER"]
etiket = f"onay-{b.id}-{kosu}"


def gh(*a):
    return subprocess.run(["gh", *a], check=True, capture_output=True, text=True).stdout.strip()


v = b.veri
kontrol(v)
gh("release", "create", etiket, str(b.cikti / f"{b.id}.mp4"), str(b.cikti / f"{b.id}-kapak.jpg"), str(b.cikti / f"{b.id}-kareler.jpg"), "--repo", depo, "--prerelease",
   "--target", os.environ["GITHUB_SHA"], "--title", f"Onay bekliyor: {v['ad']}", "--notes", "Henüz yayınlanmadı, onay bekliyor.")
kunye = json.dumps(dict(bolum=str(sys.argv[1]).strip("/"), etiket=etiket))
rapor = (b.cikti / "rapor.md").read_text(encoding="utf-8")
govde = f"""@{depo.split('/')[0]}, **{v['ad']}** hazır.

▶️ [Videoyu indir ve izle](https://github.com/{depo}/releases/download/{etiket}/{b.id}.mp4)

![Videodan kareler](https://github.com/{depo}/releases/download/{etiket}/{b.id}-kareler.jpg)

**Başlık:** {v['baslik']}

**Beğendiysen** bu sayfaya `onay` yaz, video yayın sırasına girer. **Beğenmediysen** `ret` yaz.

{rapor}

<!-- uretim {kunye} -->"""
print(gh("issue", "create", "--repo", depo, "--title", f"Onayını bekliyor: {v['ad']}", "--body", govde))
