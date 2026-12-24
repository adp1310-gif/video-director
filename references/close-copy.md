# Following a reference closely

Contents: the order that worked · joins · effects with numbers · **how the words move** · **the surface** · **your subject, not theirs** · things that have to look real · sound · what not to take

How "Now you can break it" was made: a 39 s launch film for a hackathon that follows a 37 s app launch film effect by effect, with its own words,
pictures and screens. Its code is in `examples/break-it/`.

**The first try was rejected in one line: "not even close, 1 % of the reference."** It had the same words in the same order and the right cuts. What it
didn't have was everything people actually feel: the font, the trails behind words, flashes, pictures inside the letters, clicks, zooms, and scenes
that grow into each other. The order of the shots is the easy tenth. The rest of this page is the other nine.

## The order that worked

1. **Font first.** Cut out ten big letters from sharp frames (`a g R t y 1 ’` tell the most) and lay candidates over them at the same height. Compare
   widths, not impressions: word width ÷ capital height should agree within 1 %. Then ask the person: the same font (name, price, where), a free
   look-alike, or their own. A maker's trial version is fine for a draft, not for posting.
2. **Script line for line.** Same number of lines, same length of line, same job for each. If theirs never explains the product, neither does ours.
3. **Study every frame,** not a sample. Write down for each layer, in reference seconds: position, size, blur, opacity, colour, trail.
   Fast moments last 2–4 frames; at one frame in three you'd never know they exist.
4. **Draw every frame from its time alone.** `draw(r)` with r = seconds in the *reference*. Then the measured numbers go straight into the code and
   both films can be compared at the same moment.
5. **Type the measured points in, don't pick an ease.** `Flow([(27.18, 1), (27.24, 1.036), (27.32, 1.055), …])` in the kit (`curve()` in the
   example) runs one smooth line through them. That is the whole secret of "it moves like theirs".
6. **One scene at a time:** build, sheet, fix the first difference, sheet again. Two or three rounds each. Only then the next scene.
7. **Join them with overlap,** see below. Render. Check. Then show it, with a side-by-side video as proof.

```bash
uv run <skill>/scripts/match.py sheet ref.mp4 ours.mp4 --out sheet.jpg --from 8.4 --to 9.2
uv run <skill>/scripts/match.py check ref.mp4 ours.mp4 --scenes 0,5.2,8.9,12,16
uv run <skill>/scripts/match.py video ref.mp4 ours.mp4 --out side_by_side.mp4
```

If a voice makes our opening longer than theirs, let one still moment take the difference and use `--shift "0:0.92,5.24:1.24"`. Every movement keeps
its real length.

`check` reads: rhythm above 0.85 and amount between 0.7 and 1.4 is close. A lower number isn't always wrong (our end card says more than theirs), but
you must be able to say why. A jump they don't have is a pop: fix it.

## Every cut carries a movement

The person asked for this twice, so check it at each join. What leaves is still moving when the next thing arrives, and the next thing starts with
that speed and direction.

| Join in the film | How |
|---|---|
| words → symbol | the line shrinks faster and faster into the middle; the symbol flashes white in the same spot, a little too big, and settles |
| symbol → next line | the symbol swells until its colour fills the frame for two frames; the first word is already on it |
| 3D scene → next line | the camera flies past the object: it leaves through the top, the floor through the bottom, both blurring; the new words come from the same point |
| line → pop-ups | the first pop-up opens *inside* the sentence and pushes the words apart |
| app card → next line | the card goes up, blurred; the line comes up from below at the same speed, slanted, and straightens |
| white → colour | the colour rises from the bottom: 90 % of the way in 0.2 s, the last 10 % in 0.6 s |

In code: two scenes are drawn at once for 0.2–0.3 s (`film.py` in the example).

## The effects, with numbers

Times are at 25 frames a second. Where to read the code: `s1`–`s6.py`.

- **Word by word (s1).** Each word is alone in the middle, on the voice. It starts at 60 % brightness, 20 px low, and is there after 3 frames. The size
  grows with each word. Brightness flickers a little every frame, never evenly.
- **A line rushes at us (s1).** From 31 % to 90 % size in 5 frames, the rest takes half a second. **Trail:** 5–6 solid copies of where it was during the last
  0.03–0.05 s, oldest first. Not a blur: copies.
- **Pictures behind and inside the letters (s1).** Very fast cuts, 2–4 frames each. Every picture starts overexposed and blurred and is sharp two
  frames later. The words stay still on top and turn everything under them into its negative (blend mode Difference).
