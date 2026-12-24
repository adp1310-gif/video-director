"""Drawing kit for films written in code. A film is one file, film.py, with a function that draws any moment:

    from kit import *
    SIZE, FPS, DUR = (1920, 1080), 60, 12.0
    def scene(c, t): ...            # c = skia canvas in film pixels, t = seconds. Same t, same picture, always.
    def overlay(c, t): ...          # optional: a layer that is never motion-blurred (a small logo, captions)
    def finish(t): return dict(soft=5, grain=6)     # optional: one film look over the finished picture, words included

Because every frame is worked out from t alone, any frame can be drawn on its own: that is what makes boards,
previews, two render workers and re-rendering only the changed seconds possible. So no counters, no state kept
between frames, and random numbers only from a seeded random.Random(...).
"""
import functools
import json
import math
import os
import random

import numpy as np
import skia

HERE = os.environ.get("FILM_DIR", os.getcwd())
_open = [0.0]                      # seconds since the shutter opened: footage subtracts it, so it stays on one frame per exposure


def path(p): return p if os.path.isabs(p) else os.path.join(HERE, p)


# ------------------------------------------------------------------ time and easing

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def mix(a, b, p): return a + (b - a) * p
def seg(t, a, b): return clamp((t - a) / (b - a)) if b != a else float(t >= a)     # 0..1 progress between two times
def smooth(p): return p * p * p * (p * (6 * p - 15) + 10)                          # slow, fast, slow: travel and camera
def ease_out(p, k=3): return 1 - (1 - p) ** k                                       # arrives fast, settles: entrances
def ease_in(p, k=3): return p ** k                                                  # leaves: exits
def settle(p, s=1.4): p -= 1; return p * p * ((s + 1) * p + s) + 1                   # small overshoot, for things that really bounce
def rush(p): return .07 * p + .93 * smooth(p ** .76)                                # a camera that never quite stops: drift, rush, drift


def spring(t, freq=2.6, damp=5.0):
    "0 to 1 with a wobble that dies out. t = seconds since the hit"
    return 0.0 if t <= 0 else 1 - math.exp(-damp * t) * math.cos(2 * math.pi * freq * t)


def bezier(x1, y1, x2, y2):
    "any curve from a graph editor or cubic-bezier.com, as a function of 0..1"
    def f(p):
        if p <= 0 or p >= 1: return clamp(p)
        lo, hi = 0.0, 1.0
        for _ in range(40):
            u = (lo + hi) / 2; x = 3 * u * (1 - u) ** 2 * x1 + 3 * u * u * (1 - u) * x2 + u ** 3
            if x < p: lo = u
            else: hi = u
        return 3 * u * (1 - u) ** 2 * y1 + 3 * u * u * (1 - u) * y2 + u ** 3
    return f


CURVES = {"smooth": smooth, "ease_out": ease_out, "ease_in": ease_in, "settle": settle, "rush": rush,
          "snap": bezier(.16, 1, .3, 1),            # there almost at once, then a very long landing: titles, cards
          "glide": bezier(.45, .05, .55, .95),      # softer than smooth: things that travel a short way
          "late": bezier(.7, 0, .15, 1),            # waits, rushes, lands long: big camera moves, reveals
          "linear": lambda p: p}                    # only for things without a start or an end: a turning record, a ticker


def curve(name): return CURVES[name]


class Flow:
    """One value through many points without stopping at any of them: Flow([(0, 1), (1.2, 1.4), (3, 6)]).at(t).
    It rests only where two neighbours are equal or the direction turns, and never overshoots a point. start and end = speed there."""

    def __init__(self, keys, start=0.0, end=0.0):
        self.t, self.v = [k[0] for k in keys], [k[1] for k in keys]; n = len(keys)
        h = [self.t[i + 1] - self.t[i] for i in range(n - 1)]; d = [(self.v[i + 1] - self.v[i]) / h[i] for i in range(n - 1)]; self.m = [start] + [0.0] * (n - 2) + [end]; self.soft = min(h) * .22
        for i in range(1, n - 1):
            if d[i - 1] * d[i] > 0: a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; self.m[i] = (a + b) / (a / d[i - 1] + b / d[i])

    def at(self, t):
        w = max(0, min(self.soft, t - self.t[0], self.t[-1] - t)); return sum(k * self._at(t + w * x) for x, k in ((-1, .1), (-.5, .2), (0, .4), (.5, .2), (1, .1)))      # rounds the corners of the speed graph too

    def _at(self, t):
        T, V, M = self.t, self.v, self.m
        if t <= T[0]: return V[0] + M[0] * (t - T[0])
        if t >= T[-1]: return V[-1] + M[-1] * (t - T[-1])
        i = max(k for k in range(len(T) - 1) if T[k] <= t); h = T[i + 1] - T[i]; p = (t - T[i]) / h
        return (1 + 2 * p) * (1 - p) ** 2 * V[i] + p * (1 - p) ** 2 * h * M[i] + p * p * (3 - 2 * p) * V[i + 1] + p * p * (p - 1) * h * M[i + 1]


