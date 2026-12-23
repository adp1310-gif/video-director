# Now you can break it: the code

The picture of a finished film, to read when you want to know how an effect is really done. It isn't a template: its numbers were measured from one
particular film (the Whop Invest launch film by @hukamdesign), so starting a new film from it gives you the same film again. The way of working is in
`references/close-copy.md`.

| File | What's in it (r = seconds in the film it follows) |
|---|---|
| `lib.py` | letters, curves through measured points, 3D turn, layers, trails, motion blur |
| `s1.py` | 0–5.2: word by word, the rush, pictures behind letters, silhouette, whip, break-up |
| `s2.py` | 5.2–9.1: symbol, "You built it", button, hand, click, the 3D app, the tilting floor |
| `s3.py` | 8.9–16: "You shipped it", pop-ups, the count, "Now you can", the flag that becomes a B |
| `s4.py`, `s5.py` | 16–25.5: menu, list, chart, card, submit |
| `s6.py` | 25.4–end: the lines, the word that opens, the red rise, the end card |
| `film.py` | which scene draws when, and where two overlap |
| `render.py` | frames straight into ffmpeg |
| `sound_mix.py` | how the sound was made (for reading only) |

```bash
uv run --with skia-python --with numpy --with uharfbuzz --with fonttools --with pillow python render.py out.mp4 0 985
```

The film itself uses Acid Grotesk by Folch, a paid font. Put your own `Bold.otf`, `Medium.otf` and `Regular.otf` in `fonts/`; without them it draws
in Geist (free, SIL Open Font Licence), a little wider. The pictures are from On Guard! (1956, public domain).
