#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["numpy"]
# ///
"""Voice, music and sound effects for a film.

  sound.py voices  [--engine elevenlabs|local]                      list voices
  sound.py voice   <film-folder> --engine elevenlabs|local --voice V   speak every "voice" line of plan.json
  sound.py beats   <song> [--from S]                                tempo, first beat, the strong hits
  sound.py find    "soft thud on wood" [--max 3]                    search free recorded sounds (no account)
  sound.py get     <film-folder> "soft thud on wood" --n 3          download them into sound/effects with their licences
  sound.py mix     <film-folder>                                    sound.json -> sound/mix.wav, loudness set, peaks safe

ElevenLabs uses the key in the ELEVENLABS_API_KEY environment variable and spends the person's credits.
"local" is Kokoro, a free voice that runs on this computer (one download of about 340 MB, asked for with --download).
Effects come from Openverse: real recordings, public domain by default.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

try:
    import numpy as np
except ImportError:
    sys.exit("numpy is missing. Run this with `uv run`, or: python3 -m pip install --user numpy")

SR = 48000
UA = {"User-Agent": "video-director-skill/1.0"}
ELEVEN = os.environ.get("ELEVENLABS_BASE_URL", "https://api.elevenlabs.io")
KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
db = lambda x: 10 ** (x / 20)


def level(x): return 20 * math.log10(max(1e-9, float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0))


def read(p, start=0.0, length=None, ch=2):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start)] + (["-t", str(length)] if length else []) + ["-i", p, "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode or not r.stdout: sys.exit(f"can't read the sound in {p}: {r.stderr.decode()[-300:]}")
    return np.frombuffer(r.stdout, np.float32).reshape(-1, ch).T.astype(np.float64)


def write(p, x):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", str(x.shape[0]), "-ar", str(SR), "-i", "-", "-c:a", "pcm_s24le", p], input=x.T.astype(np.float32).tobytes(), capture_output=True)
    if r.returncode: sys.exit(r.stderr.decode()[-400:])


# ------------------------------------------------------------------ voice

def eleven(path, body=None):
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key: sys.exit("ELEVENLABS_API_KEY is not set. The person sets it in their own terminal or shell profile, not in the chat. Or use --engine local")
    q = urllib.request.Request(ELEVEN + path, data=json.dumps(body).encode() if body else None, headers={"xi-api-key": key, "Content-Type": "application/json", **UA})
    try: return urllib.request.urlopen(q, timeout=120).read()
    except urllib.error.HTTPError as e: sys.exit(f"ElevenLabs answered {e.code}: {e.read().decode(errors='replace')[:300]}")


def kokoro_files(download):
    for d in (os.path.expanduser("~/.cache/video-director/kokoro"), os.path.expanduser("~/.cache/hyperframes/tts")):
        for m, v in (("kokoro-v1.0.onnx", "voices-v1.0.bin"), ("models/kokoro-v1.0.onnx", "voices/voices-v1.0.bin")):
            if os.path.exists(os.path.join(d, m)) and os.path.exists(os.path.join(d, v)): return os.path.join(d, m), os.path.join(d, v)
    d = os.path.expanduser("~/.cache/video-director/kokoro")
    if not download: sys.exit("The free local voice needs one download of about 340 MB (Kokoro, Apache 2.0 licence). Ask the person, then run again with --download")
    if shutil.disk_usage(os.path.expanduser("~")).free < 1.5e9: sys.exit("not enough free disk for the voice model")
    os.makedirs(d, exist_ok=True)
    for n in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        print("downloading", n, flush=True); urllib.request.urlretrieve(KOKORO + n, os.path.join(d, n + ".part")); os.replace(os.path.join(d, n + ".part"), os.path.join(d, n))
    return os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin")


SPEAK = """
import json,sys,soundfile as sf
from kokoro_onnx import Kokoro
j=json.load(open(sys.argv[1])); k=Kokoro(j['model'],j['voices'])
if j.get('list'): print('\\n'.join(k.get_voices())); sys.exit()
for l in j['lines']:
    a,sr=k.create(l['text'],voice=j['voice'],speed=j['speed'],lang=j['lang']); sf.write(l['out'],a,sr)
