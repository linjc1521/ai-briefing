> **Current format: `template/v3/`** (Neighbourly Notes design, see `template/v3/README.md`). Daily runs use
> `python3 template/v3/fill.py content.json YYYY-MM-DD/briefing.html`. The rest of this file documents the older scrolling template
> (still used by the 5 Dec 2026 page and by `/bendigo/`).

# briefing.html: the scrolling briefing template

One self-contained page (no build step, no framework). A normal vertically scrolling document:
sticky top bar (EN | 中文, **Aa** S/M/L/XL, and — when the issue has audio — a compact play/pause
button, a **0:00 / 6:00** time readout, and a 1× / 1.25× / 1.5× speed button), a thin reading-progress
bar, a numbered **contents** list, and a floating **⇧ Contents / ⇧ 目录** button after you scroll past it.
Each story has a **Listen / 听这段** button that starts playback at that story and updates the top control.
There is no bottom audio bar and no audio seek bar. On a narrow phone the top-bar title is dropped so the
controls stay on one row. Text reflows at every size. There is no scroll-snap and no text fitting.
The floating button sits just above iOS 26 Safari's floating toolbar (`--clear-b`, set by `setChrome()`).

**A daily run only changes one thing: the JSON block** between `<!--DATA-START-->` and `<!--DATA-END-->`.
Never edit the CSS or JS for a daily issue.

## Fill it

```
python3 template/fill.py content.json 2026-12-06/briefing.html
```

`fill.py` validates the JSON (both languages present, section times in order and inside the audio length,
duplicate ids), swaps the data block, and updates `<title>` and the meta description. Exit code 1 means it
printed errors and wrote nothing. `--template path` uses another filled copy as the template. Without it, it
uses `template/briefing.html`. `template/example.json` is the full 5 Dec 2026 AI issue. Copy it as a starting point.

## content.json schema

All text is **HTML** (use `<b>`, `<sup>`, `&amp;`). Escape plain text. A *bilingual* value is
`{"en": "...", "zh": "..."}`. Both keys are required. A plain string is shown in both languages (names, numbers).

```jsonc
{
  "meta": {
    "storage": "brief",                 // localStorage prefix: brief-fs / brief-lang / brief-rate (Bendigo: "bendigo")
    "brand": {"en":"AI Briefing","zh":"AI 简报"},        // top-right link, jumps to top
    "title": {"en":"AI Briefing","zh":"AI 简报"},        // the h1
    "eyebrow": {"en":"Curated for JC · Saturday edition","zh":"..."},  // small caps line above the h1
    "dateline": {"en":"Saturday 5 December 2026","zh":"2026年12月5日 星期六"},
    "lede": {"en":"<b>Headline.</b> One-paragraph summary","zh":"..."},   // optional
    "image": {"src":"img/x.jpg","alt":"...","credit":"<a href=...>Photo: ...</a>"},  // optional hero photo
    "accent": "#B4431B", "accentDark": "#EE9A72",        // one accent colour (light / dark mode)
    "footer": [ {"en":"...","zh":"..."} ],                // paragraphs (credits, voice, disclaimer)
    "links":  [ {"label":{"en":"All briefings","zh":"全部简报"},"href":"../"} ]   // ghost buttons in the footer
  },
  "audio": {                            // omit the whole key for a page with no audio
    "en": {"src":"audio/briefing-en.mp3","dur":362.998},  // path relative to the output html; dur in seconds
    "zh": {"src":"audio/briefing-zh.mp3","dur":360.359}
  },
  "sections": [                         // one per story, in order. The contents list is built from this.
    {
      "id": "deepseek",                 // anchor slug (a-z0-9-), unique
      "kicker": {"en":"Anthropic · Safety","zh":"Anthropic · 安全"},   // tags line
      "title":  {"en":"...","zh":"..."},
      "t": {"en": 29.35, "zh": 26.65},  // start time (seconds) of this story in each audio file → Listen button
      // body: use any of these (at least one). Rendered in this order:
      "photo":   {"src":"img/a.jpg","alt":"...","credit":"<a>Photo: ...</a>"},
      "dek":     {"en":"...","zh":"..."},                          // bigger intro line
      "stat":    {"value":"5,974","label":{"en":"votes ahead","zh":"..."}},
      "quote":   {"en":"...","zh":"..."},
      "paras":   [ {"en":"...","zh":"..."} ],                      // paragraphs
      "bullets": [ {"en":"...","zh":"..."} ],                      // hairline list
      "rows":    [ {"lead":{"en":"Sat 5","zh":"周六"}, "text":{"en":"...","zh":"..."},
                    "value":"30°",      // optional big number (weather); "href": "https://..." makes the row a link (events)
                    "href":"https://..."} ],
      "items":   [ {"head":{"en":"Claude","zh":"Claude"}, "paras":[{"en":"...","zh":"..."}], "sources":[...]} ],  // grouped posts
      "note":    {"en":"...","zh":"..."},
      "sources": [ {"label":"SCMP","href":"https://..."} ]         // label: string or bilingual. Keep one source per story
    }
  ]
}
```

## Audio and timestamps

* Generate one narration per language (one TTS call each), save as `audio/<name>-en.mp3` and `audio/<name>-zh.mp3`
  next to the output html, and put the exact durations in `audio.en.dur` / `audio.zh.dur`
  (`ffprobe -v error -show_entries format=duration -of csv=p=0 file.mp3`).
* `sections[i].t.en` / `.zh` = the second at which that story's narration starts in each file.
  Keep the narration order the same as the page order. Measure from word timestamps (Whisper or the
  chunk boundaries from the TTS script). The first story's `t` is usually 15–30 s, after the intro.
* A section with no `t` simply has no Listen button (`fill.py` warns).
* Speed (1 / 1.25 / 1.5) and language persist in `localStorage` (`<storage>-rate`, `<storage>-lang`).
  Switching language while playing continues from the same relative position in the other track.

## Notes for automated runs

* Keep `storage` the same across issues so readers' language, text-size and speed choices persist
  (`brief` for AI news, `bendigo` for Bendigo).
* Photos: put files next to the page (`img/…`), always include `credit` for CC-licensed images.
* Before publishing, open the page at 390×844 in EN and 中文 at the XL size. There should be no horizontal
  scroll. Contents links should jump to the right story, and the floating button should return to the contents.
* Fonts (Inter, Newsreader, Noto Serif/Sans SC) load from Google Fonts non-blocking with system fallbacks.
