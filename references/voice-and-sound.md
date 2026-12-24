# Voice, music and sound

You can't hear any of this. Measure, use a listening tool if there is one, and ask the person to listen to the few moments you name.

## Voice

Ask: **ElevenLabs, your own voice, or the free one here?**

| | Good for | How |
|---|---|---|
| Their own recording | Founders, stories, trust | A phone in a quiet room with soft furniture, a hand's width away. One file per line, or cut it yourself |
| ElevenLabs | Real feeling, many languages, characters | Their account and credits. They set `ELEVENLABS_API_KEY` in their own terminal. If this session has an ElevenLabs connector, use that |
| Free local voice (Kokoro) | Clear narration, tests, no cost | One download of about 340 MB. Ask, then add `--download` |

```bash
uv run <skill>/scripts/sound.py voices --engine elevenlabs
uv run <skill>/scripts/sound.py voice my-film --engine local --voice af_heart       # speaks every "voice" line in plan.json
```

- **Choose by the script:** explainer: calm, warm, unhurried. Launch: confident, a smile in it, short breaths. Joke: completely serious.
  Story: close and quiet. Suggest two voices and say why.
- Let them hear **one line first**, before making all of them.
- Ask for a close, clear, dry recording with a feeling and a reason ("tired but proud, telling a friend"). Add the room later in
  the mix. Real people don't shout when they're angry.
- Write numbers, names and short forms the way they're said (`say` in plan.json).
- The voice sets the timing: make it, look at the real lengths the tool prints, then fix the shot times in `plan.json` and
  `film.py` *before* the full render. If the approved times move by more than a little, tell the person.
- Leave a breath before the line that matters. Never cut off the end of a word or a laugh.
- Don't clone anyone's voice without that person's clear permission.

**Matching the reference's narrator.** Measure before you choose: `uv run <skill>/scripts/voice.py measure theirs.wav candidate1.mp3 candidate2.mp3`. In "The room" the placeholder voice spoke at 117 Hz and
the original at 222 Hz, so it could never have felt the same. Let three or four library voices read the *real* script (a short script costs little, say the price first) and take the one closest in pitch and
melody range that also has the right character. Closest kind of voice, never a copy of that person.

**Fitting a read to the cuts.** Write the pauses the picture needs into the text (`...`, or `[pause]` where the engine knows it) and get two takes. Then:

- Cut only in real silences (`voice.py gaps read.mp3`). Word times from a transcript can be 0.3 s off; cuts made on them clipped "anyone" to "one", and turned a clipped "find" into a swear word.
- Don't speed a phrase up by more than about 1.1×. If it doesn't fit, take it from the quicker read or have it read again.
- Put all the cut phrases in one file with a second of silence between them, transcribe that, and compare it with the script word by word. Do it again on the finished mix.

## Music

- Choose by tempo and feeling, not by title: name three words (energetic, dreamy, warm) and a tempo range.
- Free to use: the YouTube Audio Library, Pixabay Music, Free Music Archive (check each licence). The person downloads it, or says yes first.
- A chart song or the reference's song: say once that platforms can mute or remove the post and that ads need a licence, and that adding
  the song inside the app when posting is usually the safer way. Then do what they decide.
- `sound.py beats song.mp3` gives tempo, first beat, where it gets louder, and the beats where the drums drop out or come in. Start the film on a beat, and put the big moment where the song
  has its big moment. Cut the song on a bar, not wherever the film ends.

- **They want the reference's own music and effects:** say the licence line above once. If it's still yes, `close-copy.md` ("The sound") has how to
  take only the voice out of the spoken part and keep the rest untouched and in step.

## Effects

Real recordings, because people recognise fake ones at once.

```bash
uv run <skill>/scripts/sound.py find "wood knock" --max 2
uv run <skill>/scripts/sound.py get my-film "soft air whoosh" --n 3
```

They come from Openverse, public domain by default. If the person said yes to sound effects, downloading a handful of these is covered;
mention it in the plan ("four free recordings"). Their licence data isn't always checked, so list the source pages of the ones used
(in `sound/effects/credits.json`).

- Search with material + action: "paper slide", "wood knock", "glass ping". Try two or three wordings.
- **Few.** A 20 s film needs five to twelve. If everything makes a sound, nothing does.
- **Under the music**, never over the voice. Whooshes slow, low and soft; bright fast ones annoy. Before a drop, a gentle riser, not an
  extra boom. Hits only where the music hits too.
- **From something visible.** A landing, a click, a page. The hit is on the exact frame (the mixer lines up the loudest point).
- Repeats of one thing: same recording, slightly different `rate`.
- Slowing a sound (`rate` 0.7–0.9) makes it bigger and softer.

## sound.json

```json
{"seconds": 20, "loudness": -14,
 "music": {"file": "sound/music.mp3", "from": 0.0, "gain": -6, "duck": 9, "fade_out": 0.5},
 "voice": [{"file": "sound/voice/01.wav", "at": 0.4, "gain": 0}],
 "effects": [{"at": 3.2, "file": "sound/effects/x.wav", "gain": -14, "rate": 0.85, "pan": -0.2, "slice": [0.1, 0.9]}]}
```

`gain` is in dB, `duck` is how far the music steps back under the voice (6–10), `at` is where the hit falls. `line_up: "start"` puts the
beginning of the sound there instead. `sound.py mix` levels every voice line, mixes, sets the loudness and says which effects stick out.
