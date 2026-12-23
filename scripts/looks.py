"""Looks that are baked into a clip's frames. Used through `director.py treat <film> <clip> --look tv`.
Each one takes a frame (BGR), its number k, how many there are, a seeded random generator, and gives a frame back."""
import cv2
import numpy as np


def clean(f): return np.clip(f + .5, 0, 255).astype(np.uint8)


def grid(f):
    h, w = f.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); return w, h, x, y, x / w * 2 - 1, y / h * 2 - 1


def streak(f, length, angle=0.0):
    "motion blur along a line, length as a share of the width"
    n = max(int(length * f.shape[1]), 1) | 1
    if n < 3: return f
    k = np.zeros((n, n), np.float32); c = n // 2; d = np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle))]) * c
    cv2.line(k, tuple(int(round(v)) for v in (c - d[0], c - d[1])), tuple(int(round(v)) for v in (c + d[0], c + d[1])), 1.0, 1, cv2.LINE_AA)
    return cv2.filter2D(f, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT)


def fringe(f, r=1.0):
    "red and blue drift apart towards the edges, as in a cheap lens"
    o = f.copy(); h, w = f.shape[:2]
    for ch, s in ((2, 1 + .0016 * r), (0, 1 - .0016 * r)): o[..., ch] = cv2.warpAffine(f[..., ch], np.float32([[s, 0, w / 2 * (1 - s)], [0, s, h / 2 * (1 - s)]]), (w, h), borderMode=cv2.BORDER_REPLICATE)
    return o


def tv(f, k, n, rng):
    "an old 4:3 tube: it switches on, the signal tears while it locks, then scanlines, colour stripes and a slow bright band"
    w, h, x, y, nx, ny = grid(f); u = h / 1080; tw, th = min(w * .96, h * 1.296), min(h * .972, w * .72); r2 = (nx * w / tw) ** 2 + (ny * h / th) ** 2
    tx, ty = ((nx * w / tw) * (1 + .035 * r2) + 1) / 2, ((ny * h / th) * (1 + .035 * r2) + 1) / 2
    q = np.maximum(np.abs(tx * 2 - 1) - .955, 0) ** 2 / .045 ** 2 + np.maximum(np.abs(ty * 2 - 1) - .94, 0) ** 2 / .06 ** 2; glass = np.clip((1 - q) * 9, 0, 1)[..., None]
    cw = min(w, int(h * 4 / 3)); ch = min(h, int(cw * 3 / 4)); s = f[(h - ch) // 2:(h + ch) // 2, (w - cw) // 2:(w + cw) // 2]; W, H = int(tw), int(th)
    s = cv2.resize(cv2.resize(s, (640, 480), interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_LINEAR); mx, my = tx * W, ty * H
    if k < 2:
        for _ in range(9 - 4 * k): y0 = rng.integers(0, h); mx = mx + np.where((y > y0) & (y < y0 + rng.integers(8, 70) * u), rng.integers(-150, 150) * u * (1 - .5 * k), 0).astype(np.float32)
    p = np.stack([cv2.remap(s[..., c], (mx + d * u).astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for c, d in ((0, -3.2), (1, 0), (2, 3.2))], -1).astype(np.float32)
    p = p + cv2.GaussianBlur(p, (0, 0), 14 * u) * .30; band = 1 + .13 * np.exp(-((y / h - (k * .055 + .1) % 1.3) / .10) ** 2)[..., None]
    lines = (.80 + .30 * np.cos(y * 2 * np.pi / max(3, 5 * u)))[..., None]; stripe = np.stack([.86 + .24 * np.cos((x - o * u) * 2 * np.pi / max(3, 6 * u)) for o in (4, 2, 0)], -1)
    p = p * lines * stripe * band * (1 - .14 * r2[..., None]) * (.985 + .03 * (k % 2)) * 1.18 + rng.normal(0, 5, (h, w, 1))
    if k == 0: p = p * .25 * np.exp(-(ny / .10) ** 2)[..., None] + np.array([255, 244, 232]) * np.exp(-(ny / .022) ** 2)[..., None] * 1.1
    elif k == 1: p = p * 1.2 + 12
    return p * glass + np.clip(1 - np.abs(q - 1.35) * 5, 0, 1)[..., None] * 34 * (1 - glass)


def screen(f, k, n, rng):
    "a page or app filmed off a monitor: tilted, pixel grid, rainbow moire, soft far side. For screenshots"
    w, h, x, y, nx, ny = grid(f); u = k / max(n - 1, 1); z = 1.16 + .05 * u; t = .075; c = np.float32([w / 2, h / 2])
    dst = np.float32([[-1, -1 - t], [1, -1 + t], [1, 1 - t], [-1, 1 + t]]) * c * z + c + np.float32([-.0115 * w * u, -.0093 * h * u]); dst = np.float32(cv2.getRotationMatrix2D((w / 2, h / 2), -3.2, 1)[:, :2] @ (dst - c).T).T + c
    f = cv2.warpPerspective(f, cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(dst)), (w, h), flags=cv2.INTER_LINEAR, borderValue=(16, 12, 10)).astype(np.float32)
    far = np.clip((nx - .15) / .85, 0, 1)[..., None] ** 1.5; f = f * (1 - far) + cv2.GaussianBlur(f, (0, 0), 7 * h / 1080) * far
    px = np.stack([1 + .10 * np.cos((x + y * .03 - o) * 2 * np.pi / 4.2) for o in (2.8, 1.4, 0)], -1) * (1 + .07 * np.cos((y - x * .03) * 2 * np.pi / 4.2))[..., None]
    ph = 3.1 * nx + 1.5 * ny + 1.5 * nx * ny + .9 * nx ** 2 + .25 * u; moire = np.stack([1 + .085 * np.cos(ph * 2.3 + o) * np.exp(-((nx + .25) / .75) ** 2) for o in (4.2, 2.1, 0)], -1)
    return fringe(f * px * moire * (.80 - .20 * nx - .10 * ny)[..., None] + np.array([12, 8, 7]) + rng.normal(0, 4, (h, w, 1)), 2.6)


def burn(f, k, n, rng):
    "the burnt end of a film reel, then the camera smears into place. For the very first shot"
    w, h, x, y, nx, ny = grid(f)
    if k < 3:
        a = np.clip((ny + .30 * nx + (.05, .22, .50)[k] + .55) / 1.25, 0, 1) ** 1.5; teal = np.clip(-nx * .8 - .1, 0, 1) * .45
        c = np.stack([a * 246 + teal * 120, a * 244 + teal * 84, a * 236 + teal * 12], -1) * (1.0, .86, .55)[k] * (1 + rng.normal(0, .16, (h, w, 1)) * (1 - a[..., None] * .6))
        return c if k < 2 else c + streak(f, .32, -7).astype(np.float32) * .6
    return streak(f, (.27, .135, .057, .019)[k - 3], -7).astype(np.float32) * (.95, .8, .9, .96)[k - 3] if k < 7 else f


def whip_in(f, k, n, rng): return streak(f, (.35, .19, .068, .019)[k], 4) if k < 4 else f        # the camera arrives
def whip_out(f, k, n, rng): return streak(f, (.019, .078, .24)[k - n + 3], 4) if k >= n - 3 else f    # the camera leaves: put whip_out and whip_in on either side of a cut


LOOKS = {"tv": tv, "screen": screen, "burn": burn, "whip-in": whip_in, "whip-out": whip_out}
