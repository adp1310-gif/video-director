#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["numpy", "pillow", "opencv-python-headless"]
# ///
"""Measure a reference video so its breakdown rests on facts, not impressions.

  breakdown.py analyze <file-or-link> --out <study-folder> [--start S] [--end S] [--sheet-fps N]
                       [--cookies-from-browser chrome] [--whisper-model small] [--language en] [--no-transcript]
  breakdown.py zoom    <study-folder> --from S --to S [--every N] [--crop x,y,w,h] [--name label]
  breakdown.py track   <study-folder> --at S --box x,y,w,h --from S --to S [--name label]

analyze  writes facts.md (read this first), data.json, sheets/, stills/, audio/, transcript/
zoom     every frame of a short moment, on one labelled sheet (optionally cropped to one element)
track    follows one element and fits its easing curve (needs OpenCV)

All times are seconds from the start of the source video, also when --start is used.
Needs ffmpeg + ffprobe, numpy, Pillow. No frames are dumped to disk, so it is safe on a nearly full drive.
If the Python packages are missing:  uv run breakdown.py ...   installs them in a throwaway environment.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("numpy and Pillow are missing. Run this with `uv run`, or: python3 -m pip install --user numpy pillow")

SHEET_W = 1600          # wider sheets get shrunk when an agent views them, and the labels become unreadable
WORK_W = 192            # analysis width: enough for cuts, motion and colour, small enough to keep in memory


# ------------------------------------------------------------------ helpers

def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def font(size):
    for p in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def hexc(c):
    return "#%02X%02X%02X" % tuple(int(round(max(0, min(255, v)))) for v in c)


def luma(a):
    return a[..., 0] * .2126 + a[..., 1] * .7152 + a[..., 2] * .0722


def fetch(src, out, browser):
    """Return a local path. Links are downloaded into <out>/source/ref.mp4."""
    if not re.match(r"https?://", src):
        src = os.path.abspath(os.path.expanduser(src))
        if not os.path.exists(src):
            sys.exit(f"File not found: {src}")
        return src, None
    folder = os.path.join(out, "source")
    os.makedirs(folder, exist_ok=True)
    have = [p for p in glob.glob(os.path.join(folder, "ref.*")) if not p.endswith((".json", ".part"))]
    if have:
        return have[0], src
    tools = []
    if shutil.which("uvx"):                     # newest build first: sites break old ones constantly
        tools.append(["uvx", "--quiet", "yt-dlp@latest"])
    if shutil.which("yt-dlp"):
        tools.append(["yt-dlp"])
    if not tools:
        sys.exit("Can't download links: install yt-dlp or uv, or pass a video file instead.")
    err = ""
    for tool in tools:
        cmd = tool + ["--no-playlist", "--no-warnings", "-f", "bv*[height<=1080]+ba/b[height<=1080]/bv*+ba/b",
                      "--merge-output-format", "mp4", "--write-info-json", "-o", os.path.join(folder, "ref.%(ext)s")]
        if browser:
            cmd += ["--cookies-from-browser", browser]
        r = run(cmd + [src])
        have = [p for p in glob.glob(os.path.join(folder, "ref.*")) if not p.endswith((".json", ".part"))]
        if have:
            return have[0], src
        lines = [x for x in (r.stderr or r.stdout).splitlines() if "ERROR" in x]
        err = lines[-1] if lines else "unknown error"
    sys.exit(f"DOWNLOAD FAILED: {err[:300]}\nAsk the person for the video file. (Instagram usually needs a login.)")


def probe(path):
    j = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]).stdout or "{}")
    v = next((s for s in j.get("streams", []) if s["codec_type"] == "video"
              and not s.get("disposition", {}).get("attached_pic")), None)
    if not v:
        sys.exit("No video stream in that file.")
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    n, d = (v.get("avg_frame_rate") or "0/1").split("/")
    fps = float(n) / float(d) if float(d) and float(n) else 0
    if not fps:
        n, d = v["r_frame_rate"].split("/")
        fps = float(n) / float(d)
    w, h = v["width"], v["height"]
    sar = v.get("sample_aspect_ratio", "1:1")
    if sar not in ("1:1", "0:1", "N/A"):
        x, y = sar.split(":")
        w = int(round(w * int(x) / int(y)))
    rot = 0
    for sd in v.get("side_data_list", []):
        rot = int(float(sd.get("rotation", rot) or 0))
    if abs(rot) in (90, 270):
        w, h = h, w
    space, trc = v.get("color_space", "unknown"), v.get("color_transfer", "unknown")
    return {"width": w, "height": h, "fps": round(fps, 3), "duration": float(v.get("duration") or j["format"]["duration"]),
            "video_codec": v.get("codec_name"), "audio_codec": a.get("codec_name") if a else None,
            "color_space": space, "hdr": trc in ("smpte2084", "arib-std-b67"),
            "untagged_hd": space in ("unknown", None) and max(w, h) >= 1280}


def scale_filter(meta, w, h):
    # ffmpeg assumes BT.601 for untagged video; HD is almost always BT.709, and the wrong guess shifts every hex value
    return f"scale={w}:{h}:flags=area" + (":in_color_matrix=bt709" if meta["untagged_hd"] else "")


def frames(path, meta, w, h, start=None, end=None, vf_pre="", fps=None):
    """Yield (index, time, HxWx3 uint8) at constant frame rate."""
    fps = fps or meta["fps"]
    cmd = ["ffmpeg", "-v", "error"]
    if start:
        cmd += ["-ss", f"{start:.4f}"]
    cmd += ["-i", path]
    if end is not None:
        cmd += ["-t", f"{end - (start or 0):.4f}"]
    vf = f"{vf_pre}fps={fps}," + scale_filter(meta, w, h)
    cmd += ["-an", "-sn", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    size, i = w * h * 3, 0
    while True:
        b = p.stdout.read(size)
        if len(b) < size:
            break
        yield i, (start or 0) + i / fps, np.frombuffer(b, np.uint8).reshape(h, w, 3)
        i += 1
    p.stdout.close()
    p.wait()


def even(x):
    return max(2, int(round(x / 2)) * 2)


def sheet(cells, cols, cw, ch, path, band=18):
    """cells: list of (label, array-or-None, highlight)."""
    rows = -(-len(cells) // cols)
    img = Image.new("RGB", (cols * (cw + 4) + 4, rows * (ch + band + 4) + 4), (18, 18, 20))
    d, f = ImageDraw.Draw(img), font(13)
    for k, (label, arr, hot) in enumerate(cells):
        x, y = 4 + (k % cols) * (cw + 4), 4 + (k // cols) * (ch + band + 4)
        if hot:
            d.rectangle([x, y, x + cw, y + band - 1], fill=(200, 60, 40))
        d.text((x + 3, y + 1), label, fill=(255, 255, 255), font=f)
        if arr is not None:
            img.paste(Image.fromarray(arr), (x, y + band))
    img.save(path, quality=88)


def cell_size(meta, target_cols_wide=5, target_cols_tall=8):
    ar = meta["width"] / meta["height"]
    cols = target_cols_wide if ar > 1.2 else 6 if ar > .9 else target_cols_tall
    cw = even((SHEET_W - 4) / cols - 4)
    return cols, cw, even(cw / ar)


# ------------------------------------------------------------------ picture

def find_cuts(small, fps):
    """Hard cuts, flashes, and fast moments that are NOT cuts (whips, dissolves, glitches: worth zooming into)."""
    g = np.stack([luma(f.astype(np.float32)) for f in small])
    n = len(g)
    diff = np.zeros(n)
    diff[1:] = np.abs(g[1:] - g[:-1]).mean((1, 2))

    def hist(f):
        q = (f // 43).astype(int)
        return np.bincount((q[..., 0] * 36 + q[..., 1] * 6 + q[..., 2]).ravel(), minlength=216) / (f.shape[0] * f.shape[1])
    H = np.stack([hist(f) for f in small])
    hd = np.zeros(n)
    hd[1:] = np.abs(H[1:] - H[:-1]).sum(1) / 2

    def ncc(a, b):                              # does the picture keep its layout across this frame?
        a, b = a - a.mean(), b - b.mean()
        return float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-6))
    cuts, flashes, swaps = [], [], []
    for i in range(max(2, int(fps * .05)), n):
        if diff[i] < 2:
            continue
        near = np.r_[diff[max(1, i - 6):i], diff[i + 1:i + 7]]
        same = ncc(g[i], g[i - 1])
        if same > .95:                          # only the brightness moved: an exposure flash or a fade, not a cut
            continue
        before, after = diff[max(1, i - 2):i], diff[i + 1:i + 3]
        still = max(before.max(initial=0), after.max(initial=0)) < .2 * diff[i]
        # Three signatures. The high percentile in the first keeps animation on twos (change, hold, change, hold) from
        # reading as a run of cuts; the other two catch cuts so close together that they hide each other.
        spike = diff[i] >= 5 and diff[i] > 2.2 * np.percentile(near, 75) + 2 and (same < .88 or hd[i] > .35)
        replaced = diff[i] >= 3 and same < .3 and diff[i] > 1.3 * np.median(near)
        held = still and same < .73
        if not (spike or replaced or held):
            continue
        back = [j for j in range(i + 1, min(n, i + 5)) if np.abs(g[j] - g[i - 1]).mean() < .35 * diff[i]]
        if back:
            flashes.append((i, back[0] - i, "picture jumps and returns"))
            continue
        if flashes and 0 < i - flashes[-1][0] <= flashes[-1][1]:
            continue
        if cuts and i - cuts[-1] < 2:
            continue
        if not spike and (np.abs(g[i] - g[i - 1]) > 14).mean() < .25:
            swaps.append(i)                     # a word or graphic replaced in one frame while the background stays
            continue
        cuts.append(i)
    # blank or blown-out frames between shots
    mean, sd = g.mean((1, 2)), g.std((1, 2))
    i = 0
    while i < n:
        kind = "black" if mean[i] < 7 and sd[i] < 6 else "white" if mean[i] > 225 and sd[i] < 22 else None
        j = i + 1
        if kind:
            while j < n and (mean[j] < 7 and sd[j] < 6 if kind == "black" else mean[j] > 225 and sd[j] < 22):
                j += 1
            if 0 < i and j < n and j - i <= fps * .35 and abs(mean[i - 1] - mean[i]) > 12:
                flashes.append((i, j - i, kind))
        i = j
    for i in range(1, n - 1):
        if diff[i] > 25 and ncc(g[i], g[i - 1]) > .95 and mean[i] > mean[i - 1]:
            flashes.append((i, 1, "exposure burst"))
    flashes.sort()
    # fast moments outside cuts
    mask = diff.copy()
    for c in cuts:
        mask[max(0, c - 1):c + 2] = 0
    win = max(3, int(fps * .25))
    energy = np.convolve(mask, np.ones(win) / win, "same")
    thr = max(4.0, float(np.percentile(energy, 85)))
    fast, i = [], 0
    while i < n:
        if energy[i] > thr:
            j = i
            while j < n and energy[j] > thr:
                j += 1
            fast.append((i, j, float(energy[i:j].max())))
            i = j
        else:
            i += 1
    merged = []
    for s, e, v in fast:
        if merged and s - merged[-1][1] < fps * .3:
            merged[-1] = (merged[-1][0], e, max(v, merged[-1][2]))
        else:
            merged.append((s, e, v))
    return diff, cuts, flashes, swaps, sorted(merged, key=lambda q: -q[2])[:10]


def soft_changes(small, fps, bounds):
    """Scene changes inside long takes (morphs, dissolves, camera moves, page swaps), where there is no cut to find."""
    marks, K = [], max(4, int(fps * .4))
    for s, e in zip(bounds, bounds[1:]):
        if e - s < 4 * fps:
            continue
        step = max(1, int(fps / 12))
        idx = np.arange(s, e, step)
        F = []
        for i in idx:
            im = Image.fromarray(small[i])
            c = np.asarray(im.resize((24, 14))).astype(np.float32).ravel()
            q = np.asarray(im.convert("L").resize((64, 36))).astype(np.float32)
            ed = np.hypot(np.diff(q, axis=0)[:, :-1], np.diff(q, axis=1)[:-1]).ravel()
            c, ed = c - c.mean(), ed - ed.mean()
            F.append(np.r_[c / (np.linalg.norm(c) + 1e-6), ed / (np.linalg.norm(ed) + 1e-6)])
        F, w = np.array(F), max(2, K // step)
        nov = np.zeros(len(idx))
        for k in range(w, len(idx) - w):
            A, B = F[k - w:k], F[k:k + w]
            nov[k] = ((A @ A.T).mean() + (B @ B.T).mean()) / 4 - (A @ B.T).mean() / 2
        picks = []
        for k in np.argsort(-nov):
            if nov[k] < .12:
                break
            if min([abs(idx[k] - q) for q in picks] + [idx[k] - s, e - idx[k]]) >= 1.0 * fps:
                picks.append(int(idx[k]))
        marks += picks
    return sorted(marks)


def look_closer(n, fps, cuts, flashes, fast, T):
    out = [(0, min(n, int(3 * fps)), "the opening"), (max(0, n - int(3 * fps)), n, "the ending")]
    out += [(s - 2, e + 2, "fast change inside a shot") for s, e, _ in fast]
    k = 0
    while k < len(cuts):                        # bursts: four or more cuts, each under 0.4 s from the last
        j = k
        while j + 1 < len(cuts) and cuts[j + 1] - cuts[j] < .4 * fps:
            j += 1
        if j - k >= 3:
            out.append((cuts[k] - 3, cuts[j] + 3, f"burst of {j - k + 1} cuts"))
        k = j + 1
    out += [(i - 4, i + m + 4, kind) for i, m, kind in flashes]
    out.sort()
    merged = []
    for s, e, why in out:
        if merged and s <= merged[-1][1] and why not in ("the ending",) and merged[-1][2] != "the opening":
            merged[-1] = [merged[-1][0], max(e, merged[-1][1]), merged[-1][2] + ("" if why in merged[-1][2] else " + " + why)]
        elif not (merged and s >= merged[-1][0] and e <= merged[-1][1]):
            merged.append([s, e, why])
    return [{"from": T(max(0, s)), "to": T(min(n, e)), "why": why} for s, e, why in merged]


def kmeans(px, k, it=14, seed=3):
    rng = np.random.default_rng(seed)
    c = px[rng.choice(len(px), 1)].astype(np.float32)
    while len(c) < k:                           # k-means++ style spread so small accent colours get a seat
        d = ((px[:, None] - c[None]) ** 2).sum(2).min(1)
        if d.sum() <= 0:
            break
        c = np.vstack([c, px[rng.choice(len(px), p=d / d.sum())]])
    for _ in range(it):
        lab = ((px[:, None] - c[None]) ** 2).sum(2).argmin(1)
        c = np.stack([px[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(len(c))])
    share = np.bincount(lab, minlength=len(c)) / len(px)
    o = np.argsort(-share)
    return [(hexc(c[j]), round(float(share[j]) * 100, 1)) for j in o if share[j] > .004]


def grade(px):
    px = px.astype(np.float32)
    y = luma(px)
    mx, mn = px.max(1), px.min(1)
    sat = np.where(mx > 8, (mx - mn) / np.maximum(mx, 1), 0)
    p = np.percentile(y, [1, 5, 50, 95, 99])

    def cast(m):
        if m.sum() < 50:
            return None
        r, g, b = px[m].mean(0)
        return {"warm(R-B)": round(float(r - b), 1), "green(G-avgRB)": round(float(g - (r + b) / 2), 1)}
    return {"black_point": round(float(p[0])), "white_point": round(float(p[4])), "median": round(float(p[2])),
            "contrast_p95_p5": round(float(p[3] - p[1])), "saturation": round(float(sat.mean()) * 100), "vivid": round(float(np.percentile(np.where(mx > 40, sat, 0), 98)) * 100),
            "shadows": cast(y < 64), "mids": cast((y >= 64) & (y < 170)), "highlights": cast(y >= 170)}


# ------------------------------------------------------------------ sound

def audio_facts(path, out, start, end, cuts_t, dur):
    os.makedirs(f"{out}/audio", exist_ok=True)
    wav = f"{out}/audio/audio.wav"
    rng = (["-ss", str(start)] if start else []) + ["-i", path, "-t", str(end - start)]
    run(["ffmpeg", "-v", "error", "-y"] + rng + ["-vn", "-ac", "1", "-ar", "16000", wav])
    raw = subprocess.run(["ffmpeg", "-v", "error"] + rng + ["-vn", "-ac", "1", "-ar", "22050", "-f", "f32le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    if len(x) < 22050 or np.abs(x).max() < 1e-4:
        return {"silent": True}
    log = run(["ffmpeg", "-hide_banner", "-nostats"] + rng + ["-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    tail = log[log.rfind("Summary"):]
    g = lambda p: (lambda m: float(m.group(1)) if m else None)(re.search(p, tail))
    res = {"lufs": g(r"I:\s+(-?[\d.]+)"), "lra": g(r"LRA:\s+(-?[\d.]+)"), "true_peak_db": g(r"Peak:\s+(-?[\d.]+)")}

    sr, N, hop = 22050, 1024, 256
    k = 1 + (len(x) - N) // hop
    win, flux, low, rms, prev = np.hanning(N), np.zeros(k), np.zeros(k), np.zeros(k), None
    fr = np.fft.rfftfreq(N, 1 / sr)
    for i in range(k):
        s = x[i * hop:i * hop + N]
        m = np.abs(np.fft.rfft(s * win))
        rms[i], low[i] = np.sqrt((s * s).mean()), np.sqrt((m[fr < 150] ** 2).mean())
        lm = np.log1p(40 * m)
        if prev is not None:
            flux[i] = np.maximum(0, lm - prev).sum()
        prev = lm
    ft = (np.arange(k) * hop + N / 2) / sr + start
    db = 20 * np.log10(rms + 1e-7)
    w = int(sr / hop)
    flux = np.maximum(0, flux - np.convolve(flux, np.ones(w) / w, "same"))
    ons = [i for i in range(2, k - 2) if flux[i] == flux[i - 2:i + 3].max() and flux[i] > flux.std() * 2]
    res["onsets"] = [round(float(ft[i]), 3) for i in ons]

    # tempo: autocorrelation of the onset envelope. Speech blurs it, so report the strength too.
    f0 = flux - flux.mean()
    ac = np.correlate(f0, f0, "full")[k - 1:]
    if ac[0] > 0 and k > 4 * w:
        ac = ac / ac[0]
        cand = []
        for bpm in np.arange(60, 181, .5):
            lag = 60 / bpm * sr / hop
            s = sum(np.interp(lag * mlt, np.arange(len(ac)), ac) for mlt in (1, 2, 4) if lag * mlt < len(ac) - 1) / 3
            cand.append((float(s) * np.exp(-.5 * (np.log2(bpm / 115) / .9) ** 2), float(bpm)))
        s, bpm = max(cand)
        res["bpm"] = {"estimate": bpm, "strength": round(s, 2),
                      "trust": "good" if s > .25 else "weak, half or double is possible" if s > .1 else "no clear pulse"}
    # do the cuts ride the sound? Compare with what random cuts would score, otherwise busy music always looks synced
    if cuts_t and ons:
        o = np.array(res["onsets"])
        off = np.array([o[np.abs(o - c).argmin()] - c for c in cuts_t])
        rnd = np.random.default_rng(1).uniform(start, start + dur, 4000)
        chance = (np.abs(o[None] - rnd[:, None]).min(1) <= .06).mean()
        res["cut_sync"] = {"within_60ms": round(float((np.abs(off) <= .06).mean()) * 100),
                           "chance_level": round(float(chance) * 100), "median_offset_ms": round(float(np.median(off)) * 1000)}
    quiet, i = [], 0
    thr = min(-42.0, float(np.percentile(db, 95)) - 32)
    while i < k:
        if db[i] < thr:
            j = i
            while j < k and db[j] < thr:
                j += 1
            if ft[j - 1] - ft[i] > .18:
                quiet.append([round(float(ft[i]), 2), round(float(ft[j - 1]), 2)])
            i = j
        else:
            i += 1
    res["quiet_gaps"] = quiet
    # dips: a sudden drop under a continuous bed, which never counts as silence but is often the key sound moment
    m = int(.12 * w) | 1
    sm = np.convolve(np.pad(rms ** 2, m // 2, "edge"), np.ones(m) / m, "valid")[:k]
    sdb, i = 10 * np.log10(sm + 1e-12), 0
    ref = np.array([np.percentile(sdb[max(0, j - 2 * w):j + 2 * w], 70) for j in range(0, k, 8)]).repeat(8)[:k]
    res["dips"] = []
    while i < k:
        if sdb[i] < ref[i] - 9:
            j = i
            while j < k and sdb[j] < ref[j] - 9:
                j += 1
            if j - i > .3 * w and ft[i] > start + .3 and ft[j - 1] < start + dur - .4:
                res["dips"].append({"from": round(float(ft[i]), 2), "to": round(float(ft[j - 1]), 2), "db": round(float((sdb[i:j] - ref[i:j]).min()))})
            i = j
        else:
            i += 1
    ldb = 20 * np.log10(low + 1e-6)
    q = int(.5 * w)
    jump = [(float(np.median(ldb[i:i + q]) - np.median(ldb[i - q:i])), i) for i in range(q, k - q, max(1, q // 6))]
    res["bass_jumps"] = []
    for v, i in sorted(jump, reverse=True):
        if v < 9 or len(res["bass_jumps"]) >= 6:
            break
        if all(abs(ft[i] - b["t"]) > 1 for b in res["bass_jumps"]):
            res["bass_jumps"].append({"t": round(float(ft[i]), 2), "db": round(v, 1)})
    res["bass_jumps"].sort(key=lambda b: b["t"])
    res["level_per_second_db"] = [round(float(20 * np.log10(np.sqrt((rms[i:i + w] ** 2).mean()) + 1e-7)), 1) for i in range(0, k, w)]

    W, Hh = 1560, 300                           # picture: level curve, cuts in red, quiet gaps shaded
    img = Image.new("RGB", (W, Hh), (18, 18, 20))
    d, f = ImageDraw.Draw(img), font(12)
    X = lambda t: (t - start) / dur * W
    for a, b in quiet:
        d.rectangle([X(a), 0, X(b), Hh - 20], fill=(50, 50, 70))
    col = np.interp(np.arange(W), np.linspace(0, W, k), db)
    for i in range(W):
        d.line([i, Hh - 20, i, Hh - 20 - max(0, (col[i] + 60) / 60) * (Hh - 40)], fill=(110, 170, 220))
    for c in cuts_t:
        d.line([X(c), 0, X(c), Hh - 20], fill=(235, 80, 60), width=2)
    step = max(1, int(round(dur / 20)))
    for t in range(int(start), int(start + dur) + 1, step):
        d.text((X(t), Hh - 16), f"{t}s", fill=(200, 200, 200), font=f)
    img.save(f"{out}/audio/level_and_cuts.png")
    run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-lavfi", "showspectrumpic=s=1400x420:legend=1:scale=log", f"{out}/audio/spectrogram.png"])
    return res


def transcribe(out, start, model, language, names=None):
    wav = f"{out}/audio/audio.wav"
    if not os.path.exists(wav):
        return None, "no audio"
    exe = [shutil.which("whisper")] if shutil.which("whisper") else \
        ["uvx", "--quiet", "--from", "openai-whisper", "whisper"] if shutil.which("uvx") else None
    if not exe:
        return None, "Whisper is not installed"
    os.makedirs(f"{out}/transcript", exist_ok=True)
    tag, p = f"{start}|{model}|{language}|{names}|{os.path.getsize(wav)}", f"{out}/transcript/audio.json"
    mark = f"{out}/transcript/.made_with"
    cached = os.path.exists(p) and os.path.exists(mark) and open(mark).read() == tag
    r = None if cached else run(exe + [wav, "--model", model, "--output_dir", f"{out}/transcript", "--output_format", "json",
                   "--word_timestamps", "True", "--condition_on_previous_text", "False", "--fp16", "False"]
            + (["--language", language] if language else []) + (["--initial_prompt", names] if names else []))
    if not os.path.exists(p):
        return None, (r.stderr or "whisper failed").strip().splitlines()[-1][:200]
    open(mark, "w").write(tag)
    j = json.load(open(p))
    segs = []
    for s in j["segments"]:
        words = [{"w": w["word"].strip(), "s": round(w["start"] + start, 2), "e": round(w["end"] + start, 2)} for w in s.get("words", [])]
        segs.append({"start": round(s["start"] + start, 2), "end": round(s["end"] + start, 2), "text": s["text"].strip(),
                     "doubtful": s.get("no_speech_prob", 0) > .5 or s.get("avg_logprob", 0) < -1, "words": words})
    return {"language": j.get("language"), "segments": segs}, None


# ------------------------------------------------------------------ analyze

def analyze(a):
    out = os.path.abspath(os.path.expanduser(a.out))
    for s in ("sheets", "stills"):
        os.makedirs(f"{out}/{s}", exist_ok=True)
        for old in glob.glob(f"{out}/{s}/auto_*"):
            os.remove(old)
    path, link = fetch(a.src, out, a.cookies_from_browser)
    meta = probe(path)
    start, end = a.start or 0.0, min(a.end or meta["duration"], meta["duration"])
    dur, fps = end - start, meta["fps"]
    if dur <= 0:
        sys.exit("--start/--end leave nothing to analyse.")
    W, H = WORK_W, even(WORK_W * meta["height"] / meta["width"])
    if meta["height"] > meta["width"]:
        W, H = even(WORK_W * meta["width"] / meta["height"]), WORK_W
    print(f"{meta['width']}x{meta['height']} {fps} fps, {dur:.1f}s. Reading every frame…", flush=True)
    small = [f for _, _, f in frames(path, meta, W, H, start, end)]
    if len(small) < 3:
        sys.exit("Could not read the frames.")
    n = len(small)
    T = lambda i: round(start + i / fps, 3)
    diff, cuts, flashes, swaps, fast = find_cuts(small, fps)
    hand = lambda v: [int(round((float(x) - start) * fps)) for x in v.split(",")] if v else []
    gone = hand(a.drop_cuts)
    cuts = sorted({c for c in cuts if not any(abs(c - q) <= 1 for q in gone)} | {c for c in hand(a.add_cuts) if 0 < c < n})
    swaps = [q for q in swaps if all(abs(q - c) > 1 for c in cuts)]
    bounds = [0] + cuts + [n]
    soft = soft_changes(small, fps, bounds)
    n_shots, seg, ids = len(cuts) + 1, sorted(bounds + soft), []
    for k, (s0, e0) in enumerate(zip(bounds, bounds[1:])):
        parts = 1 + sum(s0 < q < e0 for q in soft)
        ids += [str(k + 1)] if parts == 1 else [f"{k + 1}.{j + 1}" for j in range(parts)]
    shot_len = [round((y - x) / fps, 2) for x, y in zip(bounds, bounds[1:])]

    print(f"{len(cuts)} hard cuts. Colour…", flush=True)
    rng = np.random.default_rng(0)
    pool = np.concatenate([small[i].reshape(-1, 3)[rng.choice(W * H, min(W * H, 500), False)]
                           for i in np.linspace(0, n - 1, min(n, 160)).astype(int)])
    palette = kmeans(pool.astype(np.float32)[rng.choice(len(pool), min(len(pool), 30000), False)], 10)
    shots = []
    for k, (s, e) in enumerate(zip(seg, seg[1:])):
        px = np.concatenate([small[i].reshape(-1, 3)[::7] for i in np.unique(np.linspace(s, e - 1, min(5, e - s)).astype(int))])
        inner = diff[s + 1:e]
        g = grade(px)
        shots.append({"n": ids[k], "start": T(s), "end": T(e), "len": round((e - s) / fps, 2), "frames": e - s,
                      "motion": round(float(inner.mean()), 1) if len(inner) else 0,
                      "repeated_frames_pct": round(float((inner < .12).mean()) * 100) if len(inner) else 0,
                      "palette": kmeans(px.astype(np.float32), 5, 8), "grade": g, "black_and_white": g["vivid"] < 14 and g["white_point"] > 20})
    total_grade = grade(pool)

    # cadence: which frames are new drawings? x = new, . = repeated
    new = diff > .12
    pattern = []
    for s, e in zip(bounds, bounds[1:]):
        run_len, runs = 1, []
        for i in range(s + 1, e):
            if new[i]:
                runs.append(run_len)
                run_len = 1
            else:
                run_len += 1
        pattern += [r for r in runs if r < fps]
    cad = {str(r): round(pattern.count(r) / len(pattern) * 100) for r in sorted(set(pattern))[:6]} if pattern else {}

    cut_t = [T(c) for c in cuts]
    print("Sound…", flush=True)
    sound = audio_facts(path, out, start, end, cut_t, dur) if meta["audio_codec"] else {"silent": True}
    words, why = None, "no audio"
    if not sound.get("silent"):
        if a.no_transcript:
            why = "skipped"
        else:
            print(f"Transcript (Whisper {a.whisper_model}; the first run may download the model)…", flush=True)
            words, why = transcribe(out, start, a.whisper_model, a.language, a.names)
    flat = [w for s in words["segments"] if not s["doubtful"] for w in s["words"]] if words else []
    for sh in shots:
        sh["words"] = " ".join(w["w"] for w in flat if sh["start"] <= (w["s"] + w["e"]) / 2 < sh["end"])

    print("Sheets…", flush=True)
    cols, cw, ch = cell_size(meta)
    rows = max(2, int(1500 // (ch + 22)))
    per = cols * rows
    sfps = a.sheet_fps or (4 if dur <= 60 else 2 if dur <= 180 else 1 if dur <= 600 else .5)
    want, files = {}, {}
    ask = lambda key, i: want.setdefault(int(max(0, min(n - 1, i))), set()).add(key)
    times = np.arange(0, dur, 1 / sfps)
    tl = [int(t * fps) for t in times]
    ov = np.unique(np.linspace(0, n - 1, min(60, max(8, int(dur)))).astype(int)) if dur > 60 else [int(t * fps) for t in range(int(dur) + 1) if t * fps < n]
    shot_cells = [(k, i) for k, (s, e) in enumerate(zip(seg, seg[1:])) for i in (s + min(1, e - s - 1), (s + e) // 2, e - 1)]
    cut_cells = [(c, c + o) for c in cuts[:80] for o in range(-4, 4)]
    for i in tl + [i for _, i in shot_cells] + [i for _, i in cut_cells]:
        ask("c", i)
    ov_cols = 10 if len(ov) > 24 else 8 if len(ov) > 12 else 6
    ocw = even((SHEET_W - 4) / ov_cols - 4)
    och = even(ocw * meta["height"] / meta["width"])
    for i in ov:
        ask("c", i)
    keep = {i: f.copy() for i, _, f in frames(path, meta, cw, ch, start, end) if i in want}
    last = max(keep)
    get = lambda i: keep[min(last, max(0, int(i)))] if min(last, max(0, int(i))) in keep else keep[min(keep, key=lambda q: abs(q - i))]
    small_of = lambda i: np.asarray(Image.fromarray(get(i)).resize((ocw, och), Image.LANCZOS))
    cutset = set(cuts)

    def paged(cells, name, c, w, h, size):
        files[name] = []
        for p in range(0, len(cells), size):
            fn = f"sheets/auto_{name}_{p // size + 1:02d}.jpg"
            sheet(cells[p:p + size], c, w, h, f"{out}/{fn}")
            files[name].append(fn)
    sheet([(f"{T(i):.1f}s", small_of(i), False) for i in ov], ov_cols, ocw, och, f"{out}/sheets/auto_overview.jpg")
    files["overview"] = ["sheets/auto_overview.jpg"]
    tlc, prev = [], -1
    for i in tl:
        tlc.append((f"{T(i):.2f}s" + "".join(f"  CUT {T(c):.2f}" for c in cuts if prev < c <= i)[:30], get(i), any(prev < c <= i for c in cutset)))
        prev = i
    paged(tlc, "timeline", cols, cw, ch, per)
    tri = 2 if cols < 6 else 3                  # shots per row: first / middle / last frame of each
    tcw = even((SHEET_W - 4) / (tri * 3) - 4)
    tch = even(tcw * meta["height"] / meta["width"])
    rs = lambda i, w, h: np.asarray(Image.fromarray(get(i)).resize((w, h), Image.LANCZOS))
    paged([(f"#{ids[k]} {T(i):.2f}s" if j % 3 == 0 else f"{T(i):.2f}s", rs(i, tcw, tch), j % 3 == 0) for j, (k, i) in enumerate(shot_cells)],
          "shots", tri * 3, tcw, tch, tri * 3 * max(2, int(1500 // (tch + 22))))
    if cuts:
        ccw = even((SHEET_W - 4) / 8 - 4)
        cch = even(ccw * meta["height"] / meta["width"])
        paged([(f"cut {T(c):.2f}s" if i - c == -4 else f"{i - c:+d}f", rs(i, ccw, cch), i - c == 0) for c, i in cut_cells],
              "cuts", 8, ccw, cch, 8 * max(2, int(1500 // (cch + 22))))
    # full-size stills, for reading type, texture, edges and grain
    pick = [(seg[k] + seg[k + 1]) // 2 for k in sorted(sorted(range(len(shots)), key=lambda q: -shots[q]["len"])[:24])]
    if len(pick) < 12:
        pick = sorted(set(pick) | set(np.linspace(0, n - 1, 14).astype(int)[1:-1].tolist()))
    files["stills"] = []
    for i in pick:
        fn = f"stills/auto_{T(i):07.2f}s.jpg"
        mat = f"scale=in_color_matrix=bt709" if meta["untagged_hd"] else "null"
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{T(i):.3f}", "-i", path, "-frames:v", "1", "-vf", mat, "-q:v", "3", f"{out}/{fn}"])
        files["stills"].append(fn)
    strip = Image.new("RGB", (1200, 120), (18, 18, 20))
    d, x0 = ImageDraw.Draw(strip), 0
    for hx, share in palette:
        w = 1200 / len(palette)
        d.rectangle([x0, 0, x0 + w, 88], fill=hx)
        d.text((x0 + 4, 94), f"{hx} {share:.0f}%", fill=(230, 230, 230), font=font(12))
        x0 += w
    strip.save(f"{out}/sheets/auto_palette.png")

    lens = shot_len
    speech = sum(w["e"] - w["s"] for w in flat)
    pace = [{"from": round(start + dur * q / 4, 1), "to": round(start + dur * (q + 1) / 4, 1),
             "cuts": sum(start + dur * q / 4 <= c < start + dur * (q + 1) / 4 for c in cut_t)} for q in range(4)]
    data = {"source": path, "link": link, "range": [start, round(end, 3)], "meta": meta, "cuts": cut_t, "soft_changes": [T(c) for c in soft], "instant_swaps": [T(c) for c in swaps],
            "flashes": [{"t": T(i), "frames": m, "kind": k} for i, m, k in flashes],
            "look_closer": look_closer(n, fps, cuts, flashes, fast, T),
            "shots": shots, "pace_by_quarter": pace, "palette": palette, "grade": total_grade,
            "frame_hold_pct": cad, "sound": sound, "transcript": words, "files": files}
    json.dump(data, open(f"{out}/data.json", "w"), indent=1, ensure_ascii=False)
    write_facts(out, data, lens, flat, speech, why, dur, sfps)
    print(f"\nDone. Read {out}/facts.md first, then the sheets it lists.")


def write_facts(out, d, lens, flat, speech, why, dur, sfps):
    m, s = d["meta"], d["sound"]
    L = ["# Measured facts", "", "Raw measurements for writing the breakdown. Not the breakdown itself.", "",
         f"- Source: `{d['source']}`" + (f" ({d['link']})" if d["link"] else ""),
         f"- Analysed: {d['range'][0]:.2f} to {d['range'][1]:.2f} s ({dur:.1f} s)",
         f"- {m['width']}x{m['height']}, {m['fps']} fps, {m['video_codec']} / {m['audio_codec'] or 'no audio'}"]
    if m["hdr"]:
        L.append("- **HDR file: the hex values and grade numbers below are not reliable.**")
    L += ["", "## Pace",
          f"- Hard cuts: {len(d['cuts'])}. Shots: {len(lens)}. Shot length: average {np.mean(lens):.2f} s, median {np.median(lens):.2f} s, shortest {min(lens):.2f} s, longest {max(lens):.2f} s",
          "- Cuts per quarter of the film: " + ", ".join(f"{q['from']}–{q['to']} s: {q['cuts']}" for q in d["pace_by_quarter"]),
          "- The detector finds hard cuts only. Dissolves, morphs, whips and match cuts can slip through or be miscounted: check the sheets."]
    if d["soft_changes"]:
        L.append("- Likely scene changes inside long takes (no cut; check them by eye): " + ", ".join(f"{t:.2f}" for t in d["soft_changes"])
                 + ". The shot table splits long takes here: 2.1, 2.2 …")
    if d["instant_swaps"]:
        L.append("- Instant swaps (a word or graphic replaced in one frame, background unchanged; on a plain background this can be a real cut): "
                 + ", ".join(f"{t:.2f}" for t in d["instant_swaps"][:40]))
    if d["flashes"]:
        L.append("- Flashes and blank frames: " + ", ".join(f"{f['t']:.2f} s ({f['kind']}, {f['frames']} f)" for f in d["flashes"][:20]))
    if d["frame_hold_pct"]:
        L.append("- How long each picture is held, in frames: " + ", ".join(f"{k} f: {v}%" for k, v in d["frame_hold_pct"].items())
                 + ". Mostly 1 = smooth, full-rate motion. Mostly 2 = animated on twos, or a lower-rate film in a higher-rate file.")
    L += ["", "## Look closer here (zoom into each before describing the motion)"]
    L += [f"- {q['from']:.2f}–{q['to']:.2f} s: {q['why']}" for q in d["look_closer"]]
    L += ["", "## Colour",
          "- Palette, whole film: " + ", ".join(f"`{h}` {p:.0f}%" for h, p in d["palette"])]
    g = d["grade"]
    L.append(f"- Black point {g['black_point']}/255, white point {g['white_point']}, median {g['median']}, contrast {g['contrast_p95_p5']}, saturation {g['saturation']}%")
    plain = d["palette"][0][1] > 45
    if plain:
        L.append("- Mostly one flat colour, so this looks like graphics: shadow and highlight tints would only describe the coloured objects and are left out.")
    for k in ("shadows", "mids", "highlights"):
        if g[k] and not plain:
            L.append(f"- {k.capitalize()}: warm {g[k]['warm(R-B)']:+}, green {g[k]['green(G-avgRB)']:+} (0 = neutral; negative warm = blue, negative green = magenta)")
    dk = [np.mean([x["grade"]["median"] for x in d["shots"] if x["start"] < q["to"] and x["end"] > q["from"]] or [np.nan]) for q in d["pace_by_quarter"]]
    L.append("- These are averages. Brightness (median, 0–255) by quarter: " + ", ".join("–" if np.isnan(v) else f"{v:.0f}" for v in dk)
             + ". Per-shot brightness and saturation are in the table at the end: look for a colour story.")
    bw = [str(x["n"]) for x in d["shots"] if x["black_and_white"]]
    if bw and not plain:
        L.append("- Black and white (or nearly) shots: " + ", ".join(bw))
    L += ["", "## Sound"]
    if s.get("silent"):
        L.append("- No audible sound.")
    else:
        L.append(f"- {s['lufs']} LUFS, range {s['lra']} LU, true peak {s['true_peak_db']} dB")
        if "bpm" in s:
            L.append(f"- Tempo about {s['bpm']['estimate']} BPM (strength {s['bpm']['strength']}: {s['bpm']['trust']})")
        if "cut_sync" in s:
            c = s["cut_sync"]
            L.append(f"- {c['within_60ms']}% of cuts land within 60 ms of a sound hit; random cuts would score {c['chance_level']}%. Only a clear gap between the two means the edit is cut to the sound.")
        L.append("- Quiet gaps: " + (", ".join(f"{a:.2f}–{b:.2f}" for a, b in s["quiet_gaps"][:25]) or "none"))
        L.append("- Dips (a sudden drop compared with the 2 s around it; may be a speech pause or a deliberate drop): "
                 + (", ".join(f"{q['from']:.2f}–{q['to']:.2f} ({q['db']} dB)" for q in s["dips"][:20]) or "none"))
        L.append("- Bass jumps (drops, swells, booms): " + (", ".join(f"{b['t']} s (+{b['db']} dB)" for b in s["bass_jumps"]) or "none"))
    L += ["", "## Words"]
    if flat:
        span = flat[-1]["e"] - flat[0]["s"]
        L += [f"- {len(flat)} words, {d['transcript']['language']}. {len(flat) / max(span, 1) * 60:.0f} words a minute from first to last word; voices fill about {speech / dur * 100:.0f}% of the film.",
              "- Whisper can mishear names and invents text over music. Check it against any on-screen captions.", ""]
        L += [f"- {q['start']:.2f}–{q['end']:.2f}  {q['text']}" + ("  _(doubtful)_" if q["doubtful"] else "") for q in d["transcript"]["segments"]]
    else:
        L.append(f"- No usable transcript ({why or 'no speech found'}).")
    L += ["", "## Shots", "", "| # | in–out | length | motion | still or repeated frames | brightness | saturation | main colours | words spoken |", "|---|---|---|---|---|---|---|---|---|"]
    for x in d["shots"]:
        L.append(f"| {x['n']} | {x['start']:.2f}–{x['end']:.2f} | {x['len']:.2f} | {x['motion']} | {x['repeated_frames_pct']}% | {x['grade']['median']} | {x['grade']['saturation']}% | "
                 + " ".join(f"`{h}`" for h, _ in x["palette"][:3]) + f" | {x['words']} |")
    f = d["files"]
    L += ["", "## Sheets to look at, in this order", "- `sheets/auto_overview.jpg`: the whole film in one picture",
          f"- `{f['timeline'][0]}` … ({len(f['timeline'])} sheets): {sfps:g} frames a second, cuts in red",
          f"- `{f['shots'][0]}` … ({len(f['shots'])}): first, middle and last frame of every shot"
          + (" (shots here are so short that the cuts sheets cover it: skim these)" if np.median(lens) < .7 else "")]
    if f.get("cuts"):
        L.append(f"- `{f['cuts'][0]}` … ({len(f['cuts'])}): the 4 frames before and after every cut, to name the transition")
    L += ["- `stills/`: full-size frames for fonts, texture, shadows and grain", "- `sheets/auto_palette.png`"]
    if not s.get("silent"):
        L.append("- `audio/level_and_cuts.png`: loudness with the cuts in red; `audio/spectrogram.png`. `audio/audio.wav` is a small 16 kHz mono copy for the transcript: point listening tools at the original video")
    open(f"{out}/facts.md", "w").write("\n".join(L) + "\n")


# ------------------------------------------------------------------ zoom / track

def load(folder):
    folder = os.path.abspath(os.path.expanduser(folder))
    p = f"{folder}/data.json"
    if not os.path.exists(p):
        sys.exit(f"No data.json in {folder}. Run analyze first.")
    return folder, json.load(open(p))


def box(text, m):
    """x,y,w,h in pixels of the full-size video, or in % of the frame: 10%,40%,80%,20%"""
    v = text.split(",")
    if len(v) != 4:
        sys.exit("Give four values: x,y,w,h (pixels, or all with a % sign).")
    size = (m["width"], m["height"]) * 2
    x, y, w, h = [int(round(float(q.strip("% ")) * (size[k] / 100 if "%" in q else 1))) for k, q in enumerate(v)]
    x, y = max(0, min(x, m["width"] - 8)), max(0, min(y, m["height"] - 8))
    return x, y, min(w, m["width"] - x), min(h, m["height"] - y)


def rulers(f, on):
    f = f.copy()
    if on:
        h, w = f.shape[:2]
        for k in range(1, 10):
            c = (255, 60, 60) if k == 5 else (0, 200, 255)
            f[int(h * k / 10), ::2] = c
            f[::2, int(w * k / 10)] = c
    return f


def zoom(a):
    out, d = load(a.study)
    m = d["meta"]
    src_w, src_h, pre = m["width"], m["height"], ""
    if a.crop:
        x, y, w, h = box(a.crop, m)
        pre, src_w, src_h = f"crop={w}:{h}:{x}:{y},", w, h
    view = dict(m, width=src_w, height=src_h)
    cols, cw, ch = cell_size(view, 5, 7)
    f0 = max(0, int(round(a.t0 * m["fps"])))    # start on a whole frame, so every label is the true frame number
    cells = [(f"f{f0 + i} {(f0 + i) / m['fps']:.3f}s", rulers(f, a.grid), False)
             for i, _, f in frames(d["source"], m, cw, ch, f0 / m["fps"], a.t1, pre) if i % a.every == 0]
    if not cells:
        sys.exit("No frames in that range.")
    size = cols * max(1, int(1500 // (ch + 22)))
    if len(cells) <= size + cols:               # no second sheet for a handful of leftovers
        size = len(cells)
    name = a.name or f"{a.t0:g}-{a.t1:g}"
    for p in range(0, len(cells), size):
        fn = f"{out}/sheets/zoom_{name}" + (f"_{p // size + 1}" if len(cells) > size else "") + ".jpg"
        sheet(cells[p:p + size], cols, cw, ch, fn)
        print(fn)


def bez(p, x):
    x1, y1, x2, y2 = p
    t = np.linspace(0, 1, 120)
    bx = 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t ** 2 * x2 + t ** 3
    by = 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t ** 2 * y2 + t ** 3
    return np.interp(x, bx, by)


def eases():
    """Named eases, so the result can be typed straight into GSAP / After Effects / CSS."""
    e = {"linear": lambda x: x}
    for nme, k in (("power1 (quad)", 2), ("power2 (cubic)", 3), ("power3 (quart)", 4)):
        e[nme + " in"] = lambda x, k=k: x ** k
        e[nme + " out"] = lambda x, k=k: 1 - (1 - x) ** k
        e[nme + " in-out"] = lambda x, k=k: np.where(x < .5, 2 ** (k - 1) * x ** k, 1 - (2 - 2 * x) ** k / 2)
    e["expo in"] = lambda x: np.where(x <= 0, 0, 2 ** (10 * x - 10))
    e["expo out"] = lambda x: np.where(x >= 1, 1, 1 - 2 ** (-10 * x))
    e["expo in-out"] = lambda x: np.where(x < .5, 2 ** (20 * x - 10) / 2, 1 - 2 ** (10 - 20 * x) / 2)
    e["back out (overshoots)"] = lambda x: 1 + 2.70158 * (x - 1) ** 3 + 1.70158 * (x - 1) ** 2
    return e


def nearest_ease(t, p, t0, seen):
    """Search ease AND duration together: a soft landing looks finished long before its keyframe ends."""
    best = (1e9, "", 0)
    keep = t >= t0 - .02
    tt, pp = t[keep], p[keep]
    for nme, fn in eases().items():
        for dur in np.arange(.7, 2.6, .05) * seen:
            for lag in (-.02, 0, .02):
                err = float(((fn(np.clip((tt - t0 - lag) / dur, 0, 1)) - pp) ** 2).mean()) ** .5
                if err < best[0]:
                    best = (err, nme, dur)
    return best


def fit(t, v):
    """Fit one move to a cubic-bezier. Returns None when the value barely changes."""
    final = float(np.median(v[-max(2, len(v) // 10):]))
    first = float(v[0])
    span = final - first
    if abs(span) < 1e-6:
        return None
    p = (v - first) / span
    moving = np.where(np.abs(p - 1) > .02)[0]
    i0 = max(0, int(np.argmax(np.abs(p) > .02)) - 1)
    i1 = min(len(p) - 1, int(moving[-1]) + 1)
    if i1 - i0 < 3:
        return {"from": first, "to": final, "start": float(t[i0]), "visible_ms": round(float(t[i1] - t[i0]) * 1000), "nearest_ease": "too few frames to fit"}
    x, y = (t[i0:i1 + 1] - t[i0]) / (t[i1] - t[i0]), p[i0:i1 + 1]
    best = (1e9, None)
    for step, centre in ((.2, None), (.07, 1), (.03, 1)):
        c = best[1]
        rngs = [np.arange(0, 1.01, step) if k % 2 == 0 else np.arange(-.2, 1.61, step) for k in range(4)] if centre is None else \
               [np.clip(c[k] + np.array([-2, -1, 0, 1, 2]) * step, 0 if k % 2 == 0 else -.6, 1 if k % 2 == 0 else 1.8) for k in range(4)]
        for x1 in rngs[0]:
            for y1 in rngs[1]:
                for x2 in rngs[2]:
                    for y2 in rngs[3]:
                        e = float(((bez((x1, y1, x2, y2), x) - y) ** 2).mean())
                        if e < best[0]:
                            best = (e, (x1, y1, x2, y2))
    if p.max() > 1.6 or p.min() < -.6:
        return {"from": round(first, 2), "to": round(final, 2), "nearest_ease": "NOT ONE MOVE: it wanders or reverses, so split the range"}
    err, nme, full = nearest_ease(t, p, float(t[i0]), float(t[i1] - t[i0]))
    if err >= .06:
        return {"from": round(first, 2), "to": round(final, 2), "start": round(float(t[i0]), 3),
                "visible_ms": round(float(t[i1] - t[i0]) * 1000), "nearest_ease": "NO GOOD FIT: describe it from the frames"}
    return {"from": round(first, 2), "to": round(final, 2), "start": round(float(t[i0]), 3),
            "visible_ms": round(float(t[i1] - t[i0]) * 1000),
            "nearest_ease": nme, "full_duration_ms": round(full * 1000),
            "ease_error": round(err, 3), "overshoot_pct": round(max(0, float(p.max()) - 1) * 100, 1),
            "done_at_25pct_time": f"{round(float(np.interp(.25, x, y)) * 100)}%",
            "bezier_of_visible_part": "cubic-bezier(%.2f, %.2f, %.2f, %.2f)" % best[1], "bezier_error": round(best[0] ** .5, 3)}


def track(a):
    try:
        import cv2
    except ImportError:
        sys.exit("track needs OpenCV. Run the script with `uv run`, or: python3 -m pip install --user opencv-python-headless")
    out, d = load(a.study)
    m = d["meta"]
    k = min(1.0, 720 / max(m["width"], m["height"]))
    W, H = even(m["width"] * k), even(m["height"] * k)
    if not a.t0 <= a.at <= a.t1:
        sys.exit("--at must lie between --from and --to.")
    fr = [(t, cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)) for _, t, f in frames(d["source"], m, W, H, max(0, a.t0), a.t1)]
    x, y, w, h = [int(round(v * k)) for v in box(a.box, m)]
    i0 = int(np.argmin([abs(t - a.at) for t, _ in fr]))
    tpl = fr[i0][1][y:y + h, x:x + w]
    if min(tpl.shape, default=0) < 6:
        sys.exit("The box is too small or outside the frame. It is x,y,w,h in full-size video pixels.")
    scales = np.exp(np.linspace(np.log(.25), np.log(3), 60))

    def follow(order):
        rows, s0 = [], 1.0
        for i in order:
            best = (-1, 0, 0, 1)
            for s in scales[np.abs(np.log(scales / s0)) < .3]:
                tt = cv2.resize(tpl, (max(4, int(w * s)), max(4, int(h * s))))
                if tt.shape[0] >= H or tt.shape[1] >= W:
                    continue
                _, mx, _, loc = cv2.minMaxLoc(cv2.matchTemplate(fr[i][1], tt, cv2.TM_CCOEFF_NORMED))
                if mx > best[0]:
                    best = (mx, loc[0] + tt.shape[1] / 2, loc[1] + tt.shape[0] / 2, s)
            if best[0] < .5:
                break
            s0 = best[3]
            rows.append((fr[i][0], best[1] / k, best[2] / k, best[3], best[0]))
        return rows
    rows = follow(range(i0 - 1, -1, -1))[::-1] + follow(range(i0, len(fr)))
    R = np.array(rows)
    if len(R) < 4:
        sys.exit("Lost the element straight away. Pick a frame where it is sharp and a tighter box.")
    os.makedirs(f"{out}/curves", exist_ok=True)
    name, proof = a.name or "track_%.2f" % a.at, []
    for q in np.unique(np.linspace(0, len(R) - 1, 10).astype(int)):
        t, cx, cy, sc, conf = R[q]
        im = cv2.cvtColor(fr[int(np.argmin([abs(t - u) for u, _ in fr]))][1], cv2.COLOR_GRAY2RGB)
        hw, hh = w * sc / 2, h * sc / 2
        cv2.rectangle(im, (int(cx * k - hw), int(cy * k - hh)), (int(cx * k + hw), int(cy * k + hh)), (255, 50, 50), 2)
        proof.append((f"{t:.2f}s match {conf:.2f}", np.asarray(Image.fromarray(im).resize((W // 2, H // 2), Image.LANCZOS)), conf < .7))
    sheet(proof, 5 if W > H else 10, W // 2, H // 2, f"{out}/curves/{name}.jpg")
    print(f"Check what it followed (red box) before using the numbers: {out}/curves/{name}.jpg")
    step = np.hypot(np.diff(R[:, 1]), np.diff(R[:, 2]))
    # a real move speeds up and slows down; a tracker that lost its target teleports and comes back
    wild = [i for i in range(1, len(step) - 1) if step[i] > .04 * m["width"] and step[i] > 6 * (np.median(step[max(0, i - 3):i + 4]) + 1)]
    if wild:
        sys.exit(f"UNRELIABLE: the match jumps around at {R[wild[0], 0]:.2f} s, so it is following different things. "
                 "Use a bigger box with more detail in it, a shorter range, or count frames on a zoom sheet instead.")
    res = {"tracked": [round(R[0, 0], 3), round(R[-1, 0], 3)], "weakest_match": round(float(R[:, 4].min()), 2)}
    for nme, col, least in (("x", 1, 6), ("y", 2, 6), ("scale", 3, .04)):
        res[nme] = (fit(R[:, 0], R[:, col]) or "moves and comes back: track each half") if np.ptp(R[:, col]) > least else "still"
    if res["weakest_match"] < .7:
        res["warning"] = "weak match somewhere: the element changed shape or blurred, so treat these numbers as rough"
    p = f"{out}/curves/{name}.json"
    json.dump(dict(res, samples=[[round(float(v), 3) for v in r] for r in rows]), open(p, "w"), indent=1)
    print(json.dumps(res, indent=1))
    print("Trust an ease_error under about 0.03. This covers one move at a time: if the element moves, rests and moves again, track each move with its own range.")
    print(p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("analyze")
    p.add_argument("src")
    p.add_argument("--out", required=True)
    p.add_argument("--start", type=float)
    p.add_argument("--end", type=float)
    p.add_argument("--add-cuts", help="cuts the detector missed, e.g. 9.76,20.16 (seconds); rerun to correct every number")
    p.add_argument("--drop-cuts", help="false cuts to remove (seconds)")
    p.add_argument("--sheet-fps", type=float, help="frames a second on the timeline sheets")
    p.add_argument("--cookies-from-browser", help="only with the person's OK: reads their browser login")
    p.add_argument("--whisper-model", default="small")
    p.add_argument("--language", help="spoken language, e.g. en or hi")
    p.add_argument("--names", help="names and odd words the transcript should spell right, e.g. 'wiive, Synteq'")
    p.add_argument("--no-transcript", action="store_true")
    p = sub.add_parser("zoom")
    p.add_argument("study")
    p.add_argument("--from", dest="t0", type=float, required=True, help="start, seconds")
    p.add_argument("--to", dest="t1", type=float, required=True, help="end, seconds")
    p.add_argument("--every", type=int, default=1, help="show every Nth frame (default: all)")
    p.add_argument("--crop", help="x,y,w,h in full-size pixels, or in %% of the frame: 10%%,40%%,80%%,20%%")
    p.add_argument("--grid", action="store_true", help="draw lines every 10%% (red = middle), to read sizes and positions")
    p.add_argument("--name", help="name for the sheet file")
    p = sub.add_parser("track")
    p.add_argument("study")
    p.add_argument("--at", type=float, required=True, help="a moment when the element is sharp, seconds")
    p.add_argument("--box", required=True, help="x,y,w,h around it at that moment, in full-size pixels or %% of the frame")
    p.add_argument("--from", dest="t0", type=float, required=True, help="start, seconds")
    p.add_argument("--to", dest="t1", type=float, required=True, help="end, seconds")
    p.add_argument("--name", help="name for the curve file")
    a = ap.parse_args()
    for t in ("ffmpeg", "ffprobe"):
        if not shutil.which(t):
            sys.exit(f"{t} is not installed (macOS: brew install ffmpeg).")
    {"analyze": analyze, "zoom": zoom, "track": track}[a.cmd](a)


if __name__ == "__main__":
    main()
