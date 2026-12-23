# Following a reference closely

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
