#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["numpy", "pillow", "opencv-python-headless"]
# ///
"""Look at both sides of every cut and ask what pulls the viewer across.

  cuts.py film.mp4                          finds the cuts itself (a reference, or any finished video)
  cuts.py film.mp4 --plan my-film           uses the shot changes in plan.json, so designed joins are looked at too
  cuts.py film.mp4 --at 3.2,7.85            only these moments
  cuts.py film.mp4 --crop 0,0,1,.45         only this part of the picture (left, top, width, height), when a fixed frame sits around it

For each one it measures: does the movement go on in the same direction, does the eye stay in the same place, does the picture keep its
shape, its colour or something pinned in place, does a sound land there or come first, does the level drop. It writes a sheet (three frames before, three after) and
cuts.json. It can't tell a good cut from a bad one. It tells you which ones have nothing helping them, so you look there first.
"""
import argparse
import json
import math
import os
import subprocess
import sys

try:
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw
except ImportError as e:
    sys.exit(f"{e.name} is missing. Run this with `uv run`, or: python3 -m pip install --user numpy pillow opencv-python-headless")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import breakdown as B

SR, PIN = 16000, .006


def movement(a, b, fps):
    "how the whole picture moves from frame a to b: right and down in frame widths a second, and zoom in 1/second"
    f = cv2.calcOpticalFlowFarneback(a, b, None, .5, 4, 21, 3, 7, 1.5, 0); h, w = a.shape
    gx, gy = cv2.Sobel(a, cv2.CV_32F, 1, 0), cv2.Sobel(a, cv2.CV_32F, 0, 1); g = np.hypot(gx, gy); m = g > max(12, np.percentile(g, 70))
    if m.sum() < 60: return None                                            # nothing to hold on to: a flat picture
    y, x = np.nonzero(m); u, v = f[m][:, 0], f[m][:, 1]; X = x - w / 2; Y = y - h / 2; tx, ty, z = np.median(u), np.median(v), 0.0
    r2 = X ** 2 + Y ** 2; far = r2 > (w * .12) ** 2
    if far.sum() > 40: z = float(np.median(((u - tx) * X + (v - ty) * Y)[far] / r2[far]))
    return np.array([tx / w * fps, ty / w * fps, z * fps])


def side(G, idx, fps):
    M = [movement(G[i], G[j], fps) for i, j in zip(idx, idx[1:]) if np.abs(G[i].astype(int) - G[j]).mean() > .05]
    M = [m for m in M if m is not None]; return np.median(M, 0) if M else np.zeros(3)


def eye(G):
    "a guess at where people look: strong local contrast, pulled a little to the middle"
    g = G.astype(np.float32); h, w = g.shape; s = np.abs(cv2.GaussianBlur(g, (0, 0), 1.2) - cv2.GaussianBlur(g, (0, 0), w / 12)); s = cv2.GaussianBlur(s, (0, 0), w / 16)
    y, x = np.mgrid[:h, :w]; s = s * np.exp(-(((x - w / 2) / w) ** 2 + ((y - h / 2) / h) ** 2) * 2); k = int(s.argmax()); return (k % w) / w, (k // w) / h


def alike(a, b):
    a, b = a - a.mean(), b - b.mean(); return float((a * b).sum() / (math.sqrt(float((a * a).sum() * (b * b).sum())) + 1e-6))


def outline(g):
    "where the edges are, whatever the brightness: a white window and a dark one with the same layout match"
    g = g.astype(np.float32); e = np.minimum(np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)), 120); return cv2.GaussianBlur(e, (0, 0), g.shape[1] / 60)


def pinned(a, b):
    "how much sharp detail sits on exactly the same pixels before and after: a title or a logo that stays while the picture changes"
    a, b = a.astype(np.float32), b.astype(np.float32); h, w = a.shape; ax, ay, bx, by = (cv2.Sobel(g, cv2.CV_32F, *d) for g in (a, b) for d in ((1, 0), (0, 1))); m, n = np.hypot(ax, ay), np.hypot(bx, by)
    y, x = slice(int(h * .15), int(h * .85)), slice(int(w * .08), int(w * .92))

    def same(dx, dy):
        p, q, l = (np.roll(v, (dy, dx), (0, 1)) for v in (bx, by, n)); return float(((np.minimum(m, l) > 130) & (ax * p + ay * q > .85 * m * l))[y, x].mean())
    return same(0, 0) - max(same(*d) for d in ((4, 0), (-4, 0), (0, 4), (0, -4), (7, 5), (-7, -5)))      # busy pictures line up a little by chance: only what is more than that counts


def tint(f):
    c = cv2.cvtColor(f, cv2.COLOR_RGB2LAB).astype(np.float32)[..., 1:] - 128; return c.reshape(-1, 2).mean(0)


