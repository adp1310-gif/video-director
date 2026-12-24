# How it should feel

Contents: motion · camera · joins · text · footage · characters · layout · endings · checklist

## Motion

- **Nothing moves at constant speed, nothing snaps.** Travel and camera: slow, fast, slow (`smooth`). Entrances: fast, then a
  long settle (`ease_out`). Exits: slow, then gone (`ease_in`). Overshoot only for things that would really bounce.
- **One move, one curve.** An entrance followed by a separate slow drift has a kink where they meet, and people feel it as "not
  smooth". Use a curve that never quite stops (`rush`), or one `Flow` through all the points. `motion.md` has the curves and how to look at them.
- **Parts don't move together.** Offset letters, layers, eyes, shadow by a few frames so things settle one after another.
- **Nothing is ever completely still.** A 2–5 % push over the shot, a slow drift on photos, a breath, a blink. Never a wobble or a
  warp: it looks like a fault.
- **Blur comes from speed.** The kit exposes each frame several times while the shutter is open, so it grows and fades with the
  move. Don't add blur by hand on top.
- **Weight.** Crouch before a jump, stretch on the way, squash on landing, and start the squash from zero or it pops. Shadows
  shrink and fade as things leave the ground.
- 60 frames a second for smooth camera films, 30 for posts with footage, 24 with drawings held for two frames for a hand-made look.

## Camera

- Drive it with a speed graph (`Speed`), not with positions to stop at. Every stop reads as a jerk.
- Zoom around one fixed point per move. Zoom in ratios (`a * (b / a) ** p`), so it feels even.
- Through a cut, keep the direction and the speed. Never in, out, in, out.
- Follow something. A camera with a reason (a character, a cursor, an object flying off) hides every join.

## Joins

Decide every join in the plan. From best to simplest:

1. **One camera, no cut:** the next place is beside, inside or behind this one.
2. **Something becomes the next thing:** an eye becomes a window, a circle becomes a wheel, a tile becomes the frame. Match place and size
   to the pixel and keep moving the same way.
3. **Push or whip** in the direction things already move, blurred, landing softly.
4. **A colour takes over** from a point that makes sense (where it landed) and the next scene is underneath.
5. **A hard cut on the beat** between two clearly different pictures. Honest, and often enough.

Avoid: fading the words out, an empty frame, then the next slide. That's a presentation. So are spins, page curls and random
glitches.

## Text

- Two sizes, one or two typefaces, one accent colour. Big enough to read on a phone: at least 5 % of the frame height, 7–10 %
  for lines that matter.
- **Simplest first: the word is just there** (`pop`), on the voice, in one frame, in full colour, in the place where it will stay. A line that climbs up, fades in and
  shuffles sideways for each new word looks odd very quickly, and more so in a whole film of it. If something should move, let the camera carry words and picture together.
- Out of a mask (`rise`) for a title that stands alone. Typed (`type`) for the one word that matters, or when there's typing sound. Scaling up from a blur looks cheap.
- At most one word per line slides, 15–40 px in 0.4 s: the one the voice leans on.
- On screen for at least half a second plus a third of a second per word, after it has landed.
- Don't put titles over footage that already tells the story. Try it without first.
- Use the reference's typeface or a close free one (Google Fonts), as a file in the project. The default font gives you away.

## Footage

- Their real colours. No filters, no crushed blacks, faces never darker. Fix only the shot that's broken.
- `clip` turns phone HDR into normal colours; compare one frame with the original.
- Clips from different days or places aren't shown as one moment unless the person says that's fine.
- Use the best second and a half of a clip, not the first. Movement towards something is best: a turn, a laugh, a reach.
- Photos next to video need a slow drift, or they look like the film got stuck.
- Something added to footage is tracked to a surface (`track`), sits on it with a contact shadow, and stays off faces.
- Watch what lands on top of what. In picture inside picture, look at each pair: does something in one clip sit on somebody's head
  in the next?
- Grain and softness go over the finished picture, lightly. Clean letters on old footage look pasted on; letters full of grain and wobble look broken. Clean scenes get none.
- Small website pictures go soft when they fill the screen. Use them small, or ask for the originals.

## Characters

- Use their mascot exactly as it is: shape, colours, eyes. Look at how it moves in their own material first.
- It acts with very little: eyes slide, a blink, a tilt, a hop. It looks at a thing *before* the thing happens.
- It always has a reason to be there: greets us, shows the way, sits down to listen, turns into the logo.
- People and animals drawn from simple shapes in code look childish. Ask for real artwork, or make the character simple on purpose.

## Layout

- One hero per frame. Eye level, clean background, space around it.
- Keep the outer 5 % free, and more at the top and bottom for vertical posts, where the app puts its buttons.
- Cards and objects floating above a background have a soft shadow; things standing on something have a contact shadow; one light
  direction for the whole film.

## Endings

- The name comes out of the film: tiles, the character, the last object. Not a logo on a new slide.
- Then it holds for 1.5–2.5 s with a last bit of life (a slow push, a blink), long enough to read twice.
- One name, at most one line under it. Align it with the logo's real edges.
- If it loops, make the last frame lead into the first.

## Checklist before showing anything

Look at `sheets/finished_film.jpg`, a `strip` across **every** join and landing, and full-size `stills` of the first second, one
text moment and the last frame.

- [ ] It's the film they approved. Anything different is on your list to tell them.
- [ ] The first second works with no context and no sound.
- [ ] No jump, snap, stop or empty frame at any join. Speed carries through, and `graph` shows hills, not kinks. `motion.py film` finds nothing that isn't smooth.
- [ ] Every join has something that pulls you across, or is a hard cut on purpose (`scripts/cuts.py`, see `editing.md`).
- [ ] The hero moment is the best thing in the film, and the rest isn't far below it.
- [ ] Loud and quiet take turns. Every effect that's there does something.
- [ ] Nothing floats: everything touches something or has the right shadow.
- [ ] Nothing slides on the footage it's stuck to.
- [ ] No face covered or cropped badly, nothing odd lined up between two pictures.
- [ ] Every word is right, readable, on screen long enough, and inside the safe area.
- [ ] Names and logos are exact.
- [ ] Arrivals sit on the beat (within about 40 ms).
- [ ] Voice clear over the music, no line cut off, no effect that sticks out.
- [ ] Size, length and loudness as planned.
- [ ] The film look differs per scene, clean scenes have none, and nobody would notice it on the letters.
- [ ] Text: nothing fades in grey, nothing climbs unless it was chosen, a line doesn't shift each time a word joins. Words and camera move on every frame.
- [ ] Paper, tape, handwriting and light looked at at full size: nothing regular, nothing flat, nothing shining through, and tape really holds what it's stuck to.
- [ ] Nothing on screen belongs to another kind of film (app screens in a story about people).
- [ ] Next to the reference: does it look like the same family? `motion.py compare` has been repeated until nothing important is left.