- **A person as light (s1).** One frame before the shot, the shape of the person is there as a plain white, soft silhouette.
- **Break-up into text (s1).** Two frames: the picture in big blocks and shifted strips, then one almost empty frame, then the word, 27 % too big,
  settling in two frames.
- **Click (s2, s4).** The hand comes from below, small, and arrives before anything happens. Button 6 % smaller for 3 frames, colour spreads from the
  fingertip, a thin ring runs outward, and what the click makes comes out of the button.
- **Flat scene becomes 3D (s2).** The floor tilts back round the button while the object rises. Words lying on the floor tilt with it.
- **Pop-ups (s3).** Wide first: small inside the sentence. Then the camera moves in 3× in 4 frames, with the next one sliding in from below.
- **Number (s3).** Counts fast, slows down at the end, turns away in space (about 57°), and its chart draws itself in the space that makes.
- **App screen (s4, s5).** Never the whole card in the middle. Come in close, at an angle, with a coloured light on the edge, and let the rest run off the
  frame. The chosen row grows, everything else fades and goes the other way.
- **A word opens (s6).** Its two halves move apart, five logos pop up in the gap from the middle outward, 0.045 s apart, each with a soft ring;
  then it closes and pushes the rest of the sentence out to the right.
- **Nothing stands still.** A line that waits still grows about 1 % a second.

## How the words move

"The room" (55 s, a film for a community that follows a product film effect by effect) was nearly done when the person said: *"the text coming in from down to up looks odd, through the
whole video it's like the odd one out."* Every line faded in, climbed from below and pushed the line aside for each new word. It looked normal to us. Measured, word by word:

| | Original | Ours |
|---|---|---|
| A word arrives | complete, in one frame, at full brightness | faded in |
| Up and down | the opening words don't move; one stressed word in a line slides 13–40 px | every word climbed |
| Sideways | words and picture glide together, once, 0.7 s, fast then slower (`(1-u)³`) | the line was shoved again for each word |

```bash
uv run <skill>/scripts/words.py track ref.mp4  --from 3.5 --to 4.2 --word "the=30%,44%,11%,11%" --word "only=41%,44%,14%,12%" --out theirs
uv run <skill>/scripts/words.py track ours.mp4 --from 3.5 --to 4.2 --word …                                                       --out ours
uv run <skill>/scripts/words.py compare theirs.json ours.json --out graph.png
```

- **Lay the line out complete, then show its words one at a time in their final places.** Nothing has to move over.
- **Let the camera do the moving.** Zoom the picture in a little so there's room at the sides, and shift picture and words by the same amount.
- **Slide one word, not all.** 0.42 s, `(1-u)³`: fast at first, slowing evenly to a stop.
- **Different scenes, different ways.** In this reference: old footage pops, white pages type one word, the later lines rise a fifth of the letter height. Measure one line of each kind.
- **Nothing on top of an arriving word.** A white flash over the first word of a scene turns it grey. Put the flash behind it.
- **Words and camera move on every frame,** also where the footage only changes 12 times a second. Stepped text was sent back as "low FPS", even though the reference does it a little.

## The surface

The first version had every cut on the right frame and looked digital. The next one had so much grain and wobble that it was worse: *"too much effect, and on the text it should not be that
evident."* Right is what the original has, scene by scene:

- **Measure it per scene, don't pick a number by eye:** `match.py look ref.mp4 ours.mp4 --at 2.4,8.2,16,40 --out look.jpg`. It names what is off and puts full-size
  close-ups side by side. In this film old footage had edges 3–4 px wide, a darkest tone of about 14 and visible grain; white pages, graphics and the ending had nothing at all.
- **It goes on last, over the finished picture, and lightly.** In `film.py`: `def finish(t): return dict(soft=3.5, black=14, white=240, grain=5, sway=0)`; other values per scene, and `None` where the
  original is clean. Letters stay straight and easy to read.
- **Don't leave one scene out.** The one shot without it is the one that looks "just thrown on".
- **Real footage has stepped time.** Old clips, paper and hand-made parts often change only 10 or 12 times a second. That belongs to them, not to the words and not to the camera.
- **A thumbnail hides all of this.** Contact sheets are for order and rhythm. Judge surface, paper and edges at full size.

## Your subject, not theirs

