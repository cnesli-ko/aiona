"""Sahibin yorumu "onay" ise videoyu videolar dalındaki sira.json'a ekler. Yayın saatini yayin.yml belirler."""
import json, os, pathlib, re, subprocess

import yaml

from yayin_kontrol import kontrol

KOK = pathlib.Path(__file__).resolve().parent.parent
V = KOK / "videolar"
SINIR = 95 * 1024 * 1024
depo, konu = os.environ["GITHUB_REPOSITORY"], os.environ["KONU"]


def gh(*a):
    subprocess.run(["gh", *a, "--repo", depo], check=True)


kunye = json.loads(re.search(r"<!-- uretim (\{.*?\}) -->", os.environ["METIN"]).group(1))
if not re.fullmatch(r"kanallar/[\w-]+/[\w-]+/[\w-]+", kunye["bolum"]) or not re.fullmatch(r"onay-[\w-]+", kunye["etiket"]):
    raise SystemExit("Künye bozuk.")
yorum = os.environ["YORUM"].strip().strip(".!`").replace("İ", "i").lower()
if yorum not in ("ret", "onay", "onaylıyorum", "onayliyorum", "onayladım", "onayladim"):
    print("Onay ya da ret değil, bir şey yapılmadı.")
    raise SystemExit
b = yaml.safe_load((KOK / kunye["bolum"] / "bolum.yml").read_text(encoding="utf-8"))
sira = json.loads((V / "sira.json").read_text(encoding="utf-8"))
if any(i["id"] == b["id"] for i in sira):
    gh("issue", "comment", konu, "--body", "Bu video daha önce yayın sırasına girmiş, bir şey değiştirmedim.")
    raise SystemExit
if yorum == "ret":
    gh("issue", "close", konu, "--reason", "not planned", "--comment", "Tamam, bu video yayınlanmayacak.")
    gh("release", "delete", kunye["etiket"], "--yes")
    raise SystemExit
kontrol(b)
video, kapak, metin = f"{b['id']}.mp4", f"{b['id']}-kapak.jpg", f"aciklamalar/{b['id']}.txt"
gh("release", "download", kunye["etiket"], "--dir", str(V), "--pattern", video, "--pattern", kapak)
if not (V / video).is_file() or not (V / kapak).is_file():
    raise SystemExit("Video ya da kapak dosyası eksik, sıraya eklenmedi.")
if (V / video).stat().st_size > SINIR:
    subprocess.run(["split", "-b", str(SINIR), "-d", video, video + ".part"], check=True, cwd=V)
    (V / video).unlink()
(V / metin).write_text(b["aciklama"].strip() + "\n", encoding="utf-8")
sira.append(dict(id=b["id"], kind=b.get("yayin", "short"), title=b["baslik"], description=metin, tags=b["etiketler"],
                 video=video, cover=kapak, approved=True))
(V / "sira.json").write_text(json.dumps(sira, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
for c in (["add", "-A"], ["commit", "-m", f"sıra: {b['id']} onaylandı"], ["pull", "--rebase"], ["push"]):
    subprocess.run(["git", *c], check=True, cwd=V)
gh("issue", "close", konu, "--comment", "Onayladığın video yayın sırasına girdi. Sırası gelince kendiliğinden yayınlanacak.")
gh("release", "delete", kunye["etiket"], "--yes")