def drift(t, seed=0, size=1.0):
    "slow, never repeating hand-held offset (x, y), about -size..size. Keeps still pictures alive"
    a, b = seed * 1.7 + 1, seed * 2.9 + 2
    return (size * .5 * (math.sin(1.19 * t + a) + math.sin(.71 * t + b)), size * .5 * (math.sin(.93 * t + b) + math.sin(1.37 * t + a)))


class Speed:
    """Camera travel from a speed graph instead of position keys, so it never brakes at a key.
    Speed([(0, .1), (1, 2.0), (1.4, .15)]) -> .at(t) = distance travelled by t. Use it as zoom = 2 ** s.at(t)."""

    def __init__(self, keys, step=1 / 480):
        self.t0, end = keys[0][0], keys[-1][0]
        ts = np.arange(self.t0, end + step, step)
        v = np.zeros(len(ts))
        for (a, va), (b, vb) in zip(keys, keys[1:]):
            m = (ts >= a) & (ts <= b)
            p = (ts[m] - a) / max(b - a, 1e-9)
            v[m] = va + (vb - va) * p * p * (3 - 2 * p)
        self.ts, self.d, self.last = ts, np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2) * step]), keys[-1][1]

    def at(self, t):
        return float(np.interp(t, self.ts, self.d)) + max(0, t - self.ts[-1]) * self.last


# ------------------------------------------------------------------ colour, paint, shapes

