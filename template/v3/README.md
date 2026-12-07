# template/v3: Neighbourly Notes design (current daily format)

The daily AI briefing uses the same design as Bendigo Neighbourly Notes · 街坊笔记: one Notion-like column (max 860px), grey page
(`#F3F4F6`) with white cards, blue `#0062CC`/`#2F7DE1` and orange `#F29A4A` accents, dark mode that follows the system
(`#000` / `#17181A` / `#6CB2FF`, plus a ☾/☀ button), inline SVG line icons in blue/orange tiles, no external scripts or fonts.
Chinese by default with an EN/中文 button, five text sizes (A− / A+, 15–23px).

Branding is baked into this template (the daily run must not edit the CSS or JS). The top-left home link is
**JCAI Studio**. Under the title, in the About card and in the footer, every page shows **Curated by JCAI Studio** /
**由 JCAI Studio 精选整理**, plus the existing AI-assisted note. `meta.brand` in the JSON is ignored for the top bar.


**Layout.** Sticky top bar: home link (back to the archive `../`), A− A+ · EN/中文 · theme, then one **mini player**
(round play/pause, current story title, `0:00 / 6:20` readout, 1× / 1.25× / 1.5× speed; no seek bar) and a 3px reading-progress line.
Below: eyebrow, h1, date/stories/audio props, a blue lede callout, a **contents** list, **section tabs**
(All · Major AI companies · Chinese AI · AI in education · On X), then one card per story under its section heading, and an About card
(AI-assisted note, per-story sources note, audio note) with your `footer` lines and "All briefings" button.
Every story card has source chips and a **Listen / 听这段** button that jumps the player to that story.
A floating **⇧ Contents / 目录** button appears after you scroll past the contents list.
The bottom is deliberately empty (the player lives at the top) and the floating button sits above iOS 26 Safari's toolbar
(`setChrome()` → `--chrome-b`, 90px fallback on iOS Safari, 48px in WeChat, plus safe-area insets; `viewport-fit=cover`).

## Daily run

1. Write `content.json` (schema below) and save the two narrations as `YYYY-MM-DD/audio/briefing-en.mp3` and `briefing-zh.mp3`.
2. Build and validate:

```
python3 template/v3/fill.py content.json 2026-12-07/briefing.html
```

`fill.py` exits 1 and writes nothing on an error (missing en/zh, bad group, duplicate id, `t` outside the audio length, bad link).
Warnings do not block (story without source link, story without `t`, audio file not next to the output).
3. Register the day on the homepage (this prepends or updates that date in `briefings.json`; do **not** edit root `index.html`):

```
python3 template/v3/add_day.py content.json 2026-12-07/briefing.html
```

The homepage (`index.html`) reads `briefings.json`. The first (newest) entry is the **Latest** hero; the archive is grouped by month automatically.
4. Write `YYYY-MM-DD/index.html` as a redirect to `briefing.html` (as before).
5. Commit, `git pull --rebase`, push.

To convert an old-format JSON (template/briefing.html): `python3 template/v3/migrate_v2.py old.json new.json` (adds `group`, prints the table).
`template/v3/example.json` is the full 5 Dec 2026 issue in the v3 schema. Copy it as a starting point.
Only the JSON block between `<!--DATA-START-->` and `<!--DATA-END-->` changes day to day. Never edit CSS/JS for an issue.

## content.json schema

Same as the old template plus one new field per story, **`group`**. All text is HTML (use `<b>`, `<sup>`, `&amp;`). A *bilingual*
value is `{"en": "...", "zh": "..."}` (both required); a plain string is shown in both languages.

