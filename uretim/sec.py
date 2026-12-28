"""Hangi bölümler üretilecek? Elle seçilen bölüm ya da son değişiklikte eklenen/değişen bölümler."""
import json, os, pathlib, re, subprocess

import yaml

secilen, once = os.environ.get("SECILEN", "").strip().strip("/"), os.environ.get("ONCE", "")
if secilen:
    adaylar = [secilen]
else:
    if not once.strip("0"):
        once = "HEAD~1"
    cikti = subprocess.run(["git", "diff", "--name-only", "--diff-filter=AM", once, "HEAD"], check=True, capture_output=True, text=True).stdout
    adaylar = [str(pathlib.PurePosixPath(d).parent) for d in cikti.splitlines() if d.endswith("/bolum.yml")]
tamam = [a for a in adaylar if re.fullmatch(r"kanallar/[\w-]+/[\w-]+/[\w-]+", a) and pathlib.Path(a, "bolum.yml").is_file()]
if secilen and not tamam:
    raise SystemExit(f"Bölüm bulunamadı: {secilen}")
def oku(a):
    return yaml.safe_load(pathlib.Path(a, "bolum.yml").read_text(encoding="utf-8"))


if not secilen and os.environ.get("DENEME") != "true":
    tamam = [a for a in tamam if not oku(a).get("kuyrukta")]
film = [a for a in tamam if oku(a).get("film")]
print("rehberler=" + json.dumps([a for a in tamam if a not in film]))
print("filmler=" + json.dumps(film))
