# Recipes

Effects that carry a whole film, and the details that make them work.

## Picture inside picture (`--template picture-in-picture`)

One endless pull-back. Each clip turns out to be playing on a screen inside the next.

- **Choosing clips:** each needs a place for the previous one: monitor, laptop, phone, projector, poster, window, whiteboard. Best at
  15–30 % of the frame width. Smaller and the pull-back gets violent; larger and there's no surprise.
- **Screens filmed straight on.** The inner picture is an upright rectangle. On a screen seen from the side it leaves a sliver of the real
  one showing, so choose another clip or a smaller box inside it.
- **Clip length:** each picture is on screen for about four beats plus the pull-back, so 2–2.5 s is enough. That's about 30 MB a clip.
- **Order:** open close on a person who is talking. Alternate close and wide, light and dark. Never two clips of the same place in
  a row. End on the biggest group.
- **Stuck to the screen:** in moving clips, `track` the screen and pass `None` as the hole so the picture follows it. Keep the box
  just inside the screen's edge so the real frame shows around it.
- **The camera:** `rush`: a slow drift, a rush that peaks at about 40 % of the way, a long settle, no stop. About two beats per
  picture. Start the next pull-back before the last one has quite arrived.
- **Both play:** the inner clip keeps running while it shrinks. Photos drift slowly.
- **Check every pair** at full size for something from one picture landing on a face in the other.
- **Ending:** two are built in. `ENDING = "card"` cuts hard to one flat colour on the song's drop and the name is typed in.
  `ENDING = "wall"`: the last picture becomes one tile among hundreds, the tiles outside the letters turn away, what's left spells the
  name, and the letters turn over to solid colour when the music hits.

## A character enters real footage

- Start with the character alone on a plain background; it does one friendly thing in under 3 seconds.
- **Go in through its eye:** the eye becomes a window with the clip already playing in it. Zoom in ratios, move the eye to the middle
  during the first 70 % of the move (`--template starter` does this).
- **Put it in the room:** track a table, step or floor. Contact shadow, right size next to people, and slightly softer than the
  footage is sharp.
- **It leads the camera:** it hops out of the frame, the camera goes after it, and the next clip is the next place.
- **Out again** the way we came in: pull back out of the eye, and the character becomes the logo.

## A shape becomes a window

A letter, logo part, ball or drop swells until its inside is the next clip. Draw the clip under a clip path of the shape. Start the clip
moving before it fills the screen. Good for four to six fast changes in a row, each a step higher in the music.

## A wall of clips becomes a logo

Small copies (about 5 % of the width) of all clips in a grid. Pre-shrink them: use the same `Media`, the kit picks the small version.
Turn tiles by scaling their width through zero; swap the picture at zero. Spread the turn from the middle or left to right, over 0.6–1.2 s.
Inside the letters draw tiles through the logo's outline, and at the end replace them with the plain shape so no seams show.

## Flash cutting to a loud hit

Six to twelve pictures at 2–4 frames each, all with the subject in the same spot and at the same size, then one that holds. It works only
if something stays the same: eyes at one height, a logo locked in the middle. No bright full-screen flashes more than three times a
second: they can trigger seizures.

## Interface films

Rebuild the screen in layers from real screenshots: background, panel, card, cursor. One continuous camera over it. The cursor arrives before
the click, everything it touches answers within a tenth of a second. Show one job being done, not a tour of the menu. Never invent
numbers or features.

## Cut to music

Get tempo and first beat with `sound.py beats`, define `BEAT = 60 / tempo` in `film.py` and write every time as `beat * BEAT`. Moves
*land* on the beat, so they start before it. When the music drops out, the picture gets simple; when it comes back, something big
arrives.
