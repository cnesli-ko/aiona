"""Tek komutla: fikir -> görseller -> video -> YouTube.
Kullanım: python -m liminal.run short | long  [--series PORTALS] [--first] [--dry-run]"""
import argparse, datetime, json, os, pathlib, shutil
from . import idea as ideas, images, render
from .series import SERIES, FIRST_SHORT

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["short", "long"])
    ap.add_argument("--series")
    ap.add_argument("--first", action="store_true", help="Nes'in yazdığı ilk Portals senaryosunu kullan")
    ap.add_argument("--dry-run", action="store_true", help="Yükleme yapma, sadece videoyu üret")
    ap.add_argument("--hours", type=float, default=float(os.environ.get("LONG_HOURS", "0.23")))
    a = ap.parse_args()

    stamp = datetime.datetime.utcnow().strftime("%Y%m%d-%H%M")
    out = pathlib.Path("out") / f"{a.kind}-{stamp}"; out.mkdir(parents=True, exist_ok=True)

    from . import youtube
    yt = None if a.dry_run else youtube.client()

    inbox = sorted(p for p in pathlib.Path("sketches/inbox").glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
    if a.kind == "short" and inbox and not a.first and not a.series:
        sketch = inbox[0]
        idea = ideas.make_sketch_idea(sketch)
        (out / "idea.json").write_text(json.dumps(idea, indent=2, ensure_ascii=False))
        print("Eskiz serisi:", sketch.name, "|", idea["title"])
        rimg = images.sketch_to_render(sketch, idea["render_prompt"], out / "img" / "render.png")
        video = render.render_sketch(sketch, rimg, out / "video.mp4", idea.get("intro", ""), idea.get("outro", ""),
                                     idea.get("ambience", "brown"))
        if a.dry_run:
            return
        vid = youtube.upload(yt, video, idea["title"], idea["description"], idea.get("tags", []))
        print("Yüklendi: https://youtu.be/" + vid)
        ideas.remember(idea, vid)
        done = pathlib.Path("sketches/done"); done.mkdir(parents=True, exist_ok=True)
        sketch.rename(done / sketch.name)
        return

    if a.first:
        idea = dict(FIRST_SHORT["idea"], kind="short", series=FIRST_SHORT["series"], choice=None)
    else:
        series = a.series or ideas.pick_series(a.kind)
        chosen = ""
        if yt and a.kind == "short" and series == "PORTALS":
            from .votes import winning_choice
            chosen = winning_choice(yt)
        idea = ideas.make_idea(a.kind, series, chosen)
    (out / "idea.json").write_text(json.dumps(idea, indent=2, ensure_ascii=False))
    print("Fikir:", idea["series"], "|", idea["title"])

    imgs = images.generate(idea["image_prompts"], out / "img", vertical=(a.kind == "short"),
                           quality="medium" if a.kind == "short" else "high",
                           palette=idea.get("palette_prompt", ""))
    render.GRADE = idea.get("grade", render.GRADE)
    if a.kind == "short":
        mode = SERIES[idea["series"]]["mode"]
        video = render.render_short(imgs, out / "video.mp4", mode, idea.get("overlays"), idea.get("intro", ""),
                                    idea.get("ambience", "wind"), idea.get("choice"))
        thumb = None
    else:
        video = render.render_long(imgs, out / "video.mp4", idea.get("ambience", "rain"), a.hours)
        thumb = render.thumbnail(imgs[0], out / "thumb.jpg")
    print("Video hazır:", video)

    if a.dry_run:
        return
    vid = youtube.upload(yt, video, idea["title"], idea["description"], idea.get("tags", []), thumb)
    print("Yüklendi: https://youtu.be/" + vid)
    ideas.remember(idea, vid)
    shutil.rmtree(out / "clips", ignore_errors=True); shutil.rmtree(out / "long", ignore_errors=True)

if __name__ == "__main__":
    main()
