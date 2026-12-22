"""Drawing kit for films written in code. A film is one file, film.py, with a function that draws any moment:

    from kit import *
    SIZE, FPS, DUR = (1920, 1080), 60, 12.0
    def scene(c, t): ...            # c = skia canvas in film pixels, t = seconds. Same t, same picture, always.
    def overlay(c, t): ...          # optional: a layer that is never motion-blurred (a small logo, captions)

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
        self.files = sorted(os.path.join(p, f) for f in os.listdir(p) if f.lower().endswith((".jpg", ".png"))) if os.path.isdir(p) else [p] if os.path.isfile(p) else []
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


def text(c, s, x, y, f, color="#ffffff", align="center", a=1.0, enter=None, leave=None, t=0.0, style="rise", by="word", step=None, dur=.55, width=None, leading=1.12, accents=None, caret=True):
    """Text that arrives and leaves properly. y = baseline of the first line. enter/leave = seconds on the film clock.
    style: rise (out of a mask) | type (live typing with a caret) | soft (small lift, fade, blur) | none
    by: word | letter. accents = {"word": "#ff5500"}"""
    lines, lh, i = wrap(s, f, width) if width else s.split("\n"), f.getSize() * leading, 0
    letters = by == "letter"; step = step if step is not None else (.028 if letters else .07) if style != "type" else .045
    for ln, line in enumerate(lines):
        lw = f.measureText(line); px = x - lw * {"left": 0, "center": .5, "right": 1}[align]; by_y = y + ln * lh
        parts = list(line) if letters or style == "type" else [w + " " for w in line.split(" ")]
        done = ""
        for part in parts:
            ox = px + f.measureText(done); done += part; word = part.strip(); n = i; i += 1
            col = (accents or {}).get(word.strip(".,!?"), color)
            if style == "type":
                if enter is not None and t < enter + n * step: continue
                q, p = 1, 1
            else: p = 1 if enter is None or style == "none" else ease_out(seg(t, enter + n * step, enter + n * step + dur), 4); q = 1
            if leave is not None: q = 1 - ease_in(seg(t, leave + n * step * .4, leave + n * step * .4 + dur * .6), 2)
            if p <= 0 or q <= 0 or not word: continue
            if style == "rise":
                c.save(); c.clipRect(rect(ox - f.getSize() * .1, by_y - f.getSize() * 1.02, f.measureText(part) + f.getSize() * .2, f.getSize() * 1.34), True)
                c.drawString(part, ox, by_y + (1 - p) * f.getSize() * 1.3 - (1 - q) * f.getSize() * 1.3, f, paint(col, a)); c.restore()
            elif style == "soft": c.drawString(part, ox, by_y + (1 - p) * f.getSize() * .22, f, paint(col, a * min(p, q), blur=(1 - min(p, q)) * f.getSize() * .08))
            else: c.drawString(part, ox, by_y, f, paint(col, a * q))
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
    return S.makeImageSnapshot()
