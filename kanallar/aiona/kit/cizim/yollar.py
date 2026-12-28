"""Klasörler. BOLUM: bölümün klasörü, SES: üretilen ses ve zaman dosyaları, UC: 3D görüntüler. uretim/film.py bunları ortamdan verir."""
import os, pathlib, sys
KIT = str(pathlib.Path(__file__).resolve().parents[1])
YAZI = str(pathlib.Path(KIT).parent / "yazi")
BOLUM, SES, UC = (os.environ.get(k, "") for k in ("BOLUM_YOLU", "SES_CIKTI", "UC_CIKTI"))
KOKORO = os.environ.get("KOKORO", "")
sys.path[:0] = [KIT + "/cizim", KIT + "/karakter/src"]
