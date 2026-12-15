"""3. günlük Short: Blender'da render edilen, kusursuz dönen parametrik mimari döngüler (yapay zekâ görseli yok).
Kullanım: python -m liminal.loops [--form twist_tower] [--dry-run]"""
import argparse, datetime, json, os, pathlib, random, subprocess, sys
from . import idea as ideas, render
from .series import PALETTES

# Her paletin 3D sahne renkleri (arka plan, ana malzeme, vurgu) — 0-1 doğrusal RGB
LOOP_COLOURS = {
    "Nocturne": ([0.010, 0.016, 0.040], [0.42, 0.48, 0.60], [0.80, 0.82, 0.90]),
    "Ember":    ([0.030, 0.014, 0.006], [0.55, 0.36, 0.18], [1.00, 0.62, 0.25]),
    "Fog":      ([0.110, 0.105, 0.095], [0.70, 0.68, 0.64], [0.92, 0.90, 0.85]),
    "Moss":     ([0.020, 0.032, 0.020], [0.38, 0.45, 0.33], [0.80, 0.78, 0.66]),
    "Dusk":     ([0.035, 0.022, 0.045], [0.52, 0.42, 0.55], [0.90, 0.72, 0.68]),
    "Terra":    ([0.050, 0.020, 0.012], [0.62, 0.32, 0.20], [0.95, 0.80, 0.58]),
    "Tide":     ([0.006, 0.030, 0.038], [0.20, 0.45, 0.48], [0.90, 0.84, 0.68]),
    "Ink":      ([0.012, 0.012, 0.012], [0.30, 0.30, 0.31], [1.00, 0.70, 0.40]),
}

FORMS = {
    "endless_arcade": "Endless Arcade",
    "oculus_dome":    "Coffered Dome",
    "kinetic_facade": "Kinetic Facade",
    "infinite_stair": "Infinite Staircase",
    "twist_tower":    "Twisting Tower",
}

TITLES = [
    "Oddly Satisfying Architecture: {f} 🌀",
    "This {f} Never Ends 🌀",
    "An Architect's Satisfying Loop: {f}",
    "Try to Find Where This {f} Loops 🌀",
    "{f} — a Perfect Architectural Loop",
]

LOOP_SECONDS = float(os.environ.get("LOOP_SECONDS", "5"))
LOOP_FPS = 24
REPEATS = int(os.environ.get("LOOP_REPEATS", "3"))     # Short = döngü x3 (~15 sn), YouTube ayrıca kendisi de döndürür
RES = (720, 1280)                                       # render çözünürlüğü; video 1080x1920'ye büyütülür
SAMPLES = int(os.environ.get("LOOP_SAMPLES", "20"))

def pick(form=None):
    hist = [h for h in ideas.history() if h.get("series") == "LOOPS"]
    recent_forms = [h.get("form") for h in hist[-3:]]
    recent_pal = [h.get("palette") for h in ideas.history()[-3:]]
    form = form or random.choice([f for f in FORMS if f not in recent_forms] or list(FORMS))
    pal = random.choice([p for p in PALETTES if p["name"] not in recent_pal] or PALETTES)
    name = FORMS[form]
    title = random.choice(TITLES).format(f=name) + " #shorts"
    description = (f"{name} — a seamless parametric loop, designed and rendered in 3D by an architect.\n"
                   f"Colour palette: {pal['name']}.\n\n"
                   "AIONA: where architecture meets the mind. Subscribe for daily neuroarchitecture, "
                   "satisfying architectural loops and calm sleep spaces.\n\n"
                   "#satisfying #architecture #3d #loop #parametricdesign #shorts")
    tags = ["satisfying", "oddly satisfying", "architecture", "3d loop", "parametric design",
            "computational design", "blender", "loop", "relaxing", name.lower()]
    return dict(kind="short", series="LOOPS", form=form, palette=pal["name"], grade=pal["grade"],
                title=title, description=description, tags=tags)

def render_loop(idea, out: pathlib.Path) -> pathlib.Path:
    frames_dir = out / "frames"; frames_dir.mkdir(parents=True, exist_ok=True)
    bg, main, acc = LOOP_COLOURS[idea["palette"]]
    params = dict(form=idea["form"], seed=random.randint(1, 10**6), frames=int(LOOP_SECONDS * LOOP_FPS),
                  width=RES[0], height=RES[1], samples=SAMPLES, out=str(frames_dir), bg=bg, main=main, accent=acc)
    pj = out / "params.json"; pj.write_text(json.dumps(params))
    script = pathlib.Path(__file__).with_name("blender_loop.py")
    subprocess.run([sys.executable, str(script), str(pj)], check=True)

    # Kareleri videoya çevir: 1080x1920'ye büyüt, palet renk düzenlemesi + hafif gren
    loop = out / "loop.mp4"
    render._run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(LOOP_FPS), "-i", str(frames_dir / "f_%04d.png"),
                 "-vf", f"scale=1080:1920:flags=lanczos,{idea['grade']},noise=alls=3:allf=t,fps=30,format=yuv420p",
                 "-c:v", "libx264", "-preset", "slow", "-crf", "18", str(loop)])
    seconds = LOOP_SECONDS * REPEATS
    music = render.music_bed(out / "music.m4a", seconds, volume=0.8)
    video = out / "video.mp4"
    # Abone yazısı tüm süre boyunca sabit (döngü kesintisiz kalsın diye, sadece en başta yumuşakça belirir)
    sub = render._subscribe(1080, 1920, 0.0, seconds + 1)
    render._run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", str(REPEATS - 1), "-i", str(loop), "-i", str(music),
                 "-filter_complex", f"[0:v]{sub},format=yuv420p[v]", "-map", "[v]", "-map", "1:a",
                 "-t", f"{seconds:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                 "-c:a", "aac", "-b:a", "192k", "-shortest", str(video)])
    return video

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--form", choices=list(FORMS))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    idea = pick(a.form)
    out = pathlib.Path("out") / ("loop-" + datetime.datetime.utcnow().strftime("%Y%m%d-%H%M"))
    out.mkdir(parents=True, exist_ok=True)
    (out / "idea.json").write_text(json.dumps(idea, indent=2, ensure_ascii=False))
    print("Döngü:", idea["form"], "|", idea["palette"], "|", idea["title"])
    video = render_loop(idea, out)
    print("Video hazır:", video)
    if a.dry_run:
        return
    from . import youtube
    yt = youtube.client()
    # Gerçek 3D render: yapay zekâ ile üretilmiş gerçekçi içerik değil, sentetik beyanı gerekmez
    vid = youtube.upload(yt, video, idea["title"], idea["description"], idea["tags"], synthetic=False)
    print("Yüklendi: https://youtu.be/" + vid)
    ideas.remember(idea, vid)

if __name__ == "__main__":
    main()
