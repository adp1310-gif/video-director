# Motion: graphs, layers, transitions

Read this before animating. `craft.md` says how a film should feel; this is how to get there, layer by layer.

Contents: speed graphs · which curve · what each layer gets · transitions · loud and quiet

## Speed graphs

An editor doesn't judge a move by where it starts and ends, but by its **speed graph**: a smooth hill, never a cliff. Look at yours:

```python
GRAPHS = {"camera": (cam.at, 0, 6), "title": (lambda t: CURVES["snap"](seg(t, 1.2, 2.0)), 1, 2.2)}     # name: (function of t, from, to), in film.py
```
```bash
uv run <skill>/scripts/director.py graph my-film        # value on top, speed below, and a warning where the speed jumps
```

For someone else's film, or a finished file of ours, `motion.py layers` draws the same graphs from the picture itself (`breakdown.md`).

- **A hill** is right. Its top is where the eye is pulled, so put the beat, the cut or the reveal there.
- **A cliff** at the start is fine for something that comes in from outside the frame or out of a mask. Anywhere else it's a jerk.
- **A valley to zero** in the middle means the move stops and starts again. Make it one move: `Flow([(0, 1), (1.2, 1.4), (3, 6)])` runs one value
  through all the points without stopping, `Speed([...])` draws the camera's speed directly.
- **A kink** is where two moves meet at different speeds. Let the second start with the speed the first one ends on.

HyperFrames films use GSAP names: `power3.out` for snap, `power2.inOut` for smooth, `expo.inOut` for late, `sine.inOut` for glide. One long tween
or a `keyframes` tween with `easeEach: "none"` and one ease on top, instead of several tweens in a row on the same property.

## Which curve

| Curve | Graph | For | Usual length |
|---|---|---|---|
| `ease_out` | fast, then a long landing | anything arriving | 0.4–0.7 s |
| `snap` | there almost at once, very long landing | titles, cards, buttons | 0.6–0.9 s |
| `ease_in` | gathers speed, gone | anything leaving | 0.2–0.35 s, about half of the arrival |
| `smooth` | slow, fast, slow | things and cameras going from A to B | 0.6–1.2 s |
| `glide` | the same, softer | short, small moves | 0.3–0.6 s |
| `late` | waits, rushes, lands long | big reveals, flying into something | 0.8–1.4 s |
| `rush` | drifts, rushes, drifts, never stops | one shot flowing into the next | 1–2 s |
| `settle`, `spring` | goes past and comes back | things with weight that really hit or snap: a sticker, a ball. Never text blocks or cameras | 0.4–0.8 s |
| `linear` | flat | only what has no start or end: a turning record, a ticker | – |
| `bezier(x1, y1, x2, y2)` | any | copying a curve from a reference or a graph editor | – |

Bigger things move slower than small ones. One film uses three or four curves, always for the same kind of thing: that is what makes it feel designed.

## What each layer gets

Take the frame apart from back to front, and ask of each layer: what does it do here, how does it arrive, what keeps it alive, what makes it
belong? Most layers need one effect. Many need none.

| Layer | Makes it better | Makes it cheap |
|---|---|---|
| **Background** | one colour or a very soft gradient that drifts over the whole film; blur when something stands in front of it | patterns, particles, a grid because it looked empty |
| **Footage, photos** | slow push of 2–5 %, an honest crop, real colours, rounded corners only when it's a card | filters, borders, glow |
| **Cards, screens** | soft shadow, 2–6° of tilt that comes back to flat, moving a little more than what's behind them | hard shadows, heavy bevels |
| **Flat drawn shapes** | a shape that does something: draws itself (trim the line), grows from the point that caused it, turns into the next thing; parts offset by 2–4 frames | everything scaling up from the middle at the same time |
| **Text** | words that are simply there, one by one on the voice, while the camera moves; the one important word typed, sliding or in the accent colour | every line climbing up and fading in, glow, outlines, bouncing letters, blur-and-zoom |
| **Logo, numbers** | exact, still, clean space; a number counts up and lands with `ease_out` | spinning, shine |
| **Hero** | the sharpest, brightest, last to stop. Contact shadow if it stands on something | sharing the stage with two others |
| **Whole picture** | motion blur from the camera (the kit does it), a little grain on flat colours if the look asks for it | vignettes, fake light leaks, glitches with no reason |

Depth comes from moving layers differently: background 0.3×, middle 1×, front 1.6× of the camera move.

Three to five layers are enough. If you can switch an effect off and the frame is no worse, leave it off.

## Transitions

A transition is one move that belongs to both scenes. Pick it from the meaning, not from a list:

| Between the scenes | Use |
|---|---|
| the next one is inside this one (screen, door, eye, letter) | `join(…, "window", window=(x, y, w, h))`: the camera flies in and it's already playing |
| the next one is beside, after, on the other side | `join(…, "push", way=(1, 0))`; 0.25–0.35 s makes it a whip |
| a new chapter | `join(…, "cover", color=…)`: a colour of the film sweeps over |
| the same thing, somewhere else | match cut: `match()`, see `recipes.md` |
| the opposite | a hard cut on the beat |

```python
join(c, t, 3.2, .8, office, screen, SIZE, "window", window=(1200, 560, 400, 225))     # office(c) and screen(c) draw the two scenes
```

- **Hand over the speed.** What moves right keeps moving right after the join, at the same speed. If the old scene stands still at the join
  and the new one starts from zero, that's two slides.
- Both scenes keep playing during the move. The most important thing in the new scene arrives as the camera lands, not after.
- The fastest moment hides the change: put it in the middle of the join and on the beat.
- One kind of transition carries the film and appears two or three times. The special one is used once, at the turn.
- Look at every join with `strip`, frame by frame. Any frame that's empty, doubled or standing still is a mistake.

## Loud and quiet

For every shot decide which one it is, and write it in the plan as `"level"`: `"quiet"` or `"loud"`.

- **Quiet:** one thing on a clean ground, one slow move. For the line that matters, a feeling, a face, a name, a number to believe.
- **Loud:** many layers, fast cuts, 3D, a camera that flies. For energy, scale, chaos, surprise, the moment the music opens up.

A loud moment needs a quiet one before it, or nobody notices. In 30 seconds, one or two loud peaks are plenty. Ask of each loud
shot: *does it say the line better than a plain picture would?* If yes, go all the way. If no, make it quiet.
