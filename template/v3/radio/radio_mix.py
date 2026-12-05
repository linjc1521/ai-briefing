#!/usr/bin/env python3
"""Turn the day's single voice recording per language into a radio show.

  python3 template/v3/radio/radio_mix.py YYYY-MM-DD/content.json \
      --en YYYY-MM-DD/audio/briefing-en.mp3 --zh YYYY-MM-DD/audio/briefing-zh.mp3 \
      --out-en YYYY-MM-DD/audio/radio-en.mp3 --out-zh YYYY-MM-DD/audio/radio-zh.mp3 --in-place

Input: content.json (or a built briefing.html with the embedded data) whose sections carry t.en / t.zh
(story start seconds in the ONE voice file) and a `group`. Output: mixed mp3 per language (-16 LUFS), and
content updated with the new t.en/t.zh, audio.<lang>.src and audio.<lang>.dur (--in-place, or --write PATH).
Alternative to content: --cues cues.json = [{"id":"a","t":12.5,"group":"companies"}, ...] (needs --lang;
writes OUT.marks.json instead).

Show: intro jingle (voice enters over its tail) -> voice split at the story starts (each cut snapped to the
nearest silence) -> short sting wherever the group changes -> outro. A synthesized bed plays under the
voice, ducked to about -22 dB below speech. Adds about 14 s. No samples, no TTS. Needs numpy, scipy, ffmpeg.
"""
import argparse, json, os, re, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from radio_sound import SR, BEAT, jingle, sting, outro, bed_loop, place

HEAD = 3.6          # voice enters this many seconds after the start (over the jingle tail)
STING_GAP = 1.4     # seconds inserted at each section change
OUT_GAP = .25
BED_DB_VOICE, BED_DB_GAP = -22.0, -15.0
MUSIC_DB = -4.5     # jingle / stings / outro level vs speech RMS


