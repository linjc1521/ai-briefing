#!/usr/bin/env python3
"""Join voice parts (e.g. the two halves of a script that was too long for one TTS call) into ONE voice file,
without losing quality, and check the result.

  python3 template/v3/join_voice.py part1.wav part2.wav [part3.wav ...] --out YYYY-MM-DD/audio/briefing-en.mp3 \
      [--gap 0.7] [--lufs -17] [--kbps 128k] [--wav-out joined.wav]

- Every part is decoded to 16-bit PCM, mono, at the highest sample rate among the parts (never downsampled,
  never converted to 8-bit). Parts are joined with `--gap` seconds of digital silence, sample-accurately, so
  the timeline is part1 + gap + part2 + ... (story timestamps stay valid).
- Optional short fades (--fade ms, default 5) at each part's edges avoid clicks; they only touch the edges.
- The mp3 is two-pass linear loudnorm to --lufs (default -17, like 6-8 Dec voice files), 44.1 kHz mono.
- CHECK: the joined audio is compared sample-by-sample with the decoded parts. If any part lost bits
  (e.g. the 8 Dec 2026 bug: the joined WAV was 8-bit, low byte zero -> hiss in every pause, about -42 dB,
  and a DC offset of -0.004) or the length is wrong, the script prints FAIL and exits 1.
"""
import argparse, json, os, re, subprocess, sys, tempfile
import numpy as np

def probe(path):
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                                            'stream=sample_rate,channels,codec_name', '-of', 'json', path]))
    s = j['streams'][0]
    return int(s['sample_rate']), int(s['channels']), s['codec_name']

def decode(path, sr):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', path, '-f', 's16le', '-ac', '1', '-ar', str(sr), '-'])
    return np.frombuffer(raw, '<i2').astype(np.int32)

def write_wav(path, x, sr):
    with tempfile.NamedTemporaryFile(suffix='.raw', delete=False) as f:
        f.write(x.astype('<i2').tobytes()); raw = f.name
    subprocess.check_call(['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ar', str(sr), '-ac', '1', '-i', raw,
                           '-c:a', 'pcm_s16le', path])
    os.unlink(raw)

def loudnorm_mp3(wav, out, target, kbps):
    for _ in range(2):
        r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', wav, '-af',
                            f'loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                           capture_output=True, text=True)
        j = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S).group(0))
        af = (f'loudnorm=I={target}:TP=-1.5:LRA=11:measured_I={j["input_i"]}:measured_TP={j["input_tp"]}:'
              f'measured_LRA={j["input_lra"]}:measured_thresh={j["input_thresh"]}:offset={j["target_offset"]}:linear=true')
        subprocess.check_call(['ffmpeg', '-y', '-v', 'error', '-i', wav, '-af', af, '-ar', '44100', '-ac', '1',
                               '-b:a', kbps, out])
        r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', out, '-af', 'ebur128', '-f', 'null', '-'],
                           capture_output=True, text=True)
        got = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)[-1])
        if abs(got - target) <= .3: break
        target = target - (got - target)
    return got

def check(joined, parts, gap_n):
    """Bit-exact comparison of the joined PCM against the source parts."""
    ok, pos, msgs = True, 0, []
    for i, p in enumerate(parts):
        seg = joined[pos:pos + len(p)]
        if len(seg) != len(p) or not np.array_equal(seg, p):
            ok = False
            diff = int(np.sum(seg != p[:len(seg)])) if len(seg) == len(p) else -1
            hi = len(seg) == len(p) and np.array_equal(seg >> 8, p >> 8)
            msgs.append(f'part {i + 1}: {diff} samples differ' + (' (only the low byte: BIT-DEPTH LOSS / 8-bit conversion)' if hi else ''))
        pos += len(p)
        if i < len(parts) - 1:
            g = joined[pos:pos + gap_n]
            if len(g) != gap_n or np.any(g != 0): ok = False; msgs.append(f'gap after part {i + 1}: not {gap_n} silent samples')
            pos += gap_n
    if pos != len(joined): ok = False; msgs.append(f'length mismatch: joined {len(joined)} vs expected {pos}')
    lb0 = float(np.mean((joined & 0xFF) == 0))
    if lb0 > 0.5: ok = False; msgs.append(f'{lb0:.0%} of samples have a zero low byte (8-bit audio)')
    return ok, msgs

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('parts', nargs='+')
    ap.add_argument('--out', required=True, help='output .mp3 (or .wav)')
    ap.add_argument('--gap', type=float, default=0.7, help='silence between parts, seconds (default 0.7)')
    ap.add_argument('--fade', type=float, default=5, help='edge fade per part in ms (default 5)')
    ap.add_argument('--lufs', type=float, default=-17.0)
    ap.add_argument('--kbps', default='128k')
    ap.add_argument('--wav-out', help='also keep the joined 16-bit WAV here')
    a = ap.parse_args()
    info = [probe(p) for p in a.parts]
    sr = max(i[0] for i in info)
    for p, (r, ch, c) in zip(a.parts, info):
        print(f'part {p}: {c} {r} Hz {ch} ch' + ('  (resampled to %d Hz)' % sr if r != sr else ''))
    parts = [decode(p, sr) for p in a.parts]
    nf = int(a.fade / 1000 * sr)
    faded = []
    for p in parts:
        p = p.copy()
        if nf and len(p) > 2 * nf:
            p[:nf] = np.round(p[:nf] * np.linspace(0, 1, nf)); p[-nf:] = np.round(p[-nf:] * np.linspace(1, 0, nf))
        faded.append(p)
    gap_n = int(round(a.gap * sr))
    seq = []
    for i, p in enumerate(faded):
        if i: seq.append(np.zeros(gap_n, np.int32))
        seq.append(p)
    joined = np.concatenate(seq)
    ok, msgs = check(joined, faded, gap_n)
    starts, pos = [], 0
    for i, p in enumerate(faded):
        starts.append(pos / sr); pos += len(p) + (gap_n if i < len(faded) - 1 else 0)
    with tempfile.TemporaryDirectory() as d:
        wav = a.wav_out or os.path.join(d, 'joined.wav')
        write_wav(wav, joined, sr)
        if a.out.endswith('.wav'):
            if os.path.abspath(wav) != os.path.abspath(a.out): write_wav(a.out, joined, sr)
            lufs = None
        else:
            lufs = loudnorm_mp3(wav, a.out, a.lufs, a.kbps)
    back = decode(a.out, sr) if a.out.endswith('.wav') else None
    dc = joined.mean() / 32768
    print('part starts (s):', [round(s, 2) for s in starts], '| total %.3f s' % (len(joined) / sr))
    print(f'DC offset {dc:+.5f}' + (f' | output {lufs:.1f} LUFS' if lufs is not None else ''))
    print('CHECK:', 'OK - joined audio is bit-exact with the source parts' if ok else 'FAIL - ' + '; '.join(msgs))
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main()
