# The plan and the storyboard

The plan is the only thing the person can judge before the time and tokens are spent, so it has to be complete enough to
picture the film.

## plan.json

`director.py new` puts a filled-in example in the project. Per film: `title`, `idea`, `for`, `where`, `reference`, `keep` (what
we take from the reference), `size`, `fps`, `seconds`, `voice`, `music`, `effects`, `colours`, `fonts`, `need` (a list), `costs`,
`approved`, and `message`: what someone will repeat to a friend. Per shot:

| Field | What goes in it |
|---|---|
| `n`, `from`, `to` | number, start and end in seconds. Shots touch: no gaps, no overlaps |
| `name` | two or three words you can both use to talk about it |
| `see` | what is on screen and what moves, in plain words: who, where, which clip, from where to where |
| `level` | `quiet` or `loud`, see `motion.md`. A film that's loud all the time isn't loud |
| `voice`, `say` | the spoken line; `say` is an optional spelling for the voice ("A I" instead of "AI") |
| `text` | words on screen |
| `sound` | what we hear besides the voice |
| `join` | how it gets to the next shot. If you can't fill this in, the transition isn't designed yet. Write "cut" or "flash" for a real cut, so the checker knows it's meant |
| `ref` | with a reference: which seconds of theirs this shot follows, `[0.7, 2.0]`. `motion.py compare` uses it to put ours next to the original |
| `hero` | `true` on the one shot people will remember. It gets finished first |
| `hook` | shot 1 only: why someone is still here after one second |
| `show` | moments (film seconds) to draw on the sheet. Give two or three for a shot where something changes |
| `image` | a sketch or still to use on the sheet instead of the film's own picture |

If `film.py` has a list `MARKS = [(from, to, best moment to show), …]`, `plan --times` copies the times into plan.json, so the two never
drift apart. The picture-in-picture template does this for you.

`director.py plan` checks that times join, lines fit their shot and every join is named, and writes `PLAN.md`.

## Drawing the boards

`director.py board` draws each shot with the film's own code (`scene()` in `film.py`, or the page in a HyperFrames film). So write a first, rough `film.py`: right clips, right
positions, right words and colours; motion can be simple. Missing clips draw as labelled placeholders. For shots that will be
generated with AI, use `image` with a sketch or an existing still, and mark in `see` that it's a stand-in.

Before showing the sheets, look at them yourself:

- Read only the pictures. Is the story there without the text?
- Read only the words, aloud. Would you say it like that to a friend?
- Does the first picture make you want the second one?
- One thing to look at per frame, big enough on a phone. No overlaps, nothing important at the very edge.
- Do two neighbours look alike? Change one.
- Are all faces clear and uncovered?
- Is every clip good enough at the size it's used? Say now which ones will look soft.

## Showing it

Put the table in the chat and send the sheets as pictures. For example:

> **The idea:** every hackathon is inside a bigger one, and together they're the community.
>
> | Time | What we see | Words | Sound |
> |---|---|---|---|
> | 0–0.7 s | Close on the speaker, mic in hand | – | the beat starts |
> | 0.7–2 s | We pull back: he's on someone's monitor | – | beat |
> | … | | | |
> | 15–18 s | Hundreds of clips turn over and spell the name | the name | the beat stops, one low hit |
>
> **I still need:** two sharper photos (5 and 11 will look soft). **Cost:** nothing.
>
> Does this look good, or would you change anything? I'm showing you this first so we don't spend your tokens building the wrong
> film.

When they ask for a change, redraw and resend only the shots that changed, and say which ones they are.