def attacks(x):
    hop = 80; w = 512; n = (len(x) - w) // hop
    if n < 10: return np.array([]), np.array([])
    win = np.hanning(w).astype(np.float32); M = np.stack([np.log1p(60 * np.abs(np.fft.rfft(x[i * hop:i * hop + w] * win))) for i in range(n)]); o = np.maximum(0, M[3:] - M[:-3]).sum(1); o = np.r_[0, 0, 0, o]
    base = cv2.blur(o.astype(np.float32).reshape(1, -1), (201, 1))[0]; thr = base + .8 * o.std(); p = [i for i in range(2, n - 2) if o[i] > thr[i] and o[i] == o[max(0, i - 12):i + 13].max()]
    return np.array([(i * hop + w * .6) / SR for i in p]), np.array([o[i] for i in p])


def loud(x, a, b):
    "the usual level between a and b, so one click in there doesn't count"
    k = SR // 20; s = x[max(0, int(a * SR)):max(0, int(b * SR))]; s = s[:len(s) // k * k].reshape(-1, k); return 20 * math.log10(max(1e-4, float(np.median(np.sqrt((s ** 2).mean(1)))))) if len(s) else -80.0


def name(m):
    z = abs(m[2]) * .35; s = math.hypot(m[0], m[1])
    if max(z, s) < .05: return "still"
    if z > s: return "zooms in" if m[2] > 0 else "pulls out"
    return ("right" if m[0] > 0 else "left") if abs(m[0]) > abs(m[1]) else ("down" if m[1] > 0 else "up")