def load_voice(path):
    raw = subprocess.check_output(['ffmpeg', '-loglevel', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'])
    return np.frombuffer(raw, np.float32).astype(float)

def read_content(path):
    txt = open(path, encoding='utf-8').read()
    if path.endswith('.html'):
        txt = re.search(r'id="brief-data">(.*?)</script>', txt, re.S).group(1).replace('<\\/', '</').replace('<\\!--', '<!--')
    return json.loads(txt)

def frames(y, n=441):
    k = len(y) // n
    return np.sqrt((y[:k * n].reshape(k, n) ** 2).mean(1) + 1e-12)

def snap(y, fr, t, lo=1.0, hi=.15, quiet=None):
    """Centre of the longest quiet run in [t-lo, t+hi]; else the quietest frame there."""
    a, b = max(0, int((t - lo) * 100)), min(len(fr) - 1, int((t + hi) * 100))
    if b <= a: return t
    seg = fr[a:b + 1]; q = seg < quiet; best, i = (0, a), 0
    while i < len(seg):
        if q[i]:
            j = i
            while j < len(seg) and q[j]: j += 1
            if j - i > best[0]: best = (j - i, a + i + (j - i) // 2)
            i = j
        else: i += 1
    return (best[1] if best[0] >= 8 else a + int(np.argmin(seg))) / 100

def rms(y):
    m = np.abs(y) > .01 * max(np.abs(y).max(), 1e-9)
    return float(np.sqrt((y[m] ** 2).mean())) if m.any() else 1e-6

def fade(y, a=.015, b=.03):
    y = y.copy(); na, nb = int(a * SR), int(b * SR)
    if len(y) > na + nb: y[:na] *= np.linspace(0, 1, na); y[-nb:] *= np.linspace(1, 0, nb)
    return y

def measure(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True)
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)[-1])

def loudnorm(y, out, kbps='128k', target=-16.0):
    _loudnorm(y, out, kbps, target)
    i = measure(out)
    if abs(i + 16) > .25: _loudnorm(y, out, kbps, target - (i + 16))    # correct the gating/true-peak shortfall

def _loudnorm(y, out, kbps, target):
    """Two-pass linear loudnorm to `target` LUFS (-1.5 dBTP), then mp3."""
    with tempfile.TemporaryDirectory() as d:
        w = os.path.join(d, 'mix.raw'); y = y / max(1.0, np.abs(y).max() / .98)
        open(w, 'wb').write(y.astype('<f4').tobytes())
        src = ['-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', w]
        r = subprocess.run(['ffmpeg', '-hide_banner', *src, '-af', f'loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True)
        j = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S).group(0))
        af = (f'loudnorm=I={target}:TP=-1.5:LRA=11:measured_I={j["input_i"]}:measured_TP={j["input_tp"]}:'
              f'measured_LRA={j["input_lra"]}:measured_thresh={j["input_thresh"]}:offset={j["target_offset"]}:linear=true')
        subprocess.check_call(['ffmpeg', '-y', '-loglevel', 'error', *src, '-af', af, '-ar', '44100', '-ac', '1', '-b:a', kbps, out])

def mix(voice_path, cues, out, kbps='128k'):
    """cues: list of (key, start_seconds, group). Returns ({key: new_start}, duration_seconds)."""
    v = load_voice(voice_path); v = v / max(np.abs(v).max(), 1e-9) * .8
    fr = frames(v); act0 = fr > .02 * fr.max(); srms = float(np.sqrt((fr[act0] ** 2).mean()))
    quiet = .12 * srms
    cues = sorted(cues, key=lambda c: c[1])
    cuts = [snap(v, fr, c[1], quiet=quiet) for c in cues]
    cuts = [min(max(c, .05), len(v) / SR - .05) for c in cuts]
    for i in range(1, len(cuts)):
        if cuts[i] <= cuts[i - 1] + .3: cuts[i] = min(cues[i][1], len(v) / SR - .05)   # too close: keep the cue time
    bounds = [0.0] + cuts + [len(v) / SR]
    segs = [fade(v[int(bounds[i] * SR):int(bounds[i + 1] * SR)]) for i in range(len(bounds) - 1)]
    pos, starts, stings, newt = HEAD, [], [], {}
    for i, s in enumerate(segs):
        if i >= 2 and cues[i - 1][2] != cues[i - 2][2]:       # segment i = story i-1; group changed -> sting
            stings.append(pos); pos += STING_GAP
            newt[cues[i - 1][0]] = pos - STING_GAP            # Listen jumps to the sting, then the story
        elif i >= 1:
            lead_in = max(0.0, cues[i - 1][1] - cuts[i - 1] - .15)
            newt[cues[i - 1][0]] = pos + lead_in
        starts.append(pos); pos += len(s) / SR
    vend = pos; pos += OUT_GAP; ostart = pos
    ol = outro(); total = ostart + len(ol) / SR - .6
    n = int(total * SR) + SR
    voice, music = np.zeros(n), np.zeros(n)
    for s, p in zip(segs, starts): place(voice, s, p)
    mscale = srms * 10 ** (MUSIC_DB / 20)
    jg = jingle(); jg = jg / rms(jg) * mscale
    jg *= np.interp(np.arange(len(jg)) / SR, [0, 3.0, 5.6], [1, 1, 0]); place(music, jg, 0)
    for k, p in enumerate(stings):
        st = sting(k); place(music, st / rms(st) * mscale * .8, p)
    place(music, ol / rms(ol) * mscale, ostart)
    # bed: loop aligned to the jingle's first beat, ducked under speech and stings, fading out before the outro
    loop = bed_loop(); loop = loop / rms(loop); b0 = int(3 * BEAT * SR)
    bed = np.zeros(n); L = len(loop)
    for k in range((n - b0) // L + 1):
        i = b0 + k * L; m = min(L, n - i)
        if m > 0: bed[i:i + m] = loop[:m]
    fa = np.zeros(n // 441 + 1); fv = frames(voice)
    fa[:len(fv)] = fv > quiet * .6
    for p in stings: fa[int(p * 100):int((p + STING_GAP + .6) * 100)] = 1
    env = np.zeros_like(fa); e = 0.
    for i, a in enumerate(fa):
        e += (a - e) * (.35 if a > e else .04); env[i] = e
    envs = np.interp(np.arange(n) / SR, np.arange(len(env)) / 100, env)
    lo, hi = srms * 10 ** (BED_DB_VOICE / 20), srms * 10 ** (BED_DB_GAP / 20)
    ramp = np.interp(np.arange(n) / SR, [0, 3.0, 5.0, vend, vend + .35], [0, 0, 1, 1, 0])
    mixed = voice + music + bed * (lo + (hi - lo) * (1 - envs)) * ramp
    loudnorm(mixed, out, kbps)
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out]))
    return newt, round(dur, 3)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('content', nargs='?', help='content.json or built briefing.html')
    ap.add_argument('--cues'); ap.add_argument('--lang', choices=['en', 'zh']); ap.add_argument('--voice'); ap.add_argument('--out')
    for l in ('en', 'zh'): ap.add_argument('--' + l); ap.add_argument('--out-' + l)
    ap.add_argument('--in-place', action='store_true'); ap.add_argument('--write'); ap.add_argument('--kbps', default='128k')
    a = ap.parse_args()
    if a.cues:
        if not (a.lang and a.voice and a.out): sys.exit('--cues needs --lang, --voice, --out')
        cues = [(c['id'], c['t'], c.get('group', '')) for c in json.load(open(a.cues))]
        newt, dur = mix(a.voice, cues, a.out, a.kbps)
        json.dump({'t': newt, 'dur': dur}, open(os.path.splitext(a.out)[0] + '.marks.json', 'w'))
        print('wrote', a.out, dur, 's'); return
    if not a.content: sys.exit('content.json required (or use --cues)')
    data = read_content(a.content); todo = [l for l in ('en', 'zh') if getattr(a, l)]
    if not todo: sys.exit('give --en and/or --zh voice files')
    for l in todo:
        out = getattr(a, 'out_' + l) or sys.exit(f'--out-{l} required')
        secs = [s for s in data['sections'] if isinstance(s.get('t'), dict) and isinstance(s['t'].get(l), (int, float))]
        if not secs: sys.exit(f'no sections with t.{l}')
        before = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', getattr(a, l)]))
        newt, dur = mix(getattr(a, l), [(s['id'], s['t'][l], s.get('group', '')) for s in secs], out, a.kbps)
        for s in secs: s['t'][l] = round(newt[s['id']], 2)
        data.setdefault('audio', {})[l] = {'src': 'audio/' + os.path.basename(out), 'dur': dur}
        print(f'{l}: {before:.1f}s -> {dur:.1f}s (+{dur - before:.1f}s)  {out}')
    dest = a.content if a.in_place else a.write
    if dest:
        if dest.endswith('.html'): sys.exit('write to a .json file')
        json.dump(data, open(dest, 'w', encoding='utf-8'), ensure_ascii=False, indent=2); print('wrote', dest)

if __name__ == '__main__':
    main()
