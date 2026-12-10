# -*- coding: utf-8 -*-
"""Erzeugt einen einfachen Test-Takt (Bassdrum, Hi-Hat, Bass, Flächenklang) NUR zum Prüfen der Beat-Synchronität.
Kein Musikstück, nicht zum Veröffentlichen gedacht."""
import numpy as np, soundfile as sf, sys, os

bpm = float(sys.argv[1]) if len(sys.argv) > 1 else 124.0
sek = 70
sr = 44100
n = int(sr * sek)
out = np.zeros(n, np.float32)
iv = 60.0 / bpm
rng = np.random.RandomState(3)


def add(sig, t):
    i = int(t * sr)
    if i >= n:
        return
    j = min(n, i + len(sig))
    out[i:j] += sig[:j - i]


tk = np.arange(int(0.35 * sr)) / sr
kick = np.sin(2 * np.pi * (48 * tk + 90 * (1 - np.exp(-tk * 30)) / 30)) * np.exp(-tk * 9)
th = np.arange(int(0.06 * sr)) / sr
hat = rng.randn(len(th)).astype(np.float32) * np.exp(-th * 90)
hat = np.diff(hat, prepend=0)
ts = np.arange(int(0.2 * sr)) / sr
snare = (rng.randn(len(ts)) * np.exp(-ts * 22) * 0.6 + np.sin(2 * np.pi * 190 * ts) * np.exp(-ts * 25) * 0.4).astype(np.float32)
tb = np.arange(int(iv * 0.9 * sr)) / sr
notes = [55.0, 55.0, 65.41, 49.0]  # A1, A1, C2, G1
beat = 0
t = 0.35  # erster Schlag bei 0,35 s, damit der Anfang nicht exakt bei 0 liegt
while t < sek - 0.5:
    add(kick * 0.9, t)
    if beat % 2 == 1:
        add(snare * 0.5, t)
    add(hat * 0.25, t + iv / 2)
    f = notes[(beat // 4) % 4]
    bass = np.sin(2 * np.pi * f * tb) * np.exp(-tb * 2.5) * 0.35
    add(bass, t + iv / 2 if beat % 2 == 0 else t)
    beat += 1
    t += iv
# Flächenklang
tt = np.arange(n) / sr
pad = np.zeros(n, np.float32)
for k, f in enumerate([220.0, 261.63, 329.63]):
    pad += (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.004 * tt)) * 0.03
out += pad * (0.6 + 0.4 * np.sin(2 * np.pi * tt / (iv * 8)))
out = out / max(1e-6, np.abs(out).max()) * 0.85
os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'musik'), exist_ok=True)
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'musik', f'TESTTON_nicht_veroeffentlichen_{int(bpm)}bpm.wav')
sf.write(p, out, sr)
print(p)