def judge(a, b):
    "how the movement gets across: goes on, turns round, stops, starts, or there was none"
    na, nb = name(a), name(b)
    if na == nb == "still": return "still to still"
    if nb == "still": return f"{na}, then stops"
    if na == "still": return f"still, then {nb}"
    p, q = np.array([a[0], a[1], a[2] * .35]), np.array([b[0], b[1], b[2] * .35]); c = float(p @ q / (np.linalg.norm(p) * np.linalg.norm(q) + 1e-9)); k = np.linalg.norm(q) / (np.linalg.norm(p) + 1e-9)
    if c > .7 or c > .3 and na == nb: return f"goes on ({na})" + ("" if 1 / 3 < k < 3 else f", but {k:.1f}x the speed" if k > 1 else f", but {1 / k:.0f}x slower")
    return f"turns round ({na}, then {nb})" if c < -.5 else f"changes direction ({na}, then {nb})"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("film"); ap.add_argument("--plan", help="the film folder with plan.json"); ap.add_argument("--at", type=lambda s: [float(v) for v in s.split(",")]); ap.add_argument("--crop", type=lambda s: [float(v) for v in s.split(",")]); ap.add_argument("--out", help="folder for the sheets; default: sheets/ in the film folder, or next to the video"); a = ap.parse_args()
    if not os.path.exists(a.film): sys.exit(f"no file {a.film}")
    q = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,avg_frame_rate", "-of", "json", a.film], capture_output=True, text=True).stdout or "{}").get("streams")
    if not q: sys.exit(f"{a.film} isn't a video this can read")
    q = q[0]; n, d = q["avg_frame_rate"].split("/"); fps = float(n) / float(d)
    W, H = q["width"], q["height"]; cut = ""
    if a.crop: cx, cy, cw, ch = a.crop; cut = f"crop={int(cw * W) // 2 * 2}:{int(ch * H) // 2 * 2}:{int(cx * W)}:{int(cy * H)},"; W, H = cw * W, ch * H
    w = 192 if W >= H else 128; h = int(round(w * H / W / 2)) * 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.film, "-vf", f"fps={fps:.6f},{cut}scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout; F = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3); N = len(F); T = N / fps
    au = subprocess.run(["ffmpeg", "-v", "error", "-i", a.film, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout; x = np.frombuffer(au, np.float32) if au else np.zeros(0, np.float32); at, power = attacks(x)
    if len(at): at = np.sort(at[np.argsort(-power)[:max(3, round(T * 1.4))]])                # only the strongest: with a sound everywhere, "a sound lands here" says nothing
    if a.at: C = [round(t * fps) for t in a.at]
    elif a.plan: S = json.load(open(os.path.join(a.plan, "plan.json"), encoding="utf-8"))["shots"]; C = [round(s["to"] * fps) for s in S[:-1]]
    else: C = B.find_cuts(F, fps)[1]
    C = [c for c in C if 3 < c < N - 3]
    if not C: print("no cuts found. For designed joins give the times: --at 3.2,7.85, or --plan <film folder>"); return
    st = max(1, round(fps / 30)); G = {}; g = lambda i: G.setdefault(i, cv2.cvtColor(F[i], cv2.COLOR_RGB2GRAY)); out, near = [], lambda t: at[np.abs(at - t).argmin()] - t if len(at) else 9
    chance = float(np.mean([-.13 <= near(t) <= .045 for t in np.arange(.3, T - .3, .037)])) if len(at) else 0
    for n, c in enumerate(C):
        lo, hi = (C[n - 1] if n else 0), (C[n + 1] if n + 1 < len(C) else N); bi = [i for i in range(c - 1 - 4 * st, c, st) if i >= lo]; ai = [i for i in range(c, c + 4 * st + 1, st) if i < hi]
        for i in bi + ai: g(i)
        mb, ma = side(G, bi, fps / st), side(G, ai, fps / st); e0, e1 = eye(G[c - 1]), eye(G[c]); jump = math.hypot(e0[0] - e1[0], (e0[1] - e1[1]) * h / w); shape = max(alike(G[c - 1].astype(np.float32), G[c].astype(np.float32)) - .1, alike(outline(G[c - 1]), outline(G[c]))); c0, c1 = tint(F[c - 1]), tint(F[c]); hue = float(min(np.hypot(*c0), np.hypot(*c1)) > 11 and np.hypot(*(c0 - c1)) < 11)
        t = c / fps; how = judge(mb, ma); s = near(t); help_ = []; drop = loud(x, t, t + .35) - loud(x, t - .6, t - .05) if len(x) else 0
        if how.startswith("goes on"): help_.append("movement")
        if shape > .5: help_.append("shape")
        elif jump < .1: help_.append("eye stays")
        pin = pinned(G[c - 1], G[c])
        if pin > PIN: help_.append("something stays pinned")
        if hue: help_.append("colour")
        if -.13 <= s <= .045: help_.append("sound leads" if s < -.03 else "sound lands")
        if drop < -12: help_.append("sound drops away")
        look = [] if help_ else ["nothing carries it"]
        if how.startswith("turns round"): look.append("the movement turns round")
        if "stops" in how and jump > .3 and shape <= .5 and pin <= PIN and not hue: look.append("the movement stops and the eye has to travel")
        out.append(dict(at=round(t, 3), movement=how, eye_jump=round(jump, 2), same_shape=round(shape, 2), pinned=round(pin, 4), sound_ms=round(s * 1000) if abs(s) < .5 else None, level_change_db=round(drop, 1), helped_by=help_, look=look, _e=(e0, e1), _m=(mb, ma), _f=[max(lo, c - 1 - 2 * st), max(lo, c - 1 - st), c - 1, c, min(hi - 1, c + st), min(hi - 1, c + 2 * st)]))
    d = a.out or (os.path.join(a.plan, "sheets") if a.plan else os.path.dirname(os.path.abspath(a.film))); os.makedirs(d, exist_ok=True); cw = 250 if w > h else 160; ch = round(cw * h / w); f1, f2 = B.font(15), B.font(13); per = 10 if w > h else 6; files = []
    for p in range(0, len(out), per):
        R = out[p:p + per]; S = Image.new("RGB", (cw * 6 + 8, len(R) * (ch + 24)), "#181818"); D = ImageDraw.Draw(S)
        for r, o in enumerate(R):
            y = r * (ch + 24); D.text((6, y + 4), f"{o['at']:.2f} s   {o['movement']}   |   {'helped by: ' + ', '.join(o['helped_by']) if o['helped_by'] else ''}{'   LOOK: ' + '; '.join(o['look']) if o['look'] else ''}", fill="#ff7b6b" if o["look"] else "#9fe3a1", font=f2)
            for k, i in enumerate(o["_f"]):
                X = k * cw + (8 if k > 2 else 0); S.paste(Image.fromarray(F[i]).resize((cw, ch), Image.LANCZOS), (X, y + 24))
                if k in (2, 3):
                    e, m = o["_e"][k - 2], o["_m"][k - 2]; px, py = X + e[0] * cw, y + 24 + e[1] * ch; D.ellipse((px - 9, py - 9, px + 9, py + 9), outline="#ffe14d", width=3); L = math.hypot(m[0], m[1])
                    if L > .05: q = min(1, L) * cw * .3 / L; cx, cy = X + cw / 2, y + 24 + ch - 14; D.line((cx, cy, cx + m[0] * q, cy + m[1] * q), fill="#4dd2ff", width=4); D.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill="#4dd2ff")
        files.append(os.path.join(d, f"cuts_{p // per + 1:02d}.jpg")); S.save(files[-1], quality=88)
    for o in out:
        print(f"{o['at']:7.2f} s  {o['movement']:<44} {', '.join(o['helped_by']) or '-':<34}" + ("  LOOK: " + "; ".join(o["look"]) if o["look"] else "")); [o.pop(k) for k in ("_e", "_m", "_f")]
    snd = sum("sound leads" in o["helped_by"] or "sound lands" in o["helped_by"] for o in out) / len(out); bad = sum(bool(o["look"]) for o in out)
    json.dump({"film": os.path.basename(a.film), "cuts": out, "with_a_sound": round(snd, 2), "with_a_sound_by_chance": round(chance, 2)}, open(os.path.join(d, "cuts.json"), "w"), indent=1)
    if not len(x): print(f"\n{len(out)} cuts, {bad} to look at. The file has no sound, so only the picture was judged\nopen", *files); return
    print(f"\n{len(out)} cuts, {bad} to look at. A sound lands on or just before {snd:.0%} of them (random moments: {chance:.0%}" + ("; little difference, so the sound isn't what leads the cuts)" if snd < chance + .15 else ")")); print("yellow ring = where the eye probably is, blue line = which way the picture moves\nopen", *files)


if __name__ == "__main__": main()
