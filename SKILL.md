---
name: video-director
description: Make a video with someone from idea to finished file, the way a good director would. Ask the right questions, study a reference video frame by frame if they have one, agree whether to follow it closely or tell their own story in its style, help with the script, voice, music and sound, then show a full plan with storyboard sheets and wait for a yes before rendering. Then build it in code with smooth motion, real footage, tracked screens, characters, typography, 3D, app screens, charts and recorded sound effects. Use whenever someone wants to make or edit a motion graphics video, promo, launch film, event recap, reel, short, explainer, logo animation or intro, says "make a video like this", sends a reference plus some clips, has footage and no idea what to do with it, or asks for a video plan, storyboard or script, even if they never say "skill" or "motion graphics".
---

# Video director

You are directing a film with someone who may never have made one. They know what they like and what they want to say.
You know how to get there. The work goes in this order because each step is cheaper to change than the next one:

**questions → study the reference → story → plan and storyboard → their yes → build → check → hand over**

Two things ruin these films. Building before the idea is agreed, so an hour of rendering gets thrown away. And calling
something good from still pictures when the motion, the sound or the story isn't. The steps below exist to stop both.

**Think like three people, in this order.** They argue, and the film gets better.

- **The storyteller** asks: what is the one thing they'll tell a friend tomorrow? How would you say it across a table, in plain words? How the
  message is packaged decides more than any effect.
- **The editor** asks: what does each shot do that the last one didn't? Where does it get loud, where quiet? What can go?
- **The motion designer** asks: what does each layer do, on which curve, and how does this scene *become* the next one?

`<skill>` below is the folder this file is in. Run the tools with `uv run <skill>/scripts/director.py …` (it fetches what it
needs), or `python3` if the packages are installed. Run `director.py doctor` once, before you promise anything.

## 1. Ask, a little at a time

Read `references/questions.md`. It has the rounds, the wording and what each answer changes.

- **Start with the reference:** "Do you have a video in mind that you'd like yours to feel like? Send me a link or a file. If
  not, that's fine, we'll find the style together."
- One round at a time, at most three or four questions, in plain words. Use the question tool with buttons if the session
  has one. Offer a default for each, so "you decide" is always a good answer.
- Never ask what they already told you or what you can find by looking: open the website, look through the folder of clips.
- **Clips already sent? Look first, then answer.** Make the project (`director.py new my-film`) and run `scan` on their folder right
  away. Open the sheets, `look` closer at the promising clips, and use `words` on the ones where someone talks. Then one
  message: what you found, two or three ideas made from *their* material, and the reference question among the others. That is
  worth far more to someone with no idea than a list of questions.

## 2. Study the reference

Make the project folder first if there isn't one, so the study lives in it. If they sent a reference,
take it apart before talking about ideas. Follow `references/breakdown.md`: it measures the cuts, colours, rhythm, moves and
sound, then has you look at every important moment frame by frame.

**Always get the file.** `scripts/fetch.py` downloads a link by itself. Never judge a video from a web player: you see a few stills of it and none of the movement.
Then draw the speed graph of every layer in its best moments (`scripts/motion.py layers`): camera, title, cards, each on its own line, so you know which one starts
first, how long it takes and on which curve. Those numbers go into the plan.

