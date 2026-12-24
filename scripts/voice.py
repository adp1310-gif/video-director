# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""Match a narrator, and cut a read cleanly.

  voice.py measure theirs.wav a.mp3 b.mp3      pitch, melody range and tone of each voice; the first file is the one to match
  voice.py gaps    read.mp3                    every real silence in a read: cut only there, never on a transcript's word times

Give it a voice without music: from a finished film, separate the voice first (for example with demucs).
"""
import argparse, subprocess, sys
import numpy as np

SR = 16000


def load(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-af", "highpass=f=60", "-f", "f32le", "-"], capture_output=True)
    x = np.frombuffer(r.stdout, np.float32).astype(float)
    if len(x) < SR // 2:
        sys.exit(f"{path}: no sound in it. {r.stderr.decode().strip()[:200]}")
    return x


def level(x, n):
    c = np.cumsum(np.r_[np.zeros(n // 2 + 1), x ** 2, np.zeros(n - n // 2)])
    return np.sqrt(np.maximum(c[n:] - c[:-n], 0)[:len(x)] / n)


def measure(path):
    x = load(path); W, H = 1024, 160; win = np.hanning(W); pad = 2 * W
    top = level(x, W).max(); w = np.fft.irfft(np.abs(np.fft.rfft(win, pad)) ** 2)[:W]; F, S, loud = [], 0, 0
    for i in range(0, len(x) - W, H):
        y = x[i:i + W]
        if np.sqrt((y ** 2).mean()) < top * .08:
            continue
        loud += 1; p = np.abs(np.fft.rfft(y * win)) ** 2; S = S + p / p.sum()
        r = np.fft.irfft(np.abs(np.fft.rfft(y * win, pad)) ** 2)[:W] / (w + 1e-9); r /= r[0]
        lo, hi = SR // 400, SR // 65; k = lo + int(np.argmax(r[lo:hi]))
        if r[k] > .6:
            F.append(SR / k)
    if len(F) < 20:
        sys.exit(f"{path}: no clear voice found. Is there music on it?")
    a, m, b = np.percentile(F, [10, 50, 90]); fr = np.fft.rfftfreq(W, 1 / SR)
    db = lambda lo, hi: 10 * np.log10(S[(fr >= lo) & (fr < hi)].sum() / S.sum())
    return m, 12 * np.log2(b / a), db(80, 250), db(1000, 3000), db(3000, 8000)


def gaps(path, low=22, shortest=.025):
    x = load(path); e = 20 * np.log10(level(x, 240) + 1e-7); q = np.r_[False, e < np.percentile(e, 95) - low, False]
    d = np.flatnonzero(np.diff(q.astype(int))).reshape(-1, 2)
    return [(a / SR, b / SR) for a, b in d if b - a > shortest * SR]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["measure", "gaps"]); p.add_argument("files", nargs="+"); a = p.parse_args()
    if a.what == "measure":
        print(f"{'':28s}  pitch   melody        warmth  presence  brightness (dB)")
        first = None
        for f in a.files:
            m, st, lo, mid, hi = measure(f); first = first or m; off = 12 * np.log2(m / first)
            print(f"{f.split('/')[-1][:28]:28s}  {m:3.0f} Hz  {st:4.1f} semitones  {lo:5.1f}  {mid:7.1f}  {hi:7.1f}" + ("   <- the one to match" if f == a.files[0] else f"   {off:+.1f} semitones" + ("  close" if abs(off) < 2 else "")))
    else:
        for f in a.files:
            print(f); print("  " + "  ".join(f"{s:.2f}-{e:.2f}" for s, e in gaps(f)))
            print("Long ones are pauses. Ones under 0.08 s are often inside a word (before p, t, k, b): don't cut there.")
