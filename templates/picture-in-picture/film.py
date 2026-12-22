"""Picture inside picture: one endless pull-back. Each clip turns out to be playing on a screen inside the next one,
and at the end the last one becomes a tile in a wall that turns into the name (or cuts to a plain card with it).
Change the settings; the camera does the rest. After changing them: director.py plan <folder> --times
Good clips for this have a screen, laptop, phone, poster or window in them. See references/recipes.md."""
from kit import *

SIZE, FPS = (1920, 1080), 60
W, H = SIZE                                                 # any shape works; the pictures inside have the same shape as the film
U, WIDE = min(W, H) / 1080, W > H * 1.2
GROUND, PAPER, NAME, FONT = "#101012", "#FFFFFF", "YOUR NAME", None
BEAT = 60 / 120                                             # seconds a beat: 60 / the song's tempo. Every arrival lands on a beat
EVERY, FIRST = 2, 3                                         # beats per picture, and for the first one: a face needs a moment
ENDING = "wall"                                             # "wall" = tiles become the name | "card" = hard cut to one colour and the name
CARD, CARD_BEATS = "#1C2BFF", 6
# innermost first. (clip or photo, where the previous picture sits: centre x, centre y, width as fractions; None = use its track,
# and, if a wide clip is cropped into a tall film, the point to keep in view as a third item: (.7, .5))
SHOTS = [
    ("media/01", None), ("media/02", (.30, .42, .30)), ("media/03", (.66, .38, .26)), ("media/04", (.45, .35, .24)),
    ("media/05", (.70, .44, .28)), ("media/06", (.38, .40, .22)), ("media/07", (.58, .34, .26)), ("media/08", (.50, .36, .22)),
]
M = [Media(s[0], focus=s[2] if len(s) > 2 else (.5, .5)) for s in SHOTS]
PULL = PullBack(list(zip(M, [s[1] for s in SHOTS])), [0] + [(FIRST + i * EVERY) * BEAT for i in range(len(SHOTS) - 1)], SIZE)
WALL = PULL.starts[-1] + BEAT                               # the last picture is read, then becomes a tile (or the cut)
OPEN, TURN, WORD = WALL + 3 * BEAT, WALL + 4 * BEAT, WALL + 7 * BEAT
DUR = round(WORD + 5 * BEAT if ENDING == "wall" else WALL + CARD_BEATS * BEAT, 2)
MARKS = PULL.marks(round(WALL, 2)) + ([(round(WALL, 2), round(OPEN, 2), round(mix(WALL, OPEN, .55), 2)), (round(OPEN, 2), DUR, [round(OPEN + .5, 2), round(WORD + .4, 2), DUR - .4])] if ENDING == "wall" else [(round(WALL, 2), DUR, DUR - .5)])
N = 20 if WIDE else 30                                      # tiles across
CW, CH, GAP = W / N, H / N, 4 * U if WIDE else 3 * U


def letters():
    "the name as one shape across the middle"
    L = [NAME] if WIDE else NAME.split(); f = font(FONT, min(fit_size(s, FONT, W * (.72 if WIDE else .84), 900, 420 * U) for s in L), 900); p = skia.Path()
    for i, s in enumerate(L):                               # a tall film gets one word a line, so the letters stay big
        x = W / 2 - f.measureText(s) / 2; y = H / 2 + f.getSize() * (.36 + .92 * (i - (len(L) - 1) / 2))
        for g, w in zip(f.textToGlyphs(s), f.getWidths(f.textToGlyphs(s))):
            q = f.getPath(g)
            if q: p.addPath(q, x, y)
            x += w
    return p


SHAPE = letters(); BOX = SHAPE.computeTightBounds()
_r = random.Random(4)
TILES = [(W / 2 + q * CW, H / 2 + r * CH, q, r, _r.randrange(len(M)), _r.random()) for r in range(-N * 13 // 20, N * 13 // 20 + 1) for q in range(-N * 13 // 20, N * 13 // 20 + 1)]


def tile(c, x, y, q, r, k, t, turn=1.0, white=False):
    if turn < .01: return
    w, h = CW - GAP, CH - GAP
    with at(c, x, y, sx=turn):
        if white: c.drawRect(rect(-CW / 2 - 1.5, -CH / 2 - 1.5, CW + 3, CH + 3), paint(PAPER))
        elif q == r == 0 and t < TURN:
            c.scale(w / W, w / W); c.translate(-W / 2, -H / 2); c.clipRect(rect(0, 0, W, H), True); PULL.inside(c, len(M) - 1, t)
        else: M[k].draw(c, -w / 2, -h / 2, w, h, t - WALL + 1)


def wall(c, t):
    p = seg(t, WALL, OPEN); z = (W / (CW - GAP)) ** (1 - (.93 * smooth(p ** .85) + .07 * p)); s = 1 + .03 * smooth(seg(t, OPEN, DUR))
    c.save(); c.translate(W / 2, H / 2); c.scale(z * s, z * s); c.translate(-W / 2, -H / 2)
    if t < OPEN:
        for x, y, q, r, k, n in TILES:
            if not c.quickReject(rect(x - CW / 2, y - CH / 2, CW, CH)): tile(c, x, y, q, r, k, t)
        c.restore(); return
    for x, y, q, r, k, n in TILES:                          # tiles outside the letters turn away, from the middle outwards
        g = seg(t, OPEN + math.hypot(x - W / 2, y - H / 2) / max(W, H) + .06 * n, OPEN + math.hypot(x - W / 2, y - H / 2) / max(W, H) + .06 * n + .22)
        if g < 1: tile(c, x, y, q, r, k, t, math.cos(math.pi / 2 * smooth(g)))
    if t > WORD + 1.15: c.drawPath(SHAPE, paint(PAPER)); c.restore(); return
    c.save(); c.clipPath(SHAPE, True); c.drawRect(rect(0, 0, W, H), paint(GROUND))
    for x, y, q, r, k, n in TILES:                          # tiles inside the letters turn over to white, left to right
        if BOX.left() - CW < x < BOX.right() + CW and BOX.top() - CH < y < BOX.bottom() + CH:
            a = WORD + .7 * (x - BOX.left()) / BOX.width() + .08 * n; g = math.cos(math.pi * smooth(seg(t, a, a + .34))); tile(c, x, y, q, r, k, t, abs(g), g < 0)
    c.restore(); c.restore()


def card(c, t):
    c.clear(rgb(CARD)); f = font(FONT, fit_size(NAME, FONT, W * (.6 if WIDE else .84), 800, 300 * U), 800); s = 1 + .025 * ease_out(seg(t, WALL, DUR), 2)
    with at(c, W / 2, H / 2, s): text(c, NAME, 0, f.getSize() * .36, f, PAPER, enter=WALL + .12, t=t, style="type", step=.05, caret=False)


def scene(c, t):
    if t < WALL: PULL.draw(c, t)
    elif ENDING == "card": card(c, t)
    else: wall(c, t)
