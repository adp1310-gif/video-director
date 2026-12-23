# Taking a reference apart

The person sent this video because something in it works on them. Find out what, precisely enough to rebuild the feeling.
Judging fast moments from a few stills is how copies end up with the right colours and the wrong soul.

## Measure

```bash
uv run <skill>/scripts/breakdown.py analyze "<link or file>" --out my-film/reference
```

The link is downloaded first, in up to 1080p, with a downloader (yt-dlp) and ffmpeg that the script fetches by itself if they're missing. Never study a reference in a web
player. For several links at once: `fetch.py links.txt --out <folder>`. Some sites want a login: ask the person to send the file. Reading the login from their browser
(`--cookies-from-browser`) needs their clear yes. Never try to get around a robot check.

One to three minutes for a one-minute film. It writes `facts.md` (cuts, shot lengths, palette, loudness, tempo, transcript),
`sheets/`, and `stills/`. For long videos add `--end 300` and ask which part matters.

## Look

1. `facts.md`, then `sheets/auto_overview.jpg` for the whole arc, then **every** `auto_timeline_*` sheet.
2. Zoom, every frame, on: the first 3 seconds, the ending, one of each way text arrives and leaves, each different
   transition, each effect, and everything under "Look closer here" in `facts.md`.
   ```bash
   uv run <skill>/scripts/breakdown.py zoom my-film/reference --from 2.9 --to 3.6
   ```
3. Take the movement apart, layer by layer, in the three to six moments that give it its character. See "The graph of every layer" below.
4. If it's cut to music, get the song's beat and write down which beat every move starts and lands on:
   ```bash
   uv run <skill>/scripts/sound.py beats my-film/reference/<video>
   ```
5. Ask of every cut what pulls you into the next shot. `cuts.py` puts both sides next to each other and measures it (`--crop` if a fixed frame sits around the film):
   ```bash
   uv run <skill>/scripts/cuts.py my-film/reference/<video> --out my-film/reference/sheets
   ```
   For its best five choices, note what breaks without them, when not to do it, and where our film has the same problem (`editing.md`).

`breakdown/what-to-look-for.md` lists the questions for each part of a film. For a full written report, follow
`breakdown/report-template.md`. Keep what is measured, what you saw and what you guess apart.

The cut counter can take a fast zoom for a cut. In films built from one long camera move, count the real cuts yourself on the sheets
and correct them with `--drop-cuts`.

## The graph of every layer

```bash
uv run <skill>/scripts/motion.py layers my-film/reference --from 3.0 --to 4.6 --out my-film/reference/motion --slow 6
```

It reads every frame, follows hundreds of small details, and puts the ones that move together into one layer: the camera, the title, a card. For each layer you get a value graph, a **speed graph**,
the curve with its kit and GSAP name, the length, and anything that isn't smooth. `--slow 6` also makes a film six times slower with the layers coloured and the graph running along.

- **Look at the coloured dots first.** Do they sit on the right things? A wrong layer gives a wrong graph.
- Follow one thing by name: `--element "title=20%,40%,60%,10%@3.5"` (x, y, width, height, and a second when it's sharp).
- The video sits inside a post, a frame or a screen recording? `--crop 0%,0%,100%,45%`. Otherwise the still part is taken for the picture.
- Read across the layers: who starts first, by how many frames, who is still moving when the others have landed. That overlap is most of what feels expensive.
- "probably" means part of the move was hidden by blur or the edge of the frame. "NOT SMOOTH" in a reference can be on purpose: a camera that pushes once per word stops and starts, and that's the idea.
- Fades, colour changes, heavy blur and plain shapes give it nothing to hold. It says how much it couldn't follow. Use `breakdown.py zoom` there and count frames.

`motion.py film <video> --out …` does this for every shot and writes `MOTION.md`, with the curves the film uses most. Allow about four minutes for each minute of film, in the background.

Write what you found into the plan like this, one line for each layer:

> 3.0–4.6 s · camera: grows ×1.3, smooth, 1.4 s · title: from below 12 %, snap, 0.6 s, starts 0.2 s after the camera · card: from the left, ease_out 0.5 s, 3 frames after the title

## Map it (this becomes the plan)

For following it closely, make one row per moment. This table is what makes the first version land:

| Reference time | Beat | What it does, exactly | Why it works | Ours |
|---|---|---|---|---|
| 0.0–0.7 s | 1–2 | close on a face, almost no movement | a person stops the thumb | their speaker, mid-sentence |
| 0.7–2.0 s | 3–5 | pulls back 3.3×, slow start, rush, soft landing | the surprise: it was a screen | same move, their laptop shot |

**If theirs is shorter,** don't squeeze every moment. Keep the opening, the pace of each move and the ending, and take whole moments
out of the middle. With the same song, keep its turn (the drop, the stop) on the same picture change and count back in beats to
find where the song has to start.

For their own story, fill in the last column with *rules* instead: "every pull-back starts slow and peaks at 40 %", "one accent
colour per frame", "text only over black".

Put the same times into plan.json as `"ref": [0.7, 2.0]` on each shot. The comparison at the end uses them.

## Compare and repair

When there is a draft, it goes next to the original, and you repair what's off, before the person sees it:

```bash
uv run <skill>/scripts/motion.py compare my-film/reference my-film --out my-film/compare        # or --map 0-2=0-2.4,2-5=2.4-6
```

1. Open `compare_01.jpg`: theirs above, ours below, both speeds in one graph, and the list of what to change.
2. Fix from the top. NOT SMOOTH always comes first. A line such as "the curve is steady, theirs is out. Use kit snap, 0.80 s" can be used as it is.
3. New draft, same command. It counts the rounds and tells you whether it's getting better.
4. Stop when nothing important is left, or when a round doesn't help any more. Then tell the person what still differs and why.

Use judgement: "theirs has 6 moves here that ours has nothing like" may be the reason ours feels empty, or something the person left out on purpose. The tool compares movement, light, colour and how much is going on. It
doesn't see type, shadows, edges, texture or the idea, and it doesn't listen. Look at those yourself, below.

## Making ours look like it

`scripts/match.py` shows every frame of theirs above ours at the same moments, plays both side by side, and finds pops and scenes with the wrong
rhythm. `close-copy.md` has the whole way of working.

What people notice when a copy is off, in this order: motion curves, type (weight, spacing, size), shadows and edges, texture,
colour, how much is on screen. `director.py compare my-film reference.mp4 --pairs 1.2=1.0,16.5=9.2` puts theirs above
yours. Fix the first difference you see. Repeat until you have to look for one. For drawn or generated pictures, attach real frames from the reference as style
examples; words alone don't carry a style.

Copy the craft. Their footage, characters, logo, words and song belong to them.