Copy what a scene *does*, not what it shows. The original of "The room" sells an app, so its middle is app screens. Ours is about a community. Its first version had invented app
screens in the same places, and the answer was *"this is a community, this is not a SaaS platform"*. The second had food carts nobody had asked for, and they went as well.

For each scene write one line first: **"This scene makes people feel … by …"**. Then find something from your own world that does the same job at the same time, with the same
kind of movement:

| Their scene | Its job | Ours |
|---|---|---|
| Rows of customer data | lots of them, all waiting | a wall of handwritten notes nobody ever acted on |
| Their product on a clean page | see it, plainly | real photos from the events, stacking up on a white page |
| Thousands of tiles seen from above | this is much bigger than you thought | those photos shrink into a city's lights, then a country, then the Earth |

- **Real beats invented.** Ask for photos and clips of the actual thing. They carry a middle better than any clever stand-in, and nobody has to be drawn.
- **Don't add a subject nobody mentioned.** A new object, place or food in the story is a new idea: ask first.
- **Shorter is allowed.** The original runs 90 s. One plain line and a quick jump to the point made ours 55 s, and better.

**One long pull-back is one speed curve.** From a photo to the Earth every layer follows the same zoom, and layers change over by zoom depth, not by time. Two layers with their own timing make it jerk.
`match.py check` finds the single frames where something pops.

## Things that have to look real

Paper, tape, pens and photos fail in the same few ways:

| Looks fake | Looks real |
|---|---|
| a regular zigzag as a torn edge | long soft drift, tiny fibres, two or three small nicks; no teeth |
| flat colour, same shadow all round | cloudy tone, folds with a lit side and a dark side, light from a window falling across it |
| everything sharp | one strip in focus, the rest softly out of it |
| a handwriting font set in a straight line | every letter a little higher, bigger, more tilted than the last; the pen presses and lets go |
| tape hanging beside the paper, moving when the photo changes | tape across the corners, half on the paper and half on the wall; paper and tape are one fixed thing, only the photo in it is swapped |
| a word floating over a taped photo | the word stands behind the paper's edge and is uncovered as the picture backs away |
| light that shines through objects in front | light that stops behind what stands in front of it |

- **People:** don't draw them if it would look cheap.
- **Faces:** strings, pins, light beams, ticks and circles stay off them. Check each photo at full size.
- **Labels you invent** never go on real people.

## Before you build version two

When somebody is unhappy with the look, don't render again straight away. Write down what was wrong and why, draw the two or three weakest places new **next to the original**, and one
finished frame for every new scene. Get the yes on those. Then animate, hero moment first.

**"It looks odd, I can't say why" is a measurement waiting to happen.** Take that one element, track it in both films, draw the two graphs. The reason is usually on the first sheet.

When you replace a drawing, check that the film really uses the new one: look at that second in the *film*, not at your test picture. Once the old one was still being called.

**A fault never lives in one place.** For every note you get, list every other scene with the same material, movement or light, fix the shared code, and look at each of those scenes again.
Then compare the new version with the last one frame by frame: only what was asked for may have changed.

## The sound

First say it once: the reference's track is somebody's song. Posts can be muted or taken down, and ads need a licence. If they still want it:

- **Usually the voice is only in one part.** Everywhere else use their sound untouched and in step; `match.py check --same-sound` should
  say 0 ± 5 ms.
- **Spoken part:** separate it (`demucs -n htdemucs_ft --two-stems vocals`, several hundred MB the first time, ask) and use the part without the voice. Look at
  the voice part too: a whoosh or a clap often ends up in it, so put that back. Run a transcript over the result: no word may be left.
- **If our opening is longer:** stretch only the steady pad under the words, take one clean click out of the original and put it on *our* words. Slip the rest into place inside
  a riser or noise, with a 0.05 s crossfade, never inside a beat.
- **Voice:** several takes; pick the one whose phrase lengths fit the picture. Cut it in the pauses, put each phrase on its words, change speed by 8 % at
  most. **Same loudness against the music as theirs, in LUFS.** Matching plain level (RMS) left ours 5–6 dB too loud, because it is a brighter voice.
- **Encoding:** measure the peak of the finished mp4, not only of the wav. ffmpeg's own AAC encoder once made a +4 dB crackle out of a clean −3 dB mix. On a Mac use `-c:a aac_at`.

## What not to take

Their logo, footage, characters, screens, names and words. Movement, rhythm, type size and light are craft. Say in the hand-over what still differs, which font
needs a licence, and credit the film you followed.
