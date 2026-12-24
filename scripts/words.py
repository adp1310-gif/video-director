#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["numpy", "pillow"]
# ///
"""How do single words arrive? Follows each word through every frame and draws the graph: height, sideways, brightness.

  words.py track theirs.mp4 --from 3.5 --to 4.3 --word "the=29%,43%,11%,14%" --word "only=41%,43%,14%,14%" --out theirs
  words.py compare theirs.json ours.json --out graph.png           the same words in both films (or more files), side by side

--word is name=x,y,w,h: a box round the word where it has come to REST, at --to (or at --rest seconds). In % of the frame, or in pixels.
--dark for dark letters on a light picture. --reach 330 looks further to the side when a word comes from far away.
Keep it to one line, up to about 3 seconds, and start after the cut: a word from the shot before can be mistaken for this one. The box has to hold that word only.
"""
import argparse
import json
import os
import subprocess
import sys

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError as e:
    sys.exit(f"{e.name} is missing. Run this with `uv run`, or: python3 -m pip install --user numpy pillow")

COL = [(255, 255, 255), (255, 96, 160), (90, 190, 255), (255, 204, 0), (126, 224, 129), (199, 146, 255), (255, 159, 67)]
W, H = 1920, 1080


def info(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "json", p], capture_output=True, text=True)
    if r.returncode: sys.exit(f"can't read {p}: {r.stderr.strip()[:200]}")
    s = json.loads(r.stdout)["streams"][0]; a, b = map(float, s["r_frame_rate"].split("/")); return s["width"], s["height"], a / b


def read(p, t0, n, w, h):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t0 - .004):.4f}", "-i", p, "-frames:v", str(n), "-vf", f"scale={w}:{h}", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    F = np.frombuffer(r, np.uint8); return F[:len(F) // (w * h) * w * h].reshape(-1, h, w)


def follow(F, box, rest, reach, dark):
    """per frame (x, y, brightness), counted from where the word rests; None while it isn't there"""
    G = (lambda i: 255 - F[i].astype(np.float32)) if dark else (lambda i: F[i].astype(np.float32))
    x0, y0, x1, y1 = box; t = G(rest)[y0:y1, x0:x1]; up = 60
    if t.size == 0: sys.exit("a word's box lies outside the frame")
    m = (t > (np.percentile(t, 99.5) + np.median(t)) / 2).astype(np.float32); ring = np.zeros_like(m)
    for dx, dy in ((5, 0), (-5, 0), (0, 5), (0, -5)): ring = np.maximum(ring, np.roll(np.roll(m, dy, 0), dx, 1))
    ring = np.clip(ring - m, 0, 1)
    if m.sum() < 40 or ring.sum() < 40: sys.exit("no letters found in that box. Is it in the right place at --to? Dark letters need --dark")
    k = m / m.sum() - ring / ring.sum(); h, w = t.shape; n0, n1 = h + 2 * up, w + 2 * reach; K = np.conj(np.fft.rfft2(k, (n0, n1)))

    def find(i):
        z = G(i); a, b = y0 - up, x0 - reach; P = np.zeros((n0, n1), np.float32); ya, xa = max(0, a), max(0, b); yb, xb = min(z.shape[0], a + n0), min(z.shape[1], b + n1)
        P[ya - a:yb - a, xa - b:xb - b] = z[ya:yb, xa:xb]; c = np.fft.irfft2(np.fft.rfft2(P) * K, (n0, n1))[:2 * up + 1, :2 * reach + 1]
        iy, ix = np.unravel_index(c.argmax(), c.shape); lit = float((P[iy:iy + h, ix:ix + w] * m).sum() / m.sum()); return int(ix - reach), int(iy - up), lit, float(c[iy, ix])

    home = find(rest); out = [None] * len(F)
    for way in (range(rest, -1, -1), range(rest, len(F))):                    # outwards from its resting place, until it isn't there any more
        last = home
        for i in way:
            q = find(i)
            if q[3] < .35 * home[3] or abs(q[0] - last[0]) > 130 or abs(q[1] - last[1]) > 45: break
            out[i] = (q[0], q[1], round(q[2])); last = q
    return out


