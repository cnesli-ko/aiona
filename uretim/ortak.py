"""Ortak ayarlar: bölüm ve kanal dosyalarını okur, klasörleri verir."""
import pathlib
import yaml

KOK = pathlib.Path(__file__).resolve().parent.parent
MODEL = KOK / "modeller"
FPS = 24
SR = 48000


class Bolum:
    """kanallar/<kanal>/<tur>/<ad>/bolum.yml ile kanallar/<kanal>/kanal.yml"""

    def __init__(self, yol):
        self.yol = (KOK / yol).resolve()
        if KOK / "kanallar" not in self.yol.parents:
            raise SystemExit(f"Bölüm kanallar/ içinde olmalı: {yol}")
        self.veri = yaml.safe_load((self.yol / "bolum.yml").read_text(encoding="utf-8"))
        self.kanal_yolu = self.yol.parent.parent
        self.kanal = yaml.safe_load((self.kanal_yolu / "kanal.yml").read_text(encoding="utf-8"))
        self.id = self.veri["id"]
        self.cikti = KOK / "out" / self.id
        self.cikti.mkdir(parents=True, exist_ok=True)
