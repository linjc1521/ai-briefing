"""Original synthesized music and effects for the JCAI Daily radio show (no samples used).

Same approach as the Bendigo kit's sound.py (additive/subtractive synthesis in numpy) but a different
sound: A-minor, 116 BPM, detuned-saw synths, side-chained pads, sub bass, 16th-note arps, whooshes
and glock hits. Needs numpy + scipy (filters).
"""
import numpy as np
from scipy.signal import butter, lfilter

SR = 44100
BPM = 116
BEAT = 60 / BPM
rng = np.random.default_rng(11)

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def tt(d): return np.arange(int(d * SR)) / SR
def lp(y, fc, o=2): b, a = butter(o, min(fc, SR / 2 - 100) / (SR / 2)); return lfilter(b, a, y)
def hp(y, fc, o=2): b, a = butter(o, fc / (SR / 2), 'high'); return lfilter(b, a, y)
def bp(y, lo, hi): b, a = butter(2, [lo / (SR / 2), min(hi, SR / 2 - 100) / (SR / 2)], 'band'); return lfilter(b, a, y)
def saw(f, t): return 2 * ((f * t) % 1) - 1

def place(buf, y, at):
    i = int(at * SR); n = min(len(y), len(buf) - i)
    if n > 0 and i >= 0: buf[i:i + n] += y[:n]

def supersaw(m, d, cut=3000, cents=(-9, 0, 9)):
    t = tt(d); f = hz(m)
    return lp(sum(saw(f * 2 ** (c / 1200), t + k * .13) for k, c in enumerate(cents)) / len(cents), cut)

def lead(m, d=.5, amp=.3, cut=4200, dec=7):      # bright plucky synth lead / arp note
    t = tt(d)
    return amp * supersaw(m, d, cut) * np.exp(-t * dec) * np.minimum(1, t * 400)

def stab(ms, d=1.0, amp=.25, dec=3.5):           # chord stab
    t = tt(d)
    return amp * sum(supersaw(m, d, 2600) for m in ms) / len(ms) * np.exp(-t * dec) * np.minimum(1, t * 300)

def pad(ms, d, amp=.1):
    t = tt(d)
    y = sum(supersaw(m, d, 1100) for m in ms) / len(ms)
    return amp * y * np.clip(np.minimum(t / .35, (d - t) / .5), 0, 1)

def bass(m, d=.45, amp=.4):
    t = tt(d); f = hz(m)
    y = np.sin(2 * np.pi * f * t) + .35 * lp(saw(f, t), 400)
    return amp * y * np.exp(-t * 3.2) * np.minimum(1, t * 200)

def glock(m, d=1.8, amp=.2):                     # bright bell
    t = tt(d); f = hz(m)
    y = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * dc) for r, a, dc in ((1, 1, 2.6), (2.76, .5, 4), (5.4, .25, 7)))
    return amp * y * np.minimum(1, t * 600)

def kick(amp=.5):
    t = tt(.28); return amp * np.sin(2 * np.pi * (50 * t + 45 * (1 - np.exp(-t * 28)) / 28)) * np.exp(-t * 14)

def hat(d=.07, amp=.12):
    t = tt(d); return amp * hp(rng.standard_normal(len(t)), 7000) * np.exp(-t * 60)

def clap(amp=.25):
    t = tt(.22); return amp * bp(rng.standard_normal(len(t)), 1200, 3800) * np.exp(-t * 22)

def crash(d=1.6, amp=.2):
    t = tt(d); return amp * hp(rng.standard_normal(len(t)), 3500) * np.exp(-t * 2.6)

def whoosh(d=.6, amp=.3, up=True):               # noise sweep
    t = tt(d); out = np.zeros(len(t)); bands = (500, 900, 1600, 2800, 4800, 8000)
    for k, c in enumerate(bands):
        centre = (k + .5) / len(bands) * d if up else d - (k + .5) / len(bands) * d
        out += bp(rng.standard_normal(len(t)), c * .7, c * 1.4) * np.exp(-((t - centre) / (d * .22)) ** 2)
    return amp * out / len(bands) * 3 * np.minimum(1, (d - t) / .05 + .01)

def blip(m, amp=.18):
    return lead(m, .16, amp, 5000, 22)

