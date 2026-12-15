"""FFmpeg ile AIONA videolarını oluşturur. Seriye göre farklı kamera dili kullanılır."""
import os, pathlib, random, subprocess, textwrap

FPS = 30
_FONTS = [os.environ.get("LIMINAL_FONT", ""), "/usr/share/fonts/opentype/inter/Inter-Light.otf",
          "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
FONT = next((f for f in _FONTS if f and pathlib.Path(f).exists()), "")

# seri -> (görsel başı saniye, geçiş süresi, kamera hareketi)
MODES = {
    "portals":  (3.5, 0.45, "through"),
    "choose":   (5.0, 0.6,  "drift"),
    "manifest": (5.5, 1.0,  "walk"),
    "sleep":    (30.0, 0.0, "breathe"),
    "reset":    (12.0, 1.5, "breathe"),
    "memories": (6.5, 1.5,  "drift"),
    "sketch":   (7.0, 2.5,  "walk"),
    "facts":    (6.0, 0.8,  "walk"),
}

def _run(cmd):
    subprocess.run(cmd, check=True)

def _esc(t: str) -> str:
    return t.replace("\\", "").replace("'", "’").replace(":", "\\:").replace("%", "\\%")

def _text(t, fs, y, extra=""):
    font = f"fontfile='{FONT}':" if FONT else ""
    return (f"drawtext={font}text='{_esc(t)}':fontcolor=white:fontsize={fs}:x=(w-text_w)/2:y={y}:"
            f"shadowcolor=black@0.55:shadowx=2:shadowy=2{extra}")

def ambience(kind: str, seconds: float) -> str:
    """Telif sorunu olmayan, FFmpeg ile sentezlenen ortam sesleri."""
    color = {"pink": "pink", "rain": "pink"}.get(kind, "brown")
    f = f"anoisesrc=color={color}:amplitude=0.3:duration={seconds}:sample_rate=48000"
    f += {"rain": ",highpass=f=500,lowpass=f=7000",
          "ocean": ",lowpass=f=800,volume='0.35+0.65*pow(sin(PI*t/8),2)':eval=frame",
          "wind": ",bandpass=f=450:width_type=h:w=500,volume='0.5+0.5*sin(2*PI*t/11)':eval=frame",
          "pink": ",lowpass=f=4000"}.get(kind, ",lowpass=f=1000")
    return f + ",aformat=channel_layouts=stereo"

GRADE = "eq=contrast=1.03:saturation=0.95"  # run.py videoya özel paletin renk düzenlemesini koyar

MUSIC_DIR = pathlib.Path(os.environ.get("MUSIC_DIR", "music"))
MUSIC_EXT = (".mp3", ".m4a", ".wav", ".ogg", ".flac", ".aac")

def music_bed(out: pathlib.Path, seconds: float, volume=0.9) -> pathlib.Path:
    """music/ klasöründeki gerçek müziklerden, aralarında yumuşak geçişle istenen uzunlukta bir ses yatağı yapar.
    Müzik yoksa çok kısık, yumuşak bir ortam sesine düşer."""
    tracks = [t for t in MUSIC_DIR.glob("*") if t.suffix.lower() in MUSIC_EXT] if MUSIC_DIR.exists() else []
    fade_out = max(0.5, min(4.0, seconds / 8))
    if not tracks:
        _run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", ambience("rain", seconds),
              "-af", f"volume=0.25,afade=t=in:d=2,afade=t=out:st={seconds-fade_out:.2f}:d={fade_out:.2f}",
              "-c:a", "aac", "-b:a", "160k", str(out)])
        return out
    random.shuffle(tracks)
    mix = out.with_name(out.stem + "_mix.m4a")
    if seconds <= 90:
        # Short: tek parça, rastgele bir yerinden değil baştan, yumuşak giriş-çıkış
        src = tracks[0]
        _run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", str(src), "-t", f"{seconds:.2f}",
              "-af", f"loudnorm=I=-16:TP=-1.5,volume={volume},afade=t=in:d=1.5,afade=t=out:st={seconds-fade_out:.2f}:d={fade_out:.2f}",
              "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(out)])
        return out
    # Uzun video: parçaları 6 sn çapraz geçişle birleştir, sonra gereken süreye kadar döngüye al
    chosen = tracks[:12]
    inputs = sum([["-i", str(t)] for t in chosen], [])
    if len(chosen) == 1:
        filt = "[0:a]anull[m]"
    else:
        filt, last = "", "0:a"
        for i in range(1, len(chosen)):
            filt += f"[{last}][{i}:a]acrossfade=d=6:c1=tri:c2=tri[x{i}];"
            last = f"x{i}"
        filt += f"[{last}]anull[m]"
    _run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", filt + ";[m]loudnorm=I=-20:TP=-2[o]",
          "-map", "[o]", "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(mix)])
    _run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", str(mix), "-t", f"{seconds:.2f}",
          "-af", f"volume={volume},afade=t=in:d=4,afade=t=out:st={seconds-8:.2f}:d=8",
          "-c:a", "aac", "-b:a", "192k", str(out)])
    return out

