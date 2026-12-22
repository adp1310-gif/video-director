"""Starter film: a small character greets us, we fly through its eye into the footage, one camera push between two
clips, and it lands on the name at the end. Change the settings first, then the scenes. See references/kit.md."""
from kit import *

SIZE, FPS, DUR = (1920, 1080), 60, 10.0
W, H = SIZE                                                  # 1920x1080, 1080x1920 or 1080x1080: the layout below follows
U, WIDE = min(W, H) / 1080, W > H * 1.2
GROUND = "#FFF4E3"
INK, BODY, POP = "#1B1B1F", "#FF5C39", "#2F6BFF"
HELLO, LINE, NAME = "Hello!", "Say one thing here.", "Your name"
FONT = None                                                  # a font file in this folder, or an installed family
A, B = Media("media/clip_1"), Media("media/clip_2")          # placeholders until these folders exist
SIDE, FLOOR, TALL = W * (.365 if WIDE else .27), H * (.76 if WIDE else .58), (430 if WIDE else 370) * U      # where the character stands, its height


def hop(t, t0, x0, x1, ground, height, length=.5):
    "one jump: position, how high (0..1) and the squash. It crouches before and gives on landing"
    p = seg(t, t0, t0 + length)
    y = ground - height * 4 * p * (1 - p)
    crouch = math.sin(math.pi * seg(t, t0 - .14, t0)) * .16
    after = max(0, t - t0 - length); land = .42 * math.exp(-9 * after) * math.sin(17 * after)      # starts from zero, so nothing snaps
    stretch = .13 * math.sin(2 * math.pi * p) ** 2 if 0 < p < 1 else 0
    return mix(x0, x1, p), y, 4 * p * (1 - p), crouch + land - stretch


def character(c, x, ground, size, squash=0.0, look=0.0, blink=0.0, t=0.0):
    "a drop with feet, drawn from its feet up so it always stands on something"
    breathe = .012 * math.sin(2.3 * t); sx, sy = 1 + squash * .8 - breathe, 1 - squash + breathe
    with at(c, x, ground, size / 300, sx=sx, sy=sy):
        for s in (-1, 1): c.drawRoundRect(rect(s * 58 - 30, -34, 60, 34), 17, 17, paint(blend(BODY, "#000000", .22)))
        b = skia.Path(); b.moveTo(0, -330); b.cubicTo(60, -300, 150, -230, 150, -140); b.cubicTo(150, -50, 90, -16, 0, -16); b.cubicTo(-90, -16, -150, -50, -150, -140); b.cubicTo(-150, -230, -60, -300, 0, -330)
        c.drawPath(b, paint(BODY))
        for s in (-1, 1):
            ex, ey, ew, eh = eye(s, look); c.drawOval(rect(ex - ew / 2, ey - eh * (1 - blink) / 2 - 2 * blink, ew, max(6, eh * (1 - blink))), paint("#ffffff" if blink < .85 else INK))


def eye(s, look): return s * 44 + look * 26, -168, 44 * (1 - .12 * abs(look)), 66
def blink_at(t, *times): return max([math.sin(math.pi * seg(t, b, b + .16)) for b in times])


def hello(c, t):
    "0 to 3.4 s: it drops in, looks at the word it throws out, then we go through its eye"
    ground, size = FLOOR, TALL
    x, y, up, sq = hop(t, -.25, SIDE, W / 2, ground, 420 * U, .55)
    x2, y2, up2, sq2 = hop(t, 1.0, W / 2, SIDE, ground, 190 * U, .42)
    if t > .9: x, y, up, sq = x2, y2, up2, sq2 + (sq if t < 1 else 0)
    look = mix(0, 1, smooth(seg(t, 1.1, 1.4))) * (1 - smooth(seg(t, 2.05, 2.35))); k = size / 300
    ex, ey, ew, eh = eye(1, look); px, py = x + ex * k, y + ey * k
    p = seg(t, 2.35, 3.4); z = 70 ** smooth(p ** 1.15); e = smooth(seg(p, 0, .7)); cx, cy = mix(px, W / 2, e), mix(py, H / 2, e)
    c.save(); c.translate(cx, cy); c.scale(z, z); c.translate(-px, -py)
    contact_shadow(c, x, ground + 4 * U, size * mix(.95, .55, up), mix(.34, .12, up))
    wx = SIDE + size * .72; text(c, HELLO, wx, ground - size * .372, font(FONT, fit_size(HELLO, FONT, W * .95 - wx, 800, 230 * U), 800), INK, "left", enter=1.32, t=t, by="letter", dur=.5)
    character(c, x, y, size, sq, look, blink_at(t, .78, 2.0), t); c.restore()
    if p > 0:                                                # the eye is a window
        w, h = ew * k * z, eh * k * z; q = clamp(max(w / W, h / H) * 1.1, .06, 1); o = skia.Path(); o.addOval(rect(cx - w / 2, cy - h / 2, w, h))
        c.save(); c.clipPath(o, True)
        with layer(c, smooth(seg(p, .02, .3))): A.draw(c, cx - W * q / 2, cy - H * q / 2, W * q, H * q, t - 2.35)
        c.restore()


def clips(c, t):
    "3.4 to 7.3 s: one camera travels from the first clip to the second; a slow push keeps both alive"
    p = rush(seg(t, 5.0, 5.75)); z = 1 + .05 * seg(t, 3.4, 7.3)
    if p < 1: A.draw(c, -p * W, 0, W, H, t - 2.35, zoom=z)
    if p > 0: B.draw(c, (1 - p) * W, 0, W, H, t - 5.0, zoom=z)
    c.drawRect(rect(0, H * .5, W, H * .5), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, H * .5), skia.Point(0, H)], [rgb("#000000", 0), rgb("#000000", .55 * smooth(seg(t, 3.4, 4.0)))])))
    f = font(FONT, 104 * U, 700); n = len(wrap(LINE, f, W * .84)); base = H * (.89 if WIDE else .76)      # tall films keep clear of the app's buttons
    text(c, LINE, W * (.057 if WIDE else .08), base - (n - 1) * f.getSize() * 1.12, f, "#ffffff", "left", enter=3.55, leave=6.7, t=t, width=W * .84)


def ending(c, t):
    "6.9 to 10 s: the character jumps in, its colour spreads from where it lands, the name rises, it sits on top"
    r = ease_out(seg(t, 7.3, 8.05), 2.4) * math.hypot(W, H); land = H * (.593 if WIDE else .5)
    if r > 0: c.drawCircle(W / 2, land, r, paint(GROUND))
    x, y, up, sq = hop(t, 6.85, W / 2, W / 2, land, 0, .45); y = land + (1 - ease_out(seg(t, 6.85, 7.3), 1.6)) * H * .85 - math.sin(math.pi * seg(t, 6.85, 7.3)) * 160 * U
    f = font(FONT, fit_size(NAME, FONT, W * (.65 if WIDE else .84), 800, 260 * U), 800)
    if t > 7.6: text(c, NAME, W / 2, land + 14 * U + f.getSize() * .74, f, INK, enter=7.62, t=t, by="letter", dur=.6)
    contact_shadow(c, W / 2, land + 6 * U, 300 * U, .3 * seg(t, 7.25, 7.4)); character(c, x, y, 330 * U, sq if t >= 7.3 else -.06, .5 * math.sin(math.pi * seg(t, 8.3, 9.0)), blink_at(t, 8.2, 9.3), t)


def scene(c, t):
    if t < 3.4: hello(c, t)
    elif t < 8.1: clips(c, t)
    if t >= 6.85: ending(c, t)
