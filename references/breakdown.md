# Taking a reference apart

The person sent this video because something in it works on them. Find out what, precisely enough to rebuild the feeling.
Judging fast moments from a few stills is how copies end up with the right colours and the wrong soul.

## Measure

```bash
uv run <skill>/scripts/breakdown.py analyze "<link or file>" --out my-film/reference
```

One to three minutes for a one-minute film. It writes `facts.md` (cuts, shot lengths, palette, loudness, tempo, transcript),
`sheets/`, and `stills/`. For long videos add `--end 300` and ask which part matters. If a link fails, ask for the file.

## Look

1. `facts.md`, then `sheets/auto_overview.jpg` for the whole arc, then **every** `auto_timeline_*` sheet.
2. Zoom, every frame, on: the first 3 seconds, the ending, one of each way text arrives and leaves, each different
   transition, each effect, and everything under "Look closer here" in `facts.md`.
   ```bash
   uv run <skill>/scripts/breakdown.py zoom my-film/reference --from 2.9 --to 3.6
   ```
3. Measure the two to five moves that give it its character, so you know the real curve and length:
   ```bash
   uv run <skill>/scripts/breakdown.py track my-film/reference --at 3.5 --box 15%,20%,14%,9% --from 3.1 --to 4.0
   ```
   Open the picture it saves and check the box followed the right thing.
4. If it's cut to music, get the song's beat and write down which beat every move starts and lands on:
   ```bash
   uv run <skill>/scripts/sound.py beats my-film/reference/<video>
   ```

`breakdown/what-to-look-for.md` lists the questions for each part of a film. For a full written report, follow
`breakdown/report-template.md`. Keep what is measured, what you saw and what you guess apart.

The cut counter can take a fast zoom for a cut. In films built from one long camera move, count the real cuts yourself on the sheets
and correct them with `--drop-cuts`.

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

## Making ours look like it

What people notice when a copy is off, in this order: motion curves, type (weight, spacing, size), shadows and edges, texture,
colour, how much is on screen. `director.py compare my-film reference.mp4 --pairs 1.2=1.0,16.5=9.2` puts theirs above
yours. Fix the first difference you see. Repeat until you have to look for one. For drawn or generated pictures, attach real frames from the reference as style
examples; words alone don't carry a style.

Copy the craft. Their footage, characters, logo, words and song belong to them.
