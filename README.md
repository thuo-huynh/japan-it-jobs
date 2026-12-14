# Japan IT Jobs

A personal dashboard of IT jobs in Japan, refreshed every morning by GitHub Actions.

- **Crawler** (`crawler/`, Python 3.12): one adapter per job board (TokyoDev, Japan Dev). GaijinPot blocks automated clients, so it is not crawled.
  It stores only metadata and a link to the original posting, never the full description.
- **Data** (`data/`): `jobs.json`, `companies.json`, `meta.json`, committed daily by the bot as
  `chore: daily data update`. Git history doubles as the data history.
- **Dashboard** (`web/`, Vite + React): a static site on GitHub Pages that filters entirely in the browser.
  Stars, "applied" and hidden jobs are saved in your browser's localStorage.

## How a daily run works

`.github/workflows/daily.yml` runs at 23:00 UTC (06:00 in Vietnam, 08:00 in Japan):

1. Crawl every source (about 1.5 s between requests, robots.txt respected).
2. Normalise salary (yen per year), Japanese level, tech, role, remote policy.
3. Merge with yesterday: the same opening on two sites becomes one job with both links;
   jobs no longer listed are marked closed and dropped after 90 days.
4. A source that errors, or returns under 30% of yesterday's count, is marked stale and its
   jobs are kept. After 3 failing days in a row the bot opens a `source-failing` issue.
5. Commit `data/`, then build and deploy the site.

The first page or two of each source are saved as the `page-samples` artifact of each run,
for writing parser fixtures when a site changes its layout.

## Local development

```bash
uv sync && uv run pytest              # crawler tests
uv run python -m crawler.run --only tokyodev
cd web && npm ci && npm run dev       # dashboard on http://localhost:5173
```

## One-time GitHub setup

- Settings → Pages → Source: **GitHub Actions**.
- Settings → Actions → General → Workflow permissions: **Read and write**.
- Run **Daily data update** once by hand from the Actions tab.
