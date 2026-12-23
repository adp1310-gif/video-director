#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Get the real video file, so it can be studied frame by frame. Never study a reference from a web player.

  fetch.py <link> --out <folder>                     one video, up to 1080p with sound -> <folder>/source/ref.mp4
  fetch.py <link> --out <folder> --from 30 --to 120  only that part of a long one
  fetch.py links.txt --out <folder>                  a list, one link per line -> <folder>/01, 02 ...; a link that fails is reported and skipped

The engine is yt-dlp (YouTube, X, Instagram, TikTok, Vimeo and hundreds more) in its newest version, because sites break old ones every few weeks.
uv fetches it when it's needed; nothing has to be installed. ffmpeg is fetched the same way if the computer hasn't got it.
Only for studying. Someone's film, song and footage stay theirs.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

YTDLP = "yt-dlp[default]@latest"            # [default] brings the part that solves YouTube's player; without it only the sound, or nothing, comes down


def run(cmd): return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, errors="replace")


def need_ffmpeg():
    "use the installed ffmpeg, or let uv fetch one for this computer. Returns the folder it's in"
    f = shutil.which("ffmpeg")
    if f and shutil.which("ffprobe"): return os.path.dirname(f)
    if shutil.which("uvx"):
        print("ffmpeg isn't installed; fetching a copy (about 80 MB, once)", file=sys.stderr, flush=True)
        r = run(["uvx", "--quiet", "--from", "static-ffmpeg", "static_ffmpeg_paths"]); p = [x for x in re.findall(r"(?:[A-Za-z]:)?[/\\][^\n]*?ff(?:mpeg|probe)(?:\.exe)?(?=\s|$)", r.stdout) if os.path.exists(x)]
        if len(p) >= 2: os.environ["PATH"] = os.path.dirname(p[0]) + os.pathsep + os.environ["PATH"]; return os.path.dirname(p[0])
    sys.exit("ffmpeg is missing. macOS: brew install ffmpeg · Windows: winget install ffmpeg · Linux: apt install ffmpeg")


def engines():
    out = []; js = next((["--js-runtimes", n] for n in ("deno", "node", "bun") if shutil.which(n)), [])
    if shutil.which("uvx"): out.append(["uvx", "--quiet", "--python", "3.12", "--from", YTDLP, "yt-dlp"] + js)
    if shutil.which("yt-dlp"): out.append(["yt-dlp"])
    return out


def have(folder): return [p for p in sorted(glob.glob(os.path.join(folder, "ref.*"))) if not p.endswith((".json", ".part", ".ytdl", ".txt"))]


def facts(p):
    j = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", p]).stdout or "{}"); s = j.get("streams", []); v = next((x for x in s if x["codec_type"] == "video"), None); n, d = (v or {}).get("avg_frame_rate", "0/1").split("/")
    return dict(picture=bool(v), sound=any(x["codec_type"] == "audio" for x in s), size=f"{v['width']}x{v['height']}" if v else "-", fps=round(float(n) / float(d), 3) if float(d) else 0, seconds=round(float(j.get("format", {}).get("duration", 0)), 2))


def download(link, folder, browser=None, part=None, height=1080):
    "-> (path, None) or (None, why it failed in one line)"
    os.makedirs(folder, exist_ok=True); old = have(folder); mark = os.path.join(folder, "from.txt"); what = f"{link} {part or ''}".strip()
    if old and (not os.path.exists(mark) or open(mark).read() == what): return old[0], None
    for p in old: os.remove(p)
    if shutil.disk_usage(folder).free < 4e8: return None, "less than 0.4 GB free on this disk; free some space or point --out at an external drive"
    if not engines(): return None, "no downloader: install uv (https://docs.astral.sh/uv/), or send the video file"
    ff = need_ffmpeg(); err = "unknown error"
    for tool in engines():
        cmd = tool + ["--no-playlist", "--no-warnings", "--retries", "3", "--ffmpeg-location", ff, "-S", f"res:{height},fps,vcodec:h264", "-f", "bv*+ba/b", "--merge-output-format", "mp4", "--write-info-json", "-o", os.path.join(folder, "ref.%(ext)s")]
        if part: cmd += ["--download-sections", f"*{part[0]}-{part[1]}", "--force-keyframes-at-cuts"]
        if browser: cmd += ["--cookies-from-browser", browser]
        r = run(cmd + [link]); got = have(folder)
        if r.returncode == 0 and got:
            f = facts(got[0])
            if f["picture"]: open(mark, "w").write(what); return got[0], None
            err = "only the sound came down, no picture"; [os.remove(p) for p in got]; continue
        lines = [x for x in (r.stderr + r.stdout).splitlines() if "ERROR" in x]; err = re.sub(r"^ERROR:\s*", "", lines[-1])[:260] if lines else err
        if re.search(r"429|not a bot|rate.?limit", err, re.I): break                       # asking again at once makes it worse
    if re.search(r"not a bot|429", err, re.I): err += "  -> the site wants a break. Wait an hour, or ask the person for the file"
    elif re.search(r"log.?in|private|cookies|empty media", err, re.I): err += "  -> needs a login. Ask the person for the file, or (only with their clear yes) --cookies-from-browser chrome"
    return None, err


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("link"); ap.add_argument("--out", required=True); ap.add_argument("--from", dest="a", type=float); ap.add_argument("--to", dest="b", type=float); ap.add_argument("--height", type=int, default=1080); ap.add_argument("--cookies-from-browser", help="only with the person's OK: reads their browser login"); a = ap.parse_args(); need_ffmpeg()
    if (a.a is None) != (a.b is None): sys.exit("give both --from and --to")
    many = not re.match(r"https?://", a.link)
    if many and not os.path.exists(a.link): sys.exit(f"not a link and not a file: {a.link}")
    L = re.findall(r"https?://[^\s<>\")\]]+", open(a.link, encoding="utf-8").read()) if many else [a.link]; L = list(dict.fromkeys(L)); bad = 0; out = os.path.abspath(os.path.expanduser(a.out))
    for i, u in enumerate(L):
        folder = os.path.join(out, f"{i + 1:02d}" if many else "", "source"); new = not have(folder); p, why = download(u, folder, a.cookies_from_browser, (a.a, a.b) if a.b else None, a.height)
        if p: f = facts(p); print(f"ok      {p}  {f['size']}, {f['fps']:g} fps, {f['seconds']:.1f} s, {'with' if f['sound'] else 'no'} sound", flush=True)
        else: bad += 1; print(f"FAILED  {u}  {why}", flush=True)
        if new and i + 1 < len(L): time.sleep(3)                                            # be a polite visitor
    if many: print(f"{len(L) - bad} of {len(L)} downloaded")
    sys.exit(1 if bad == len(L) else 0)


if __name__ == "__main__": main()
