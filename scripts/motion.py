#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["numpy", "pillow", "opencv-python-headless"]
# ///
"""Take the movement in a video apart, layer by layer, and draw the speed graph of each one.

  motion.py layers <video|study> --from 3.0 --to 4.6 --out <folder>     every layer in this moment: its path, its speed graph, its ease
           [--element "title=20%,40%,60%,10%@3.5"]                      follow one thing you name: box x,y,w,h at a second when it's sharp (repeat for more)
           [--slow 6]                                                   also a slowed-down film with the layers coloured and the graph running
  motion.py film   <video|study> --out <folder>                         the same for every shot, plus a check for anything that isn't smooth
  motion.py compare <reference> <ours> --out <folder>                   ours next to the original: what differs, and what to change
           [--plan my-film | --map 0-2=0-2.4,2-5=2.4-6]                 which part of theirs belongs to which part of ours

How it works: hundreds of small details are followed through every single frame. Details that move together are one layer. For each layer
that gives position, size and turn in every frame, and from those the speed graph. Times are seconds from the start of the video.
It needs detail to hold on to: a plain colour, a very blurred thing or a fade has none, and it says how much it couldn't follow.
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
from fetch import need_ffmpeg

LONG = 640                                                                   # working size: the longer side in pixels
COL = ["#ffcc00", "#00d0ff", "#ff5a4f", "#7ee081", "#c792ff", "#ff9f43", "#4f8cff", "#ff7ac6", "#b8e986", "#e0c3a0"]
OURS = {"linear": "linear", "power1 (quad) in": "ease_in", "power2 (cubic) in": "ease_in", "power3 (quart) in": "ease_in", "expo in": "ease_in", "power1 (quad) out": "ease_out", "power2 (cubic) out": "ease_out", "power3 (quart) out": "snap", "expo out": "snap",
        "power1 (quad) in-out": "glide", "power2 (cubic) in-out": "smooth", "power3 (quart) in-out": "smooth", "expo in-out": "late", "back out (overshoots)": "settle"}
GSAP = {"linear": "none", "power1 (quad)": "power1", "power2 (cubic)": "power2", "power3 (quart)": "power3", "expo": "expo", "back": "back"}


def source(p):
    "a video, or a study / film folder that has one"
    if os.path.isdir(p):
        for c in ("data.json",):
            if os.path.exists(os.path.join(p, c)): return json.load(open(os.path.join(p, c)))["source"]
        mine = [q for q in (os.path.join(p, "out", x) for x in ("film.mp4", "draft.mp4")) if os.path.exists(q)]
        if mine: return max(mine, key=os.path.getmtime)                       # the one drawn last
        if os.path.exists(os.path.join(p, "source/ref.mp4")): return os.path.join(p, "source/ref.mp4")
        sys.exit(f"no video found in {p}")
    if not os.path.exists(p): sys.exit(f"no file {p}. For a link, first: fetch.py <link> --out <folder>")
    return p


def video(path, crop=None):
    "what's in the file; with a crop (x,y,w,h in % of the frame) everything after this only sees that part"
    m = B.probe(path)
    if crop:
        try: v = [float(q.strip("% ")) / (100 if "%" in q else (m["width"], m["height"])[i % 2]) for i, q in enumerate(crop.split(","))]; x, y, w, h = v; assert 0 <= x < 1 and 0 <= y < 1 and w > .02 and h > .02 and x + w < 1.01 and y + h < 1.01
        except (ValueError, AssertionError): sys.exit("write the crop as x,y,width,height, for example 0%,0%,100%,45%")
        W, H = B.even(m["width"] * min(w, 1 - x)), B.even(m["height"] * min(h, 1 - y)); m.update(pre=f"crop={W}:{H}:{int(m['width'] * x)}:{int(m['height'] * y)},", width=W, height=H)
    return m


def read(path, m, a, b, long=LONG):
    k = min(1.0, long / max(m["width"], m["height"])); w, h = B.even(m["width"] * k), B.even(m["height"] * k); f0 = max(0, round(a * m["fps"]))
    F = [f for _, _, f in B.frames(path, m, w, h, f0 / m["fps"], b, m.get("pre", ""))]
    if len(F) < 4: sys.exit(f"fewer than 4 frames between {a} and {b} s")
    return np.stack(F), f0 / m["fps"]


# ------------------------------------------------------------------ follow the details

def follow(G):
    "points through every frame: P[track, frame] = x, y (nan where it isn't seen). Checked forwards and backwards"
    n, (h, w) = len(G), G[0].shape; lk = dict(winSize=(17, 17), maxLevel=4, criteria=(3, 25, .01)); dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); born, path = [], []; live = []

    def seed(g, taken, many):
        mask = np.full(g.shape, 255, np.uint8)
        for x, y in taken: cv2.circle(mask, (int(x), int(y)), 6, 0, -1)
        q = cv2.goodFeaturesToTrack(g, many, .004, 6, mask=mask, blockSize=5); return [] if q is None else q[:, 0]
    for x, y in seed(G[0], [], 900): live.append(len(path)); born.append(0); path.append([(x, y)])
    for i in range(n - 1):
        a, b = G[i], G[i + 1]
        if live:
            p = np.float32([path[t][-1] for t in live]).reshape(-1, 1, 2)
            if np.abs(a.astype(np.int16) - b).max() < 4: q, good = p, np.ones(len(live), bool)                       # the same picture held
            else:
                f = dis.calc(a, b, None); r = dis.calc(b, a, None); ix = np.clip(np.round(p[:, 0]).astype(int), 0, (w - 1, h - 1)); g0 = p + f[ix[:, 1], ix[:, 0]][:, None]
                q, s1, _ = cv2.calcOpticalFlowPyrLK(a, b, p, g0.copy(), flags=cv2.OPTFLOW_USE_INITIAL_FLOW, **lk); jx = np.clip(np.nan_to_num(np.round(q[:, 0])).astype(int), 0, (w - 1, h - 1))
                back, s2, _ = cv2.calcOpticalFlowPyrLK(b, a, q, (q + r[jx[:, 1], jx[:, 0]][:, None]).copy(), flags=cv2.OPTFLOW_USE_INITIAL_FLOW, **lk)
                d = np.hypot(*(back - p)[:, 0].T); go = np.hypot(*(q - p)[:, 0].T); good = (s1[:, 0] == 1) & (s2[:, 0] == 1) & (d < .7 + .03 * go) & (q[:, 0, 0] > 1) & (q[:, 0, 1] > 1) & (q[:, 0, 0] < w - 2) & (q[:, 0, 1] < h - 2)
            for t, v, ok in zip(live, q[:, 0], good):
                if ok: path[t].append((float(v[0]), float(v[1])))
            live = [t for t, ok in zip(live, good) if ok]
        if i < n - 3:
            now = [path[t][-1] for t in live]
            for x, y in seed(b, now, max(0, 900 - len(live)) or 1): live.append(len(path)); born.append(i + 1); path.append([(x, y)])
    keep = [k for k in range(len(path)) if len(path[k]) >= min(5, n)]; P = np.full((len(keep), n, 2), np.nan, np.float32)
    for r, k in enumerate(keep): P[r, born[k]:born[k] + len(path[k])] = path[k]
    return P


# ------------------------------------------------------------------ which details move together

def sim(p, q, w=None):
    "best shift + size + turn from p to q, as complex numbers: q = a * p + b"
    w = np.ones(len(p)) if w is None else w; s = w.sum(); pm, qm = (w * p).sum() / s, (w * q).sum() / s; d = p - pm; return_a = (w * np.conj(d) * (q - qm)).sum() / max((w * np.abs(d) ** 2).sum(), 1e-9)
    return return_a, qm - return_a * pm


def robust(p, q, rounds=5):
    w = np.ones(len(p))
    for _ in range(rounds): a, b = sim(p, q, w); e = np.abs(a * p + b - q); w = 1 / (1 + (e / max(.4, 1.5 * np.median(e))) ** 4)
    return a, b


def pose(Z, ids, start=None):
    "one layer's movement: its details get fixed places on the layer, and every frame says where the layer is. -> A, B per frame (nan = not seen), places"
    n = Z.shape[1]; alive = ~np.isnan(Z[ids].real); f0 = int(alive.sum(0).argmax()) if start is None else start; can = np.full(len(ids), np.nan + 0j); can[alive[:, f0]] = Z[ids[alive[:, f0]], f0]; A = np.full(n, np.nan + 0j); O = A.copy(); A[f0], O[f0] = 1, 0
    for order in (range(f0 + 1, n), range(f0 - 1, -1, -1)):
        for j in order:
            k = alive[:, j] & ~np.isnan(can.real)
            if k.sum() < 4: break
            A[j], O[j] = robust(can[k], Z[ids[k], j]); new = alive[:, j] & np.isnan(can.real)
            if new.any() and abs(A[j]) > 1e-3: can[new] = (Z[ids[new], j] - O[j]) / A[j]
    return A, O, can


def misfit(Z, A, O, ids):
    "how badly each detail follows this layer: its place on the layer from its own average, then the 85th percentile of the error over its life"
    a, o = A[None], O[None]
    with np_quiet():
        c = (Z[ids] - o) / a; can = np.nanmedian(c.real, 1) + 1j * np.nanmedian(c.imag, 1); e = np.abs(a * can[:, None] + o - Z[ids]); speed = np.abs(np.diff(Z[ids], axis=1, prepend=Z[ids][:, :1])); e = np.maximum(0, e - .05 * np.nan_to_num(speed)); both = (~np.isnan(e)).sum(1); own = (~np.isnan(Z[ids].real)).sum(1); r = np.nanpercentile(np.where(both[:, None] > 0, e, 0), 85, axis=1)
    return np.where(both >= np.maximum(4, .6 * own), r, 99), can


class np_quiet:
    def __enter__(self):
        import warnings; self.w = warnings.catch_warnings(); self.w.__enter__(); warnings.simplefilter("ignore")
    def __exit__(self, *a): self.w.__exit__(*a)


def pieces(q, w):
    "which of these points form one thing: no gap wider than about 4 % of the picture. q: complex positions -> a number for each"
    q = np.stack([q.real, q.imag], 1)
    if not np.isfinite(q).any(): return np.zeros(len(q), int)
    q = np.where(np.isfinite(q), q, np.nanmedian(np.where(np.isfinite(q), q, np.nan), 0)); q = (q - q.min(0)).astype(int) + 40; size = q.max(0) + 41
    if size.max() > 6000: return np.zeros(len(q), int)
    M = np.zeros(size[::-1], np.uint8); [cv2.circle(M, (int(x), int(y)), max(9, int(.022 * w)), 255, -1) for x, y in q]; return cv2.connectedComponents(M)[1][q[:, 1], q[:, 0]]


def fills(q, w, h):
    "how much of the picture these points are spread over, in 8 x 6 fields"
    x, y = np.floor(q.real / w * 8), np.floor(q.imag / h * 6); k = (x >= 0) & (x < 8) & (y >= 0) & (y < 6); return len(set(zip(x[k], y[k]))) / 48


def groups(P, w, h, most=14):
    "sort the followed details into layers, the biggest first"
    Z = P[..., 0].astype(np.complex128) + 1j * P[..., 1]; T, n = Z.shape; step = max(1, min(4, n // 6)); W = list(range(0, n - step, max(1, step // 2))); left = np.ones(T, bool); out = []; cv2.setRNGSeed(7); rng = np.random.default_rng(7)
    while left.sum() >= 6 and len(out) < most:
        ids = np.where(left)[0]; L = np.full((len(ids), len(W)), -1)
        for c, i in enumerate(W):
            ok = np.where(~np.isnan(Z[ids, i].real) & ~np.isnan(Z[ids, i + step].real))[0]
            for lab in range(5):
                if len(ok) < 6: break
                p, q = P[ids[ok], i], P[ids[ok], i + step]; M, inl = cv2.estimateAffinePartial2D(p, q, method=cv2.RANSAC, ransacReprojThreshold=1.0 + .02 * float(np.median(np.hypot(*(q - p).T))), maxIters=600, confidence=.99)
                if M is None or inl.sum() < 6: break
                L[ok[inl[:, 0] == 1], c] = lab; ok = ok[inl[:, 0] == 0]
        seen = (L >= 0).sum(1); best = None
        if not seen.any(): break
        for s in rng.choice(len(ids), min(24, int((seen > 0).sum())), False, p=seen / seen.sum()):          # try some details as the start of a layer, keep the one with most company
            both = (L >= 0) & (L[s] >= 0); m = both.sum(1); same = ((L == L[s]) & both).sum(1); k = (m >= min(2, max(1, seen[s] // 2))) & (same >= .9 * m)
            if best is None or k.sum() > best.sum(): best = k
        core = ids[best]; al = ~np.isnan(Z[core].real); f = int(al.sum(0).argmax()); core = core[al[:, f]] if al[:, f].sum() >= 6 else core
        if fills(Z[core, f][~np.isnan(Z[core, f].real)], w, h) < .5:         # not a whole picture: take one thing at a time, even if others stand just as still
            lab = pieces(Z[core, f], w); core = core[lab == np.bincount(lab).argmax()]; near = Z[core, f]; reachx, reachy = .06 * w, .06 * w; one = (near.real.min() - reachx, near.real.max() + reachx, near.imag.min() - reachy, near.imag.max() + reachy)
        else: one = None
        if len(core) < 6: break
        for _ in range(3):
            A, O, _c = pose(Z, core, f if (~np.isnan(Z[core, f].real)).sum() >= 4 else None); e, can = misfit(Z, A, O, ids); inside = True if one is None else (can.real > one[0]) & (can.real < one[1]) & (can.imag > one[2]) & (can.imag < one[3]); new = ids[(e < 1.3) & inside]
            if len(new) < 8: break
            if len(new) == len(core) and (new == core).all(): break
            core = new
        if len(new) < 8: left[core] = False; continue
        A, O, _c = pose(Z, core); e, can = misfit(Z, A, O, core); out.append(dict(ids=core, A=A, O=O, can=can)); left[core] = False
    return Z, out


def tidy(Z, L, w, h):
    """Things that only rest together aren't one thing: split a layer where there is a wide gap in it. Put pieces of one thing back together. Drop the strays that sit
    on the edge between two layers and follow neither."""
    out = []
    for g in L:
        if g.get("camera"): out.append(g); continue
        lab = pieces(g["can"], w)
        for v in np.unique(lab):
            ids = g["ids"][lab == v]
            if len(ids) >= 10: A, O, _c = pose(Z, ids); _, can = misfit(Z, A, O, ids); out.append(dict(ids=ids, A=A, O=O, can=can))
    box = lambda g, i: (lambda q: (np.percentile(q.real, 3), np.percentile(q.imag, 3), np.percentile(q.real, 97), np.percentile(q.imag, 97)))(g["A"][i] * g["can"] + g["O"][i])

    def share(a, b):                                                         # how much of the smaller one lies on the other, where both are seen
        k = np.where(~np.isnan(a["A"].real) & ~np.isnan(b["A"].real))[0]
        if not len(k): return 0
        p, q = box(a, k[len(k) // 2]), box(b, k[len(k) // 2]); i = max(0, min(p[2], q[2]) - max(p[0], q[0])) * max(0, min(p[3], q[3]) - max(p[1], q[1])); return i / max(1, min((p[2] - p[0]) * (p[3] - p[1]), (q[2] - q[0]) * (q[3] - q[1])))
    out.sort(key=lambda g: -len(g["ids"])); i = 0
    while i < len(out):
        j = i + 1
        while j < len(out):
            if out[i].get("camera"): j += 1; continue
            k = np.where(~np.isnan(out[i]["A"].real) & ~np.isnan(out[j]["A"].real))[0]
            if len(k) > 4 and (np.abs(np.diff(out[j]["O"][k] + out[j]["A"][k] * np.median(out[j]["can"]))) > .8).sum() >= 3 and np.median(misfit(Z, out[i]["A"], out[i]["O"], out[j]["ids"])[0]) < 1.1:        # they really travel together: words of one line, a page under one camera
                ids = np.r_[out[i]["ids"], out[j]["ids"]]; A, O, _c = pose(Z, ids); _, can = misfit(Z, A, O, ids); out[i] = dict(ids=ids, A=A, O=O, can=can); del out[j]
            elif share(out[i], out[j]) > .5:
                e, _ = misfit(Z, out[i]["A"], out[i]["O"], out[j]["ids"])
                if np.median(e) < 1.6: ids = np.r_[out[i]["ids"], out[j]["ids"]]; A, O, _c = pose(Z, ids); _, can = misfit(Z, A, O, ids); out[i] = dict(ids=ids, A=A, O=O, can=can)
                elif len(out[j]["ids"]) > .4 * len(out[i]["ids"]): j += 1; continue
                del out[j]
            else: j += 1
        i += 1
    return out


def element(P, Z, box, k0, w, h):
    "the layer that lives in a box somebody drew"
    x, y, bw, bh = box; q = P[:, k0]; ids = np.where((q[:, 0] >= x) & (q[:, 0] <= x + bw) & (q[:, 1] >= y) & (q[:, 1] <= y + bh))[0]
    if len(ids) < 4: return None
    for _ in range(4):
        A, O, _c = pose(Z, ids, k0); e, can = misfit(Z, A, O, np.arange(len(Z))); near = (can.real > x - .1 * bw) & (can.real < x + 1.1 * bw) & (can.imag > y - .1 * bh) & (can.imag < y + 1.1 * bh); new = np.where((e < 1.8) & near)[0]
        if len(new) < 4 or (len(new) == len(ids) and (new == ids).all()): break
        ids = new
    A, O, _c = pose(Z, ids, k0); _, can = misfit(Z, A, O, ids); return dict(ids=ids, A=A, O=O, can=can)


def cutout(G, g, w, h, near=None):
    "the layer's own picture, from its sharpest frame (near one end, if asked). -> frame, picture, middle and half size on the layer"
    A, O, can = g["A"], g["O"], g["can"]; on = np.where(~np.isnan(A.real))[0]; x = np.percentile(can.real, (3, 97)); y = np.percentile(can.imag, (3, 97)); c = complex(x.mean(), y.mean()); half = np.array([np.ptp(x), np.ptp(y)]) / 2 + 5; best = None
    if len(on) < 5 or 2 * half[0] > .75 * w or 2 * half[1] > .75 * h or min(half) < 7: return None
    K = on if near is None else on[:12] if near < 0 else on[-12:]
    for k in K:
        p = A[k] * c + O[k]; q = half * abs(A[k]); x0, y0, x1, y1 = [int(round(v)) for v in (p.real - q[0], p.imag - q[1], p.real + q[0], p.imag + q[1])]
        if x0 < 0 or y0 < 0 or x1 > w or y1 > h or min(x1 - x0, y1 - y0) < 8: continue
        T = G[k][y0:y1, x0:x1]; e = float(cv2.Laplacian(T, cv2.CV_32F).var())
        if best is None or e > 1.05 * best[0]: best = (e, k, T.astype(np.float32))
    return None if best is None or best[2].std() < 8 else (best[1], best[2], c, half)


def smear(Q, v):
    n = int(abs(v)) | 1
    if n < 3: return Q
    m = np.zeros((n, n), np.float32); q = n // 2; u = v / abs(v) * q; cv2.line(m, (int(round(q - u.real)), int(round(q - u.imag))), (int(round(q + u.real)), int(round(q + u.imag))), 1); return cv2.filter2D(Q, -1, m / m.sum(), borderType=cv2.BORDER_REPLICATE)


def spot(F, T, size, v, mid, radius, pad, sizes):
    "where is this picture in frame F (already padded)? -> score, middle, size"
    best = (-1, mid, size); yy = xx = None
    for sc in sizes:
        Q0 = cv2.resize(T, None, fx=size * sc, fy=size * sc, interpolation=cv2.INTER_AREA if size * sc < 1 else cv2.INTER_LINEAR)
        if min(Q0.shape) < 7 or Q0.shape[0] >= F.shape[0] or Q0.shape[1] >= F.shape[1]: continue
        for gain in ((.3, .55, .95) if abs(v) > 3 else (0,)):                 # how long the smear is depends on the shutter, so try
            Q = smear(Q0, v * gain); hq = np.array(Q.shape[::-1]) / 2; X = [int(np.clip(z, 0, None)) for z in (mid.real + pad - radius - hq[0], mid.imag + pad - radius - hq[1], mid.real + pad + radius + hq[0] + 1, mid.imag + pad + radius + hq[1] + 1)]; W = F[X[1]:X[3], X[0]:X[2]]
            if W.shape[0] <= Q.shape[0] or W.shape[1] <= Q.shape[1]: continue
            M = cv2.matchTemplate(W, Q, cv2.TM_CCOEFF_NORMED); my, mx = np.unravel_index(M.argmax(), M.shape); top = float(M[my, mx]); fx = fy = 0.0
            if 0 < mx < M.shape[1] - 1 and 0 < my < M.shape[0] - 1:
                l, r_, u, d = M[my, mx - 1], M[my, mx + 1], M[my - 1, mx], M[my + 1, mx]; fx = float(np.clip((l - r_) / (2 * (l + r_ - 2 * top) - 1e-9), -.5, .5)); fy = float(np.clip((u - d) / (2 * (u + d - 2 * top) - 1e-9), -.5, .5))
            if top > best[0] + .004: best = (top, complex(X[0] + mx + fx + hq[0] - pad, X[1] + my + fy + hq[1] - pad), size * sc)
    return best


def padded(G, i, pad): return cv2.copyMakeBorder(G[i], pad, pad, pad, pad, cv2.BORDER_REPLICATE).astype(np.float32)


def reach(G, g, w, h):
    """A thing that rushes is too blurred for its details to be found. So take its picture from when it was sharp, smear it the way it's moving, and look for that
    in the next frame out, and the next. Stops as soon as the match is weak."""
    A, O = g["A"], g["O"]; n = len(A); on = np.where(~np.isnan(A.real))[0]
    for way in (-1, 1):
        edge = on[0] if way < 0 else on[-1]; cu = cutout(G, g, w, h, way)
        if cu is None or not 0 <= edge + way < n: continue
        k, T, c, half = cu; at = lambda i: A[i] * c + O[i]; back = edge - 2 * way
        if not 0 <= back < n or np.isnan(A[back].real): continue
        v = (at(edge) - at(back)) / 2; rate = (abs(A[edge]) / max(abs(A[back]), 1e-6)) ** .5; turn = np.angle(A[edge]); i = edge + way; prev = at(edge); size = abs(A[edge]) / abs(A[k]); pad = int(max(half) * 2)
        if abs(v) < .8 and abs(rate - 1) < .006: continue
        while 0 <= i < n:
            grow = abs(rate - 1) > .004; sizes = [rate * z for z in ((.9, .95, 1, 1.05, 1.1) if grow else (.97, 1, 1.03))]; f = spot(padded(G, i, pad), T, size, v, prev + v * 1.2, 12 + 1.5 * abs(v), pad, sizes)
            if f[0] < .7: break
            step = f[1] - prev; rate = f[2] / size
            if abs(step) > 3 * abs(v) + 9: break
            size = f[2]; A[i] = abs(A[k]) * size * np.exp(1j * turn); O[i] = f[1] - A[i] * c; prev = f[1]; v = step if abs(step) > .3 else v * .5; i += way


def stitch(G, L, w, h):
    "one thing that got lost while it rushed is two layers now, before and after. If the picture is the same, join them; the frames between are marked as not seen"
    life = lambda g: np.where(~np.isnan(g["A"].real))[0]; done = False
    while not done:
        done = True
        for a in L:
            for b in L:
                if a is b or a.get("camera") or b.get("camera"): continue
                la, lb = life(a), life(b)
                if not (la[0] < lb[0] and la[-1] < lb[-1] and -10 <= lb[0] - la[-1] <= 14): continue
                ca, cb = cutout(G, a, w, h), cutout(G, b, w, h)
                if ca is None or cb is None: continue
                (ka, T, c, ha), (kb, _, d, hb) = ca, cb; ratio = float(np.sqrt(np.prod(hb) / np.prod(ha))) * abs(b["A"][kb]) / abs(a["A"][ka]); mid = b["A"][kb] * d + b["O"][kb]
                if not .25 < ratio < 4: continue
                pad = int(max(ha) * 2); f = spot(padded(G, kb, pad), T, ratio, 0j, mid, 10 + .5 * max(hb) * abs(b["A"][kb]), pad, np.geomspace(.75, 1.33, 15)); f = spot(padded(G, kb, pad), T, f[2], 0j, f[1], 6, pad, np.linspace(.98, 1.02, 9)) if f[0] > .6 else f
                if f[0] < .8: continue
                Pa = a["A"][ka] * f[2]; Po = f[1] - Pa * c; Ra = Pa / b["A"][kb]; Ro = (Po - b["O"][kb]) / b["A"][kb]            # b's places, written in a's
                for i in lb:
                    if np.isnan(a["A"][i].real) or i > la[-1] - 2: a["A"][i], a["O"][i] = b["A"][i] * Ra, b["A"][i] * Ro + b["O"][i]
                gap = [i for i in range(la[0], lb[-1] + 1) if np.isnan(a["A"][i].real)]; ok = [i for i in range(la[0], lb[-1] + 1) if i not in gap]
                for z in ("A", "O"):
                    if gap: a[z][gap] = np.interp(gap, ok, a[z][ok].real) + 1j * np.interp(gap, ok, a[z][ok].imag)
                a["gap"] = sorted(set(a.get("gap", []) + gap)); a["ids"] = np.r_[a["ids"], b["ids"]]; a["can"] = np.r_[a["can"], (b["can"] - Ro) / Ra]; a["name"] = a.get("name") or b.get("name")
                if not a["name"]: del a["name"]
                L[:] = [q for q in L if q is not b]; done = False; break
            if not done: break
    return L


# ------------------------------------------------------------------ from positions to a speed graph

def soften(v, s):
    if s <= 0: return v
    r = int(3 * s + 1); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum(); p = np.r_[2 * v[0] - v[r:0:-1], v, 2 * v[-1] - v[-2:-r - 2:-1]] if len(v) > r + 1 else np.pad(v, r, mode="edge"); return np.convolve(p, k, "valid")


def moves(t, v, fps, least, fine):
    "the separate moves in one curve: from rest (or a cut) to rest. least = how much counts as a move, fine = speed that counts as standing still"
    sp = np.abs(np.gradient(soften(v, .6), 1 / fps)); top = sp.max(); on = sp > max(fine, .025 * top); out = []; i = 0
    while i < len(v):
        if on[i]:
            j = i
            while j + 1 < len(v) and (on[j + 1] or on[j + 1:j + 4].any()): j += 1
            if j - i >= 2 and np.ptp(v[i:j + 1]) > least: out.append((max(0, i - 1), min(len(v) - 1, j + 1)))
            i = j + 1
        else: i += 1
    return out


def fit_ease(t, v, before, after):
    """Which named ease is this? Searches the curve, its real start and its real length together, and lets the size of the move be whatever fits: a soft
    landing looks finished long before its last keyframe. before / after: may the move have begun before we saw it, or go on after?"""
    L = t[-1] - t[0]; o = v.mean(); y = v - o; span = np.ptp(v); E = B.eases(); limit = 4 if before or after else 1.35

    def search(fn, S, D):
        s, d = (q.ravel() for q in np.meshgrid(S, D)); k = (d > .1 * L) & (s + d > t[0] + .5 * L) & (s + d > t[-1] - .25 * L) & (after | (s + d < t[-1] + 1.3 * L)); s, d = s[k], d[k]
        if not len(s): return (9e9, 0, 1, 0)
        X = fn(np.clip((t[None] - s[:, None]) / d[:, None], 0, 1)); X0 = X - X.mean(1, keepdims=True); amp = (X0 @ y) / np.maximum((X0 ** 2).sum(1), 1e-9); e = np.sqrt(((amp[:, None] * X0 - y[None]) ** 2).mean(1)) / span + .02 * np.maximum(0, np.abs(amp) / span - limit); i = int(e.argmin()); return float(e[i]), float(s[i]), float(d[i]), float(amp[i])
    S, D = np.arange(-(1.2 if before else .4) * L, .16 * L, L / 24) + t[0], np.arange(.6, 2.9, .08) * L; R = sorted((search(fn, S, D), nme) for nme, fn in E.items())[:7]; out = []
    for q, nme in R:
        for w in (.07, .02, .006): q = min(q, search(E[nme], q[1] + np.linspace(-w, w, 13) * L, q[2] + np.linspace(-1.6 * w, 1.6 * w, 13) * L))
        out.append((q[0], nme, *q[1:]))
    return min(out)


def shape(t, v, fps, a, b, n, gap=()):
    "one move in words and numbers"
    z = soften(v[a:b + 1], .8); g = np.abs(z - z[0]) / max(abs(z[-1] - z[0]), .5 * np.ptp(z), 1e-9); k0, k1 = int(np.argmax(g > .012)), len(g) - 1 - int(np.argmax(np.abs(g[::-1] - g[-1]) > .012))
    if k1 - k0 >= 3: a, b = (a if a == 0 and k0 < 2 else a + max(0, k0 - 1)), (b if b == n - 1 and len(g) - 1 - k1 < 2 else a + min(len(g) - 1, k1 + 1))
    x, y = t[a:b + 1], v[a:b + 1]; d = np.abs(np.diff(y)); steps = len(d) > 8 and np.mean(d < .1 * d.max()) > .4; sm = 2.0 if steps else max(.5, len(y) / 45); s = np.gradient(soften(y, sm), 1 / fps); S = np.abs(s); pk = S.max(); L = x[-1] - x[0]; at = (x[int(S.argmax())] - x[0]) / L; s0, s1 = S[:2].mean() / pk, S[-2:].mean() / pk
    cutin, cutout = a == 0 and s0 > .15, b == n - 1 and s1 > .15; q = len(S) // 5; flat = S[q:len(S) - q]; steady = len(flat) > 2 and flat.min() > .75 * pk
    kind = "steady speed" if steady else "speed ramp (slow, fast, slow, never stops)" if cutin and cutout and .15 < at < .85 and max(s0, s1) < .6 else "already moving, slows down" if cutin and s1 < .5 else "speeds up into the cut" if cutout and s0 < .5 else "moving all through" if cutin and cutout else "ease in-out" if .27 <= at <= .73 else "ease out (fast, then lands softly)" if at < .27 else "ease in (gathers speed)"
    r = dict(start=round(float(x[0]), 3), end=round(float(x[-1]), 3), seconds=round(float(L), 3), by=round(float(y[-1] - y[0]), 4), kind=kind, peak_at=round(float(at), 2), peak_speed=round(float(pk), 4), speed_at_start=round(float(s0), 2), speed_at_end=round(float(s1), 2))
    if len(x) >= 6 and not steady:
        see = np.array([i not in gap for i in range(a, b + 1)]); e, nme, st, du, amp = fit_ease(x[see], y[see], cutin, cutout) if see.sum() > 5 else (1, "linear", 0, 0, 0)
        if e < .03 and nme != "linear": nm = nme.replace(" (overshoots)", ""); base, way = nm.rsplit(" ", 1); r.update(ease=nme, kit=OURS[nme], gsap=GSAP.get(base, base) + {"in": ".in", "out": ".out", "in-out": ".inOut"}[way], real_start=round(st, 3), full_seconds=round(du, 2), error=round(e, 3), **({"guess": "only part of the move was seen"} if cutin or cutout or abs(amp) > 1.5 * abs(y[-1] - y[0]) else {}))
    return r


def rough(t, v, fps, still, noise):
    "what people feel as 'not smooth', with the moment. v: a position in frame widths (or log size). noise: what the measuring itself wobbles"
    out = []; d = np.diff(v) * fps; pk = np.abs(d).max()
    if pk < 12 * noise * fps / 10 or pk * (t[-1] - t[0]) < .01: return out
    held = [i for i in range(1, len(d) - 1) if abs(d[i]) < .08 * pk and min(abs(d[i - 1]), abs(d[i + 1])) > .3 * pk and d[i - 1] * d[i + 1] > 0]          # at the top of a bounce the speed is zero for a moment too: that's fine
    if len(held) >= 3 or (len(d) > 8 and (st := [i for i in range(1, len(d) - 1) if abs(d[i]) < .08 * pk and np.abs(d[max(0, i - 4):i]).max() > .5 * pk and np.abs(d[i + 1:i + 5]).max() > .5 * pk and max(d[max(0, i - 4):i], key=abs) * max(d[i + 1:i + 5], key=abs) > 0]) and len(st) >= 6 and (held := st)): out.append((float(t[held[0]]), "stutter", f"{len(held)} frames stand still in the middle of the move (repeated frames: wrong frame rate, or drawn on twos)"))
    s = soften(d, 1.0); r = d - soften(d, 2.0); inner = slice(3, -3)
    if len(d) > 14 and not held:
        q = np.abs(r[inner]); flips = np.mean(np.sign(r[inner][1:]) != np.sign(r[inner][:-1])); w = float(np.sqrt((q ** 2).mean())) / pk
        if w > .07 and flips > .6 and w * pk / fps > 3 * noise: out.append((float(t[3 + int(q.argmax())]), "shaky", f"the speed trembles by {w:.0%} of its top speed"))
    a = np.abs(s); i = 2
    while i < len(a) - 2:                                                    # moves, all but stops, moves on the same way
        if a[i] == a[max(0, i - 3):i + 4].min() and a[i] < .12 * pk:
            l, m = int(.45 * fps), 0; L, R = a[max(0, i - l):i], a[i + 1:i + 1 + l]
            if len(L) and len(R) and min(np.sort(L)[-3:].min() if len(L) > 5 else 0, np.sort(R)[-3:].min() if len(R) > 5 else 0) > .35 * pk and s[max(0, i - l) + int(L.argmax())] * s[i + 1 + int(R.argmax())] > 0 and (a < .12 * pk)[max(0, i - 6):i + 7].sum() < .25 * fps: out.append((float(t[i]), "stops halfway", "it nearly stops and starts again in the same direction: make it one move")); i += l
        i += 1
    for i in range(2, len(d) - 3):                                           # the speed itself jumps while it's already moving and goes on moving
        if min(abs(np.median(d[max(0, i - 3):i + 1])), abs(np.median(d[i + 1:i + 5]))) > .12 * pk and abs(np.median(d[i + 1:i + 4]) - np.median(d[max(0, i - 2):i + 1])) > .5 * pk and abs(d[i + 1] - d[i]) > .45 * pk and i not in held and i + 1 not in held: out.append((float(t[i + 1]), "kink", "the speed jumps from one frame to the next: two moves meet badly")); break
    return out


def measure(Z, g, m, w, h, t0, cam=None):
    fps = m["fps"]; ids, A, O, can = g["ids"], g["A"], g["O"], g["can"]; on = np.where(~np.isnan(A.real))[0]; i0, i1 = on[0], on[-1]; A, O = A[i0:i1 + 1], O[i0:i1 + 1]; n = len(A); t = t0 + np.arange(i0, i1 + 1) / fps
    if n < 4: return None
    c = np.median(can.real) + 1j * np.median(can.imag); c = w / 2 + 1j * h / 2 if g.get("camera") else c; pos = A * c + O; size = np.log(np.abs(A)); turn = np.unwrap(np.angle(A)) * 57.2958; r = float(np.percentile(np.abs(can - c), 80)); noise = .12 / math.sqrt(len(ids))
    xy = np.stack([pos.real, pos.imag], 1) / w; d = np.diff(xy, axis=0); main = xy[-1] - xy[0]; u, s, vt = np.linalg.svd(xy - xy.mean(0), full_matrices=False); ax = vt[0] * (np.sign(vt[0] @ main) or 1); straight = s[1] < .12 * s[0]
    path = (xy - xy[0]) @ ax if straight else np.r_[0, np.cumsum(np.hypot(*soften2(d).T))]
    C = dict(place=path, size=size - size[0], turn=turn - turn[0]); still = dict(place=(.006, .008), size=(.02, .02), turn=(1.5, 1.5)); res = {}; bad = []
    for k, v in C.items():
        lim, slow = still[k]; nz = {"place": noise / w * 3, "size": noise / max(r, 1), "turn": noise / max(r, 1) * 57}[k]; lim = max(lim, 14 * nz)
        gap = {i - i0 for i in g.get("gap", [])}; M = [shape(t, v, fps, a, b, n, gap) for a, b in moves(t, v, fps, lim, 9 * nz)] if np.ptp(steady(v)) > lim and np.abs(np.gradient(soften(v, .6), 1 / fps)).max() > slow else []
        if M: res[k] = M
        if M and np.ptp(v) > {"place": .02, "size": .04, "turn": 3}[k]: bad += [dict(at=round(a, 2), what=b, why=f"{ {'place': 'movement', 'size': 'zoom', 'turn': 'rotation'}[k]}: {why}") for a, b, why in rough(t, {'place': (xy - xy[0]) @ ax, 'size': v, 'turn': v / 57.3}[k], fps, lim, nz if k != "turn" else nz / 57)]
    hull = cv2.contourArea(cv2.convexHull(np.float32(np.stack([can.real, can.imag], 1)))) / (w * h) if len(ids) > 2 else 0; ang = math.degrees(math.atan2(main[1], main[0])); way = "" if np.hypot(*main) < .006 else ("right", "down-right", "down", "down-left", "left", "up-left", "up", "up-right")[int(round(ang / 45)) % 8]
    e = misfit(Z, g["A"], g["O"], ids)[0]; loose = float(np.median(e[e < 90])) if (e < 90).any() else 9.0                  # drawn things keep their shape (below .2 px); people and filmed things bend and turn (above .3)
    for b in bad: b["sure"] = loose < .25 or b["what"] == "stutter" or bool(g.get("name"))
    return dict(loose=round(loose, 2), seen=[round(float(t[0]), 3), round(float(t[-1]), 3)], details=int(len(ids)), covers=round(float(hull), 3), way=way, straight=bool(straight), travel=round(float(np.ptp(path)), 4), zoom=round(float(np.exp(size[-1] - size[0])), 3), turned=round(float(turn[-1] - turn[0]), 1), _xy=[round(float(pos[-1].real) / w, 3), round(float(pos[-1].imag) / h, 3)], moves=res, rough=bad, _t=t, _c=C, _pos=pos, _i=(i0, i1), _g=g)


def steady(v):
    "without spikes of one or two frames: those are the tracking slipping, not a move"
    return np.array([np.median(v[max(0, i - 2):i + 3]) for i in range(len(v))])


def soften2(d): return np.stack([soften(d[:, 0], .6), soften(d[:, 1], .6)], 1) if len(d) > 4 else d


def study(F, m, t0, named=()):
    "F: frames of ONE shot. -> layers, how much of the detail was explained"
    G = [cv2.cvtColor(f, cv2.COLOR_RGB2GRAY) for f in F]; h, w = G[0].shape; P = follow(G)
    if len(P) < 6: return [], 0.0
    Z, L = groups(P, w, h); out = []
    big = L
    for g in big:
        k = np.where(~np.isnan(g["A"].real))[0]; k = k[len(k) // 2]; g["camera"] = fills(g["A"][k] * g["can"] + g["O"][k], w, h) >= .5
    L = tidy(Z, L, w, h); cam = None
    for g in L:                                                              # one layer at most is the picture itself: the widest
        k = np.where(~np.isnan(g["A"].real))[0]; k = k[len(k) // 2]; q = g["A"][k] * g["can"] + g["O"][k]; g["camera"] = False; wide = np.ptp(np.percentile(q.real, (3, 97))) / w * np.ptp(np.percentile(q.imag, (3, 97))) / h; f = fills(q, w, h)
        if (f >= .5 or wide > .45) and (cam is None or f > cam[0]): cam = (f, g)
    if cam: cam[1]["camera"] = True
    for name, box, at in named:
        k0 = int(np.clip(round((at - t0) * m["fps"]), 0, len(F) - 1)); g = element(P, Z, [v * s for v, s in zip(box, (w, h, w, h))], k0, w, h)
        if g is None: print(f"  '{name}': nothing to hold on to in that box at {at} s. Pick a moment when it's sharp, or a bigger box"); continue
        g["name"] = name; L.append(g)
    for g in L:                                                              # details that were never seen together with their layer have no place on it
        ok = np.isfinite(g["can"]); g["ids"], g["can"] = g["ids"][ok], g["can"][ok]
    L = [g for g in L if len(g["ids"]) >= 4]
    for g in L:
        if not g.get("camera"): reach(G, g, w, h)
    for g in stitch(G, L, w, h):
        r = measure(Z, g, m, w, h, t0)
        if r is None: continue
        if not r["moves"] and not g.get("name") and not g.get("camera"): continue        # stands still: nothing to draw
        r["name"] = g.get("name") or ("whole picture" if g.get("camera") else ""); out.append(r)
    out.sort(key=lambda r: (r["name"] != "whole picture", not r["name"], -r["details"])); k = 0
    for r in out:
        if not r["name"]: k += 1; x, y = np.nanmedian(r["_pos"].real) / w, np.nanmedian(r["_pos"].imag) / h; r["name"] = f"layer {k} ({('top', 'middle', 'bottom')[min(2, int(max(0, y) * 3))]} {('left', 'centre', 'right')[min(2, int(max(0, x) * 3))]})"
    known = len({i for g in L for i in g["ids"]}); return out, known / len(P)


# ------------------------------------------------------------------ pictures and words

def paint(f, layers, i, scale=1.0):
    im = Image.fromarray(f); im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS) if scale != 1 else im; d = ImageDraw.Draw(im)
    for k, r in enumerate(layers):
        g, (i0, i1) = r["_g"], r["_i"]
        if not i0 <= i <= i1: continue
        q = (g["A"][i] * g["can"] + g["O"][i]) * scale; c = COL[k % len(COL)]
        for z in q: d.ellipse((z.real - 2, z.imag - 2, z.real + 2, z.imag + 2), fill=c)
        if r["name"] != "whole picture":
            x0, x1 = np.percentile(q.real, (2, 98)); y0, y1 = np.percentile(q.imag, (2, 98)); d.rectangle((x0 - 6, y0 - 6, x1 + 6, y1 + 6), outline=c, width=2); d.text((x0 - 4, y0 - 22), str(k + 1), fill=c, font=B.font(15))
    return im


def line(d, box, t, v, T, colour, zero=True, dots=False):
    x0, y0, x1, y1 = box; lo, hi = min(v.min(), 0 if zero else v.min()), max(v.max(), 0 if zero else v.max()); hi = hi if hi - lo > 1e-9 else lo + 1; X = x0 + (t - T[0]) / (T[1] - T[0]) * (x1 - x0); Y = y1 - (v - lo) / (hi - lo) * (y1 - y0)
    if zero: z = y1 + lo / (hi - lo) * (y1 - y0); d.line((x0, z, x1, z), fill="#4a4a50")
    d.line(list(zip(X, Y)), fill=colour, width=3, joint="curve")
    if dots:
        for a, b in zip(X, Y): d.ellipse((a - 2, b - 2, a + 2, b + 2), fill=colour)


def words(r):
    out = []
    for k, M in r["moves"].items():
        for q in M:
            how = f"{q['kind'].split(' (')[0] + ', probably ' if 'guess' in q else ''}{q['ease']}  =  kit {q['kit']}, GSAP {q['gsap']}, {q['full_seconds']:.2f} s from {q['real_start']:.2f}" if "ease" in q else q["kind"]; what = {"place": f"moves {r['way'] or 'and comes back'} {abs(q['by']) * 100:.1f}% of the width", "size": f"size x{math.exp(q['by']):.2f}", "turn": f"turns {q['by']:.0f} degrees"}[k]
            out.append(f"{q['start']:.2f}-{q['end']:.2f} s  {what}  |  {how}  |  fastest at {q['peak_at']:.0%}")
    return out or ["stands still"]


def chart(F, m, t0, L, path, title):
    "frames on top, then for every layer the value and the speed on one shared time line, so you see who starts first"
    T = (t0, t0 + (len(F) - 1) / m["fps"]); h, w = F[0].shape[:2]; cols = 4 if w > h else 6; W = 1560; tw = (W - 20) // cols; th = round(tw * h / w); RH = 150; H = 40 + th + 30 + max(1, len(L)) * RH + 30; S = Image.new("RGB", (W, H), "#151517"); d = ImageDraw.Draw(S); d.text((12, 10), title, fill="white", font=B.font(18))
    for c, i in enumerate(np.linspace(0, len(F) - 1, cols).round().astype(int)): S.paste(paint(F[i], L, i, tw / w).resize((tw - 6, th)), (10 + c * tw, 40)); d.text((14 + c * tw, 42), f"{t0 + i / m['fps']:.2f} s", fill="white", font=B.font(14))
    X0, X1 = 430, W - 20
    for k, r in enumerate(L):
        y = 40 + th + 30 + k * RH; c = COL[k % len(COL)]; d.line((10, y - 8, W - 10, y - 8), fill="#303036"); d.text((12, y), f"{k + 1}  {r['name']}", fill=c, font=B.font(16)); ln = 0
        for s in words(r)[:4]:
            for piece in s.split("  |  "):
                if ln < 7: d.text((12, y + 22 + ln * 16), piece[:62], fill="#d8d8dc" if piece[0].isdigit() else "#9a9aa2", font=B.font(12)); ln += 1
        main = max(r["moves"], key=lambda q: abs(max((z["by"] for z in r["moves"][q]), key=abs)) / {"place": .1, "size": .1, "turn": 10}[q]) if r["moves"] else None
        for a in np.arange(math.ceil(T[0] * 5) / 5, T[1], .2): px = X0 + (a - T[0]) / (T[1] - T[0]) * (X1 - X0); d.line((px, y, px, y + RH - 26), fill="#26262b"); d.text((px + 2, y + RH - 26), f"{a:.1f}", fill="#66666e", font=B.font(10))
        if main:
            t, v = r["_t"], r["_c"][main]; line(d, (X0, y + 2, X1, y + 52), t, v, T, "#6f6f78"); line(d, (X0, y + 60, X1, y + RH - 30), t, np.gradient(v, 1 / m["fps"]) * (1 if v[-1] >= v[0] else -1), T, c, dots=len(t) < 140); d.text((X0 + 4, y), {"place": "distance", "size": "size", "turn": "turn"}[main], fill="#8a8a92", font=B.font(11)); d.text((X0 + 4, y + 58), "speed", fill=c, font=B.font(11))
        for b in r["rough"]: px = X0 + (b["at"] - T[0]) / (T[1] - T[0]) * (X1 - X0); d.line((px, y + 58, px, y + RH - 28), fill="#ff3b30" if b["sure"] else "#7a5a56", width=2); d.text((px + 4, y + 70), b["what"] + ("" if b["sure"] else "?"), fill="#ff6b60" if b["sure"] else "#9a7a76", font=B.font(12))
    S.save(path, quality=90)


def slowfilm(F, m, t0, L, path, times):
    "every frame held for a while, layers coloured, and the speed graphs with a running mark"
    h, w = F[0].shape[:2]; k = 960 / max(w, h) if w >= h else 720 / h; vw, vh = B.even(w * k), B.even(h * k); gh = B.even(26 + 70 * min(5, max(1, len(L)))); T = (t0, t0 + (len(F) - 1) / m["fps"]); base = Image.new("RGB", (max(vw, 720), gh), "#151517"); d = ImageDraw.Draw(base); gw = base.width; R = [r for r in L if r["moves"]][:5]
    for j, r in enumerate(R):
        q = max(r["moves"], key=lambda z: abs(max((v["by"] for v in r["moves"][z]), key=abs)) / {"place": .1, "size": .1, "turn": 10}[z]); v = r["_c"][q]; c = COL[L.index(r) % len(COL)]; d.text((8, 8 + j * 70), f"{L.index(r) + 1} {r['name']}: speed", fill=c, font=B.font(13)); line(d, (8, 26 + j * 70, gw - 8, 70 + j * 70), r["_t"], np.abs(np.gradient(soften(v, .5))), T, c)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{gw}x{vh + gh}", "-r", "30", "-i", "-", "-c:v", "libx264", "-crf", "23", "-preset", "fast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE); hold = max(1, round(times * 30 / m["fps"]))
    for i, f in enumerate(F):
        im = Image.new("RGB", (gw, vh + gh), "black"); im.paste(paint(f, L, i, vw / w).resize((vw, vh)), ((gw - vw) // 2, 0)); im.paste(base, (0, vh)); x = 8 + i / max(1, len(F) - 1) * (gw - 16); q = ImageDraw.Draw(im); q.line((x, vh, x, vh + gh), fill="white", width=2); q.text((8, 8), f"{t0 + i / m['fps']:.3f} s   frame {i}   {times:g}x slower", fill="white", font=B.font(16)); b = im.tobytes()
        for _ in range(hold): p.stdin.write(b)
    p.stdin.close(); p.wait()


def clean(r): return {**{k: v for k, v in r.items() if k[0] != "_"}, "_xy": r["_xy"]}


def shots(path, m, a, b):
    "cut the range at its hard cuts, so no layer is followed across one"
    w, h = (192, B.even(192 * m["height"] / m["width"])) if m["width"] >= m["height"] else (B.even(192 * m["width"] / m["height"]), 192); f0 = round(a * m["fps"]); S = [f for _, _, f in B.frames(path, m, w, h, f0 / m["fps"], b, m.get("pre", ""))]
    C = B.find_cuts(np.stack(S), m["fps"])[1] if len(S) > 8 else []; E = [0] + [c for c in C] + [len(S)]; return [(f0 + x, f0 + y) for x, y in zip(E, E[1:]) if y - x >= 5], [round((f0 + c) / m["fps"], 3) for c in C], S


def layers(a):
    path = source(a.video); m = video(path, a.crop); b = min(a.b, m["duration"])
    if b - a.a > 10: sys.exit("ten seconds at most: a moment, not a film. For everything at once use: motion.py film")
    os.makedirs(a.out, exist_ok=True); N = []
    for e in a.element or []:
        try: nm, rest = e.split("=", 1); bx, at = rest.rsplit("@", 1); v = [float(q.strip("% ")) / (100 if "%" in q else (m["width"], m["height"])[i % 2]) for i, q in enumerate(bx.split(","))]; assert len(v) == 4; N.append((nm, v, float(at)))
        except (ValueError, AssertionError): sys.exit('write it like this: --element "title=20%,40%,60%,10%@3.5"  (x, y, width, height at that second)')
    R, _, _ = shots(path, m, a.a, b); allr = []
    for f0, f1 in R:
        t0 = f0 / m["fps"]; F, t0 = read(path, m, t0, f1 / m["fps"] - .5 / m["fps"]); L, known = study(F, m, t0, [e for e in N if t0 - .02 <= e[2] < f1 / m["fps"]]); nm = os.path.join(a.out, f"layers_{t0:06.2f}.jpg"); t1 = t0 + (len(F) - 1) / m["fps"]
        chart(F, m, t0, L, nm, f"{t0:.2f} to {t1:.2f} s   {len(F)} frames, every one looked at   {len(L)} layers   {known:.0%} of the detail belongs to one of them"); print(f"\n{t0:.2f}-{t1:.2f} s   {nm}")
        for k, r in enumerate(L):
            print(f"  {k + 1} {r['name']}  ({r['details']} details, seen {r['seen'][0]:.2f}-{r['seen'][1]:.2f} s)"); [print("      " + s) for s in words(r)]; [print(f"      {'NOT SMOOTH' if q['sure'] else 'maybe not smooth (it bends, so perhaps a person or filmed thing)'} at {q['at']} s: {q['what']}, {q['why']}") for q in r["rough"]]
        if known < .6: print(f"  only {known:.0%} of the detail could be followed: blur, a fade or a change of shape. Look at it with `breakdown.py zoom`, or name one thing with --element")
        if a.slow: s = nm[:-4] + "_slow.mp4"; slowfilm(F, m, t0, L, s, a.slow); print("  slowed down:", s)
        allr.append(dict(start=round(t0, 3), end=round(t1, 3), explained=round(known, 2), layers=[clean(r) for r in L]))
    json.dump(allr, open(os.path.join(a.out, f"layers_{a.a:06.2f}_{b:06.2f}.json"), "w"), indent=1); print("\nFirst look at the coloured dots in the frames: do they sit on the right things? Then read the graphs. A name like kit `snap` or GSAP `power3.out` can be used as it is.")


# ------------------------------------------------------------------ the whole film

def piece(job):
    "one shot, in a process of its own"
    path, m, a, b, out, draw = job; cv2.setNumThreads(2); F, t0 = read(path, m, a, b); fn = ""
    try: L, known = study(F, m, t0)
    except (ValueError, IndexError, np.linalg.LinAlgError) as e: print(f"  {t0:.2f} s: this shot couldn't be followed ({e}); the others go on", file=sys.stderr, flush=True); L, known = [], 0.0
    if draw and any(r["moves"] for r in L): fn = os.path.join(out, f"layers_{t0:06.2f}.jpg"); chart(F, m, t0, L, fn, f"{t0:.2f} to {t0 + (len(F) - 1) / m['fps']:.2f} s   {known:.0%} of the detail followed")
    return dict(start=round(t0, 3), end=round(t0 + len(F) / m["fps"], 3), explained=round(known, 2), sheet=os.path.basename(fn), layers=[clean(r) for r in L])


def every(path, m, a, b, out, draw):
    from concurrent.futures import ProcessPoolExecutor
    R, C, S = shots(path, m, a, b); fps = m["fps"]; J = []
    for f0, f1 in R:
        n = max(1, math.ceil((f1 - f0) / fps / 8)); E = np.linspace(f0, f1, n + 1).round().astype(int); J += [(path, m, x / fps, (y - .5) / fps, out, draw) for x, y in zip(E, E[1:]) if y - x >= 5]
    if len(J) < 2: return [piece(j) for j in J], C, S
    with ProcessPoolExecutor(2) as ex: return list(ex.map(piece, J)), C, S


def held(S, fps):
    "frames that repeat while everything around them moves: seen as a stutter even when no layer could be followed"
    g = np.stack([f.astype(np.float32).mean(2) for f in S]); d = np.abs(np.diff(g, axis=0)).mean((1, 2)); out = []; w = int(fps * .5)
    for i in range(0, len(d) - w, w):
        q = d[i:i + w]; top = np.percentile(q, 80); low = q < .06 * top; good = [j for j in np.where(low)[0] if q[max(0, j - 4):j].max(initial=0) > .5 * top and q[j + 1:j + 5].max(initial=0) > .5 * top]          # still, with real movement right before AND right after: a rest between two moves isn't that
        runs = 1 + int((np.diff(good) > 1).sum()) if good else 0
        if top > .8 and len(good) > .25 * w and runs >= 3: out.append((i / fps, len(good) / w))
    return out


def film(a):
    path = source(a.video); m = video(path, a.crop); lo, hi = a.a or 0, min(a.b or m["duration"], m["duration"]); os.makedirs(a.out, exist_ok=True); R, C, S = every(path, m, lo, hi, a.out, True); st = held(S, m["fps"]); L = [f"# Movement: {os.path.basename(path)}", "", f"{lo:.1f} to {hi:.1f} s, {m['fps']:g} frames a second, every frame followed. {len(C)} cuts.", ""]; bad = []; maybe = []; fam = {}
    for q in R:
        L.append(f"## {q['start']:.2f}–{q['end']:.2f} s" + (f"  ([graphs]({q['sheet']}))" if q["sheet"] else "")); L.append("")
        for r in q["layers"]:
            if not r["moves"]: continue
            L.append(f"- **{r['name']}**"); L += ["  - " + s for s in words(r)]
            for M in r["moves"].values():
                for z in M: k = z.get("ease") if "guess" not in z else None; fam[k or z["kind"].split(" (")[0]] = fam.get(k or z["kind"].split(" (")[0], 0) + 1
            for z in r["rough"]: (bad if z["sure"] else maybe).append((z["at"], r["name"], z["what"], z["why"]))
        if not any(r["moves"] for r in q["layers"]): L.append("- nothing that could be followed moves")
        if q["explained"] < .5: L.append(f"- only {q['explained']:.0%} of the detail could be followed (blur, fades, changing shapes): look at it with `breakdown.py zoom`")
        L.append("")
    bad += [(round(lo + t, 2), "picture", "stutter", f"{k:.0%} of the frames repeat while it moves: the footage has fewer frames than the film") for t, k in st]; bad.sort()
    L[3:3] = ["", "**The curves it uses:** " + ", ".join(f"{k} ×{v}" for k, v in sorted(fam.items(), key=lambda z: -z[1])[:8]), "", "**Not smooth:** " + ("nothing found" if not bad else ""), *[f"- {t:.2f} s, {n}: {w}, {y}" for t, n, w, y in bad], *(["", f"**Worth a look** (these things bend, so it's probably how a person or the filmed world moves): " + "; ".join(f"{t:.2f} s {n.split(' (')[0]} {w}" for t, n, w, _ in sorted(maybe))] if maybe else [])]
    open(os.path.join(a.out, "MOTION.md"), "w", encoding="utf-8").write("\n".join(L) + "\n"); json.dump(dict(video=path, cuts=C, shots=R, not_smooth=[dict(at=t, layer=n, what=w, why=y) for t, n, w, y in bad]), open(os.path.join(a.out, "motion.json"), "w"), indent=1)
    print("\n".join(L[:12 + len(bad) + 2 * bool(maybe)])); print("\nwrote", os.path.join(a.out, "MOTION.md"), "and", sum(bool(q["sheet"]) for q in R), "sheets with graphs")


# ------------------------------------------------------------------ ours next to theirs

def way(q): e = q.get("ease") or q["kind"]; return "in-out" if "in-out" in e or "ramp" in e else "out" if " out" in e or "slows down" in e else "in" if " in" in e or "speeds up" in e else "steady"


def listed(R, a, b):
    "every move that matters in a stretch, the most visible first"
    out = []
    for q in R:
        for r in q["layers"]:
            for k, M in r["moves"].items():
                for z in M:
                    size = abs(z["by"]) / {"place": .15, "size": .2, "turn": 25}[k]; weight = min(2, size) * (3 if r["name"] == "whole picture" else .4 + min(1, 3 * r["covers"]))
                    if size > .12: out.append(dict(z, key=k, layer=r["name"], cam=r["name"] == "whole picture", dir=r["way"], xy=r["_xy"], weight=weight, rel=(z.get("real_start", z["start"]) - a)))
    return sorted(out, key=lambda z: -z["weight"])


def energy(S, fps, n=48):
    g = np.stack([cv2.GaussianBlur(f.astype(np.float32).mean(2), (0, 0), 1.5) for f in S]); d = np.abs(np.diff(g, axis=0)).mean((1, 2)); med = np.array([np.median(d[max(0, i - 2):i + 3]) for i in range(len(d))]); d = np.minimum(d, 2.5 * med + .2); d = soften(d, max(.6, len(d) / 30)); return np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(d)), d)


def tone(S):
    q = np.stack(S[::max(1, len(S) // 12)]); L = np.stack([cv2.cvtColor(f, cv2.COLOR_RGB2LAB) for f in q]).astype(np.float32); return dict(bright=float(L[..., 0].mean() / 2.55), contrast=float((np.percentile(L[..., 0], 95) - np.percentile(L[..., 0], 5)) / 2.55), colour=float(np.hypot(L[..., 1] - 128, L[..., 2] - 128).mean()), hue=[float(L[..., 1].mean() - 128), float(L[..., 2].mean() - 128)], detail=float(np.mean([np.abs(cv2.Laplacian(cv2.cvtColor(f, cv2.COLOR_RGB2GRAY), cv2.CV_32F)).mean() for f in q])))


def label(q): return ("the whole picture" if q["cam"] else q["layer"]) + " " + {"place": f"moving {q['dir'] or 'there and back'} {abs(q['by']) * 100:.0f}%", "size": f"{'growing' if q['by'] > 0 else 'shrinking'} x{math.exp(q['by']):.2f}", "turn": f"turning {q['by']:.0f} degrees"}[q["key"]]


def when(q): return "already going at the start" if q["rel"] < -.03 else f"at +{max(0, q['rel']):.2f} s"


def curve_name(q): return f"{q['ease']} ({'kit ' + q['kit']}, GSAP {q['gsap']}, {q['full_seconds']:.2f} s)" if "ease" in q else q["kind"]


def differ(X, Y, same_length):
    "X: theirs, Y: ours -> [(how much it matters, what to change)]"
    fix, note = [], []; dx, dy = X["b"] - X["a"], Y["b"] - Y["a"]
    if abs(dy / dx - 1) > .12: note.append(f"ours lasts {dy:.2f} s, theirs {dx:.2f} s" + (": all speeds change with it" if same_length else ""))
    e, f = X["energy"], Y["energy"]; c = float(np.corrcoef(e, f)[0, 1]) if e.std() > .02 and f.std() > .02 else 1.0; pe, pf = e.argmax() / (len(e) - 1), f.argmax() / (len(f) - 1)
    if e.max() > .6 and e.max() > 2.2 * np.median(e) and c < .5 and abs(pe - pf) > .15: fix.append((2.0, f"the fast part sits in another place: theirs peaks {pe:.0%} into the moment, ours {pf:.0%}. Move it"))
    repeats = held(Y["small"], Y["fps"]); jerky = repeats or held(X["small"], X["fps"])          # each jump of a stutter looks like a cut: don't count those
    if len(X["cuts"]) != len(Y["cuts"]) and not jerky: fix.append((1.5, f"theirs has {len(X['cuts'])} hard cuts here, ours {len(Y['cuts'])}"))
    gone = []; M, O = listed(X["shots"], X["a"], X["b"]), listed(Y["shots"], Y["a"], Y["b"]); used = set(); k = dy / dx
    for q in M[:6]:
        if q["weight"] < .35: continue
        best = None
        for j, z in enumerate(O):
            if j in used or z["key"] != q["key"] or q["cam"] != z["cam"]: continue
            if q["key"] == "place" and q["dir"] and z["dir"] and q["dir"] != z["dir"] and not (set(q["dir"].split("-")) & set(z["dir"].split("-"))): continue
            if q["key"] != "place" and q["by"] * z["by"] < 0: continue
            cost = abs(math.log(max(abs(z["by"]), 1e-4) / max(abs(q["by"]), 1e-4))) + 1.5 * abs(z["rel"] / k - q["rel"]) + (0 if q["cam"] else 2 * math.hypot(q["xy"][0] - z["xy"][0], q["xy"][1] - z["xy"][1]))
            if cost < 1.8 and (best is None or cost < best[0]): best = (cost, j)
        if best is None: gone.append(q); continue
        used.add(best[1]); z = O[best[1]]; w = q["weight"]; who = f"{label(z)} {when(z)}"; lx, lz = (v.get("full_seconds", v["seconds"]) for v in (q, z))
        say = []; heavy = 0
        if way(q) != way(z): say.append(f"the curve is {way(z)}, theirs is {way(q)}. Use {curve_name(q)}"); heavy = 1.5
        elif abs(q["peak_at"] - z["peak_at"]) > .2 and way(q) != "steady": say.append(f"fastest at {z['peak_at']:.0%} of the move, theirs at {q['peak_at']:.0%}. Use {curve_name(q)}"); heavy = 1
        if abs(math.log(lz / (lx * k))) > .3: say.append(f"takes {lz:.2f} s, should take about {lx * k:.2f} s"); heavy = max(heavy, 1)
        if abs(z["rel"] - q["rel"] * k) > .12: say.append(f"starts {abs(z['rel'] - q['rel'] * k):.2f} s too {'late' if z['rel'] > q['rel'] * k else 'early'}"); heavy = max(heavy, .8)
        if abs(math.log(abs(z["by"]) / abs(q["by"]))) > .4: say.append(f"theirs goes {abs(q['by'] / z['by']):.1f}x as far"); heavy = max(heavy, .8)
        if say: fix.append((w * heavy, f"{who}: " + "; ".join(say)))
    if gone: fix.append((max(q["weight"] for q in gone), f"theirs has {'a move' if len(gone) == 1 else f'{len(gone)} moves'} here that ours has nothing like: " + "; ".join(f"{label(q)}, {when(q)}, {curve_name(q)}" for q in gone[:3]) + ("; and more" if len(gone) > 3 else "")))
    if c > .99 and abs(dy / dx - 1) < .02 and abs(math.log((e.mean() + .05) / (f.mean() + .05))) < .1: fix = []          # the same speed in every instant: then layers that seem to differ were only grouped differently
    for r in (r for s in Y["shots"] for r in s["layers"]):
        for b in (z for z in r["rough"] if z["sure"]):
            same = any(z["what"] == b["what"] and abs((z["at"] - X["a"]) / dx - (b["at"] - Y["a"]) / dy) < .08 for q in X["shots"] for l in q["layers"] for z in l["rough"])
            if same: note.append(f"{b['what']} at {b['at']:.2f} s, {r['name']}: the original has it too, so it may be on purpose")
            else: fix.append((3.0, f"NOT SMOOTH at {b['at']:.2f} s, {r['name']}: {b['what']}, {b['why']}"))
    for t, q in repeats: fix.append((3.0, f"NOT SMOOTH at {Y['a'] + t:.2f} s: {q:.0%} of the frames repeat while it moves"))
    p, q = X["tone"], Y["tone"]
    if abs(p["bright"] - q["bright"]) > 14: note.append(f"ours is {'brighter' if q['bright'] > p['bright'] else 'darker'} ({q['bright']:.0f} against {p['bright']:.0f} of 100)")
    if abs(p["contrast"] - q["contrast"]) > 22: note.append(f"contrast {q['contrast']:.0f} against {p['contrast']:.0f}")
    if abs(p["colour"] - q["colour"]) > 10: note.append(f"ours is {'stronger' if q['colour'] > p['colour'] else 'paler'} in colour ({q['colour']:.0f} against {p['colour']:.0f})")
    if max(p["detail"], q["detail"]) > 1.9 * max(.5, min(p["detail"], q["detail"])): note.append(f"{'more' if q['detail'] > p['detail'] else 'less'} going on in our picture ({q['detail']:.1f} against {p['detail']:.1f})")
    seen = min([s["explained"] for s in X["shots"] + Y["shots"]] or [0])
    if seen < .5: note.append(f"only {seen:.0%} of the detail could be followed in one of them, so check this moment by eye")
    return sorted(fix, key=lambda z: -z[0]), note, c


def compare(a):
    P, Q = source(a.reference), source(a.ours); mp, mq = video(P, a.crop), video(Q, a.crop_ours); os.makedirs(a.out, exist_ok=True); pairs = []
    if a.map:
        for z in a.map.split(","): l, r = z.split("="); pairs.append((*map(float, l.split("-")), *map(float, r.split("-")), ""))
    elif a.plan or os.path.exists(os.path.join(a.ours, "plan.json")):
        S = json.load(open(os.path.join(a.plan or a.ours, "plan.json"), encoding="utf-8"))["shots"]; pairs = [(*s["ref"], s["from"], s["to"], s.get("name", "")) for s in S if s.get("ref")]
    if not pairs:
        if abs(mp["duration"] / mq["duration"] - 1) > .05: sys.exit('which part of theirs belongs to which part of ours? Give every shot in plan.json a "ref": [from, to] (seconds in the reference), or --map 0-2=0-2.4,2-5=2.4-6')
        _, C, _ = shots(P, mp, 0, mp["duration"]); E = [0] + C + [mp["duration"]]; k = mq["duration"] / mp["duration"]; pairs = [(x, y, x * k, y * k, "") for x, y in zip(E, E[1:]) if y - x > .3]
    J, total, lines = [], 0, []
    for n, (a0, a1, b0, b1, name) in enumerate(pairs, 1):
        V = []
        for path, m, x, y in ((P, mp, a0, min(a1, mp["duration"])), (Q, mq, b0, min(b1, mq["duration"]))): R, C, S = every(path, m, x, y, a.out, False); V.append(dict(a=x, b=y, shots=R, cuts=C, small=S, fps=m["fps"], energy=energy(S, m["fps"]), tone=tone(S)))
        fix, note, c = differ(*V, abs(mp["duration"] / mq["duration"] - 1) < .05); total += len(fix); J.append(dict(n=n, name=name, theirs=[a0, a1], ours=[b0, b1], speed_alike=round(c, 2), fix=[z for _, z in fix], note=note)); lines.append((n, name, V, fix, note, c)); print(f"\n{n}  {name}  theirs {a0:g}-{a1:g} s, ours {b0:g}-{b1:g} s   the speed over time is {max(0, c):.0%} alike"); print("\n".join(["   FIX   " + z for _, z in fix] + ["   note  " + z for z in note]) or "   nothing to fix")
    files = []
    for p in range(0, len(lines), 4):
        G = lines[p:p + 4]; W, cw = 1560, 178; hs = [round(cw * mp["height"] / mp["width"]), round(cw * mq["height"] / mq["width"])]; hs = [min(h, 200) for h in hs]; RH = sum(hs) + 60; S = Image.new("RGB", (W, RH * len(G)), "#151517"); d = ImageDraw.Draw(S)
        for r, (n, name, V, fix, note, c) in enumerate(G):
            y = r * RH; d.line((0, y, W, y), fill="#444"); d.text((10, y + 6), f"{n}  {name}   theirs above, ours below", fill="white", font=B.font(15)); yy = y + 28
            for v, h, who in zip(V, hs, ("theirs", "ours")):
                for i, k in enumerate(np.linspace(0, len(v["small"]) - 1, 5).round().astype(int)): im = Image.fromarray(v["small"][k]); im.thumbnail((cw - 4, h), Image.LANCZOS); im = im.resize((round(im.width * min((cw - 4) / im.width, h / im.height)), round(im.height * min((cw - 4) / im.width, h / im.height))), Image.LANCZOS); S.paste(im, (10 + i * cw, yy)); d.text((13 + i * cw, yy + 1), f"{v['a'] + k / v['fps']:.2f}", fill="white", font=B.font(11))
                yy += h + 8
            X0 = 10 + 5 * cw + 10; T = (0, 1); u = np.linspace(0, 1, 48); H = min(110, RH - 90); d.text((X0, y + 26), "speed over time: theirs grey, ours yellow", fill="#9a9aa2", font=B.font(11)); mx = max(v["energy"].max() for v in V) or 1
            for v, col in zip(V, ("#9a9aa2", "#ffcc00")): line(d, (X0, y + 44, X0 + 250, y + 44 + H), u, np.r_[v["energy"]] / max(v["energy"].max(), .3), T, col)
            tx, ty = X0 + 265, y + 24; import textwrap
            for z, col in [(z, "#ff7b6b") for _, z in fix] + [(z, "#9a9aa2") for z in note] or [("nothing to fix", "#9fe3a1")]:
                for l in textwrap.wrap(z, 56):
                    if ty < y + RH - 14: d.text((tx, ty), l, fill=col, font=B.font(12)); ty += 15
                ty += 4
        files.append(os.path.join(a.out, f"compare_{p // 4 + 1:02d}.jpg")); S.save(files[-1], quality=90)
    lp = os.path.join(a.out, "compare.json"); old = json.load(open(lp))["rounds"] if os.path.exists(lp) else []; old.append(dict(round=len(old) + 1, to_fix=total, not_smooth=sum(z.startswith("NOT SMOOTH") for j in J for z in j["fix"]))); json.dump(dict(rounds=old, moments=J), open(lp, "w"), indent=1)
    print(f"\nROUND {len(old)}: {total} to fix, {old[-1]['not_smooth']} of them not smooth" + (f" (before: {', '.join(str(z['to_fix']) for z in old[:-1])})" if len(old) > 1 else "")); print("open", *files)
    if not total: print("Movement matches. Now look at the sheet yourself: type, shadows, edges and texture aren't measured here.")
    elif len(old) >= 3 and total >= old[-2]["to_fix"]: print("It isn't getting better any more. Stop, tell the person what still differs and why, and let them decide.")
    else: print("Fix from the top (not smooth first), draw a new draft, and run the same command again.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("layers"); p.set_defaults(fn=layers); p.add_argument("video"); p.add_argument("--from", dest="a", type=float, required=True); p.add_argument("--to", dest="b", type=float, required=True); p.add_argument("--out", required=True); p.add_argument("--element", action="append"); p.add_argument("--slow", type=float)
    p = sp.add_parser("film"); p.set_defaults(fn=film); p.add_argument("video"); p.add_argument("--out", required=True); p.add_argument("--from", dest="a", type=float); p.add_argument("--to", dest="b", type=float)
    p = sp.add_parser("compare"); p.set_defaults(fn=compare); p.add_argument("reference"); p.add_argument("ours"); p.add_argument("--out", required=True); p.add_argument("--plan"); p.add_argument("--map")
    p.add_argument("--crop-ours", help="the same for our film")
    for q in sp.choices.values(): q.add_argument("--crop", metavar="X,Y,W,H", help="look at this part of the picture only, for a video that sits inside a post or a screen recording: 0%%,0%%,100%%,45%%")
    a = ap.parse_args(); need_ffmpeg(); a.fn(a)


if __name__ == "__main__": main()