def rgb(h, a=1.0):
    h = h.lstrip("#")
    return skia.ColorSetARGB(int(round(255 * clamp(a))), int(h[:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def blend(a, b, p):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join("%02x" % round(mix(int(a[i:i + 2], 16), int(b[i:i + 2], 16), clamp(p))) for i in (0, 2, 4))


def paint(color="#000000", a=1.0, stroke=0, blur=0):
    p = skia.Paint(AntiAlias=True, Color=rgb(color, a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke)
        p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def rect(x, y, w, h): return skia.Rect.MakeXYWH(x, y, w, h)
def box(c, x, y, w, h, r=0, **k): c.drawRoundRect(rect(x, y, w, h), r, r, paint(**k))


def soft_shadow(c, x, y, w, h, r=0, a=.28, blur=30, dy=18):
    "the shadow of a card floating above the background"
    c.drawRoundRect(rect(x, y + dy, w, h), r, r, paint("#000000", a, blur=blur))


def contact_shadow(c, x, y, w, a=.35, h=None):
    "the dark patch under something that touches a surface. Shrink w and a as the thing leaves the ground"
    h = h or w * .13
    c.drawOval(rect(x - w / 2, y - h / 2, w, h), paint("#000000", a, blur=max(1, h * .35)))


class at:
    "with at(c, x, y, scale=1, turn=0): draw around (0, 0)"

    def __init__(self, c, x=0, y=0, scale=1, turn=0, sx=1, sy=1): self.c, self.v = c, (x, y, scale, turn, sx, sy)

    def __enter__(self):
        x, y, s, r, sx, sy = self.v
        self.c.save(); self.c.translate(x, y); self.c.rotate(r); self.c.scale(s * sx, s * sy)

    def __exit__(self, *e): self.c.restore()


class layer:
    "with layer(c, a=.5, blur=0): everything inside fades (or softens) as one picture, so parts never show through each other"

    def __init__(self, c, a=1.0, blur=0):
        self.c, self.p = c, skia.Paint(Alphaf=clamp(a))
        if blur > .2: self.p.setImageFilter(skia.ImageFilters.Blur(blur, blur))

    def __enter__(self): self.c.saveLayer(None, self.p)
    def __exit__(self, *e): self.c.restore()


# ------------------------------------------------------------------ footage, photos, logos

_UP = skia.SamplingOptions(skia.CubicResampler.Mitchell())
_DN = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


@functools.lru_cache(int(os.environ.get("FILM_CACHE", 24)))     # small on purpose: a full HD frame is about 11 MB with its smaller copies
def _image(p):
    return skia.Image.open(p).makeRasterImage().withDefaultMipmaps()


class Media:
    """A clip (folder of numbered frames made by `director.py clip`), a photo or a logo.
    Missing files draw a labelled placeholder, so a board can be made before the footage exists."""

    def __init__(self, src, fps=30, start=0.0, loop="bounce", focus=(.5, .5)):
        self.src, self.fps, self.start, self.loop, self.focus, p = src, fps, start, loop, focus, path(src)
        self.files = sorted(os.path.join(p, f) for f in os.listdir(p) if f[:2] != "._" and f.lower().endswith((".jpg", ".png"))) if os.path.isdir(p) else [p] if os.path.isfile(p) else []
        self.missing, self.still = not self.files, len(self.files) == 1
        t = path(src.rstrip("/") + ".track.json")
        self.track = json.load(open(t)) if os.path.exists(t) else None

    def index(self, t):
        n, i = len(self.files), int(max(0, self.start + t - _open[0]) * self.fps + 1e-3)
        if n < 2: return 0
        if self.loop == "hold": return min(i, n - 1)
        i %= 2 * n - 2
        return i if i < n else 2 * n - 2 - i                        # forward, then back: no jump when a clip is short

    def image(self, t=0): return _image(self.files[self.index(t)])

    def draw(self, c, x, y, w, h, t=0.0, zoom=1.0, focus=None, r=0, fit="cover", a=1.0):
        "fills x,y,w,h. t = seconds into the clip. focus = the point kept in view when cropping (set it here or on the Media)"
        focus = focus or self.focus
        c.save(); c.clipRRect(skia.RRect.MakeRectXY(rect(x, y, w, h), r, r), True)
        if self.missing:
            seed = random.Random(self.src); hue = seed.random() * 360
            p = skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(x, y), skia.Point(x + w, y + h)], [skia.HSVToColor([hue, .28, .62]), skia.HSVToColor([(hue + 40) % 360, .38, .34])]))
            c.drawRect(rect(x, y, w, h), p); label = os.path.basename(self.src.rstrip("/"))
            f = font(size=max(1, h * .07)); c.drawString(label, x + w / 2 - f.measureText(label) / 2, y + h / 2, f, paint("#ffffff", .85)); c.restore(); return
        im = self.image(t); k = (max if fit == "cover" else min)(w / im.width(), h / im.height()) * zoom
        iw, ih = im.width() * k, im.height() * k
        ox, oy = (clamp(view / 2 - at_ * size, view - size, 0) if size > view else (view - size) / 2 for size, view, at_ in ((iw, w, focus[0]), (ih, h, focus[1])))
        m = c.getTotalMatrix(); px = k * math.hypot(m.getScaleX(), m.getSkewY())
        c.drawImageRect(im, rect(x + ox, y + oy, iw, ih), _UP if px > 1.02 else _DN, skia.Paint(AntiAlias=True, Alphaf=clamp(a))); c.restore()

    def spot(self, t=0.0):
        "tracked surface (from `director.py track`) as fractions of the frame: centre x, centre y, width"
        if not self.track: return None
        return self.track[min(self.index(t), len(self.track) - 1)]

    def spot_in(self, t, w, h):
        "the same, as fractions of a w x h frame the clip is cropped into (a wide clip in a tall film, for example)"
        x, y, q = self.spot(t); im = self.image(t); k = max(w / im.width(), h / im.height()); iw, ih = im.width() * k, im.height() * k
        ox, oy = clamp(w / 2 - self.focus[0] * iw, w - iw, 0), clamp(h / 2 - self.focus[1] * ih, h - ih, 0)
        return (ox + x * iw) / w, (oy + y * ih) / h, q * iw / w


def match(c, m, circle, x, y, R, turn=0.0, t=0.0, a=1.0, only=True):
    """Match cut: draws a photo or clip so that the round thing in it lands exactly on x, y with radius R, turned by `turn` degrees.
    circle = (centre x, centre y, radius) of the thing as fractions of the picture's WIDTH, read off with `director.py look`.
    only=True keeps just the round thing. Swap pictures while x, y, R and turn carry on smoothly, and the eye sees one object changing."""
    if m.missing: im = None; iw = 1.0
    else: im = m.image(t); iw = im.width()
    cx, cy, r = (v * iw for v in circle); k = R / r; c.save(); c.translate(x, y)
    if only: o = skia.Path(); o.addCircle(0, 0, R); c.clipPath(o, True)
    c.rotate(turn); c.scale(k, k); c.translate(-cx, -cy); s = k * math.hypot(c.getTotalMatrix().getScaleX(), c.getTotalMatrix().getSkewY()) / k
    if im is None: c.drawPaint(paint("#6b7a88", a))
    else: c.drawImage(im, 0, 0, _UP if s > 1.02 else _DN, skia.Paint(AntiAlias=True, Alphaf=clamp(a)))
    c.restore()


def join(c, t, start, seconds, before, after, size, kind="push", way=(1, 0), window=None, radius=0, color="#111111", ease=None):
    """From one scene to the next in a single move. before(c) and after(c) draw the two scenes; both keep playing while it happens.
    push    the camera slides over to the next scene; way = where it goes, (1, 0) right, (0, 1) down. A quarter of a second makes it a whip
    window  the camera flies into window=(x, y, w, h) of the first scene, where the next one is already playing (a screen, a door, a letter)
    cover   a colour sweeps across, and the next scene is under it when it leaves the same way"""
    W, H = size; p = seg(t, start, start + seconds)
    if p <= 0: return before(c)
    if p >= 1: return after(c)
    q = (ease or (CURVES["late"] if kind == "window" else smooth))(p); dx, dy = way
    if kind == "push":
        for f, k in ((before, -q), (after, 1 - q)): c.save(); c.translate(dx * W * k, dy * H * k); c.clipRect(rect(0, 0, W, H)); f(c); c.restore()
    elif kind == "window":
        x, y, w, h = window; r = W / H; w, h = (w, w / r) if w / h > r else (h * r, h); x, y = window[0] + (window[2] - w) / 2, window[1] + (window[3] - h) / 2     # same shape as the film
        k = (W / w) ** q; f = (k - 1) / (W / w - 1); c.save(); c.scale(k, k); c.translate(-x * f * W / w / k, -y * f * W / w / k); before(c)
        c.clipRRect(skia.RRect.MakeRectXY(rect(x, y, w, h), radius * (1 - q), radius * (1 - q)), True); c.translate(x, y); c.scale(w / W, w / W); after(c); c.restore()
    else:
        (before if q < .5 else after)(c); s = 1.25 * (2 * q - 1); c.save(); c.translate(dx * W * s, dy * H * s); c.drawRect(rect(-.125 * W, -.125 * H, 1.25 * W, 1.25 * H), paint(color)); c.restore()


# ------------------------------------------------------------------ text

@functools.lru_cache(64)
def _face(name, weight, italic):
    p = path(name) if name else ""
    if name and os.path.isfile(p): return skia.Typeface.MakeFromFile(p)
    style = skia.FontStyle(weight, skia.FontStyle.kNormal_Width, skia.FontStyle.kItalic_Slant if italic else skia.FontStyle.kUpright_Slant)
    for n in (name, "Inter", "Helvetica Neue", "Segoe UI", "Arial", "DejaVu Sans"):
        if n:
            f = skia.FontMgr().matchFamilyStyle(n, style)
            if f and (n != name or f.getFamilyName().lower() == name.lower()): return f
    return skia.Typeface(None)


def font(name=None, size=80, weight=700, italic=False):
    "name = a font file in the project, or an installed family"
    f = skia.Font(_face(name, weight, italic), size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); f.setHinting(skia.FontHinting.kNone)
    return f


def fit_size(s, name, width, weight=700, most=400): return min(most, 100 * width / max(1, font(name, 100, weight).measureText(s)))


def wrap(s, f, width):
    out = []
    for para in s.split("\n"):
        line = ""
        for w in para.split():
            if line and f.measureText(line + " " + w) > width: out.append(line); line = w
            else: line = (line + " " + w).strip()
        out.append(line)
    return out


def text(c, s, x, y, f, color="#ffffff", align="center", a=1.0, enter=None, leave=None, t=0.0, style="rise", by="word", step=None, dur=.55, width=None, leading=1.12, accents=None, caret=True, at=None, slides=None):
    """Text that arrives and leaves properly. y = baseline of the first line. enter/leave = seconds on the film clock.
    style: pop (each word is there in one frame, in its final place) | rise (out of a mask) | type (live typing with a caret) | soft (small lift, fade, blur) | none
    by: word | letter. accents = {"word": "#ff5500"}. at = [seconds] one time for each word, from the voice.
    slides = {"word": 30}: with pop, this one word comes from 30 px below (-30: above) in .42 s. Keep it to the word the voice leans on."""
    lines, lh, i = wrap(s, f, width) if width else s.split("\n"), f.getSize() * leading, 0
    letters = by == "letter"; step = step if step is not None else (.028 if letters else .07) if style != "type" else .045
    for ln, line in enumerate(lines):
        lw = f.measureText(line); px = x - lw * {"left": 0, "center": .5, "right": 1}[align]; by_y = y + ln * lh
        parts = list(line) if letters or style == "type" else [w + " " for w in line.split(" ")]
        done = ""
        for part in parts:
            ox = px + f.measureText(done); done += part; word = part.strip(); n = i; i += 1
            col = (accents or {}).get(word.strip(".,!?"), color)
            t0 = at[min(n, len(at) - 1)] if at else enter + n * step if enter is not None else None
            if style in ("type", "pop"):
                if t0 is not None and t < t0 - 1e-4: continue
                q, p = 1, 1
            else: p = 1 if t0 is None or style == "none" else ease_out(seg(t, t0, t0 + dur), 4); q = 1
            if leave is not None: q = 1 - ease_in(seg(t, leave + n * step * .4, leave + n * step * .4 + dur * .6), 2)
            if p <= 0 or q <= 0 or not word: continue
            if style == "rise":
                c.save(); c.clipRect(rect(ox - f.getSize() * .1, by_y - f.getSize() * 1.02, f.measureText(part) + f.getSize() * .2, f.getSize() * 1.34), True)
                c.drawString(part, ox, by_y + (1 - p) * f.getSize() * 1.3 - (1 - q) * f.getSize() * 1.3, f, paint(col, a)); c.restore()
            elif style == "soft": c.drawString(part, ox, by_y + (1 - p) * f.getSize() * .22, f, paint(col, a * min(p, q), blur=(1 - min(p, q)) * f.getSize() * .08))
            else: c.drawString(part, ox, by_y + ((slides or {}).get(word.strip(".,!?"), 0) * (1 - ease_out(seg(t, t0, t0 + .42), 3)) if style == "pop" and t0 is not None else 0), f, paint(col, a * q))
    if style == "type" and caret and enter is not None and enter <= t < (leave if leave is not None else 1e9):
        k = min(i, int((t - enter) / step) + 1); typing = k < i
        for ln, line in enumerate(lines):
            if k <= len(line) or ln == len(lines) - 1:
                if typing or int((t - enter) * 2) % 2 == 0:
                    px = x - f.measureText(line) * {"left": 0, "center": .5, "right": 1}[align] + f.measureText(line[:k])
                    c.drawRect(rect(px + f.getSize() * .04, y + ln * lh - f.getSize() * .78, f.getSize() * .055, f.getSize() * .95), paint(color, a))
                break
            k -= len(line)


# ------------------------------------------------------------------ picture inside picture

class PullBack:
    """One endless pull-back: each picture turns out to be on a screen inside the next one.
    shots = [(Media, hole)] from the innermost out. hole = where the previous picture sits: (centre x, centre y, width) as
    fractions of the frame, or None to use the clip's own track. starts[i] = when picture i fills the screen;
    the camera leaves picture i at starts[i] and has arrived at i+1 by starts[i+1]. .marks(end) = when each picture takes over on screen."""

    def __init__(self, shots, starts, size, alive=.045):
        self.s, self.starts, (self.W, self.H), self.alive = shots, starts, size, alive

    def hole(self, j, t):
        m, h = self.s[j]; x, y, w = m.spot_in(self.local(j, t), self.W, self.H) if h is None and m.spot(0) else h; z, dx, dy = self.sway(j, t)
        return dx + (x - w / 2) * self.W * z, dy + (y - w / 2) * self.H * z, w * self.W * z

    def local(self, j, t): return max(0, t - (self.starts[j - 1] if j else 0))

    def sway(self, j, t):
        if not (self.s[j][0].still or self.s[j][0].missing): return 1, 0, 0
        z = 1 + self.alive; a, b = drift(t, j, self.alive * .28); return z, (-self.alive / 2 + a) * self.W, (-self.alive / 2 + b) * self.H

    def inside(self, c, j, t):
        z, dx, dy = self.sway(j, t); self.s[j][0].draw(c, dx, dy, self.W * z, self.H * z, self.local(j, t))
        if j:
            x, y, w = self.hole(j, t); m = c.getTotalMatrix()
            if w * m.getScaleX() > 5:
                c.save(); c.translate(x, y); c.scale(w / self.W, w / self.W); c.clipRect(rect(0, 0, self.W, self.H), True); self.inside(c, j - 1, t); c.restore()

    def marks(self, end):
        "(from, to, best moment to show) per picture. A picture takes over when the one before has shrunk to 60% of the width"
        cut = [0.0]
        for j in range(len(self.s) - 1):
            a, b = self.starts[j], self.starts[j + 1]; w = self.hole(j + 1, b)[2] / self.W
            cut.append(next((a + (b - a) * k / 200 for k in range(201) if w ** rush(k / 200) < .6), b))
        cut.append(end); return [(round(a, 2), round(b, 2), round(min(max(self.starts[i], a), b - .02), 2)) for i, (a, b) in enumerate(zip(cut, cut[1:]))]

    def draw(self, c, t):
        j = max(0, sum(t >= s for s in self.starts) - 1)
        if j >= len(self.s) - 1: self.inside(c, len(self.s) - 1, t); return
        x, y, w = self.hole(j + 1, t); z = w * (self.W / w) ** rush(seg(t, self.starts[j], self.starts[j + 1])); k = (self.W - z) / (self.W - w)
        c.save(); c.scale(self.W / z, self.W / z); c.translate(-x * k, -y * k); self.inside(c, j + 1, t); c.restore()


# ------------------------------------------------------------------ frames

def _surface(film, scale): return skia.Surface(int(round(film.SIZE[0] * scale)), int(round(film.SIZE[1] * scale)))


def _once(film, S, t, scale):
    c = S.getCanvas(); c.save(); c.clear(rgb(getattr(film, "GROUND", "#000000"))); c.scale(scale, scale); film.scene(c, t); c.restore()


def travel(film, t, h):
    "roughly how much the picture changes while the shutter is open"
    s = 160 / film.SIZE[0]; S = _surface(film, s); _once(film, S, t, s); a = S.toarray()[..., :3].astype(np.int16)
    _once(film, S, t + h, s); d = np.abs(S.toarray()[..., :3].astype(np.int16) - a).max(2); return float(np.percentile(d, 97))


_FILM = """uniform shader a; uniform shader b; uniform shader n; uniform float2 size; uniform float lift; uniform float top; uniform float lines; uniform float grain; uniform float colour; uniform float sway; uniform float k; uniform float halo; uniform float u;
half4 main(float2 p) {
  float w = (n.eval(float2(40.5, mod(p.y / u * 0.5 + k * 97.0, 1080.0))).g - 0.5) * sway * 9.0 * u; float2 q = float2(clamp(p.x + w, 0.5, size.x - 0.5), p.y);
  float m = clamp((length((p - size * 0.5) / (size * 0.5)) - 0.72) / 0.55, 0.0, 1.0); float3 s = a.eval(q).rgb, f = b.eval(q).rgb;
  float3 o = mix(s + (s - f) * halo, f, m); float L = dot(o, float3(0.3333)); float3 t = n.eval(p / u).rgb - 0.5;
  o += t.r * grain / 58.0; o += float3(t.g, t.b, -t.g - t.b) * colour / 51.0 * (0.45 + 0.9 * L); float dark = clamp(1.0 - L * 1.25, 0.0, 1.0); float y = p.y / u;
  float row = mod(floor(y), 4.0) < 2.0 ? 1.0 : 0.0; float v = 0.62 + 0.38 * sin(y / 57.0 + k * 1.7 + p.x / u / 900.0) * sin(y / 23.0 + k * 2.9); o = o * (1.0 - lines * row * v * dark);
  return half4(half3(clamp(o, 0.0, 1.0) * (top - lift) / 255.0 + lift / 255.0), 1.0); }"""


@functools.lru_cache(maxsize=1)
def _film_shader():
    e = skia.RuntimeEffect.MakeForShader(_FILM); e = e[0] if isinstance(e, tuple) else e
    if e is None: raise RuntimeError("this skia-python is too old for finish(): pip install -U skia-python")
    return e


@functools.lru_cache(maxsize=8)
def _film_noise(k):
    "fine grain in one channel, slow blotches of colour in the other two"
    g = np.random.default_rng(500 + k); lin = skia.SamplingOptions(skia.FilterMode.kLinear)
    def up(q, blur=0):
        i = skia.Image.fromarray(np.dstack([q, q, q, np.full_like(q, 255)]).copy()); S = skia.Surface(1920, 1080)
        S.getCanvas().drawImageRect(i, skia.Rect.MakeWH(1920, 1080), lin, skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur, blur, skia.TileMode.kMirror)) if blur else None); return S.toarray()[..., 0]
    f = up(g.normal(128, 60, (1080, 1920)).clip(0, 255).astype(np.uint8), .75); c = [up(g.uniform(0, 255, (135, 240)).astype(np.uint8), 3) for _ in range(2)]
    return skia.Image.fromarray(np.dstack([f, c[0], c[1], np.full_like(f, 255)]).copy(), skia.kRGBA_8888_ColorType)


