# Editing taste: the choice behind each cut

The other guides say how to do things. This one is for deciding *whether*. Each entry is a choice real editors made: what it does, when to leave it
out, and how to notice that your film needs it. Read it while planning, and again before showing the film.

Contents: order of work · keep them watching · pull them across the cut · sound · hold it together · put it in front of people · the four passes · where this comes from

## Order of work

1. **One sentence**, then the script, read aloud.
2. **Sound before pictures.** Lay the rough voice and the music on the timeline first, with the silences. If it's dull with your eyes closed, pictures won't
   save it. For a film with only music: mark its build, its drop and its quiet part, and give each a job.
3. **The whole film, rough**, on that sound: grey boxes, stills, raw clips. Don't polish the opening for two days while the middle doesn't exist.
4. **One moment, finished completely:** the one people will remember. Real light, texture, movement and sound. Put it beside the reference. If this one isn't
   good enough, the look is wrong, and it costs one moment to find out, not a film.
5. **Everything else up to that level**, then joins, then final sound.
6. **Watch it as a stranger**, and take out a tenth.

## Keep them watching

**Feeling beats everything else.** When feeling, story, rhythm and smoothness pull in different directions, give up smoothness first and feeling last. Keep the
awkward pause if the feeling is in it. *Leave it out:* when the pause is only slow. *Notice it:* you tightened a line and it became information.

**Every shot changes something.** A new fact, place, size, mood or question. *Without it* the viewer feels "I've got it" and leaves. *Leave it out:* repetition that
is the joke. *Notice it:* cover a shot. If the film still makes sense and feels the same, it can go. Three shots saying one thing become one.

**Each answer opens the next need.** In a demo, the music is too loud, so the next feature turns it down. *Without it* you have a list of features. *Notice it:* you
can swap two scenes and nobody would know. Join them with "but" or "so", never "and then".

**Set a pattern, then break it once.** Same length, same framing, three times, then the odd one. The break is where they laugh or look up. *Leave it out:* when the
pattern hasn't been felt yet. *Notice it:* a joke or a turn that nobody reacts to usually has no pattern before it.

**Stop the movement for the thing that matters.** The big word, the number, the name: everything arrives, then holds long enough to read twice. *Notice it:* you know
what it says only because you wrote it.

**Long jobs become three or four key steps.** Click, logo, first letter typed, result. The mind fills in the rest. *Leave it out:* when the effort is the story.

## Pull them across the cut

**Movement goes on.** Leave on the right, come in still moving right; a push in goes on pushing in. *Leave it out:* when the cut should feel like a slap. *Notice it:* the
cut looks like a mistake although both shots are good.

**The eye doesn't have to search.** Where they look at the end of one shot is where the important thing sits in the next. The faster the cutting, the stricter. *Notice it:*
play the cut and ask what you saw first. If it was the wrong thing, move the picture, not the cut.

**Pin one thing, change the world around it.** The same question at the same spot while four apps swap behind it; the same header while the country changes; one
sentence where a single word is replaced. It says "this is true everywhere" in two seconds. *Leave it out:* when the difference matters more than what stays. *Notice it:* a
list of examples that feels long.

**One shape or colour becomes the next thing.** A highlighted word grows until its blue is the whole screen; a lit key turns into a billboard of the same shape at
the same tilt. *Leave it out:* when the two things have nothing to do with each other. It then says something you don't mean.

**The action lands on the beat, not the cut.** Cut a little earlier, so the hand touches, the word arrives or the door closes on the hit. *Notice it:* it's cut exactly to
the music and still feels mechanical.

**A transition needs a reason.** Time passes, we go inside, these two belong together. If you can't say it in five words, use a plain cut. When every join is special, none is.

**Fast at the cut, slow in the middle.** Speed carries across, then eases so the shot can be seen. Keep the speeds of neighbours related: jumping between very fast and very
slow again and again feels broken.

## Sound