```jsonc
{
  "meta": {
    "storage": "brief",            // localStorage prefix: brief-lang / brief-size / brief-theme / brief-rate. Keep it the same every day
    "brand":   {"en":"AI Briefing","zh":"AI 简报"},          // top-left home link text
    "title":   {"en":"AI Briefing","zh":"AI 简报"},          // h1 and mini-player idle title
    "eyebrow": {"en":"Curated by JCAI Studio · Sunday edition","zh":"由 JCAI Studio 精选整理 · 周日版"},
    "dateline":{"en":"Sunday 6 December 2026","zh":"2026年12月6日 星期日"},
    "lede":    {"en":"<b>Headline.</b> Summary of the day","zh":"..."},
    "image":   {"src":"img/x.jpg","alt":"...","credit":"..."},     // optional
    "footer":  [ {"en":"AI Briefing · Sunday 6 December 2026 · Curated by JCAI Studio","zh":"..."},
                 {"en":"Audio narration: Gemini voice (Puck), made for this page.","zh":"..."} ],
    "links":   [ {"label":{"en":"All briefings","zh":"全部简报"},"href":"../"} ],   // optional, default is All briefings
    "home":    "../"                                            // optional
    // meta.accent / accentDark are ignored: the design has fixed colours
  },
  "audio": {                       // omit for a page with no audio
    "en": {"src":"audio/briefing-en.mp3","dur":386.325},   // dur from ffprobe, in seconds
    "zh": {"src":"audio/briefing-zh.mp3","dur":380.682}
  },
  "sections": [                    // one per story; page order = group order, then this order
    { "id":"crypto",               // lowercase slug, unique, used for anchors
      "group":"companies",         // companies | china | education | onx | concept | notes
      "kicker":{"en":"Lead story · OpenAI · Security","zh":"头条 · OpenAI · 安全"},
      "title":{"en":"...","zh":"..."},
      "t":{"en":39.73,"zh":37.71}, // second this story starts in each audio file (Listen button); order may differ from the page
      // body, any of: photo, dek, stat{value,label}, quote, paras[], bullets[], rows[{lead,text,value,href}], items[{head,paras,sources}], note
      "paras":[{"en":"...","zh":"..."}],
      "sources":[{"label":"OpenAI","href":"https://..."}]   // one or more per story (warning if none)
    }
  ]
}
```

Groups: `companies` = Major AI companies, `china` = Chinese AI, `education` = AI in education (incl. the "For schools" take),
`onx` = On X (use `items` with `head` = Claude / ChatGPT / Notion / Grok, each item with its own `sources`),
`concept` = "AI 小白概念课 / AI concept of the day": one beginner-friendly explainer card per issue (id `concept`; title = the concept; plain-language paragraphs with an everyday analogy and a one-line "why it matters / 跟你有什么关系"; one reputable explainer link in sources), placed after On X.
`notes` = the closing "What we didn't find today" card (no tab, shown under All). If `group` is missing `fill.py` infers it from the id/kicker
and warns; set it explicitly.

## Audio and timestamps

One TTS call per language, whole script, saved next to the page as `audio/briefing-en.mp3` / `briefing-zh.mp3`.
`sections[i].t.en/.zh` is where that story begins in each file (from Whisper word timestamps or chunk boundaries). Switching language
while playing continues from the same spot in the same story. Speed and language persist in `localStorage`.

### Joining voice parts (when a script needed more than one TTS call)

Keep each script under about 6.8k EN / 2.6k ZH characters so each language fits ONE TTS call. If it still had to be split,
join the parts ONLY with `join_voice.py` (16-bit PCM throughout, sample-accurate silence gap, bit-exact check):

```
python3 template/v3/join_voice.py wav/part1a.wav wav/part1b.wav --out YYYY-MM-DD/audio/briefing-en.mp3 --gap 0.7
```
It must print `CHECK: OK`. Never join with an 8-bit / u8 intermediate (e.g. `-c:a pcm_u8`, `sample_fmts=u8`, numpy `uint8`,
or a byte-wise concat): on 8 Dec 2026 that cut the joined WAV to 8 bits (low byte zero), which put a steady hiss
(about -42 dB) into every pause of both languages plus a DC offset of about -0.004, and the radio mix carried it on.
Quick test for any voice file: in its pauses the level should be below about -60 dB, and DC offset about 0.000x.

## Checks before publishing

Open the page at 390×844: ZH and EN, light and dark, smallest and largest text size. No horizontal scroll (`scrollWidth == clientWidth`),
Listen seeks to the right story, tabs filter, contents links scroll to the story. Needs an HTTP server with Range support
(GitHub Pages has it) for seeking.
