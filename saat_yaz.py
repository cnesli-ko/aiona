"""yayin-saati.txt içindeki satırı yayınlanmamış bütün Short açıklamalarına yazar, eskisini değiştirir.
Saat değişince yalnızca yayin-saati.txt'yi düzenle, sonra: python3 saat_yaz.py"""
import json, pathlib

kok = pathlib.Path(__file__).resolve().parent
BAS = "When we post:"
satir = (kok / "yayin-saati.txt").read_text(encoding="utf-8").strip()
assert satir.startswith(BAS) and "\n" not in satir and "#" not in satir
for i in json.loads((kok / "sira.json").read_text(encoding="utf-8")):
    if i["kind"] != "short" or i.get("video_id") or i.get("status"):
        continue
    yol = kok / i["description"]
    satirlar = [s for s in yol.read_text(encoding="utf-8").strip().split("\n") if not s.startswith(BAS)]
    yer = next((n for n, s in enumerate(satirlar) if "ubscribe" in s), None)
    if yer is None:
        satirlar += ["", satir]
    else:
        satirlar.insert(yer, satir)
    metin = "\n".join(satirlar) + "\n"
    assert len(metin.encode("utf-8")) <= 4900, i["id"]
    yol.write_text(metin, encoding="utf-8")
    print(i["id"], "eklendi")