**Let the sound go first.** The next voice or place starts 0.2 to 2 s before its picture; or the old sound runs on over the new shot. *Leave it out:* on a surprise. *Notice
it:* scenes feel like separate files.

**Take the sound away before the big moment.** Half a second to a second of nothing, then the hit together with the picture. *Leave it out:* more than once, or
twice in 30 s at most. *Notice it:* the drop is loud and still doesn't feel big. It isn't too quiet; what comes before it is too loud.

**The loudest point sits on the fastest point.** A whoosh peaks as the thing passes the lens, not at the start of the shot. One sound across three quick cuts of
one movement makes them one movement.

**Uneven cuts, even pulse.** When shot lengths differ, keep the hits evenly spaced and let the pictures fall around them. If one is a frame off, move the sound, not the shot.

**Size decides the sound.** Heavy and slow is low and long; light and quick is high and short. A riser says "wait", a hit says "this matters", clicks carry small quick steps. If
everything gets a hit, nothing matters.

**Endings roll off.** Put the room's echo on the last bit only, so a cut-off voice or song dies away instead of stopping.

**One song end to end gets dull.** Drop it out, change to its quiet part, come back.

## Hold it together

**Through lines.** Pick three or four things that never change: one material (map paper), one accent colour, one lettering style, one kind of sound, one frame shape. With those
fixed, the pictures can be as different as you like. *Notice it:* the film looks like clips from five films.

**Take the promise literally.** "Don't be on call" becomes a grandmother with a crying baby. One plain claim, one picture of it, and stay there.

**Make it real once.** Print the post, scan it, tear it, photograph it. A real edge, grain or a slightly lower frame rate also helps AI pictures sit next to footage. Don't
rough up a clean interface that people have to read, and never use it to pass an AI picture off as something that happened.

**Come back at the end.** The first picture returns, wider or changed, and now means more. *Leave it out:* under ten seconds, unless it loops.

## Put it in front of people

Write the first line of the post and the first second of the film together, before building. Open on the strange thing, close. For each three seconds ask: when would I leave?
Show it to someone who doesn't edit, once, without explaining, and ask what it was about.

## The four passes

Do these on the draft, before the final render. Each catches what the others miss.

1. **Both sides of every cut.**
   ```bash
   uv run <skill>/scripts/cuts.py my-film/out/draft.mp4 --plan my-film       # also works on any reference: cuts.py ref.mp4
   ```
   It shows three frames before and after each join, where the eye probably is, which way things move, and what carries the viewer over: movement, shape, place, colour or sound. For the
   ones marked LOOK, say in one sentence what pulls you into the next shot. If you can't, change it, or keep it as a plain hard cut because you want the jolt. The tool gives reasons to
   look, not a grade: a word sliding in sideways can be marked and be fine.
2. **No sound.** Is it still clear, and do you still want the next shot?
3. **No picture.** Only voice and music, then only the effects (take the others out of a copy of `sound.json` and mix). Does it build, stop and land? Someone has to listen; if you can't,
   ask the person and name the two or three moments.
4. **Take it away.** Remove each effect, transition and shot in turn. What broke? If nothing did, leave it out.

When you study a reference, write the same four things for its best choices: **what they did, what breaks without it, when not to do it, and where our film has the same problem.** A copied effect
without its reason is what makes a film feel cheap.

## Where this comes from

A study of one launch film (Gethookd, 57 s) and the reading list its maker published, put into our own words. Thanks to
[beegnyc](https://x.com/beegnyc/status/2134363157141582132) for the list, and to the people on it: Tim Runia, Tommy DeWitt, Herman Huang, Skymography, Elliott Sauvage, Balladarez, Gaku Lange,
Karl Shakur, aaronWORLDD, HOBO Ae, Sleepy Charlie, Andrew (Simple Editing), Creative Mind, Y Combinator, Skale, Fixe Studio, Red5, VETTED and Beech.