def film_look(S, t, soft=5.0, black=14, white=240, grain=5.0, colour=3.0, lines=0.0, sway=.4, halo=.2, fps=24):
    """Old film over everything that is already on the surface, words included. That's the point: grain under sharp words is what looks digital.
    soft = how many pixels an edge takes at 1080p (measure it: match.py look). black, white = the darkest and lightest tone, 0-255.
    lines = uneven scan lines in the dark parts, sway = rows that wander a little. The grain changes `fps` times a second."""
    w, h = S.width(), S.height(); u = h / 1080; k = int(t * fps + 1e-6) % 8; i = S.makeImageSnapshot(); lin = skia.SamplingOptions(skia.FilterMode.kLinear); s = max(0, soft - 1) / 2.7 * u; C = skia.TileMode.kClamp
    def soft_copy(r):
        T = skia.Surface(w // 2, h // 2); T.getCanvas().drawImageRect(i, skia.Rect.MakeWH(w // 2, h // 2), lin, skia.Paint(ImageFilter=skia.ImageFilters.Blur(r / 2, r / 2, C))); return T.makeImageSnapshot()
    a = i
    if s > .3: T = skia.Surface(w, h); T.getCanvas().drawImage(i, 0, 0, lin, skia.Paint(ImageFilter=skia.ImageFilters.Blur(s, s, C))); a = T.makeImageSnapshot()
    b = soft_copy(s * 1.6 + 1.6 * u); R = skia.TileMode.kRepeat
    v = np.array([w, h, black, white, lines, grain, colour, sway, k, halo, u], np.float32); kids = [a.makeShader(C, C, lin), b.makeShader(C, C, lin, skia.Matrix.Scale(w / (w // 2), h / (h // 2))), _film_noise(k).makeShader(R, R, lin)]
    box_ = skia.VectorRuntimeEffectChildPtr([skia.RuntimeEffectChildPtr(q) for q in kids])        # keep the name: skia only borrows the list
    S.getCanvas().drawPaint(skia.Paint(Shader=_film_shader().makeShader(skia.Data.MakeWithCopy(v.tobytes()), skia.SpanRuntimeEffectChildPtr(box_))))


def frame(film, t, scale=1.0, blur=True):
    "one finished frame as a skia image. Motion blur = many exposures while a 200-degree shutter is open"
    h = .55 / film.FPS; n = 1
    if blur:
        d = travel(film, t, h); n = 1 if d < 3 else int(clamp(round(3 + d * .22), 3, getattr(film, "MAX_BLUR", 18)))
    S, acc = _surface(film, scale), None
    for k in range(n):
        _open[0] = h * k / n; _once(film, S, t + _open[0], scale)
        if n > 1:
            a = S.toarray(); acc = a.astype(np.uint16) if acc is None else np.add(acc, a, out=acc)
    _open[0] = 0.0; c = S.getCanvas()
    if n > 1: c.drawImage(skia.Image.fromarray(((acc + n // 2) // n).astype(np.uint8)), 0, 0)
    if hasattr(film, "overlay"): c.save(); c.scale(scale, scale); film.overlay(c, t); c.restore()
    look = film.finish(t) if hasattr(film, "finish") else None
    if look: film_look(S, t, **look)
    return S.makeImageSnapshot()
