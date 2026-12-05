# Hosting

This is a static site. There is no build step. Every link and asset path is relative, so the same files work:

- on GitHub Pages at a subpath, e.g. `https://linjc1521.github.io/ai-briefing/`
- on Netlify at the site root, e.g. `https://your-site.netlify.app/`

## Today (GitHub Pages)

The repo `linjc1521/ai-briefing` is published with GitHub Pages from the `main` branch, site root of the repo. The live URL is currently `https://linjc1521.github.io/ai-briefing/`.

## Moving to Netlify later

Do not create or deploy a site until you are ready. When you are:

1. Sign in to [Netlify](https://app.netlify.com/) and add a new site from the GitHub repo `linjc1521/ai-briefing`.
2. Leave the build command empty. Set the publish directory to `.` (this is already in `netlify.toml`).
3. Deploy. The homepage will be at the Netlify URL root (`/`), and each day at `/YYYY-MM-DD/briefing.html`.
4. Optional: attach a custom domain in the Netlify domain settings.
5. Once the Netlify site looks right, you can turn off GitHub Pages, or keep it as a backup. Update any short links you share (the daily routine currently uses the GitHub Pages URL).

`briefings.json` is sent with `Cache-Control: max-age=0, must-revalidate` so the Latest hero updates as soon as a new day is pushed.

The daily routine does not need to change for the move, apart from the public URL it puts in the morning message.
