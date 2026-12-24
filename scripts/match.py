#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["numpy", "pillow"]
# ///
"""Our film next to the one it follows, at the same moments.

  match.py sheet ref.mp4 ours.mp4 --out sheet.jpg --from 8.4 --to 9.2          every frame, theirs above ours (add --every 3 for longer stretches)
  match.py video ref.mp4 ours.mp4 --out side_by_side.mp4                       both playing together, theirs left, our sound
  match.py check ref.mp4 ours.mp4                                              movement scene by scene, jumps, frozen frames, sound in step
  match.py look  ref.mp4 ours.mp4 --at 2.4,8.2,16,40 --out look.jpg            the surface: how soft, how dark, how grainy, and close-ups next to each other

Times are seconds in the REFERENCE. If ours runs later or earlier, say so with --shift "0:0.92,5.24:1.24":
from 0 s of theirs ours is 0.92 s later, from 5.24 s it is 1.24 s later. Scenes for check: --scenes 0,5.24,10.1,16"""
import argparse, json, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw


def info(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,avg_frame_rate:format=duration", "-of", "json", p], capture_output=True, text=True)
    if r.returncode: sys.exit(f"Can't read {p}: {r.stderr.strip()}")
    d = json.loads(r.stdout); s = d["streams"][0]; a, b = map(float, s["avg_frame_rate"].split("/")); return s["width"], s["height"], a / b, float(d["format"]["duration"])


def frames(p, w, h, fps, a=0.0, b=None, pix="rgb24"):
    "frames from a to b at a fixed rate. Cut by frame number, not by seeking, so it's never one frame off"
    i, j = int(round(a * fps)), "" if b is None else f"*lte(n\\,{int(round(b * fps))})"
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-an", "-vf", f"fps={fps:.6f},select=gte(n\\,{i}){j},scale={w}:{h}", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", pix, "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape((-1, h, w, 3) if pix == "rgb24" else (-1, h, w))


def shifts(s): return sorted(tuple(float(v) for v in x.split(":")) for x in s.split(","))
def shift(S, t): return [d for a, d in S if a <= t + 1e-6][-1] if t >= S[0][0] - 1e-6 else S[0][1]


def sheet(a):
    W, H, fps, dur = info(a.reference); w = a.width; h = int(round(w * H / W / 2)) * 2; oW, oH, _, _ = info(a.ours); oh = int(round(w * oH / oW / 2)) * 2; end = min(a.end, dur - 1 / fps)
    if end < a.start: sys.exit(f"The reference is only {dur:.1f} s long.")
    ks = list(range(int(round(a.start * fps)), int(round(end * fps)) + 1, a.every)); T = [k / fps for k in ks]; O = [t + shift(a.shift, t) for t in T]; lo = max(0, min(O))
    R, U = frames(a.reference, w, h, fps, T[0], T[-1]), frames(a.ours, w, oh, fps, lo, max(O)); cols = min(a.cols, len(T)); rows = -(-len(T) // cols); ch = h + oh + 12
    S = Image.new("RGB", (cols * (w + 4), rows * ch), (120, 120, 120)); d = ImageDraw.Draw(S)
    for i, (k, t, o) in enumerate(zip(ks, T, O)):
        x, y = i % cols * (w + 4), i // cols * ch; q = k - ks[0]; u = int(round(o * fps)) - int(round(lo * fps))
        if q < len(R): S.paste(Image.fromarray(R[q]), (x, y))
        if 0 <= u < len(U): S.paste(Image.fromarray(U[u]), (x, y + h + 2))
        d.text((x + 3, y + 2), f"{t:.2f}", fill=(255, 225, 0), stroke_width=1, stroke_fill=(0, 0, 0))
    S.save(a.out, quality=88); print(f"{a.out}: {len(T)} moments, theirs above, ours below. Open it and look for the first difference.")


def video(a):
    W, H, fps, dur = info(a.reference); _, _, _, od = info(a.ours); w = 960; h = int(round(w * H / W / 2)) * 2; d = a.shift[-1][1]
    pre = f"tpad=start_duration={d}:start_mode=add:color=black," if d > 0 else f"trim=start={-d},setpts=PTS-STARTPTS," if d < 0 else ""
    fc = f"[0:v]fps={fps:.6f},{pre}tpad=stop_mode=clone:stop_duration=30,scale={w}:{h}[r];[1:v]fps={fps:.6f},scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2[o];[r][o]hstack,format=yuv420p[v]"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.reference, "-i", a.ours, "-filter_complex", fc, "-map", "[v]", "-map", "1:a?", "-t", f"{od:.3f}", "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", a.out], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr)
    print(f"{a.out}: theirs left, ours right." + (f" Lined up from {a.shift[-1][0]:g} s of theirs onward." if len(a.shift) > 1 else ""))


