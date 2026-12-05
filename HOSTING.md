# Hosting

This is a static site. There is no build step. Every link and asset path is relative, so the same files work at a domain root or a subpath.

## Live sites

- **Primary (Netlify):** [https://jcai-ai-briefing.netlify.app/](https://jcai-ai-briefing.netlify.app/)
  - Site name: `jcai-ai-briefing`
  - Site id: `bb7bf630-1e1e-45b6-8554-8e4009358e88`
  - Team: `linjuncai` (Visualise Project)
  - Dashboard: [app.netlify.com/projects/jcai-ai-briefing](https://app.netlify.com/projects/jcai-ai-briefing)
  - Daily page: `https://jcai-ai-briefing.netlify.app/YYYY-MM-DD/briefing.html`
- **Backup (GitHub Pages):** [https://linjc1521.github.io/ai-briefing/](https://linjc1521.github.io/ai-briefing/) from repo `linjc1521/ai-briefing`, branch `main`. Leave this running.

`netlify.toml` publishes `.` and sends `briefings.json` with `Cache-Control: max-age=0, must-revalidate` so the homepage Latest hero updates as soon as a new day is deployed.

## Daily publish / deploy

Git-backed continuous deployment is **not** wired up yet. The Netlify connector can create sites and trigger a deploy, but it cannot attach a GitHub repo, and this machine has no Netlify CLI login. Do not ask JC for a Netlify token.

After `fill.py` / `add_day.py` and a commit + `git push` to `main` (that already updates GitHub Pages):

1. From the repo directory, call the **user-Netlify** connector tool `netlify-deploy-services-updater`, operation `deploy-site`, with `siteId` `bb7bf630-1e1e-45b6-8554-8e4009358e88`.
2. The tool returns a one-off shell command, typically:

   `npx -y @netlify/mcp@latest --site-id bb7bf630-1e1e-45b6-8554-8e4009358e88 --proxy-path "<url from the tool>"`

   Run it **in the repo directory**. Wait until it prints `Deploy is ready!` (do not add `--no-wait`). The `--proxy-path` URL is a short-lived credential — never commit it, never paste it into this file or into a chat with JC.
3. Give JC only the Netlify link: `https://jcai-ai-briefing.netlify.app/YYYY-MM-DD/briefing.html`

## Optional: connect GitHub for auto-deploy

If JC connects the repo once in the dashboard, every push to `main` will auto-deploy and the MCP step above can be dropped:

1. Open [the project](https://app.netlify.com/projects/jcai-ai-briefing) → Project configuration → Build & deploy → Continuous deployment → Connect to Git (or Import from Git).
2. Choose GitHub. This Netlify account already has GitHub connected as `linjc1521`. Pick `linjc1521/ai-briefing`, production branch `main`.
3. Leave the build command empty. Publish directory `.` (already in `netlify.toml`).
4. If Netlify asks to install or authorize the GitHub App on that repo, JC needs to approve it.

After that, a push is enough. Do not also run a manual `deploy --prod` on a Git-connected site unless you intend to replace the last Git deploy (the next push will overwrite it).

Do not commit `.netlify/` (see `.gitignore`).

## Continuous deployment (since 6 Dec 2026)
Netlify is now linked to GitHub for continuous deployment: Netlify site jcai-ai-briefing auto-deploys every push to main of linjc1521/ai-briefing. The daily run only needs to push, then confirm https://jcai-ai-briefing.netlify.app/ serves the new day (no connector deploy step needed). Use the connector deploy-site step only as a fallback if the auto-deploy has not appeared within ~5 minutes.