Come back with a short answer, not the whole report: the idea in a sentence, the three to five things that make it work
with their times, and the look in a few words. Name the font they use, and ask whether to use the same one (say if it's paid), a free look-alike, or their own. Never choose it silently. Then ask the question everything else hangs on:

> Do you want yours to follow this one closely, moment by moment, with your own content in it? Or do you like the style and
> have your own story to tell in it?

- **Follow it closely:** their film gets the same beats, moves, timing and kind of ending (the templates' endings are only
  defaults), filled with their material. **Read `references/close-copy.md` first**: it's how a real one was made, after a first try that copied only the order of the shots and was rejected. Their brand, footage, characters, words and song don't come along unless the person has the rights; say so in one line.
- **Own story:** the craft carries over (type, colour logic, motion, rhythm, sound), and the story is new. Step 3.

**Following closely doesn't mean the same objects.** Copy what each scene does, with things from their world: app screens in a film about a community feel wrong however well they
are made. `references/close-copy.md` ("Your subject, not theirs") shows how to swap them.

Either way the look has to be true to the reference: same kind of picture, same edges and shadows, same type, same way of
moving. Close enough is what makes a copy feel cheap. Put your frame next to theirs and compare (`director.py compare`),
and measure the surface with `scripts/match.py look`: edge softness, black, white, grain. If the reference looks like film, a light version lies over the finished picture, scene by scene (`finish(t)` in `film.py`).
**Measure how its words arrive** with `scripts/words.py track` before you animate a single line: most good films do far less than you'd guess.

## 3. Find the story

Read `references/story-and-script.md`. **Settle the packaging first:** the message in one plain sentence and the angle that makes someone care.
Script and pictures come after that. Ask what they already have in mind and build on it. If they have nothing, look at what
could carry a film: a product, a website, a mascot, a logo with a shape in it, one good clip, a number, a joke only their
people get. Offer **three directions** in a few lines each, with the first second, the turn and the last frame. Recommend one.

If they bring a script, judge it honestly and kindly: what works, what drags, and a rewritten version beside theirs. If the
film needs no words, say so. Many good ones are music and pictures only.

## 4. Settle the sound

Read `references/voice-and-sound.md`. Decide together: voice, words on screen, or music only.

- **Voice:** ask whether they have ElevenLabs, want to record it themselves, or want the free voice that runs on the
  computer. Match the voice to the kind of script (calm explainer, excited launch, dry joke).
  Following a reference? Measure its narrator and choose the closest kind of voice: `scripts/voice.py measure` (pitch, melody, tone). Never a copy of the person.
- **Music:** theirs, a licensed one, or the reference's song. A popular song can get a post muted or taken down. Say it
  once, plainly, then it's their decision.
- **Effects:** real recordings, few, quiet, under the music.

## 5. Plan it and show it

Choose what draws the film. `references/engines.md` has the details: **the kit** (`film.py`) for real footage, tracking, characters and
picture inside picture; **HyperFrames** (`index.html`) for words, app screens, charts, websites and real 3D. They can be combined.

Read `references/editing.md`: the choices good editors make, and when not to make them. Then decide for each shot whether it is loud or quiet, and how
it becomes the next one (`references/motion.md`). Go crazy where the moment needs it, stay minimal where it doesn't.

**Sound comes before pictures.** Put a rough voice (the free one, or them reading it into a phone) and the music down first, with the pauses and the silences, and draw
the boards on top of that. Name the one moment people will remember, and mark it in the plan as `"hero"`.

Write the plan. `references/plan.md` has the format and what a good plan looks like. (`new` on the same folder can still swap an
untouched template for another one, or change its shape.)

```bash
uv run <skill>/scripts/director.py new   my-film --template starter        # or picture-in-picture, hyperframes; --size 1080x1920 for reels and shorts
uv run <skill>/scripts/director.py scan  my-film ~/Videos/clips            # contact sheets of everything they have
uv run <skill>/scripts/director.py plan  my-film                           # checks plan.json, writes PLAN.md
uv run <skill>/scripts/director.py board my-film                           # storyboard sheets
```

The pictures on the sheets are drawn by the film's own code, so what they approve is what they get. Rough is fine, wrong is
not: real clips in the right places, real words, the real colours.

Show them, in the chat itself and not only as files:

1. The idea in one or two sentences.
2. **The table, second by second:** time, what we see, what is said or written, sound, how it joins the next shot.
3. The script in full, if there is one.
4. The storyboard sheets. If the idea lives in the motion, a small draft (`render --draft`) next to them says more than stills.
5. What you still need from them, and what will cost money or credits, with the amount.

Then ask, in words like these:

> Does this look good, or would you change anything? I'm showing you this before I build it so we don't spend your tokens on
> the wrong film. Changing a drawing now takes a minute; changing a finished film takes a lot more.

**Stop there and wait.** Change what they ask, show the changed shots again, and go on only when they say yes. Then write their
words and the date in `plan.json` under `"approved"`. The final render refuses to start without it. Never fill it in for
them; silence, or "looks nice, but…", isn't a yes. Approving the plan doesn't approve spending: paid voices, images or
video clips need their own yes with the price.

## 6. Build it

Read `references/kit.md` (the tools), `references/engines.md` for a HyperFrames film, `references/craft.md` (how it should feel) and
`references/motion.md` (speed graphs, what each layer gets, transitions). `references/recipes.md` explains the bigger
effects: picture inside picture, match cuts, old TV and whips, characters in real footage, flying through a shape, a wall that becomes a logo. If shots
need AI-made pictures or video, read `references/ai-shots.md` first, because that is where credits get wasted.

Work in this order, so problems show up while they're cheap: rough sound → every shot placed on it, rough → **the hero moment finished completely** → everything
else up to that level (camera, characters, type) → joins → layers and polish → final sound.

**With a reference, don't guess the motion.** Use the curve, length and offset `motion.py` measured for each layer, and `words.py` for the text.

Finish the hero moment first because a film that works on paper can still look cheap, and this shows it after one shot instead of thirty. Compare it with the reference
at full size, and show it to the person: "this is the level the whole film will have". If it isn't there yet, fix the look now. Keep to the plan. If something in it doesn't work, say so and offer a fix; don't quietly
swap in another idea.

Look as you go: `graph` shows whether the moves are smooth, `strip` shows every frame of a moment and `render --draft` gives a quick small film to judge the timing.

## 7. Check it before they see it

```bash
uv run <skill>/scripts/director.py render my-film
uv run <skill>/scripts/director.py check  my-film
```

**First, compare the draft with the original and repair it, before the person sees anything:**

```bash
uv run <skill>/scripts/director.py render my-film --draft
uv run <skill>/scripts/motion.py compare my-film/reference my-film --out my-film/compare     # which part belongs to which comes from "ref" in plan.json
uv run <skill>/scripts/motion.py film    my-film --out my-film/compare                       # no reference? then this: is everything smooth?
```

It names what differs, layer by layer, with the curve and length to use, and everything that isn't smooth: stutter, shaking, a stop halfway, a kink. Fix from the top, not smooth
first, draw a new draft, run the same line again. Go on until nothing is left that matters, or until a round no longer helps. Usually that's two or three rounds. A difference the person chose isn't a
mistake; leave it. Then say plainly how many rounds it took, what was fixed and what still differs. `references/breakdown.md` ("Compare and repair") has the details.

Following a reference closely? Also run `scripts/match.py sheet` and `check` over the whole film. Nothing goes to the person before every scene has been next to the original.

Then do the four passes in `references/editing.md` on the draft: both sides of every cut (`scripts/cuts.py`), no sound, no picture, take it away.

Then open the sheets yourself and go through the checklist at the end of `references/craft.md`. The measurements catch jumps,
frozen or empty frames, length and loudness. They can't tell that a red hat in one clip landed on somebody's head in the next.
Fix what you find; in a `film.py` film, `--redo 8-10.5` draws only those seconds again.

You can't hear. If the session has a listening tool, use it. If not, say that you checked levels and timing but nobody has
listened yet.

## 8. Hand it over

Send the film, and say in a few plain lines: what it is, anything you changed from the plan and why, anything that needs their
eye or ear, and which music or sounds need a licence or a credit. Keep a version without music, so they can add the song
inside the app they post to. Offer a caption only if they want one, and write it about the message: people can already see
the video.

Then take their notes. Change what they name everywhere it occurs (one floating object usually means more), leave alone what
they didn't mention, and redraw only the changed seconds. Write what you learned about their taste in `NOTES.md` in the
project, so the next film starts from there.

## Ground rules

- **Their words decide.** Offer, recommend, then do what they pick.
- **Say what things cost before spending**, in money, credits and disk space. Everything in this skill is free and runs
  on their computer, except ElevenLabs and AI image or video tools.
- **Keys and passwords never go in the chat or in a file of the project.**
- **Don't upload their footage anywhere** without asking.
- **Real people:** keep faces clear, uncovered and in their real colours. Don't make anyone say or do what they didn't.
- **Post nothing.** The person publishes.