CH = {'Am': [57, 60, 64], 'F': [57, 60, 65], 'C': [55, 60, 64], 'G': [55, 59, 62]}
ROOT = {'Am': 45, 'F': 41, 'C': 48, 'G': 43}
HOOK = [(81, 0), (84, .5), (88, 1.0), (84, 1.5), (91, 2.0)]   # A5 C6 E6 C6 G6: the show's motif

def groove(chords, drums=True, arp=True, amp=1.0):
    d = len(chords) * 4 * BEAT; out = np.zeros(int((d + 2.5) * SR)); s16 = BEAT / 4
    for i, c in enumerate(chords):
        s = i * 4 * BEAT; ns = CH[c]; r = ROOT[c]
        pump = np.ones(int((4 * BEAT + .3) * SR)); tp = tt(4 * BEAT + .3)
        pump -= .55 * np.exp(-(tp % BEAT) * 9)                   # side-chain pump on every beat
        place(out, pad(ns, 4 * BEAT + .3, .13 * amp) * pump, s)
        for k, off in enumerate((0, 1.5, 2, 3.5)):
            place(out, bass(r if k % 2 == 0 else r + 12, .4, .34 * amp), s + off * BEAT)
        if arp:
            pat = [0, 1, 2, 1, 2, 1, 0, 1, 2, 1, 2, 3, 2, 1, 0, 1]
            tones = ns + [ns[0] + 12]
            for k, n in enumerate(pat):
                place(out, lead(tones[n] + 12, .3, (.12 if k % 4 else .17) * amp, 3600, 9), s + k * s16)
        if drums:
            for b in range(4):
                place(out, kick(.42 * amp), s + b * BEAT)
                place(out, hat(.07, .1 * amp), s + b * BEAT + BEAT / 2)
                if b % 2 == 1: place(out, clap(.2 * amp), s + b * BEAT)
    return out

def jingle():                                    # intro, about 5.7 s: riser, hit on beat 4, two bars of groove
    HIT = 3 * BEAT; out = np.zeros(int(7 * SR))
    place(out, whoosh(HIT, .5, True), 0)
    for k, m in enumerate((57, 60, 64, 69, 72, 76, 81, 84, 88, 93, 96)):
        place(out, lead(m, .3, .1 + .012 * k, 4200, 8), k * BEAT / 4 * 1.6)
    place(out, crash(1.8, .22), HIT); place(out, kick(.7), HIT)
    place(out, stab(CH['F'] + [72], 1.2, .3), HIT)
    place(out, groove(['F', 'G'], True, True, 1.0), HIT)
    for m, b in HOOK[:4]: place(out, lead(m + 0, .6, .28, 5200, 4.5), HIT + 4 * BEAT * 0 + b * BEAT)
    place(out, glock(93, 1.8, .15), HIT + 2 * BEAT)
    return out

def sting(k=0):                                  # section transition, about 1.4 s plus tail
    out = np.zeros(int(2.6 * SR)); base = ((81, 84, 88), (79, 83, 86), (77, 81, 84), (76, 79, 83))[k % 4]
    place(out, whoosh(.5, .38, True), 0)
    place(out, kick(.6), .45); place(out, crash(1.0, .14), .45)
    for j, m in enumerate(base):
        place(out, lead(m, .5, .3, 5200, 5), .45 + j * .13)
        place(out, glock(m + 12, 1.4, .13), .45 + j * .13)
    place(out, stab(CH['Am'] if k % 2 == 0 else CH['F'], .9, .18), .45)
    return out

def outro():                                     # about 5 s: rising motif, crash, final stab
    out = np.zeros(int(6 * SR)); HIT = 2 * BEAT
    place(out, whoosh(HIT, .4, True), 0)
    for k, m in enumerate((69, 72, 76, 81)): place(out, lead(m, .35, .22, 4800, 6), k * BEAT / 2)
    place(out, crash(2.4, .24), HIT); place(out, kick(.7), HIT)
    place(out, stab(CH['Am'] + [69, 76], 2.6, .32, 1.6), HIT)
    for m, b in HOOK[:3]: place(out, lead(m, .8, .3, 5200, 3.5), HIT + b * BEAT * .6)
    place(out, glock(93, 2.6, .2), HIT + .3); place(out, bass(33, 2.0, .5), HIT)
    return out

def bed_loop():                                  # quiet loop, no drums; the mixer ducks it under speech
    return groove(['Am', 'F', 'C', 'G'], False, True, .8)[:int(16 * BEAT * SR)]
