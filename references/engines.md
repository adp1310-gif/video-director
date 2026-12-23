# The engines

Two engines draw the picture. Pick one per film in the plan, tell the person in half a sentence why, and use its template. The questions, plan,
storyboard, their yes, sound and checks are the same for both.

| The film is mostly… | Engine | Start with |
|---|---|---|
| their clips and photos, picture inside picture, a character in real footage, things stuck to a tracked screen | **the kit** (`film.py`, Skia) | `starter`, `picture-in-picture` |
| words, app screens, charts, a website, captions, a product in 3D, Lottie or canvas drawings | **HyperFrames** (`index.html`) | `hyperframes` |

Not sure? Footage: the kit. Everything else: HyperFrames.

## What each one brings

| Tool | Does | Comes from |
|---|---|---|
| ffmpeg | reads clips, writes the film, joins sound | installed by the person |
| Skia, through `kit.py` | drawing, type, footage, motion blur | fetched by `uv` |
| OpenCV | tracking, sharpness, measuring | fetched by `uv` |
| HyperFrames | turns a web page into a film, frame by frame, in a headless Chrome | fetched by `npx` the first time |
| GSAP | timing and easing inside HyperFrames | loaded by the template |
| Three.js | real 3D inside HyperFrames | loaded by the template |
| Whisper | transcripts | optional |
| Kokoro or ElevenLabs | voices | `sound.py`, see `voice-and-sound.md` |

HyperFrames needs Node.js 22 or newer (`doctor` checks), and internet for the first run, GSAP, Three.js and fonts. Say before the first use
that it downloads a browser of a few hundred MB. It is a separate open-source project (Apache 2.0, github.com/heygen-com/hyperframes).
`director.py` uses the release it was tested with; `HYPERFRAMES_CLI=hyperframes@latest` picks another. It switches HyperFrames' usage reports off
unless the person sets `HYPERFRAMES_NO_TELEMETRY` themselves. If you call `npx hyperframes` directly, set `HYPERFRAMES_NO_TELEMETRY=1` too.

## A HyperFrames film

```bash
uv run <skill>/scripts/director.py new my-film --template hyperframes      # --size 1080x1920 for reels
uv run <skill>/scripts/director.py board my-film                           # the same storyboard sheets
uv run <skill>/scripts/director.py render my-film --draft
uv run <skill>/scripts/director.py render my-film                          # after their yes; stops on mistakes HyperFrames finds
```

`stills`, `strip`, `compare`, `check` and `sound.py mix` work too. Two differences: `--redo` isn't available (the film is drawn whole), and scene
times are written by hand in both `index.html` and `plan.json`, so change them together.

The template is a 10.6 s product film: a line, a phone in real 3D that we fly into, a number with a chart, the name. Colours are at the top of
`index.html`, each scene is a file in `compositions/`.

**The rules that keep it correct:**

- Every frame is worked out from the time alone, because frames are drawn out of order. No `Date.now()`, timers, `requestAnimationFrame`
  loops, endless repeats, or `Math.random()` without a seed.
- One paused GSAP timeline per scene, registered last: `window.__timelines["scene-id"] = tl`. The id is the same on the mount in `index.html`, on
  the scene's root and in that line.
- `fromTo` instead of `from`. Move things with transforms or `clip-path`; `left`, `top`, `width` and `height` snap to whole pixels and stutter.
- Anything timed has `class="clip"`, `data-start` and `data-duration`. Never call `play()` on media.
- Three.js, canvas and p5 draw in an `hf-seek` listener from `e.detail.time`, which is film time: subtract the scene's start.
  Loading goes in `window.__hf.buildReady["scene-id"]`, a promise, so no frame is taken too early.
- Measure text once, when the scene is set up, not while it moves.
- End a scene on one flat colour or shape and start the next one on exactly that. That's how the template hides its cuts.

**Their clips:** `clip my-film video.mov --name desk --seconds 2.5` also writes `media/desk.mp4` and prints the `<video>` line to paste.

**3D:** one hero object, one light from the side, a soft shadow under it, a camera that goes somewhere. For a real product, load their
model with `GLTFLoader`, or put a real screenshot on the screen.

**Ready-made parts:** `npx hyperframes@0.9.102 catalog --query "bar chart"` searches a few hundred transitions, charts, captions and cards;
`add <name>` puts one in the film folder as code you can change. Restyle it: an untouched part looks like everybody else's.

**More depth:** HyperFrames has its own skills for motion, captions, charts and 3D. If they're installed, read `/hyperframes` before a bigger
film. If not, the person can add them with `npx skills add heygen-com/hyperframes --all`. In this skill's projects, the plan and the yes still come first.

## Both in one film

A title, chart or 3D shot from HyperFrames can lie over real footage in a kit film. Build it with a see-through page (`background: transparent`), then:

```bash
npx hyperframes@0.9.102 render my-title --format png-sequence --fps 30 --output my-film/media/title
```

and draw it like any clip: `Media("media/title", fps=30, loop="hold").draw(c, 0, 0, W, H, t - 3.0)`.
The other way round, render the kit film and use the finished file as a `<video>` in the page.

## Something else

If the person already works in After Effects, Remotion or Blender, the questions, plan and checks work the same way. Build in that instead.