def _zoom(motion, frames):
    c = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    if motion == "through":   # kapıya doğru hızlanarak dal
        return f"z='1+0.9*pow(on/{frames},2)':{c}"
    if motion == "walk":      # yürür gibi ileri
        return f"z='1+0.22*on/{frames}':{c}"
    if motion == "breathe":   # nefes alan yavaş zoom, başı ve sonu aynı
        return f"z='1.05+0.05*sin(2*PI*on/{frames})':{c}"
    d = random.choice([1, -1])  # drift: yavaş yana kayma
    return f"z='1.12':x='(iw-iw/zoom)*({0 if d>0 else 1}+{d}*on/{frames})':y='ih/2-(ih/zoom/2)'"

def _caption(text, out_dir, idx, w, h, seconds):
    """Okunaklı, satırlara bölünmüş bilgi yazısı (yarı saydam kutu içinde)."""
    lines = textwrap.wrap(text, 26)
    tf = out_dir / f"cap{idx:02d}.txt"
    tf.write_text("\n".join(lines))
    font = f"fontfile='{FONT}':" if FONT else ""
    fade = f"alpha='if(lt(t,0.5),t/0.5,if(gt(t,{seconds-0.5}),({seconds}-t)/0.5,1))'"
    return (f"drawtext={font}textfile='{tf}':fontcolor=white:fontsize={int(h*0.033)}:line_spacing={int(h*0.012)}:"
            f"x=(w-text_w)/2:y=h*0.66:box=1:boxcolor=black@0.38:boxborderw={int(w*0.035)}:{fade}")

SUBSCRIBE = "Subscribe to AIONA for more"

def _subscribe(w, h, start, end):
    """Altta, kısa süre görünen sade 'abone ol' yazısı."""
    font = f"fontfile='{FONT}':" if FONT else ""
    a = f"alpha='if(lt(t,{start}+0.6),(t-{start})/0.6,if(gt(t,{end}-0.6),({end}-t)/0.6,1))'"
    return (f"drawtext={font}text='{_esc(SUBSCRIBE)}':fontcolor=white:fontsize={int(h*0.026)}:x=(w-text_w)/2:y=h*0.90:"
            f"box=1:boxcolor=black@0.35:boxborderw={int(h*0.012)}:enable='between(t,{start},{end})':{a}")

