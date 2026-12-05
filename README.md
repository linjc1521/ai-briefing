# JCAI Daily

Daily AI news briefings, curated by JCAI Studio. Bilingual (Simplified Chinese / English), to read or to hear.

- Live site: [https://jcaidaily.netlify.app/](https://jcaidaily.netlify.app/)
- Homepage: `index.html` (latest issue + monthly archive). The list lives in `briefings.json`.
- Each day: `YYYY-MM-DD/briefing.html`, built with `template/v3/` (`python3 template/v3/fill.py content.json YYYY-MM-DD/briefing.html`, then `python3 template/v3/add_day.py content.json YYYY-MM-DD/briefing.html`).
- Design notes and the content schema: `template/v3/README.md`.
- Hosting: `HOSTING.md`. GitHub Pages remains as a backup at `https://linjc1521.github.io/ai-briefing/`.