def fit(t, v):
    "the way left to go, as A * (1 - t/T) ** p"
    best = None; t, v = np.array(t, float), np.array(v, float)
    for p in (1, 2, 3, 4, 5):
        for T in np.arange(.05, 2.5, .0167):
            m = np.clip(1 - t / T, 0, 1) ** p; e = float(np.sqrt((((m @ v) / (m @ m) * m - v) ** 2).mean()))
            if best is None or e < best[0] - .05: best = (e, p, float(T))
    return best


def tell(L, fps):
    "one word in one line of plain English"
    s = [i for i, q in enumerate(L) if q]; a = s[0]; P = [L[i] for i in s]; rest = P[-1][2]
    full = next((i for i, q in enumerate(P) if abs(q[2] - rest) <= max(14, .08 * rest)), 0); out = [f"first seen {a / fps:.2f} s into the piece" if a else "already there at the start"]
    out.append("full brightness in its first frame" if full == 0 else f"fades in: full brightness after {full} frame{'s' * (full > 1)}")
    for ax, far, near in ((1, "below", "above"), (0, "right", "left")):
        v = [q[ax] for q in P]; top = max(v, key=abs)
        if abs(top) < 3: out.append("no movement up or down" if ax else "none sideways"); continue
        ch = [0] + [i for i in range(1, len(v)) if v[i] != v[i - 1]]; hold = round(float(np.median(np.diff(ch)))) if len(ch) > 2 else 1; use = ch if hold > 1 else range(len(v))
        e, p, T = fit([i / fps for i in use], [v[i] for i in use]); name = {1: "even speed", 2: "ease-out quad", 3: "ease-out cubic", 4: "ease-out quart", 5: "ease-out quint"}[p]
        out.append(f"comes {abs(top)} px from {'the ' if not ax else ''}{far if top > 0 else near}, " + (f"{name}, {T:.2f} s (off by {e:.1f} px)" if e < max(2.5, .06 * abs(top)) else "not one curve: it is pushed more than once, or speeds up on the way")
                   + (f", a new position only every {hold} frames" if hold > 1 else ""))
    return "; ".join(out)


def track(a):
    w, h, fps = info(a.video); sc = 1080 / min(w, h); w, h = round(w * sc), round(h * sc); n = round((a.end - a.start) * fps) + 1
    if n < 4: sys.exit("--to has to come after --from")
    if n > 400: sys.exit(f"{n} frames is a lot. Take one line of text, up to about 3 seconds")
    F = read(a.video, a.start, n, w, h); rest = min(len(F) - 1, round(((a.rest if a.rest is not None else a.end) - a.start) * fps)); D = {}
    if len(F) < 4: sys.exit("no frames there: is --from inside the film?")
    print(f"{a.video}, {a.start:g}-{a.end:g} s, {fps:g} frames a second. Pixels as in a 1080p film.")
    for q in a.word:
        try: name, b = q.split("="); v = [float(x.strip("% ")) * ((w, h)[i % 2] / 100 if "%" in x else sc) for i, x in enumerate(b.split(","))]; x, y, bw, bh = v
        except ValueError: sys.exit(f'--word "{q}": write it as name=x,y,w,h')
        D[name] = follow(F, (max(0, round(x)), max(0, round(y)), min(w, round(x + bw)), min(h, round(y + bh))), rest, a.reach, a.dark); print(f"  {name}: {tell(D[name], fps)}")
    N = list(D)
    if len(N) > 1:
        g = [abs(D[p][i][0] - D[q][i][0]) for p, q in zip(N, N[1:]) for i in range(len(F)) if D[p][i] and D[q][i]]; far = max(abs(q[0]) for L in D.values() for q in L if q)
        if far >= 3 and g: print("  The words travel sideways together: that's the camera or the whole line." if max(g) <= 4 else f"  The words don't travel sideways together (up to {max(g)} px apart).")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True); R = dict(video=os.path.basename(a.video), start=a.start, fps=fps, dark=a.dark, words=D); json.dump(R, open(a.out + ".json", "w")); draw([R], a.out + ".png"); print(f"{a.out}.png and {a.out}.json")