"""


def kokoro(job, folder):
    if not shutil.which("uv"): sys.exit("the local voice needs uv: https://docs.astral.sh/uv/")
    p = os.path.join(folder, "_voice_job.json"); json.dump(job, open(p, "w"))
    r = subprocess.run(["uv", "run", "--no-project", "--python", "3.11", "--with", "kokoro-onnx", "--with", "soundfile", "python", "-c", SPEAK, p], capture_output=True, text=True); os.remove(p)
    if r.returncode: sys.exit("the local voice failed: " + r.stderr[-600:])
    return r.stdout


def voices(a):
    if a.engine == "elevenlabs":
        for v in json.loads(eleven("/v1/voices"))["voices"]: print(v["voice_id"], v["name"], "·", ", ".join(str(x) for x in (v.get("labels") or {}).values()))
    else:
        m, v = kokoro_files(a.download); print(kokoro(dict(model=m, voices=v, list=True), os.path.dirname(v)), "\nfirst letter: a American, b British, h Hindi, e Spanish, f French, i Italian, j Japanese, p Portuguese, z Mandarin; second: f female, m male")


def trim(x, thr=-45):
    "cut the silence at both ends, keep 30 ms before and 120 ms after so words aren't clipped"
    e = np.abs(x).max(0); k = np.flatnonzero(e > db(thr) * e.max())
    return x if not len(k) else x[:, max(0, k[0] - int(.03 * SR)):k[-1] + int(.12 * SR)]


def voice(a):
    f = os.path.abspath(a.folder); P = json.load(open(os.path.join(f, "plan.json"), encoding="utf-8")); o = os.path.join(f, "sound", "voice"); os.makedirs(o, exist_ok=True)
    L = [s for s in P["shots"] if (s.get("voice") or "").strip() and (not a.only or s["n"] in a.only)]
    if not L: sys.exit("no shot in plan.json has a \"voice\" line")
    if a.engine == "elevenlabs":
        for i, s in enumerate(L):
            b = {"text": s.get("say") or s["voice"], "model_id": a.model, "voice_settings": {"stability": a.stability, "similarity_boost": .8, "speed": a.speed}}
            if a.model != "eleven_v3": b.update({k: v for k, v in (("previous_text", L[i - 1]["voice"] if i else None), ("next_text", L[i + 1]["voice"] if i + 1 < len(L) else None)) if v})   # keeps one flow across lines
            open(os.path.join(o, f"{s['n']:02d}.mp3"), "wb").write(eleven(f"/v1/text-to-speech/{urllib.parse.quote(a.voice)}?output_format=mp3_44100_128", b))
        ext = "mp3"
    else:
        m, v = kokoro_files(a.download); kokoro(dict(model=m, voices=v, voice=a.voice, speed=a.speed, lang=a.lang, lines=[dict(text=s.get("say") or s["voice"], out=os.path.join(o, f"{s['n']:02d}.raw.wav")) for s in L]), o); ext = "raw.wav"
    p = os.path.join(f, "sound.json"); S = json.load(open(p)) if os.path.exists(p) else {"seconds": P["seconds"], "effects": []}; old = {v["file"]: v for v in S.get("voice", [])}
    for s in L:
        src = os.path.join(o, f"{s['n']:02d}.{ext}"); x = trim(read(src, ch=1)); rel = f"sound/voice/{s['n']:02d}.wav"; write(os.path.join(f, rel), x); os.remove(src); n = x.shape[1] / SR; room = s["to"] - s["from"]
        old[rel] = {**old.get(rel, {"at": round(s["from"] + min(.15, max(0, room - n) / 2), 2), "gain": 0}), "file": rel, "seconds": round(n, 2)}
        print(f"  shot {s['n']}: {n:.2f} s for a {room:.2f} s shot" + ("" if n <= room else f"   TOO LONG by {n - room:.2f} s: shorten the line or lengthen the shot"))
    S["voice"] = sorted(old.values(), key=lambda v: v["at"]); json.dump(S, open(p, "w"), indent=1, ensure_ascii=False); print("lines are in sound/voice and placed in sound.json")


# ------------------------------------------------------------------ music

def beats(a):
    "tempo from the rhythm of the attacks, then the phase that puts most of them on the beat"
    x = read(a.song, a.start, 90, 1)[0]; hop = 480; w = 2048; n = (len(x) - w) // hop; win = np.hanning(w)
    M = np.stack([np.log1p(50 * np.abs(np.fft.rfft(x[i * hop:i * hop + w] * win))[:700]) for i in range(n)]); on = np.maximum(0, np.diff(M, axis=0)).sum(1); on = np.maximum(0, on - np.convolve(on, np.ones(41) / 41, "same")); r = SR / hop
    ac = np.correlate(on, on, "full")[len(on) - 1:]; ac = ac / ac[0]; best = (0, 0, 0)
    for bpm in np.arange(70, 180, .1):
        p = 60 / bpm * r; g = [np.interp(p * k, np.arange(len(ac)), ac) for k in (1, 2, 4, 8, 16) if p * k < len(ac)]; s = float(np.mean(g)) * math.exp(-.5 * (math.log2(bpm / 120) / .9) ** 2)
        if s > best[0]: best = (s, bpm, float(np.mean(g)))
    _, bpm, strength = best; ix = np.arange(len(on)); on2 = np.convolve(on, [.25, .5, .25], "same"); fine = (0, bpm, 0)                      # then line a whole row of beats up with the attacks
    for b in np.arange(bpm - .8, bpm + .8, .04):
        p = 60 / b * r
        for o in np.arange(0, p, .5):
            v = float(np.interp(np.arange(o, len(on), p), ix, on2).mean())
            if v > fine[0]: fine = (v, b, o)
    _, bpm, ph = fine; p = 60 / bpm * r; first = (ph + 1 + w / 2 / hop) / r; first = a.start + (first - 60 / bpm if first >= 60 / bpm else first)
    rms = np.array([level(x[int(i * SR / 10):int((i + 5) * SR / 10)]) for i in range(int(len(x) / SR * 10) - 5)]); ups = [(round(a.start + (i + 5) / 10, 1), round(float(rms[i + 5] - rms[i]), 1)) for i in range(len(rms) - 5) if rms[i + 5] - rms[i] > 5]; out = []
    for t, g in ups:
        if not out or t - out[-1][0] > 1.5: out.append((t, g))
    q = 60 / bpm; X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR); X[(fr < 35) | (fr > 160)] = 0; low = np.abs(np.fft.irfft(X, len(x))); k0 = first - a.start; nb = int((len(x) / SR - k0) / q)   # low sound, beat by beat
    lv = np.array([level(low[int((k0 + i * q) * SR):int((k0 + (i + 1) * q) * SR)]) for i in range(nb)]); step = np.array([lv[i:i + 4].mean() - lv[i - 4:i].mean() if 4 <= i <= nb - 4 else 0 for i in range(nb)])
    turns = [dict(beat=i, at=round(first + i * q, 2), what="the bass and drums drop out" if step[i] < 0 else "the bass and drums come in", db=round(float(step[i]))) for i in range(4, nb - 3) if abs(step[i]) > 6 and abs(step[i]) == np.abs(step[max(0, i - 4):i + 5]).max()]
    print(json.dumps({"tempo": round(float(bpm), 1), "sure": "yes" if strength > .25 else "weak: check by ear", "strength": round(strength, 2), "first_beat": round(float(first), 3), "beat_seconds": round(60 / bpm, 4), "gets_louder_at": out[:12], "turns": turns[:16]}, indent=1)); print("half and double tempos are easy to confuse; the person can tap along to confirm")


# ------------------------------------------------------------------ effects

def openverse(q, most, credit, count=20):
    p = {"q": q, "page_size": count, **({"license_type": "commercial"} if credit else {"license": "cc0,pdm"})}
    r = json.load(urllib.request.urlopen(urllib.request.Request("https://api.openverse.org/v1/audio/?" + urllib.parse.urlencode(p), headers=UA), timeout=30)); out = []
    for s in r.get("results", []):
        d = (s.get("duration") or 0) / 1000
        if s.get("url") and (s.get("license") or "") in ("cc0", "pdm", "by", "by-sa") and (not d or d <= most): out.append(dict(id=s["id"], title=s.get("title") or "", by=s.get("creator") or "", licence=s["license"], page=s.get("foreign_landing_url") or "", url=s["url"], seconds=round(d, 2), credit=s.get("attribution") or ""))
    return out


def find(a):
    R = openverse(a.words, a.max, a.credit); print(f"{len(R)} recordings"); [print(f"  {s['seconds']:5.2f} s  {s['licence']:5} {s['title'][:56]}  · {s['by'][:22]}  {s['page']}") for s in R]


def get(a):
    f = os.path.abspath(a.folder); o = os.path.join(f, "sound", "effects"); os.makedirs(o, exist_ok=True); c = os.path.join(o, "credits.json"); C = json.load(open(c)) if os.path.exists(c) else {}; n = 0
    for s in openverse(a.words, a.max, a.credit):
        if n >= a.n: break
        name = (re.sub(r"[^a-z0-9]+", "_", (a.words + "_" + s["title"]).lower()).strip("_")[:60] or "sound") + "_" + s["id"][:6] + ".wav"
        try:
            raw = os.path.join(o, "_raw"); open(raw, "wb").write(urllib.request.urlopen(urllib.request.Request(s["url"], headers=UA), timeout=60).read()); x = read(raw); os.remove(raw)
        except (OSError, SystemExit): continue
        write(os.path.join(o, name), x); m = np.abs(x).max(0); pk = int(m.argmax()); X = np.abs(np.fft.rfft(x.mean(0))) ** 2; fr = np.fft.rfftfreq(x.shape[1], 1 / SR); T = X.sum() + 1e-12
        C[name] = {k: s[k] for k in ("title", "by", "licence", "page", "credit")}; n += 1
        print(f"  sound/effects/{name}\n      {x.shape[1] / SR:.2f} s, hits at {pk / SR:.2f} s, low {X[fr < 200].sum() / T:.0%} · middle {X[(fr >= 200) & (fr < 2000)].sum() / T:.0%} · high {X[fr >= 2000].sum() / T:.0%}, {s['licence'].upper()}")
    json.dump(C, open(c, "w"), indent=1, ensure_ascii=False); print(n, "downloaded" if n else "found: try two or three plain sound words, like \"wood knock\" or \"soft air whoosh\"")


# ------------------------------------------------------------------ mix

def place(bed, x, at):
    o = int(round(at * SR)); 
    if o < 0: x, o = x[:, -o:], 0
    n = min(x.shape[1], bed.shape[1] - o)
    if n > 0: bed[:, o:o + n] += x[:, :n]


def fades(x, i=.003, o=.02):
    x = x.copy(); a, b = min(int(i * SR), x.shape[1] // 2), min(int(o * SR), x.shape[1] // 2)
    if a: x[:, :a] *= np.linspace(0, 1, a)
    if b: x[:, -b:] *= np.linspace(1, 0, b)
    return x


def bands(x):
    X = np.abs(np.fft.rfft(x.mean(0) * np.hanning(x.shape[1]))) ** 2; f = np.fft.rfftfreq(x.shape[1], 1 / SR); return [10 * math.log10(X[(f >= a) & (f < b)].sum() / x.shape[1] ** 2 + 1e-14) for a, b in ((20, 200), (200, 2000), (2000, 16000))]


def mix(a):
    f = os.path.abspath(a.folder); J = json.load(open(os.path.join(f, "sound.json"), encoding="utf-8")); n = int(round(J["seconds"] * SR)); full = lambda p: p if os.path.isabs(p) else os.path.join(f, p); V, E, M = (np.zeros((2, n)) for _ in range(3)); notes, used = [], []
    ends = 0
    for v in J.get("voice", []):
        x = read(full(v["file"]), ch=1); x = x / 10 ** ((level(x[0]) + 20) / 20) * db(v.get("gain", 0))                    # every line at the same level first
        if v["at"] < ends - .02: notes.append(f"voice at {v['at']} s starts before the line before it has ended ({ends:.2f} s)")
        ends = v["at"] + x.shape[1] / SR
        if ends > J["seconds"]: notes.append(f"voice at {v['at']} s runs past the end of the film")
        place(V, np.repeat(fades(x), 2, 0), v["at"])
    m = J.get("music") or {}
    if m.get("file") and os.path.exists(full(m["file"])):
        x = read(full(m["file"]), m.get("from", 0), J["seconds"] + .5)
        if x.shape[1] < n: notes.append(f"the music ends at {x.shape[1] / SR:.1f} s, before the film")
        place(M, x / 10 ** ((level(x.mean(0)) + 16) / 20) * db(m.get("gain", -6)), 0)
        if m.get("duck") and V.any():                                       # the music steps back under the voice, softly both ways
            k = 480; e = np.sqrt(np.convolve(V[0] ** 2, np.ones(4800) / 4800, "same"))[::k] > db(-42); g, G = 0.0, []
            for on in e: g += ((1 if on else 0) - g) * (1 - math.exp(-k / SR / (.09 if on else .35))); G.append(g)
            M *= db(-m["duck"] * np.interp(np.arange(n), np.arange(len(G)) * k, G))
        for key, side in (("fade_in", 0), ("fade_out", 1)):
            d = int(m.get(key, 0) * SR)
            if d: M[:, :d] *= np.linspace(0, 1, d) if not side else 1; 
            if d and side: M[:, -d:] *= np.linspace(1, 0, d) ** 1.5
    elif m.get("file"): notes.append(f"music file {m['file']} isn't there yet")
    C = json.load(open(full("sound/effects/credits.json"))) if os.path.exists(full("sound/effects/credits.json")) else {}
    for s in J.get("effects", []):
        if not s.get("file"): notes.append(f"effect at {s['at']} s has no file yet: {s.get('find', '')}"); continue
        x = read(full(s["file"]))
        if s.get("slice"): x = x[:, int(s["slice"][0] * SR):int(s["slice"][1] * SR)]
        r = s.get("rate", 1)
        if r != 1: q = np.arange(0, x.shape[1] - 1, r); x = np.stack([np.interp(q, np.arange(x.shape[1]), c) for c in x])   # slower = lower and longer
        x = fades(x / max(1e-6, np.abs(x).max()), .003, s.get("fade", .03)) * db(s.get("gain", -14)); p = s.get("pan", 0); x = x * np.array([[math.cos((p + 1) * math.pi / 4)], [math.sin((p + 1) * math.pi / 4)]]) * 1.414
        hit = np.abs(x).max(0).argmax() / SR if s.get("line_up", "hit") == "hit" else 0; at = s["at"] - hit; place(E, x, at); used.append(os.path.basename(s["file"])); i, j = max(0, int(at * SR)), min(n, int(at * SR) + x.shape[1])
        if j - i > 2000:
            fx, rest = bands(E[:, i:j]), bands((M + V)[:, i:j])
            if (M + V)[:, i:j].any() and fx[2] > rest[2] + 6: notes.append(f"effect at {s['at']} s is {fx[2] - rest[2]:.0f} dB brighter than everything around it and will stick out: lower gain or rate, or a softer recording")
    X = M + V + E
    if not X.any(): sys.exit("nothing to mix yet:\n  " + "\n  ".join(notes))
    o = os.path.join(f, "sound", "mix.wav"); tmp = o + ".tmp.wav"; write(tmp, X); os.makedirs(os.path.dirname(o), exist_ok=True)
    loud = lambda p: float(re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr)[-1]); g = J.get("loudness", -14) - loud(tmp)
    for _ in range(3):                                                      # the limiter takes a little back, so measure and correct
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"volume={g:.2f}dB,aresample=192000,alimiter=limit=0.84:attack=3:release=60:level=disabled,aresample={SR}", "-c:a", "pcm_s24le", o], check=True); d = J.get("loudness", -14) - loud(o)
        if abs(d) < .3: break
        g += d
    os.remove(tmp); print(f"sound/mix.wav: {n / SR:.2f} s, {loud(o):.1f} LUFS"); print("\n".join("LOOK: " + x for x in notes) or "nothing overlaps or sticks out in the measurements"); cr = [C[u]["credit"] or C[u]["title"] for u in dict.fromkeys(used) if u in C and C[u]["licence"] not in ("cc0", "pdm")]
    if cr: print("credit these in the post:\n  " + "\n  ".join(cr))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="cmd", required=True); eng = dict(choices=["elevenlabs", "local"], default="local")
    p = sp.add_parser("voices"); p.set_defaults(fn=voices); p.add_argument("--engine", **eng); p.add_argument("--download", action="store_true")
    p = sp.add_parser("voice"); p.set_defaults(fn=voice); p.add_argument("folder"); p.add_argument("--engine", **eng); p.add_argument("--voice", required=True); p.add_argument("--speed", type=float, default=1.0); p.add_argument("--lang", default="en-us"); p.add_argument("--model", default="eleven_multilingual_v2"); p.add_argument("--stability", type=float, default=.45); p.add_argument("--only", type=lambda s: [int(x) for x in s.split(",")], help="shot numbers"); p.add_argument("--download", action="store_true")
    p = sp.add_parser("beats"); p.set_defaults(fn=beats); p.add_argument("song"); p.add_argument("--from", dest="start", type=float, default=0)
    for name, fn in (("find", find), ("get", get)):
        p = sp.add_parser(name); p.set_defaults(fn=fn); name == "get" and p.add_argument("folder"); p.add_argument("words"); p.add_argument("--max", type=float, default=6, help="longest, seconds"); p.add_argument("--credit", action="store_true", help="also sounds that need a credit line (CC BY, BY-SA)"); name == "get" and p.add_argument("--n", type=int, default=3)
    p = sp.add_parser("mix"); p.set_defaults(fn=mix); p.add_argument("folder"); a = ap.parse_args(); a.fn(a)


if __name__ == "__main__": main()
