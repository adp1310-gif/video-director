# Video Director

**Tell Claude what you want to say. It asks the right questions, shows you the whole film as a storyboard, and builds it when you
say yes.**

A skill for Claude (and any agent that reads `SKILL.md` skills) for making motion graphics and edited videos without
knowing how to edit. Bring a video you love, a folder of phone clips, a mascot, a website, or only an idea.

| | |
|---|---|
| ![Every picture is inside a bigger one](media/picture-in-picture.gif) | ![A character lets us into the clips](media/character.gif) |

*These come with the skill as starting points. Your clips go where the little drawings are.*

![A line, a phone in real 3D, a number and a name](media/product.gif)

*The third one: words, a product in real 3D and a chart, drawn with [HyperFrames](https://github.com/heygen-com/hyperframes) and Three.js.*

## How it goes

1. **It asks.** Is there a video you'd like yours to feel like? What have you got: clips, a logo, a mascot, a website? A few
   questions at a time, and "you decide" is always a good answer.
2. **It studies your reference.** Cuts, rhythm, colours, moves and sound, measured and looked at frame by frame.
3. **You choose:** follow that video closely with your own content, or tell your own story in its style. No idea yet? You get three.
4. **Script, voice, music.** It tells you honestly whether a script works. Voice from ElevenLabs, your own recording, or a free
   voice on your computer. Sound effects are real recordings.
5. **You see everything first:** a second-by-second plan and storyboard sheets. Change what you like. This is where you save
   time and tokens.
6. **Then it builds, checks and hands over** the finished film.

![A storyboard sheet the skill makes before anything is rendered](media/storyboard.jpg)

## Install

```bash
git clone https://github.com/adp1310-gif/video-director ~/.claude/skills/video-director
```

You need [ffmpeg](https://ffmpeg.org) and [uv](https://docs.astral.sh/uv/). With uv, everything else is fetched when it's needed. Without
it: Python 3.9+ and `pip install numpy pillow opencv-python-headless skia-python`.

For 3D, app screens, charts and web pages it uses HyperFrames, which needs [Node.js](https://nodejs.org) 22 or newer. HyperFrames and the browser it
draws with are downloaded the first time (a few hundred MB). Films made from your clips don't need it.

Check your computer:

```bash
uv run ~/.claude/skills/video-director/scripts/director.py doctor
```

Optional: `yt-dlp` (references from links), [Whisper](https://github.com/openai/whisper) (transcripts), an ElevenLabs account.

## Say something like

- "Make a video like this one" + a link or file
- "I have 12 clips from our meetup and no idea what to do with them"
- "Here's my script for a launch video. Is it any good?"
- "I have a mascot. Can it walk into my event footage?"
- "Make a launch video for my app, here are some screenshots"

Wide, vertical and square videos all work: just say where you'll post it.

## What it costs

The skill is free and works on your own computer. Your footage isn't uploaded by it, though Claude looks at the frames and sheets it makes. ElevenLabs and AI image or video tools cost
money or credits; it tells you the price and asks before using them.

## What's inside

| Path | What it is |
|---|---|
| `SKILL.md` | the workflow |
| `references/` | the questions, story and script, planning, craft, recipes, voice and sound, AI shots, the engines, the tools |
| `scripts/director.py` | clips in, tracking, storyboards, rendering, checks |
| `scripts/sound.py` | voices, tempo, free recorded effects, the mix |
| `scripts/breakdown.py` | measures a reference video (from [Video Breakdown](https://github.com/adp1310-gif/video-breakdown)) |
| `scripts/kit.py` | the drawing kit: easing, camera, type, footage, motion blur |
| `templates/` | three films to start from |

## Good to know

- Studying someone's video teaches you the craft. Their footage, characters, words and song stay theirs.
- Popular songs can get a post muted or taken down, even if the reference used one.
- Claude can't hear. It measures the sound and tells you which moments to listen to yourself.
- Built and tested on a Mac. It should work on Linux and Windows, but nobody has checked yet: please open an issue if something breaks.

## Licence

MIT. HyperFrames (Apache 2.0), Three.js (MIT), GSAP (its own free licence), the Kokoro voice model (Apache 2.0) and sounds from Openverse are downloaded separately and keep their own licences.