def edge(g):
    "how many pixels the clearest edges take from dark to light (10-90 %). Digital drawings: 1. Film: 3-8"
    d = np.abs(np.diff(g, axis=1))[:, 12:-12]; W = []
    for i in np.argsort(d.ravel())[-4000::8]:
        y, x = divmod(int(i), d.shape[1]); s = g[y, x + 3:x + 23]; lo, hi = s.min(), s.max()
        if hi - lo < 90: continue
        u = ((s if s[0] < s[-1] else s[::-1]) - lo) / (hi - lo); a, b = np.nonzero(u > .1)[0], np.nonzero(u > .9)[0]
        if b[0] >= a[0]: W.append(b[0] - a[0])
    return float(np.median(W)) if len(W) > 20 else float("nan")


def grain(g):
    "noise in the flattest parts, where there is nothing else to see"
    q = 24; H, W = (n // q * q for n in g.shape); d = (g[:-2, :-2] - 2 * g[1:-1, 1:-1] + g[2:, 2:])[:H - q, :W - q] / 2.45; h, w = (n // q for n in d.shape)
    return float(np.percentile(d[:h * q, :w * q].reshape(h, q, w, q).std((1, 3)), 20))


def look(a):
    _, _, fps, dur = info(a.reference); C, warn = [], 0; print("  time     edge px         darkest       lightest      grain        (theirs / ours)")
    for t in a.at or [dur * (k + .5) / 12 for k in range(12)]:
        P = []
        for p, s in ((a.reference, t), (a.ours, t + shift(a.shift, t))):
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, s):.3f}", "-i", p, "-frames:v", "1", "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
            if len(r) != 1920 * 1080 * 3: break
            P.append(np.frombuffer(r, np.uint8).reshape(1080, 1920, 3))
        if len(P) < 2: continue
        (e, b, w, n), (E, B, V, N) = [(edge(g), np.percentile(g, 1), np.percentile(g, 99), grain(g)) for g in (p.astype(np.float32).mean(2) for p in P)]
        off = [m for m, bad in (("too sharp", E < e * .6), ("too soft", E > e * 1.7 + 1), ("blacks", abs(B - b) > 12), ("whites", abs(V - w) > 18), ("grain", abs(N - n) > 2 + n * .5)) if bad]; warn += bool(off)
        print(f"{t:6.2f}   {e:4.1f} {E:4.1f}      {b:4.0f} {B:4.0f}     {w:4.0f} {V:4.0f}     {n:4.1f} {N:4.1f}" + ("   <- " + ", ".join(off) if off else "")); C.append((t, P))
    if a.out and C:
        S = Image.new("RGB", (1284, len(C) * 364), (120, 120, 120)); d = ImageDraw.Draw(S)
        for j, (t, P) in enumerate(C):
            for i, p in enumerate(P): S.paste(Image.fromarray(p[360:720, 640:1280]), (i * 644, j * 364))
            d.text((4, j * 364 + 2), f"{t:.2f}", fill=(255, 225, 0), stroke_width=1, stroke_fill=(0, 0, 0))
        S.save(a.out, quality=92); print(f"{a.out}: the middle of each picture at full size, theirs left, ours right.")
    print(f"{warn} of {len(C)} moments differ." + (" Edges and grain go over the finished picture, lightly and scene by scene: finish(t) in film.py." if warn else ""))