def type_(z):
    for f in ("/System/Library/Fonts/Helvetica.ttc", "DejaVuSans.ttf", "arial.ttf"):
        try: return ImageFont.truetype(f, z)
        except OSError: pass
    return ImageFont.load_default()


def draw(R, path):
    cw, rh = 760, 380; im = Image.new("RGB", (max(1200, 60 + cw * len(R)), 130 + 3 * rh), (18, 18, 20)); d = ImageDraw.Draw(im); f, s = type_(28), type_(22); x = 60; names = list(dict.fromkeys(n for r in R for n in r["words"]))
    for i, n in enumerate(names): q = COL[i % len(COL)]; d.rectangle((x, 34, x + 24, 58), fill=q); d.text((x + 34, 30), n, font=f, fill=q); x += 60 + int(d.textlength(n, font=f))
    every = [q for r in R for L in r["words"].values() for q in L if q]
    for row, (title, un) in enumerate((("up and down, px below its place", 1), ("sideways, px from its place", 0), ("brightness of the letters", 2))):
        lo, hi = (0, 255) if un == 2 else (min(-4, min(q[un] for q in every)), max(30, max(q[un] for q in every))); lo -= (hi - lo) * .04; hi += (hi - lo) * .06
        for col, r in enumerate(R):
            x0, y0 = 60 + col * cw + 60, 130 + row * rh; x1, y1 = x0 + cw - 110, y0 + rh - 110; d.rectangle((x0, y0, x1, y1), fill=(28, 28, 31)); d.text((x0, y0 - 38), (r["video"] + ":  " if row == 0 else "") + title, font=f, fill=(220, 220, 220))
            n = max(len(L) for L in r["words"].values()); px = lambda i: x0 + i / max(1, n - 1) * (x1 - x0); py = lambda v: y1 - (v - lo) / (hi - lo) * (y1 - y0)
            for g in (0, round(hi * .45), round(hi * .9)): d.line((x0, py(g), x1, py(g)), fill=(62, 62, 68)); d.text((x0 - 54, py(g) - 12), str(g), font=s, fill=(140, 140, 146))
            for i in range(0, n, max(1, n // 5)): d.text((px(i) - 18, y1 + 6), f"{r['start'] + i / r['fps']:.2f}", font=s, fill=(140, 140, 146))
            for name, L in r["words"].items():
                q = COL[names.index(name) % len(COL)]; P = [(px(i), py(255 - v[2] if un == 2 and r.get("dark") else v[un])) for i, v in enumerate(L) if v]
                if un == 2 and P: d.line([(P[0][0], y1), P[0]], fill=q, width=2)
                if len(P) > 1: d.line(P, fill=q, width=4)
                for a, b in P: d.ellipse((a - 4, b - 4, a + 4, b + 4), fill=q)
    im.save(path)


def compare(a):
    R = [json.load(open(p)) for p in a.files]; draw(R, a.out); print(a.out)
    for r in R:
        print(r["video"])
        for n, L in r["words"].items(): print(f"  {n}: {tell(L, r['fps'])}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("track"); p.set_defaults(fn=track); p.add_argument("video"); p.add_argument("--from", dest="start", type=float, required=True); p.add_argument("--to", dest="end", type=float, required=True); p.add_argument("--rest", type=float)
    p.add_argument("--word", action="append", required=True); p.add_argument("--dark", action="store_true"); p.add_argument("--reach", type=int, default=220); p.add_argument("--out", required=True)
    p = sp.add_parser("compare"); p.set_defaults(fn=compare); p.add_argument("files", nargs="+"); p.add_argument("--out", required=True)
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__": main()
