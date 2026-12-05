# Radio mix (music + effects for the voice)

`radio_mix.py` turns the day's ONE voice recording per language into a radio show: intro jingle, the voice split at
the story starts (cuts snapped to silence), a sting at each section change (companies / china / education / onx / notes),
a quiet synthesized bed ducked about 22 dB under speech, and an outro. Output is -16 LUFS mp3, about +16 s. No samples,
no TTS. `radio_sound.py` holds the synthesis (A minor, 116 BPM, detuned saws, side-chained pads, glock, whooshes), adapted
from the Bendigo kit's approach but with its own sound. Same music for EN and ZH. Needs numpy, scipy, ffmpeg.

```
python3 template/v3/radio/radio_mix.py YYYY-MM-DD/content.json \
  --en YYYY-MM-DD/audio/briefing-en.mp3 --zh YYYY-MM-DD/audio/briefing-zh.mp3 \
  --out-en YYYY-MM-DD/audio/radio-en.mp3 --out-zh YYYY-MM-DD/audio/radio-zh.mp3 --in-place
```
`--in-place` rewrites content.json: every `sections[].t.en/zh`, `audio.<lang>.src` (-> `audio/radio-*.mp3`) and `audio.<lang>.dur`.
Run it after the content.json has the voice start times and BEFORE `fill.py`. Keep the plain `briefing-*.mp3` files in the folder (input only).
Cue-list mode: `--cues cues.json --lang en --voice v.mp3 --out radio.mp3` (cues = `[{"id","t","group"}]`, writes `radio.marks.json`).
Check: loudness `ffmpeg -i radio-en.mp3 -af ebur128 -f null -`; a faster-whisper pass over a 60 s chunk.
