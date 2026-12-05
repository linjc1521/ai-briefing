# Hosting

This is a static site. There is no build step. Every link and asset path is relative, so the same files work at a domain root or a subpath.

## Live sites

- **Primary (Netlify):** [https://jcaidaily.netlify.app/](https://jcaidaily.netlify.app/)
  - Site name: `jcaidaily`
  - Site id: `bb7bf630-1e1e-45b6-8554-8e4009358e88`
  - Team: `linjuncai` (Visualise Project)
  - Dashboard: [app.netlify.com/projects/jcaidaily](https://app.netlify.com/projects/jcaidaily)
  - Daily page: `https://jcaidaily.netlify.app/YYYY-MM-DD/briefing.html`
- **Backup (GitHub Pages):** [https://linjc1521.github.io/ai-briefing/](https://linjc1521.github.io/ai-briefing/) from repo `linjc1521/ai-briefing`, branch `main`. Leave this running.

`netlify.toml` publishes `.` and sends `briefings.json` with `Cache-Control: max-age=0, must-revalidate` so the homepage Latest hero updates as soon as a new day is deployed.

The old hostname `jcai-ai-briefing.netlify.app` no longer serves this site (Netlify does not redirect after a site rename). Use `https://jcaidaily.netlify.app/`.

## Continuous deployment

Netlify is linked to GitHub: every push to `main` of `linjc1521/ai-briefing` auto-deploys to `https://jcaidaily.netlify.app/`. After `fill.py` / `add_day.py`, commit and `git push` to `main`, then confirm the new day is live. Give JC only `https://jcaidaily.netlify.app/YYYY-MM-DD/briefing.html`.

Use the user-Netlify connector `deploy-site` step (siteId `bb7bf630-1e1e-45b6-8554-8e4009358e88`) only as a fallback if the auto-deploy has not appeared within about 5 minutes. Do not also run a manual production deploy when auto-deploy is working — the next push will overwrite it.

Do not commit `.netlify/` (see `.gitignore`).