def _clip(img, out, seconds, w, h, motion, overlay="", look="", caption=""):
    frames = int(seconds * FPS)
    vf = (f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2},"
          f"zoompan={_zoom(motion, frames)}:d={frames}:s={w}x{h}:fps={FPS},setsar=1")
    if look == "warm":
        vf += ",colorbalance=rs=0.06:gs=0.02:bs=-0.06,eq=saturation=0.85,vignette=PI/5"
    vf += f",{GRADE},noise=alls=4:allf=t"  # palete özel renk düzenlemesi + hafif film greni
    if caption:
        vf += "," + _caption(caption, pathlib.Path(out).parent, int(random.random()*1e6), w, h, seconds)
    elif overlay:
        fade = f":alpha='if(lt(t,0.6),t/0.6,if(gt(t,{seconds-0.6}),({seconds}-t)/0.6,1))'"
        vf += "," + _text(overlay, int(h * 0.034), "h*0.72", fade)
    vf += ",format=yuv420p"
    _run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(img), "-vf", vf, "-t", str(seconds),
          "-c:v", "libx264", "-preset", "medium", "-crf", "19", str(out)])

def _end_card(img, out, w, h, choice, seconds=4.0):
    fs = int(h * 0.03)
    vf = (f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},gblur=sigma=20,eq=brightness=-0.15,"
          + ",".join([_text("Which door next?", int(fs * 1.4), "h*0.33"),
                      _text(f"A · {choice['A']}", fs, "h*0.46"),
                      _text(f"B · {choice['B']}", fs, "h*0.53"),
                      _text("Comment A or B", int(fs * 0.8), "h*0.65")]) + f",fps={FPS},setsar=1,format=yuv420p")
    _run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(img), "-vf", vf, "-t", str(seconds),
          "-c:v", "libx264", "-preset", "medium", "-crf", "19", str(out)])

