"""sound_tones.py - is a musical note left in a sound? For every .wav in a folder: how far the strongest steady line stands out of the noise round it, in dB, and where. Noise alone reaches about 8 to 11; a note is far above that. Below 120 Hz (thumps) is not counted.
  python scripts/sound_tones.py review/sounds_hadal [another folder or file ...]"""
import glob, os, sys, wave, numpy as np
def read(p): w = wave.open(p); return np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).mean(1) / 32768, w.getframerate()
def tone(p, N=4096, hop=512, hold=10):   # a line must hold for about a tenth of a second
    x, sr = read(p); x = np.pad(x, (N // 2, N)); S = np.array([np.abs(np.fft.rfft(x[i:i + N] * np.hanning(N))) ** 2 for i in range(0, len(x) - N, hop)]); e = S.sum(1); best = (0, 0)
    f = np.arange(S.shape[1]) * sr / N; lo, hi = np.searchsorted(f, [120, 7000])
    for i in range(max(1, len(S) - hold)):
        m = S[i:i + hold]
        if e[i:i + hold].mean() < e.max() * 10 ** -3.5: continue
        m = np.exp(np.log(m + 1e-12).mean(0)); r = np.array([m[k] / np.median(m[max(1, k - 14):k + 15]) for k in range(lo, hi)]); k = int(r.argmax()); best = max(best, (10 * np.log10(r[k]), f[lo + k]))
    return best
for a in sys.argv[1:]:
    fs = sorted(glob.glob(os.path.join(a, "*.wav"))) if os.path.isdir(a) else [a]; out = [(os.path.basename(q)[:-4], *tone(q)) for q in fs]
    print(a, "| worst", ", ".join(f"{n} {d:.0f} dB at {h:.0f} Hz" for n, d, h in sorted(out, key=lambda o: -o[1])[:6]), "| middle", f"{np.median([o[1] for o in out]):.0f} dB")
