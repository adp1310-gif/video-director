# The tools

Everything runs on the person's computer: ffmpeg, Python, and `kit.py`, a small drawing library on top of Skia (the engine Chrome draws with).
This page is about films with a `film.py`. The commands also work for HyperFrames films with an `index.html`; see `engines.md`.

## The project

```
my-film/
  plan.json      the plan; PLAN.md is made from it
  film.py        the picture: SIZE, FPS, DUR and scene(c, t)
  sound.json     music, voice and effects with their times
  media/         clips as frames (from `clip`), photos, logos
  sound/         voice, effects, mix.wav
  sheets/        everything to look at
  out/           draft.mp4, film.mp4
```

## Commands

| Command | Use it for |
|---|---|
| `doctor` | first, on a new computer |
| `new my-film --template starter` | start (also `picture-in-picture` and `hyperframes`) |
| `scan my-film <folder>` | contact sheets of all their clips and photos, with dates |
| `words my-film 3 5` | what people say in clips 3 and 5 of the scan. Takes minutes, so pick the clips |
| `clip my-film video.mov --name desk --start 1.2 --seconds 2.5` | frames of the best moment, phone HDR converted |
| `look my-film desk --box .52,.40,.18` | big stills with a ruler: read positions, test a box, pick the best second (also works on a video file) |
| `treat my-film desk --look tv` | bake a look into a copy of a clip: `tv`, `screen`, `burn`, `whip-in`, `whip-out`, see `recipes.md` |
| `graph my-film` | draw the speed graphs of the moves listed in `GRAPHS`, and warn about kinks |
| `track my-film desk --box .52,.40,.18` | follow a screen or table: centre x, centre y, width as fractions of the frame. Read them off `look`. Then look at the sheet it saves |
| `plan`, `board` | check the plan, draw the storyboard |
| `stills my-film 1.5 4` · `strip my-film --from 3 --to 3.8` | look at moments and at motion |
| `compare my-film ref.mp4 --pairs 1.2=3.4,5=6.1` | reference above, ours below |
| `scripts/cuts.py out/draft.mp4 --plan my-film` | both sides of every join, and what carries the viewer across (a script of its own, see `editing.md`) |
| `scripts/motion.py layers <video> --from 3 --to 4.6` | the speed graph of every layer in a moment, measured from the picture (see `breakdown.md`) |
| `scripts/motion.py compare my-film/reference my-film` | ours next to the original: what differs, what isn't smooth, what to change. Repeat after each repair |
| `scripts/words.py track <video> --from 3.5 --to 4.3 --word "the=x,y,w,h"` | how single words arrive: height, sideways and brightness, frame by frame, with the curve. `compare` puts theirs and ours next to each other |
| `scripts/motion.py film my-film` | without a reference: every shot checked for stutter, shaking, stops and kinks |
| `render my-film --draft` | small and quick, allowed before approval |
| `render my-film` | the film; needs `"approved"` in plan.json |
| `render my-film --redo 8-10.5` | after a small change, only those seconds. It keeps the rest as it was, so use it only when nothing else changed |
| `check my-film` | measures the file, makes `sheets/finished_film.jpg` |

`sound.py` has `voices`, `voice`, `beats`, `find`, `get`, `mix` (see `voice-and-sound.md`). Mix before the final render, or render again
afterwards: finished parts are reused, so joining in new sound takes seconds.

**Other shapes:** `director.py new my-film --size 1080x1920` (reels, shorts) or `1080x1080`. All templates arrange themselves for the
shape. For your own scenes, place things for the new frame; don't crop the wide one. Wide clips lose most of their sides in a tall
film, so set `Media("media/x", focus=(.7, .5))` to the point that has to stay in view, and extract 4K clips with `clip --width 3400` so they
stay sharp.

**Time:** a simple film draws in about 4 s for every second of film, picture inside picture in about 13 s with two workers (measured on one
laptop). Run long renders in the background and tell the person how long it will take.

**Slow or small computers:** two render workers at most (`--workers 1` with 8 GB). Frames take about 0.5 MB each. Read the free disk space
from `doctor` first.

`check` says "very fast change" for real pops, but also for a planned cut or a quick reveal. Look at it with `strip` before changing anything.

## Writing film.py

`scene(c, t)` draws the film at second `t` and must give the same picture every time it's asked for the same `t`. No counters, no state, no
`random` without a seed. That's why single frames, boards and re-rendering parts work.

| Part of the kit | What it does |
|---|---|
| `seg(t, a, b)` | progress 0–1 between two times. Everything starts here: `x = mix(200, 900, smooth(seg(t, 1, 1.6)))` |
| `smooth` `ease_out` `ease_in` `settle` `rush` `spring` | the curves, see `craft.md` |
| `snap` `glide` `late` as `CURVES["snap"]`, `bezier(.16, 1, .3, 1)` | more curves, see `motion.md` |
| `Flow([(0, 1), (1.2, 1.4), (3, 6)]).at(t)` | one value through many points without stopping |
| `Speed([(0, .1), (1, 2), (1.4, .1)]).at(t)` | camera from a speed graph: `zoom = 2 ** s.at(t)` |
| `drift(t, seed, size)` | slow hand-held offset for photos |
| `with at(c, x, y, scale, turn):` | draw around a point |
| `with layer(c, a, blur):` | fade or soften a group as one picture |
| `box` `soft_shadow` `contact_shadow` `paint` `rgb` `blend` | shapes, shadows, colour |
| `Media("media/desk").draw(c, x, y, w, h, t, zoom=, focus=, r=)` | a clip, photo or logo filling a box. `t` is seconds into the clip |
| `Media(...).spot(t)` | the tracked surface: centre x, centre y, width as fractions |
| `font("Inter-Bold.ttf", 90)` `fit_size` `wrap` | type |
| `text(c, "Hello", x, y, f, color, "center", enter=1.2, leave=3, t=t, style="rise", by="word")` | text that arrives and leaves. Styles: `pop`, `rise`, `type` (`caret=False` hides the caret), `soft`, `none`. `at=[1.2, 1.4, 1.7]` gives each word its own second from the voice; `slides={"it": 30}` lets one popped word come from 30 px below |
| `join(c, t, start, seconds, before, after, SIZE, "push")` | from one scene to the next in one move: `push`, `window`, `cover` |
| `match(c, photo, circle, x, y, R, turn)` | match cut: the round thing in a photo lands exactly here |
| `PullBack(shots, starts, SIZE)` | picture inside picture |

`c` is a normal skia-python canvas, so anything Skia can do is available. An `overlay(c, t)` function is drawn on top without blur: a name in
the corner, captions.

**A film look over everything:** `def finish(t): return dict(soft=5, black=18, white=240, grain=6, colour=3, lines=.5, sway=.5)`. It runs last, over the whole picture, so words and
footage belong to the same picture. Keep it light: nobody should notice it on the letters, and letters stay straight (`sway=0`) wherever text matters. `soft` is the number of pixels an edge takes at 1080p (1 = digital, 3–8 = film); measure the reference's with `match.py look`.
`lines` are old scan lines in the dark parts. Return other values per scene, or `None` for a clean one. It costs about 0.4 s per frame. Without `finish` nothing changes.

Put the settings (names, colours, times, clips) at the top and give each scene its own function. Let scenes overlap in time, so one
can grow out of the other.