def render_short(images, out: pathlib.Path, mode="portals", overlays=None, intro="", amb="wind", choice=None):
    w, h = 1080, 1920
    per, fade, motion = MODES[mode]
    if mode == "sleep":
        per = 30.0 / max(1, len(images))
    overlays = overlays or [""] * len(images)
    work = out.parent / "clips"; work.mkdir(parents=True, exist_ok=True)
    clips, durs = [], []
    for i, img in enumerate(images):
        txt = overlays[i] if i < len(overlays) else ""
        if i == 0 and intro and not txt:
            txt = intro
        c = work / f"c{i:02d}.mp4"
        if mode == "facts":
            _clip(img, c, per, w, h, motion, "", "", txt)
        else:
            _clip(img, c, per, w, h, motion, txt, "warm" if mode == "memories" else "")
        clips.append(c); durs.append(per)
    if choice:
        c = work / "end.mp4"; _end_card(images[-1], c, w, h, choice); clips.append(c); durs.append(4.0)
    total = sum(durs) - fade * (len(clips) - 1)
    inputs = sum([["-i", str(c)] for c in clips], [])
    filt, last, off = "", "0:v", 0.0
    for i in range(1, len(clips)):
        off += durs[i - 1] - fade
        tr = "fade"
        filt += f"[{last}][{i}:v]xfade=transition={tr}:duration={fade}:offset={off:.3f}[v{i}];"
        last = f"v{i}"
    bed = music_bed(work / "music.m4a", total)
    inputs += ["-i", str(bed)]
    filt = filt.rstrip(";") if filt else ""
    vmap = f"[{last}]" if len(clips) > 1 else "0:v"
    sub = _subscribe(w, h, max(0, total - 3.5), total)
    if filt:
        filt += f";[{last}]{sub}[vs]"
    else:
        filt = f"[0:v]{sub}[vs]"
    vmap = "[vs]"
    fc = ["-filter_complex", filt]
    _run(["ffmpeg", "-y", "-loglevel", "error", *inputs, *fc, "-map", vmap, "-map", f"{len(clips)}:a",
          "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "160k", "-t", f"{total:.2f}", "-movflags", "+faststart", str(out)])
    return out

def _duration(path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())

def render_long(images, out: pathlib.Path, amb="rain", hours=2.0, loop_minutes=1.5, fade=5.0):
    """16:9 uzun video: gerçekçi mekanlar, çok yavaş kamera, huzurlu müzik.
    Her mekan için kısa bir döngü üretilir ve yeniden kodlanmadan uzatılır (hızlı);
    birden fazla mekan varsa aralarına yumuşak 'eşikten geçiş' klibi eklenir. Müzik en sonda eklenir."""
    w, h = 1920, 1080
    work = out.parent / "long"; work.mkdir(parents=True, exist_ok=True)
    seg = int(loop_minutes * 60)
    per_space = hours * 60 / len(images)
    parts = []
    enc = ["-an", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-g", str(FPS * 2), "-pix_fmt", "yuv420p"]
    grain = f",{GRADE},noise=alls=3:allf=t"
    for i, img in enumerate(images):
        loop = work / f"loop{i}.mp4"
        frames = seg * FPS
        vf = (f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2},"
              f"zoompan={_zoom('breathe', frames)}:d={frames}:s={w}x{h}:fps={FPS},setsar=1{grain}")
        _run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(img), "-vf", vf, "-t", str(seg), *enc, str(loop)])
        parts += [loop.name] * max(1, round(per_space / loop_minutes))
        if i + 1 < len(images):
            nxt = images[i + 1]
            tr = work / f"tr{i}.mp4"
            n = int(fade * 2 * FPS)
            _run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", str(fade * 2), "-i", str(img),
                  "-loop", "1", "-t", str(fade * 2), "-i", str(nxt), "-filter_complex",
                  f"[0:v]scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2},"
                  f"zoompan=z='1.05+0.35*pow(on/{n},2)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={w}x{h}:fps={FPS},setsar=1[a0];"
                  f"[1:v]scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2},"
                  f"zoompan={_zoom('breathe', seg*FPS)}:d={n}:s={w}x{h}:fps={FPS},setsar=1[b0];"
                  f"[a0][b0]xfade=transition=fade:duration={fade}:offset={fade*0.5}{grain},format=yuv420p[v]",
                  "-map", "[v]", "-t", str(fade * 1.5), *enc, str(tr)])
            parts.append(tr.name)
    outro = work / "outro.mp4"
    frames = 20 * FPS
    vf = (f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2},"
          f"zoompan={_zoom('breathe', seg*FPS)}:d={frames}:s={w}x{h}:fps={FPS},setsar=1{grain},{_subscribe(w, h, 2, 18)}")
    _run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(images[-1]), "-vf", vf, "-t", "20", *enc, str(outro)])
    parts.append(outro.name)
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    silent = work / "video_only.mp4"
    _run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(silent)])
    bed = music_bed(work / "music.m4a", _duration(silent), volume=0.8)
    _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(bed), "-map", "0:v", "-map", "1:a",
          "-c", "copy", "-shortest", "-movflags", "+faststart", str(out)])
    return out

def thumbnail(image, out: pathlib.Path, title: str = ""):
    vf = "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720"
    if title:
        vf += "," + _text(title.upper(), 64, "h*0.80")
    _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(image), "-vf", vf, "-frames:v", "1", "-q:v", "2", str(out)])
    return out


def render_sketch(sketch, render_img, out: pathlib.Path, intro="", outro="", amb="brown"):
    """Eskiz kağıt üzerinde başlar, soldan sağa 'çizim canlanıyor' geçişiyle fotogerçekçi mekana dönüşür."""
    w, h = 1080, 1920
    work = out.parent / "clips"; work.mkdir(parents=True, exist_ok=True)
    a, b = work / "sk.mp4", work / "rn.mp4"
    _clip(sketch, a, 6.0, w, h, "walk", intro)
    _clip(render_img, b, 9.0, w, h, "walk", outro)
    total = 6.0 + 9.0 - 2.5
    bed = music_bed(work / "music.m4a", total)
    _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(a), "-i", str(b), "-i", str(bed), "-filter_complex",
          f"[0:v][1:v]xfade=transition=wiperight:duration=2.5:offset=3.5[v]",
          "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "160k", "-t", str(total), "-movflags", "+faststart", str(out)])
    return out
