#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["numpy", "pillow", "opencv-python-headless", "skia-python"]
# ///
"""Everything between "I have an idea" and a finished film, run on your own computer.

  director.py doctor                                       what is installed, what is missing
  director.py new    <film-folder> [--template starter|picture-in-picture|hyperframes]
  director.py scan   <film-folder> <files or folders...>    look through the person's clips and photos: contact sheets + list
  director.py clip   <film-folder> <video> --name N --start S --seconds S    pull a clip out as frames, ready to draw
  director.py words  <film-folder> [clip numbers]           what people say in the clips (needs whisper; a few minutes)
  director.py look   <film-folder> <clip or video> [--box cx,cy,w]   big stills with a ruler, to read positions and pick moments
  director.py track  <film-folder> <clip> --box cx,cy,w     follow a screen or surface, so things stay stuck to it
  director.py treat  <film-folder> <clip or photo> --look tv|screen|burn|whip-in|whip-out    bake a look into a copy of a clip
  director.py graph  <film-folder> [name ...]    draws value and speed of every move in GRAPHS, and warns about kinks
  director.py plan   <film-folder> [--times]                check plan.json, write PLAN.md (the shot table). --times takes the shot times from film.py
  director.py board  <film-folder>                          the storyboard sheets to show the person
  director.py stills <film-folder> 1.0 2.5 ...              single frames at full size
  director.py strip  <film-folder> --from S --to S          every frame of a short moment, to judge motion
  director.py compare <film-folder> <reference video> --pairs 1.2=3.4,...   reference above, ours below
  director.py render <film-folder> [--draft]                the film (draft = small, fast, no blur, allowed before approval)
  director.py check  <film-folder>                          measure the finished file

Two engines. A film with a film.py is drawn by kit.py (Skia). A film with an index.html is drawn by HyperFrames (HTML, GSAP,
Three.js, canvas, Lottie in a headless Chrome; needs Node 22). Plan, boards, approval, sound and checks are the same for both.

Run it with `uv run director.py ...` (fetches the Python packages by itself) or python3 if they are installed.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
try:
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError as e:
    if len(sys.argv) < 2 or sys.argv[1] != "doctor":
        sys.exit(f"{e.name} is missing. Run this with `uv run`, or: python3 -m pip install --user numpy pillow opencv-python-headless skia-python")
VIDEO, PHOTO = (".mp4", ".mov", ".m4v", ".webm", ".mkv"), (".jpg", ".jpeg", ".png", ".webp", ".heic")


def run(cmd, **k): return subprocess.run([str(x) for x in cmd], capture_output=True, text=True, **k)
def must(cmd, **k):
    r = run(cmd, **k)
    if r.returncode: sys.exit(f"failed: {' '.join(map(str, cmd[:4]))}...\n{r.stderr[-900:]}")
    return r


def fnt(size, bold=False):
    names = (["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if bold
             else ["/System/Library/Fonts/Supplemental/Arial.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
    for p in names:
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()


HF = os.environ.get("HYPERFRAMES_CLI", "hyperframes@0.9.102")        # the release this was tested with; set the variable to use another one


def hf(*args, stop=True):
    npx = shutil.which("npx")
    if not npx: sys.exit("this film is drawn with HyperFrames, which needs Node.js 22 or newer: https://nodejs.org")
    env = {"HYPERFRAMES_NO_TELEMETRY": "1", "HYPERFRAMES_NO_UPDATE_CHECK": "1", "HYPERFRAMES_SKIP_SKILLS": "1", **os.environ}      # no usage reports unless the person sets this to 0
    r = subprocess.run([npx, "--yes", HF, *map(str, args)], capture_output=True, text=True, env=env, encoding="utf-8", errors="replace")
    if r.returncode and stop: sys.exit(f"hyperframes {args[0]} failed:\n{(r.stderr + r.stdout)[-1500:]}")
    return r


class Html:
    "a film written for HyperFrames: index.html. Frames are asked for in one go, because starting the browser is the slow part"

    def __init__(self, f):
        s = open(os.path.join(f, "index.html"), encoding="utf-8").read(); root = next((m for m in re.findall(r"<div[^>]*data-composition-id[^>]*>", s)), "")
        g = lambda k: float(re.search(rf'data-{k}="([\d.]+)"', root)[1])
        try: self.SIZE, self.DUR = (int(g("width")), int(g("height"))), g("duration")
        except TypeError: sys.exit("the first <div data-composition-id> in index.html needs data-width, data-height and data-duration")
        self.f, self.FPS, self.got = f, read_plan(f).get("fps", 30), {}

    def shoot(self, times):
        T = sorted({min(round(t, 3), round(self.DUR - .001, 3)) for t in times} - set(self.got)); d = os.path.join(self.f, "sheets", ".frames")
        if not T: return
        shutil.rmtree(d, ignore_errors=True); hf("snapshot", self.f, "--at", ",".join(f"{t:g}" for t in T), "--output", d, "--keep", "--no-end")
        for t in T:
            p = os.path.join(d, f"at-{t:g}s.png")
            if not os.path.exists(p): sys.exit(f"HyperFrames gave no picture for {t:g} s; it made {sorted(ls(d))[:8]}")
            self.got[t] = Image.open(p).convert("RGB").copy()
        shutil.rmtree(d, ignore_errors=True)


def prepare(film, times):
    if isinstance(film, Html): film.shoot(times)


def load(folder):
    f = os.path.abspath(folder)
    if os.path.exists(os.path.join(f, "index.html")) and not os.path.exists(os.path.join(f, "film.py")): return f, Html(f), None
    if not os.path.exists(os.path.join(f, "film.py")): sys.exit(f"no film.py or index.html in {f}. Start one with: director.py new {folder}")
    os.environ["FILM_DIR"] = f; sys.path[:0] = [HERE, f]
    spec = importlib.util.spec_from_file_location("film", os.path.join(f, "film.py")); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    import kit
    return f, m, kit


def picture(kit, film, t, scale, blur=False):
    if isinstance(film, Html):
        film.shoot([t]); im = film.got[min(round(t, 3), round(film.DUR - .001, 3))]; return im.resize((round(film.SIZE[0] * scale), round(film.SIZE[1] * scale)), Image.LANCZOS)
    im = kit.frame(film, t, scale, blur); return Image.fromarray(im.toarray(colorType=kit.skia.kRGBA_8888_ColorType)).convert("RGB")


# ------------------------------------------------------------------ setup

def ls(d):
    "what's in a folder, without the ._ helper files macOS leaves on external drives"
    return [x for x in os.listdir(d) if x[:2] != "._"]


def doctor(a):
    ok = True
    def line(good, what, why, fix=""):
        print(("  ok       " if good else "  MISSING  ") + what + ("" if good else f"  ({why}). {fix}"))
    ff = shutil.which("ffmpeg") and shutil.which("ffprobe"); ok &= bool(ff)
    line(ff, "ffmpeg", "needed for everything", "`scripts/fetch.py` and `scripts/motion.py` fetch a copy by themselves; better: macOS: brew install ffmpeg · Windows: winget install ffmpeg · Linux: apt install ffmpeg")
    line(shutil.which("uv"), "uv", "handy: runs these tools without installing Python packages", "https://docs.astral.sh/uv/")
    for m, why in (("numpy", ""), ("PIL", ""), ("cv2", ""), ("skia", "")):
        got = importlib.util.find_spec(m) is not None; ok &= got; line(got, f"python: {m}", "needed", "use `uv run`, or pip install numpy pillow opencv-python-headless skia-python")
    v = run(["node", "-v"]).stdout.strip() if shutil.which("node") and shutil.which("npx") else ""; line(v and int(re.sub(r"\D.*", "", v[1:]) or 0) >= 22, f"node {v or '22+'}", "only for films drawn with HyperFrames: 3D, app screens, charts, web pages", "https://nodejs.org, version 22 or newer. HyperFrames and its browser are fetched the first time, a few hundred MB")
    line(shutil.which("yt-dlp") or shutil.which("uv"), "yt-dlp", "only to study a reference from a link", "pip install yt-dlp, or send the file instead")
    line(shutil.which("whisper"), "whisper", "only for transcripts", "pip install openai-whisper")
    line(os.environ.get("ELEVENLABS_API_KEY"), "ElevenLabs key", "optional: the free local voice works without it", "set ELEVENLABS_API_KEY in your own terminal; never paste it in the chat")
    print(f"  free disk {shutil.disk_usage(os.path.expanduser('~')).free / 1e9:.1f} GB, {os.cpu_count()} cores"); sys.exit(0 if ok else 1)


def new(a):
    f = os.path.abspath(a.folder); TD = os.path.join(HERE, "..", "templates"); rd = lambda p: open(p, encoding="utf-8").read()
    files = lambda t: sorted(os.path.relpath(os.path.join(d, n), os.path.join(TD, t)) for d, _, ns in os.walk(os.path.join(TD, t)) for n in ns if n[0] not in "._" and "__" not in d)
    SHAPE = (r"\(\d+, \d+\), 60", r'"size": \[[^\]]*\]', r'data-width="\d+" data-height="\d+"', r"width=\d+, height=\d+")
    norm = lambda p: re.sub("|".join(SHAPE), "SIZE", rd(p)); same = lambda x, y: os.path.exists(x) and norm(x) == norm(y)                    # a chosen shape is not "worked on"
    if any(os.path.exists(os.path.join(f, n)) for n in ("film.py", "index.html")):          # an untouched template may be swapped for another one
        old = next((t for t in ls(TD) if t[0] != "." and all(same(os.path.join(f, n), os.path.join(TD, t, n)) for n in files(t))), None)
        if not old: sys.exit("there is already a film here that has been worked on; nothing was changed")
        a.size = a.size or "x".join(map(str, read_plan(f)["size"]))                         # keep the shape they chose
        for n in files(old): os.remove(os.path.join(f, n))
    w, h = [int(x) for x in a.size.lower().split("x")] if a.size else (1920, 1080)
    for n in files(a.template):
        p = os.path.join(f, n); os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p): continue
        s = rd(os.path.join(TD, a.template, n))
        for r, b in zip(SHAPE, (f"({w}, {h}), 60", f'"size": [{w}, {h}]', f'data-width="{w}" data-height="{h}"', f"width={w}, height={h}")): s = re.sub(r, b, s)
        open(p, "w", encoding="utf-8").write(s)
    for d in ("media", "sound", "sheets", "out"): os.makedirs(os.path.join(f, d), exist_ok=True)
    print("made", f, sorted(ls(f)))


# ------------------------------------------------------------------ the person's own material

def probe(p):
    j = json.loads(must(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", p]).stdout); v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    if not v: return None
    rot = 0
    for s in v.get("side_data_list", []): rot = abs(int(s.get("rotation", 0))) or rot
    w, h = (v["height"], v["width"]) if rot in (90, 270) else (v["width"], v["height"]); n, d = map(float, (v.get("avg_frame_rate") or "0/1").split("/"))
    return dict(w=w, h=h, seconds=round(float(j["format"].get("duration", 0)), 2), fps=round(n / d, 2) if d else 0, sound=any(s["codec_type"] == "audio" for s in j["streams"]), hdr=v.get("color_transfer") in ("arib-std-b67", "smpte2084"), filmed=next((str(g[k])[:16].replace("T", " ") for g in (j["format"].get("tags", {}),) for k in ("com.apple.quicktime.creationdate", "creation_time") if g.get(k)), None))


def grab(p, t, w):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", p, "-frames:v", "1", "-vf", f"scale={w}:-2", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout
    return cv2.imdecode(np.frombuffer(r, np.uint8), 1) if r else None


def scan(a):
    f = os.path.abspath(a.folder); files = []
    for s in a.src:
        s = os.path.expanduser(s)
        files += [os.path.join(d, n) for d, _, ns in os.walk(s) for n in ns if n[:2] != "._"] if os.path.isdir(s) else [s]
    files = sorted(p for p in files if p.lower().endswith(VIDEO + PHOTO) and os.path.basename(p)[0] != ".")[:a.max]
    if not files: sys.exit("no videos or photos found there")
    def one(p):
        try:
            if p.lower().endswith(VIDEO):
                m = probe(p); T = [m["seconds"] * k for k in (.08, .25, .42, .59, .76, .93)]; ims = [grab(p, t, 320) for t in T]
            else:
                im = cv2.imread(p)
                if im is None and shutil.which("sips"):
                    tmp = os.path.join(f, "sheets", f"_{os.path.basename(p)}.jpg"); run(["sips", "-s", "format", "jpeg", "-Z", "1600", p, "--out", tmp]); im = cv2.imread(tmp); os.path.exists(tmp) and os.remove(tmp)
                if im is None: return None
                e = None
                try: x = Image.open(p).getexif(); e = x.get_ifd(0x8769).get(36867) or x.get(306)
                except Exception: pass
                m = dict(w=im.shape[1], h=im.shape[0], photo=True, filmed=str(e)[:16].replace(":", "-", 2) if e else None); T, ims = [0], [im]
            ims = [i for i in ims if i is not None]; m["file"] = p; m["sharp"] = round(float(np.median([cv2.Laplacian(cv2.resize(cv2.cvtColor(i, cv2.COLOR_BGR2GRAY), (320, 180)), cv2.CV_64F).var() for i in ims])))
            return m, T, ims
        except (Exception, SystemExit): return None
    os.makedirs(os.path.join(f, "sheets"), exist_ok=True); got = [g for g in ThreadPoolExecutor(3).map(one, files) if g]; rows, cw, ch = [], 250, 141
    mid = float(np.median([g[0]["sharp"] for g in got])) if got else 0
    for n, (m, T, ims) in enumerate(got, 1):
        m["n"] = n; row = Image.new("RGB", (cw * 6, ch + 24), "#202020"); d = ImageDraw.Draw(row)
        what = "photo" if m.get("photo") else f"{m['seconds']} s, {m['fps']:g} fps" + (", HDR" if m["hdr"] else "") + (", has sound" if m["sound"] else "")
        d.text((6, 4), f"{n}   {os.path.basename(m['file'])}   {m['w']}x{m['h']}   {what}   {m.get('filmed') or 'no date'}" + ("   LOOKS SOFT next to the others" if m["sharp"] < .3 * mid else ""), "#ffffff", fnt(13, True))
        for k, (t, im) in enumerate(zip(T, ims)):
            z = min(cw / im.shape[1], ch / im.shape[0]); im = cv2.resize(im, (int(im.shape[1] * z), int(im.shape[0] * z)), interpolation=cv2.INTER_AREA); row.paste(Image.fromarray(im[..., ::-1]), (k * cw + (cw - im.shape[1]) // 2, 24))
            if not m.get("photo"): d.text((k * cw + 5, ch + 6), f"{t:.1f}s", "#ffe14d", fnt(12, True))
        rows.append(row)
    for p in range(0, len(rows), 9):
        R = rows[p:p + 9]; S = Image.new("RGB", (cw * 6, (ch + 24) * len(R)), "#202020"); [S.paste(r, (0, i * (ch + 24))) for i, r in enumerate(R)]; o = os.path.join(f, "sheets", f"your_clips_{p // 9 + 1}.jpg"); S.save(o, quality=86); print(o)
    json.dump([g[0] for g in got], open(os.path.join(f, "media.json"), "w"), indent=1); print(len(got), "files read,", len(files) - len(got), "could not be read. List: media.json"); days = sorted({g[0]["filmed"][:10] for g in got if g[0].get("filmed")})
    if len(days) > 1: print(f"filmed on {len(days)} different days: {', '.join(days)}. Ask before telling it as one event")
    if any(g[0].get("sound") for g in got): print("some clips have sound: `words` writes down what people say, often the best line of the film is in there")


def words(a):
    f = os.path.abspath(a.folder); L = [m for m in json.load(open(os.path.join(f, "media.json"))) if m.get("sound") and (not a.clips or m["n"] in a.clips)]; d = os.path.join(f, "sound", "said"); os.makedirs(d, exist_ok=True)
    if not shutil.which("whisper"): sys.exit("whisper isn't installed: pip install openai-whisper (the first run downloads a speech model)")
    wav = []
    for m in L: w = os.path.join(d, f"{m['n']:02d}.wav"); must(["ffmpeg", "-v", "error", "-y", "-i", m["file"], "-ac", "1", "-ar", "16000", w]); wav.append(w)
    must(["whisper", *wav, "--model", a.model, "--output_dir", d, "--output_format", "json", "--verbose", "False", "--fp16", "False"] + (["--language", a.language] if a.language else []))
    for m, w in zip(L, wav):
        j = w[:-4] + ".json"; S = json.load(open(j))["segments"] if os.path.exists(j) else []; os.remove(w); print(f"{m['n']}  {os.path.basename(m['file'])}")
        for s in S: print(f"    {s['start']:.1f}-{s['end']:.1f} s  {s['text'].strip()}" + ("   (unsure)" if s["avg_logprob"] < -.8 or s["no_speech_prob"] > .5 else ""))
    print("a speech model mishears names and noisy rooms: check a line with the person before it goes in the film")


def clip(a):
    f = os.path.abspath(a.folder); o = os.path.join(f, "media", a.name); m = probe(a.video)
    if a.start + a.seconds > m["seconds"] + .05: sys.exit(f"the clip is only {m['seconds']} s long")
    n = int(round(a.seconds * a.fps)); shutil.rmtree(o, ignore_errors=True); os.makedirs(o)
    need = n * .45e6
    if shutil.disk_usage(f).free < need + 1e9: sys.exit("not enough free disk for these frames")
    if m["hdr"] and sys.platform == "darwin" and shutil.which("swiftc"):      # Apple's own HDR to SDR conversion keeps skin tones right
        tool = os.path.join(f, "media", ".sdr")
        if not os.path.exists(tool): must(["swiftc", "-O", os.path.join(HERE, "sdr.swift"), "-o", tool])
        must([tool, a.video, o, a.start, n, a.fps])
        for x in ls(o):                                             # phones film in 4K; keep only the size we draw at
            q = os.path.join(o, x); im = Image.open(q)
            if im.width <= a.width: break
            im.resize((a.width, round(im.height * a.width / im.width)), Image.LANCZOS).save(q, quality=93)
    else:
        tm = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p," if m["hdr"] else ""
        must(["ffmpeg", "-v", "error", "-ss", a.start, "-i", a.video, "-vf", f"{tm}fps={a.fps},scale='min({a.width},iw)':-2:flags=lanczos", "-frames:v", n, "-q:v", 2, "-start_number", 0, os.path.join(o, "%03d.jpg")])
        if m["hdr"]: print("HDR clip converted with a general recipe: compare the colours with the original")
    print(f"{sum(os.path.getsize(os.path.join(o, x)) for x in ls(o)) / 1e6:.0f} MB,", len(ls(o)), "frames in", os.path.relpath(o, f), "· use it as Media('media/%s')" % a.name)
    if os.path.exists(os.path.join(f, "index.html")):                          # a browser plays a file, not a folder
        must(["ffmpeg", "-v", "error", "-y", "-framerate", a.fps, "-i", os.path.join(o, "%03d.jpg"), "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "14", "-g", "10", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", o + ".mp4"]); print(f'in index.html: <video class="clip" src="media/{a.name}.mp4" muted data-start="0" data-duration="{a.seconds:g}">. The folder of frames is only needed for `track`')


def look(a):
    f = os.path.abspath(a.folder); d = os.path.join(f, "media", a.clip); C = []
    if os.path.isdir(d): F = sorted(x for x in ls(d) if x.endswith(".jpg")); at = [int(x) for x in a.at] if a.at else sorted({0, len(F) // 2, len(F) - 1}); G = [(f"frame {i}", cv2.imread(os.path.join(d, F[min(i, len(F) - 1)]))) for i in at]
    else: L = probe(a.clip)["seconds"]; G = [(f"{t:.2f} s", grab(a.clip, t, 1280)) for t in (a.at or [L * k for k in (.06, .2, .34, .48, .62, .76, .9)])]
    for name, im in G:
        if im is None: continue
        im = cv2.resize(im, (780, round(780 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA); h, w = im.shape[:2]
        for k in range(1, 10): c = (90, 90, 255) if k == 5 else (255, 255, 255); cv2.line(im, (w * k // 10, 0), (w * k // 10, h), c, 1); cv2.line(im, (0, h * k // 10), (w, h * k // 10), c, 1)
        if a.box: x, y, q = [float(v) for v in a.box.split(",")]; cv2.rectangle(im, (int((x - q / 2) * w), int((y - q / 2) * h)), (int((x + q / 2) * w), int((y + q / 2) * h)), (0, 220, 255), 3)
        cv2.rectangle(im, (0, 0), (170, 26), (0, 0, 0), -1); cv2.putText(im, name, (6, 19), 0, .6, (0, 255, 255), 1, cv2.LINE_AA); C.append(im)
    if len(C) % 2: C.append(np.zeros_like(C[0]))
    os.makedirs(os.path.join(f, "sheets"), exist_ok=True); o = os.path.join(f, "sheets", f"look_{os.path.splitext(os.path.basename(a.clip))[0]}.jpg"); cv2.imwrite(o, np.vstack([np.hstack(C[i:i + 2]) for i in range(0, len(C), 2)])); print(o, "- lines every 10 %, red = middle")


def compare(a):
    f, film, kit = load(a.folder); R = []; prepare(film, [float(p.split("=")[1]) for p in a.pairs.split(",")])
    for r, o in (p.split("=") for p in a.pairs.split(",")):
        x = grab(a.reference, float(r), 520); y = np.array(picture(kit, film, float(o), 520 / film.SIZE[0], True))[..., ::-1]; h = max(x.shape[0], y.shape[0]); pad = lambda im: cv2.copyMakeBorder(im, 0, h - im.shape[0], 0, 520 - im.shape[1], cv2.BORDER_CONSTANT)
        x, y = pad(x), pad(np.ascontiguousarray(y)); [cv2.putText(im, s, (8, 22), 0, .6, (0, 255, 255), 2, cv2.LINE_AA) for im, s in ((x, f"reference {r}s"), (y, f"ours {o}s"))]; R.append(np.vstack([x, y]))
    while len(R) % 3 and len(R) > 3: R.append(np.zeros_like(R[0]))
    o = os.path.join(f, "sheets", "compare.jpg"); cv2.imwrite(o, np.vstack([np.hstack(R[i:i + 3]) for i in range(0, len(R), 3)])); print(o)


def track(a):
    """Follows a flat surface through a clip. Points are matched against the start frame, checked forwards and
    backwards, then smoothed. The numbers it prints say how much to trust it."""
    f = os.path.abspath(a.folder); d = os.path.join(f, "media", a.clip); F = sorted(x for x in ls(d) if x.endswith(".jpg")); n = len(F); k0 = min(a.frame, n - 1)
    g = lambda x: cv2.imread(os.path.join(d, x), 0); h0, w0 = g(F[0]).shape; W, H = 960, round(960 * h0 / w0); G = [cv2.resize(g(x), (W, H), interpolation=cv2.INTER_AREA) for x in F]
    cx, cy, w = [float(v) for v in a.box.split(",")]; cx, cy, w = cx * W, cy * H, w * W; h = w * H / W; e = a.reach; mask = np.zeros((H, W), np.uint8)
    cv2.rectangle(mask, (int(cx - w * e / 2), int(cy - h * e / 2)), (int(cx + w * e / 2), int(cy + h * e / 2)), 255, -1); p0 = cv2.goodFeaturesToTrack(G[k0], 500, .008, 5, mask=mask)
    if p0 is None or len(p0) < 12: sys.exit("too little detail around that spot to follow it. Pick another surface, or raise --reach")
    T, lost, few = [None] * n, 0, 999; T[k0] = (cx, cy, 1.0); lk = dict(winSize=(25, 25), maxLevel=4)
    for step in (1, -1):
        p, ok, i = p0.copy(), np.ones(len(p0), bool), k0
        while 0 <= i + step < n:
            q, s, _ = cv2.calcOpticalFlowPyrLK(G[i], G[i + step], p, None, **lk); b, s2, _ = cv2.calcOpticalFlowPyrLK(G[i + step], G[i], q, None, **lk)
            ok &= (s[:, 0] == 1) & (s2[:, 0] == 1) & (np.abs(b - p).max((1, 2)) < 1); p, i, pr = q, i + step, T[i]
            M, inl = cv2.estimateAffinePartial2D(p0[ok], p[ok], method=cv2.RANSAC, ransacReprojThreshold=2.5) if ok.sum() >= 8 else (None, None); good = False
            if M is not None:
                c, z, cnt = M @ np.array([cx, cy, 1]), float(np.hypot(M[0, 0], M[1, 0])), int(inl.sum()); good = cnt >= min(25, len(p0) * .3) and abs(z / pr[2] - 1) < .02 and np.hypot(c[0] - pr[0], c[1] - pr[1]) < 22; few = min(few, cnt)
            if good: T[i] = (float(c[0]), float(c[1]), z)
            else:                                                       # lost it: carry on with the shift of the whole picture
                g0 = cv2.goodFeaturesToTrack(G[i - step], 400, .01, 8); g1, st, _ = cv2.calcOpticalFlowPyrLK(G[i - step], G[i], g0, None, **lk); m = np.median((g1 - g0)[st[:, 0] == 1], 0)[0]; T[i] = (pr[0] + float(m[0]), pr[1] + float(m[1]), pr[2]); lost += 1
    A = np.array(T); k = np.exp(-.5 * (np.arange(-4, 5) / 1.2) ** 2); k /= k.sum(); P = np.pad(A, ((4, 4), (0, 0)), "edge"); S = np.stack([np.convolve(P[:, j], k, "valid") for j in range(3)], 1)
    json.dump([[round(x / W, 5), round(y / H, 5), round(z * w / W, 5)] for x, y, z in S], open(d + ".track.json", "w")); C = []
    for i in sorted({0, n // 4, n // 2, 3 * n // 4, n - 1}):
        im = cv2.cvtColor(G[i], cv2.COLOR_GRAY2BGR); x, y, z = S[i]; cv2.rectangle(im, (int(x - w * z / 2), int(y - h * z / 2)), (int(x + w * z / 2), int(y + h * z / 2)), (60, 60, 255), 3); C.append(cv2.resize(im, (480, 480 * H // W)))
    o = os.path.join(f, "sheets", f"track_{a.clip}.jpg"); cv2.imwrite(o, np.hstack(C)); step = np.abs(np.diff(S[:, :2], axis=0)).max() * 2 if n > 1 else 0
    print(f"{n} frames, {len(p0)} points, fewest that agreed {few if few < 999 else 0}, frames guessed {lost}, biggest step {step:.1f} px. Open {o} and check the red box stays on the surface")


def treat(a):
    "a copy of the clip with the look on every frame; the original stays as it was"
    f = os.path.abspath(a.folder); sys.path.insert(0, HERE); from looks import LOOKS, clean
    s = os.path.join(f, "media", a.clip); F = sorted(os.path.join(s, x) for x in ls(s) if x.lower().endswith((".jpg", ".png"))) if os.path.isdir(s) else [s] * int(round(a.seconds * 30)) if os.path.isfile(s) else sys.exit(f"nothing called {a.clip} in {f}/media")
    name = f"{os.path.splitext(a.clip)[0]}_{a.look}"; o = os.path.join(f, "media", name); shutil.rmtree(o, ignore_errors=True); os.makedirs(o); W, H = read_plan(f)["size"]
    def one(k):
        im = cv2.imread(F[k]); z = max(W / im.shape[1], H / im.shape[0]); im = cv2.resize(im, (math.ceil(im.shape[1] * z), math.ceil(im.shape[0] * z)), interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC); y, x = (im.shape[0] - H) // 2, (im.shape[1] - W) // 2
        cv2.imwrite(os.path.join(o, f"{k:03d}.jpg"), clean(np.asarray(LOOKS[a.look](im[y:y + H, x:x + W], k, len(F), np.random.default_rng(k + 7)), np.float32)), [cv2.IMWRITE_JPEG_QUALITY, 93])
    list(ThreadPoolExecutor(2).map(one, range(len(F)))); show = [cv2.resize(cv2.imread(os.path.join(o, f"{min(k, len(F) - 1):03d}.jpg")), (480, round(480 * H / W))) for k in (0, 1, 3, len(F) // 2, len(F) - 2, len(F) - 1)]
    os.makedirs(os.path.join(f, "sheets"), exist_ok=True); sh = os.path.join(f, "sheets", f"look_{name}.jpg"); cv2.imwrite(sh, np.vstack([np.hstack(show[:3]), np.hstack(show[3:])])); print(f"{len(F)} frames in media/{name} · use it as Media('media/{name}', loop='hold') · open {sh}")


def graph(a):
    "GRAPHS = {name: (function of t, from, to)} in film.py -> a sheet with the value on top and its speed below. A kink in the speed is what people feel as a jerk"
    _, film, kit = load(os.path.abspath(a.folder)); G = getattr(film, "GRAPHS", None) or {n: (kit.curve(n), 0, 1) for n in kit.CURVES}; G = {k: v for k, v in G.items() if not a.names or k in a.names}
    if not G: sys.exit("no such graph")
    w, h, col = 460, 380, 3; sheet = np.full((h * math.ceil(len(G) / col), w * col, 3), 244, np.uint8)
    for i, (name, (fn, t0, t1)) in enumerate(G.items()):
        x0, y0 = i % col * w + 30, i // col * h; T = np.linspace(t0, t1, 601); v = np.array([float(fn(t)) for t in T]); s = np.gradient(v, T); jump = np.abs(np.diff(s, 2)).max() / max(np.ptp(s), 1e-9)
        def line(y, top, size, colour):
            lo, hi = min(y.min(), 0), max(y.max(), 1e-9); p = np.stack([x0 + np.linspace(0, w - 60, len(y)), top + size - (y - lo) / max(hi - lo, 1e-9) * size], 1)
            z = int(top + size + lo / max(hi - lo, 1e-9) * size); cv2.line(sheet, (x0, z), (x0 + w - 60, z), (205, 205, 205), 1, cv2.LINE_AA); cv2.polylines(sheet, [np.round(p * 16).astype(np.int32)], False, colour, 3, cv2.LINE_AA, 4)
        kink = jump > .12; cv2.putText(sheet, name, (x0, y0 + 34), cv2.FONT_HERSHEY_SIMPLEX, .75, (20, 20, 20), 2, cv2.LINE_AA); line(v, y0 + 60, 120, (150, 60, 20)); line(s, y0 + 220, 110, (40, 70, 220))
        cv2.putText(sheet, "value" + " " * 26 + "speed below" + ("   KINK" if kink else ""), (x0, y0 + 205), cv2.FONT_HERSHEY_SIMPLEX, .42, (40, 40, 200) if kink else (120, 120, 120), 1, cv2.LINE_AA)
        print(f"{name:<14} starts at speed {s[0]:6.2f}  peak {np.abs(s).max():6.2f} at {T[np.abs(s).argmax()]:.2f}  ends at {s[-1]:6.2f}" + ("   <- the speed jumps: two moves meet badly here" if kink else ""))
    o = os.path.join(os.path.abspath(a.folder), "sheets"); os.makedirs(o, exist_ok=True); cv2.imwrite(os.path.join(o, "graphs.jpg"), sheet); print(os.path.join(o, "graphs.jpg"))


# ------------------------------------------------------------------ plan and boards

def read_plan(f):
    try: return json.load(open(os.path.join(f, "plan.json"), encoding="utf-8"))
    except FileNotFoundError: sys.exit("no plan.json in this film folder")
    except json.JSONDecodeError as e: sys.exit(f"plan.json is not valid: {e}")


def problems(P):
    out, S = [], P["shots"]; end = 0
    for s in S:
        n = s["n"]; L = s["to"] - s["from"]
        if abs(s["from"] - end) > .02: out.append(f"shot {n} starts at {s['from']} s but the one before ends at {end} s")
        end = s["to"]
        if L <= 0: out.append(f"shot {n} has no length"); continue
        for key, limit, what in (("voice", 2.9, "said"), ("text", 3.4, "read")):
            w = len(re.findall(r"\S+", s.get(key) or ""))
            if w and w / L > limit * 1.05: out.append(f"shot {n}: {w} words can't be {what} in {L:.1f} s (needs about {w / limit:.1f} s)")
        r = s.get("ref")
        if r and not (isinstance(r, list) and len(r) == 2 and all(isinstance(q, (int, float)) for q in r) and r[0] < r[1]): out.append(f"shot {n}: \"ref\" is two times in the reference, like [0.7, 2.0]")
        if not s.get("see"): out.append(f"shot {n} doesn't say what we see")
        if s is not S[-1] and not s.get("join"): out.append(f"shot {n} doesn't say how it joins the next one")
    if abs(end - P["seconds"]) > .02: out.append(f"the shots add up to {end} s, the film is {P['seconds']} s")
    if len(S) > 2 and not any(s.get("hero") for s in S): out.append("no shot is marked as the one people will remember (\"hero\": true)")
    if not (S and S[0].get("hook")): out.append("nothing says why someone keeps watching after the first second (shot 1, \"hook\")")
    return out


def plan(a):
    f = os.path.abspath(a.folder); P = read_plan(f)
    if a.times:
        _, film, _ = load(f); K = getattr(film, "MARKS", None)
        if isinstance(film, Html): sys.exit("--times reads a film.py. For a HyperFrames film, copy each scene's data-start and data-duration into plan.json")
        if not K: sys.exit("film.py has no MARKS = [(from, to, best moment), ...]")
        if len(K) != len(P["shots"]): sys.exit(f"film.py has {len(K)} shots, plan.json has {len(P['shots'])}: add or remove shots first")
        for s, (x, y, m) in zip(P["shots"], K): s["from"], s["to"], s["show"] = x, y, list(m) if isinstance(m, (list, tuple)) else [m]
        P["seconds"], P["fps"], P["size"] = film.DUR, film.FPS, list(film.SIZE); json.dump(P, open(os.path.join(f, "plan.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("shot times taken from film.py")
    esc = lambda s: str(s or "").replace("|", "/").replace("\n", " ")
    L = [f"# {P['title']}: plan", "", f"**The idea:** {P['idea']}", ""] + ([f"**What people will repeat:** {P['message']}", ""] if P.get("message") else [])
    L += [f"- {k}: {P[v]}" for k, v in (("For", "for"), ("Where it will be posted", "where"), ("Reference", "reference"), ("What we keep from the reference", "keep"), ("Voice", "voice"), ("Music", "music"), ("Sound effects", "effects"), ("Colours", "colours"), ("Fonts", "fonts")) if P.get(v)]
    L += [f"- Size: {P['size'][0]}x{P['size'][1]}, {P['fps']} frames a second, {P['seconds']} seconds", "", "| # | Time | What we see | Words | Sound | How it joins the next |", "|---|---|---|---|---|---|"]
    for s in P["shots"]:
        words = " ".join(x for x in (f"Voice: “{esc(s['voice'])}”" if s.get("voice") else "", f"On screen: “{esc(s['text'])}”" if s.get("text") else "") if x)
        L.append(f"| {s['n']} | {s['from']:.1f}–{s['to']:.1f} s | **{esc(s['name'])}{', ' + esc(s['level']) if s.get('level') else ''}{', the hero moment' if s.get('hero') else ''}.** {esc(s['see'])} | {words or '–'} | {esc(s.get('sound')) or '–'} | {esc(s.get('join')) or '–'} |")
    if P.get("need"): L += ["", "## Still needed"] + [f"- {x}" for x in P["need"]]
    if P.get("costs"): L += ["", "## What it will cost", P["costs"]]
    open(os.path.join(f, "PLAN.md"), "w", encoding="utf-8").write("\n".join(L) + "\n"); bad = problems(P)
    print("wrote PLAN.md"); print("\n".join("FIX: " + b for b in bad) if bad else "plan adds up: times join, and every line fits its shot")


def board(a):
    f = os.path.abspath(a.folder); P = read_plan(f); film = kit = None
    if any(os.path.exists(os.path.join(f, n)) for n in ("film.py", "index.html")): _, film, kit = load(f)
    mid = lambda s: s.get("show") or [s["from"] + (s["to"] - s["from"]) * .62]; prepare(film, [t for s in P["shots"] if not s.get("image") for t in mid(s)])
    W, H = P["size"]; tall = H > W; cols = 4 if tall else 3; cw = 400 if tall else 520; ph = round(cw * H / W); per = cols * (2 if tall else 3); pad = 22; cells = []
    b, n = fnt(17, True), fnt(15); wrap = lambda s, w: textwrap.wrap(s, w)
    for s in P["shots"]:
        for k, t in enumerate(mid(s)):
            if s.get("image"):
                im = Image.open(os.path.join(f, s["image"])).convert("RGB"); z = max(cw / im.width, ph / im.height); im = im.resize((math.ceil(im.width * z), math.ceil(im.height * z))); x, y = (im.width - cw) // 2, (im.height - ph) // 2; im = im.crop((x, y, x + cw, y + ph))
            elif film: im = picture(kit, film, t, cw / W).resize((cw, ph))
            else: im = Image.new("RGB", (cw, ph), "#d9d9d9")
            head = f"{s['n']}{'abcdef'[k] if len(s.get('show') or []) > 1 else ''}   {s['from']:.1f}–{s['to']:.1f} s   {s['name']}"
            said = [("", s["see"], "{}"), ("v", s.get("voice"), "Voice: “{}”"), ("v", s.get("text"), "On screen: “{}”"), ("s", s.get("sound"), "Sound: {}"), ("s", s.get("join"), "Then: {}")]
            body = [] if k else [(kind, l) for kind, v, form in said if v for l in wrap(form.format(v), cw // 8)]
            cells.append((im, head if not k else f"{head}  (at {t:.1f} s)", body))
    os.makedirs(os.path.join(f, "sheets"), exist_ok=True)
    for x in ls(os.path.join(f, "sheets")):
        if x.startswith("board_"): os.remove(os.path.join(f, "sheets", x))
    for p in range(0, len(cells), per):
        C = cells[p:p + per]; rows = [C[i:i + cols] for i in range(0, len(C), cols)]; hs = [ph + 44 + 21 * max(len(c[2]) for c in r) + pad for r in rows]; S = Image.new("RGB", (cols * (cw + pad) + pad, 62 + sum(hs) + pad), "#f6f5f2"); d = ImageDraw.Draw(S)
        d.text((pad, 18), f"{P['title']}   ·   {P['seconds']} s   ·   sheet {p // per + 1} of {math.ceil(len(cells) / per)}", "#111111", fnt(24, True)); y = 62
        for r, h in zip(rows, hs):
            for i, (im, head, body) in enumerate(r):
                x = pad + i * (cw + pad); S.paste(im, (x, y)); d.rectangle((x, y, x + cw - 1, y + ph - 1), outline="#00000030"); d.text((x, y + ph + 9), head, "#111111", b)
                for j, (kind, l) in enumerate(body): d.text((x, y + ph + 35 + j * 21), l, {"": "#333333", "v": "#0b57d0", "s": "#7a5a00"}[kind], n)
            y += h
        o = os.path.join(f, "sheets", f"board_{p // per + 1}.jpg"); S.save(o, quality=90); print(o)
    bad = problems(P); print("\n".join("FIX: " + x for x in bad) if bad else "plan adds up")


def stills(a):
    f, film, kit = load(a.folder); os.makedirs(os.path.join(f, "sheets"), exist_ok=True); prepare(film, a.at)
    for t in a.at: o = os.path.join(f, "sheets", f"still_{t:06.2f}.png"); picture(kit, film, t, a.scale, True).save(o); print(o)


def strip(a):
    f, film, kit = load(a.folder); a0, b0 = round(a.start * film.FPS), round(a.end * film.FPS); F = list(range(a0, b0 + 1, a.every))[:96]; W, H = film.SIZE; cols = 6 if W > H else 10; cw = 1600 // cols; ph = round(cw * H / W); S = Image.new("RGB", (cols * cw, math.ceil(len(F) / cols) * (ph + 18)), "#202020"); d = ImageDraw.Draw(S)
    prepare(film, [k / film.FPS for k in F])
    for i, k in enumerate(F): x, y = i % cols * cw, i // cols * (ph + 18); S.paste(picture(kit, film, k / film.FPS, cw / W, True).resize((cw, ph)), (x, y + 18)); d.text((x + 4, y + 2), f"{k / film.FPS:.2f}s  frame {k}", "#ffe14d", fnt(12, True))
    o = os.path.join(f, "sheets", f"strip_{a.start:.2f}_{a.end:.2f}.jpg"); S.save(o, quality=88); print(o, len(F), "frames")


# ------------------------------------------------------------------ render

def print_hash(f):
    h = hashlib.sha1(open(os.path.join(HERE, "kit.py"), "rb").read())
    for d, ds, ns in sorted(os.walk(f)):
        ds[:] = [x for x in ds if x not in ("out", "sheets", "sound", "__pycache__")]
        for n in sorted(ns):
            p = os.path.join(d, n)
            if n.endswith(".py"): h.update(open(p, "rb").read())
            elif os.path.basename(d) != "" and "media" in os.path.relpath(p, f).split(os.sep): s = os.stat(p); h.update(f"{n}{s.st_size}{int(s.st_mtime)}".encode())
    return h.hexdigest()[:10]


def part(a):
    f, film, kit = load(a.folder); W, H = film.SIZE; s = a.scale; w, h = int(round(W * s)) // 2 * 2, int(round(H * s)) // 2 * 2; tmp = a.out + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", str(a.fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-crf", "12" if s == 1 else "23", "-threads", "3", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", tmp], stdin=subprocess.PIPE)
    for k in range(a.a, a.b):
        im = kit.frame(film, k / a.fps, s, not a.draft).toarray(colorType=kit.skia.kRGBA_8888_ColorType)
        if im.shape[:2] != (h, w): im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
        p.stdin.write(np.ascontiguousarray(im).tobytes())
    p.stdin.close()
    if p.wait(): sys.exit("ffmpeg stopped")
    os.replace(tmp, a.out)


def render_html(a, f, film):
    if a.redo: sys.exit("--redo is for films with a film.py. A HyperFrames film is drawn whole; use render --draft while you are changing things")
    if shutil.disk_usage(f).free < film.DUR * 2.5e7 + 1e9: sys.exit("not enough free disk to render safely")
    bad = [x for x in findings(f) if x[0] == "error"]
    if bad and not a.draft: sys.exit("HyperFrames found mistakes to fix first:\n" + "\n".join("FIX: " + x[1] for x in bad[:12]))
    o = os.path.join(f, "out", "draft.mp4" if a.draft else "film.mp4"); tmp = o[:-4] + ".picture.mp4"; snd = os.path.join(f, "sound", "mix.wav"); t0 = time.time()
    print("HyperFrames is drawing the film", flush=True)
    hf("render", f, "--output", tmp, "--quality", "draft" if a.draft else "delivery", "--fps", min(30, film.FPS) if a.draft else film.FPS, "--workers", max(1, min(2, a.workers)), "--quiet", *(["--page-motion-blur", "off"] if a.draft else ["--no-best-effort"]))
    if os.path.exists(snd): must(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", snd, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-t", film.DUR, "-movflags", "+faststart", o]); os.remove(tmp)
    else: os.replace(tmp, o)
    print("wrote", o, "with sound/mix.wav" if os.path.exists(snd) else "(no sound/mix.wav yet)", f"{time.time() - t0:.0f}s")


def findings(f):
    "what `hyperframes check` says: [(error|warning, text)]"
    r = hf("check", f, "--json", stop=False); out = []
    try: j = json.loads(r.stdout[r.stdout.index("{"):])
    except ValueError: return [("error", "hyperframes check gave no report: " + (r.stderr + r.stdout)[-400:])]
    def walk(x):
        if isinstance(x, dict):
            if x.get("severity") in ("error", "warning") and x.get("message"): out.append((x["severity"], " ".join(str(x[k]) for k in ("selector", "message", "fixHint") if x.get(k))))
            else: [walk(v) for v in x.values()]
        elif isinstance(x, list): [walk(v) for v in x]
    walk(j); return list(dict.fromkeys(out))


def render(a):
    f, film, kit = load(a.folder); P = read_plan(f); draft = a.draft
    if not draft and not P.get("approved"):
        sys.exit("The plan hasn't been approved. Show the person PLAN.md and the board sheets, and when they say yes put their words and the date in plan.json as \"approved\". For a motion check now, use --draft.")
    if isinstance(film, Html): return render_html(a, f, film)
    fps = min(30, film.FPS) if draft else film.FPS; scale = 640 / max(film.SIZE) if draft else 1; N = int(round(film.DUR * fps)); step = int(fps * 2); R = [(i, min(N, i + step)) for i in range(0, N, step)]; h = print_hash(f)
    d = os.path.join(f, "out", "draft_parts" if draft else "parts"); os.makedirs(d, exist_ok=True); stamp = os.path.join(d, "made_from.txt"); old = open(stamp).read() if os.path.exists(stamp) else h
    keep = lambda r: old == h or (a.redo is not None and not any(r[0] / fps < y and r[1] / fps > x for x, y in a.redo)); names = {r: os.path.join(d, f"{r[0]:06d}_{r[1]:06d}.mp4") for r in R}
    for x in ls(d):
        p = os.path.join(d, x)
        if x.endswith(".mp4") and (p not in names.values() or not keep(next(r for r in R if names[r] == p))): os.remove(p)
    open(stamp, "w").write(h); todo = [r for r in R if not os.path.exists(names[r])]; t0 = time.time()
    if shutil.disk_usage(f).free < film.DUR * (2e6 if draft else 1.2e7) + 5e8: sys.exit("not enough free disk to render safely")
    def go(r):
        p = run([sys.executable, os.path.abspath(__file__), "_part", f, "--a", r[0], "--b", r[1], "--fps", fps, "--scale", scale, "--out", names[r]] + (["--draft"] if draft else []))
        print(f"  {r[0] / fps:.1f}-{r[1] / fps:.1f} s", "done" if p.returncode == 0 else "FAILED " + p.stderr[-600:], f"{time.time() - t0:.0f}s", flush=True); return p.returncode
    print(f"{len(todo)} of {len(R)} parts to draw, {a.workers} at a time", flush=True)
    if any(ThreadPoolExecutor(a.workers).map(go, todo)): sys.exit("some parts failed; fix the cause and run the same command again, finished parts are kept")
    lst = os.path.join(d, "list.txt"); open(lst, "w").write("".join(f"file '{names[r]}'\n" for r in R)); snd = os.path.join(f, "sound", "mix.wav"); has = os.path.exists(snd); o = os.path.join(f, "out", "draft.mp4" if draft else "film.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst] + (["-i", snd, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "320k"] if has else [])
    must(cmd + ["-t", N / fps] + (["-c:v", "copy"] if draft else ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-maxrate", "30M", "-bufsize", "60M", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]) + ["-movflags", "+faststart", o])
    print("wrote", o, "with sound" if has else "without sound (no sound/mix.wav yet)")


def check(a):
    f = os.path.abspath(a.folder); P = read_plan(f); o = a.file or os.path.join(f, "out", "film.mp4"); m = probe(o); bad = []; W, H = P["size"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", o, "-vf", "scale=160:90,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout; A = np.frombuffer(raw, np.uint8).reshape(-1, 90, 160).astype(np.float32); fps = m["fps"]; n = len(A); d = np.abs(np.diff(A, axis=0)).mean((1, 2))
    print(f"{m['w']}x{m['h']}, {fps:g} fps, {n} frames, {n / fps:.2f} s, {os.path.getsize(o) / 1e6:.1f} MB")
    if a.file is None and (m["w"], m["h"]) != (W, H): bad.append(f"size should be {W}x{H}")
    if abs(n / fps - P["seconds"]) > .06: bad.append(f"length should be {P['seconds']} s")
    cuts = [s["to"] for s in P["shots"] if "cut" in (s.get("join") or "").lower() or "flash" in (s.get("join") or "").lower()]
    for i in range(4, len(d) - 4):
        around = np.median(np.r_[d[i - 4:i], d[i + 1:i + 5]]); t = (i + 1) / fps
        if d[i] > 4 and d[i] > 2.2 * around and not any(abs(t - c) < .12 for c in cuts): bad.append(f"very fast change at {t:.2f} s (frame {i + 1})")
    still = 0
    for i, v in enumerate(d):
        still = still + 1 if v < .02 else 0
        if still == int(fps * .8): bad.append(f"picture completely frozen around {(i - still / 2) / fps:.1f} s")
    dark = [i / fps for i in range(n) if A[i].std() < 1.5]
    if dark: bad.append(f"{len(dark)} frames of one flat colour, {dark[0]:.2f} to {dark[-1]:.2f} s (fine if it's a planned plain card)")
    if os.path.exists(os.path.join(f, "index.html")): bad += [f"HyperFrames {k}: {x}" for k, x in findings(f)[:12]]
    if m["sound"]:
        e = run(["ffmpeg", "-hide_banner", "-i", o, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr; I = float(re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", e)[-1]); pk = float(re.findall(r"Peak:\s+(-?[\d.]+|-inf)", e)[-1]); print(f"loudness {I} LUFS, true peak {pk} dB")
        if not -16.5 < I < -12: bad.append(f"loudness {I} LUFS; -14 suits social posts")
        if pk > -.5: bad.append(f"peak {pk} dB may distort")
        sil = re.findall(r"silence_start: (-?[\d.]+)[\s\S]*?silence_duration: ([\d.]+)", run(["ffmpeg", "-hide_banner", "-i", o, "-af", "silencedetect=n=-50dB:d=0.6", "-f", "null", "-"]).stderr); bad += [f"silence at {float(s):.1f} s for {float(l):.1f} s (fine if planned)" for s, l in sil if float(s) + float(l) < n / fps - .1]
    else: bad.append("no sound track (fine if planned)")
    k = max(1, n // 48); sh = os.path.join(f, "sheets", "finished_film.jpg"); must(["ffmpeg", "-v", "error", "-y", "-i", o, "-vf", f"select='not(mod(n,{k}))',scale={240 if W > H else 130}:-1:in_color_matrix=bt709,format=rgb24,tile=8x{math.ceil(math.ceil(n / k) / 8)}", "-frames:v", 1, sh])
    print("\n".join("LOOK: " + b for b in bad) if bad else "all measurements fine"); print("now open", sh)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="cmd", required=True)
    def add(name, fn, folder=True):
        p = sp.add_parser(name); p.set_defaults(fn=fn); folder and p.add_argument("folder"); return p
    add("doctor", doctor, False); p = add("new", new); p.add_argument("--template", default="starter", choices=sorted(x for x in ls(os.path.join(HERE, "..", "templates")) if x[0] != ".")); p.add_argument("--size", help="1920x1080 (default), 1080x1920 for reels and shorts, 1080x1080")
    p = add("scan", scan); p.add_argument("src", nargs="+"); p.add_argument("--max", type=int, default=120)
    p = add("clip", clip); p.add_argument("video"); p.add_argument("--name", required=True); p.add_argument("--start", type=float, default=0); p.add_argument("--seconds", type=float, required=True); p.add_argument("--fps", type=float, default=30); p.add_argument("--width", type=int, default=1920)
    p = add("words", words); p.add_argument("clips", nargs="*", type=int); p.add_argument("--model", default="small"); p.add_argument("--language")
    p = add("look", look); p.add_argument("clip"); p.add_argument("--box"); p.add_argument("--at", type=lambda s: [float(x) for x in s.split(",")], help="seconds in a video, frame numbers in a clip")
    p = add("compare", compare); p.add_argument("reference"); p.add_argument("--pairs", required=True, help="reference second = our second: 1.2=3.4,5=6.1")
    p = add("track", track); p.add_argument("clip"); p.add_argument("--box", required=True, help="centre x, centre y, width of the surface, as fractions of the frame: .52,.40,.18"); p.add_argument("--frame", type=int, default=0, help="the frame the box was read from"); p.add_argument("--reach", type=float, default=1.9, help="how far around the box to look for detail (1 = the box itself)")
    p = add("graph", graph); p.add_argument("names", nargs="*")
    p = add("treat", treat); p.add_argument("clip"); p.add_argument("--look", required=True, choices=["tv", "screen", "burn", "whip-in", "whip-out"]); p.add_argument("--seconds", type=float, default=1.5, help="how long, for a photo or screenshot")
    p = add("plan", plan); p.add_argument("--times", action="store_true"); add("board", board); p = add("stills", stills); p.add_argument("at", nargs="+", type=float); p.add_argument("--scale", type=float, default=1)
    p = add("strip", strip); p.add_argument("--from", dest="start", type=float, required=True); p.add_argument("--to", dest="end", type=float, required=True); p.add_argument("--every", type=int, default=1)
    p = add("render", render); p.add_argument("--draft", action="store_true"); p.add_argument("--workers", type=int, default=2, help="more than 2 can fill the memory of a 16 GB computer")
    p.add_argument("--redo", type=lambda s: [tuple(float(v) for v in r.split("-")) for r in s.split(",")], help="after a small change, draw only these seconds again: 8-10.5,14-15")
    p = add("check", check); p.add_argument("--file")
    p = add("_part", part); [p.add_argument("--" + x, type=t, required=True) for x, t in (("a", int), ("b", int), ("fps", float), ("scale", float), ("out", str))]; p.add_argument("--draft", action="store_true")
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__": main()
