# JCAI Studio · AI Briefing

Daily AI news briefings, curated by JCAI Studio. Bilingual (Simplified Chinese / English), to read or to hear.

- Homepage: `index.html` (latest issue + monthly archive). The list lives in `briefings.json`.
- Each day: `YYYY-MM-DD/briefing.html`, built with `template/v3/` (`python3 template/v3/fill.py content.json YYYY-MM-DD/briefing.html`, then `python3 template/v3/add_day.py content.json YYYY-MM-DD/briefing.html`).
- Design notes and the content schema: `template/v3/README.md`.
- Moving the site to Netlify later: `HOSTING.md`. All paths are relative, so GitHub Pages (subpath) and Netlify (root) both work.