def sound(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", "8000", "-f", "f32le", "-"], capture_output=True).stdout; return np.frombuffer(r, np.float32)


def check(a):
    W, H, fps, dur = info(a.reference); G = lambda p: frames(p, 192, 108, fps, pix="gray").astype(np.float32); D = lambda F: np.abs(np.diff(F, axis=0)).mean((1, 2))
    r, o = D(G(a.reference)), D(G(a.ours)); at = lambda i: i + int(round(shift(a.shift, i / fps) * fps)); E = a.scenes or list(np.arange(0, dur, 3)); E = [e for e in E if e < dur - .2] + [dur]
    print("Movement, scene by scene (1.00 = the same rhythm)")
    for s, e in zip(E, E[1:]):
        I = [i for i in range(int(round(s * fps)), min(int(round(e * fps)), len(r))) if 0 <= at(i) < len(o)]
        if len(I) < 5: continue
        x, y = o[[at(i) for i in I]], r[I]; c = np.corrcoef(x, y)[0, 1] if x.std() > 1e-6 and y.std() > 1e-6 else float("nan"); m = x.mean() / max(y.mean(), 1e-6)
        print(f"  {s:6.2f}-{e:6.2f} s  rhythm {c:5.2f}  amount {m:4.2f}x" + ("   <- look here" if c < .8 or not .6 < m < 1.7 else ""))
    print("Sudden jumps in ours (one frame much bigger than its neighbours)"); n = 0; back = {at(i): i for i in range(len(r))}
    for i in range(1, len(o) - 1):
        if o[i] > 4 and o[i] > 4 * max(o[i - 1], o[i + 1], .4):
            j = next((back[q] for q in (i, i + 1, i - 1, i + 2, i + 8) if q in back), None); k = r[max(0, j - 2):j + 3].max() if j is not None else 0; n += 1; print(f"  {(i + 1) / fps:6.2f} s  size {o[i]:5.1f}, theirs there {k:5.1f}" + ("   <- theirs has none: a pop?" if k < o[i] * .5 else ""))
    if not n: print("  none")
    z = [f"{(i + 1) / fps:.2f}" for i in np.where(o == 0)[0]]; print(f"Frozen frames in ours: {len(z)}" + (f" ({', '.join(z[:12])}{' ...' if len(z) > 12 else ''})" if z else ""))
    if a.same_sound:
        A, B = sound(a.reference), sound(a.ours); print("Sound against theirs")
        for t in np.arange(1, dur - 3, max(3, dur / 8)):
            u = int((t + shift(a.shift, t)) * 8000); x = B[u:u + 16000]; s0 = int((t - .1) * 8000); y = A[s0:s0 + 17600]
            if len(x) < 16000 or len(y) < 17600 or (x ** 2).sum() < 1e-3: continue
            N = 65536; c = np.fft.irfft(np.fft.rfft(y, N) * np.conj(np.fft.rfft(x, N)), N)[:1601]; k = int(np.argmax(np.abs(c))); q = abs(c[k]) / np.sqrt((x ** 2).sum() * (y[k:k + 16000] ** 2).sum() + 1e-9)
            print(f"  {t:5.1f} s  " + (f"{(800 - k) / 8:+.0f} ms, match {q:.2f}" if q > .5 else "a different sound here"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("sheet", sheet), ("video", video), ("check", check), ("look", look)):
        p = sp.add_parser(name); p.set_defaults(fn=fn); p.add_argument("reference"); p.add_argument("ours"); p.add_argument("--shift", type=shifts, default=[(0.0, 0.0)])
        if name != "check": p.add_argument("--out", required=name != "look")
        if name == "look": p.add_argument("--at", type=lambda s: [float(v) for v in s.split(",")])
        if name == "sheet":
            p.add_argument("--from", dest="start", type=float, required=True); p.add_argument("--to", dest="end", type=float, required=True); p.add_argument("--every", type=int, default=1); p.add_argument("--cols", type=int, default=7); p.add_argument("--width", type=int, default=270)
        if name == "check": p.add_argument("--scenes", type=lambda s: [float(v) for v in s.split(",")]); p.add_argument("--same-sound", action="store_true", help="ours uses the reference's own music: check it is in step")
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__": main()
