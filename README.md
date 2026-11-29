# Learn from GitHub

**Every week, turn GitHub Trending and Show HN into learning guides and solo side-project plans.**
每周把 GitHub 热门项目和 Show HN 新作变成「学习指南 + 一个人能做的项目方案」，中英双语。

**Live: https://hailey-studio.github.io/learn-from-github/**

![This week's dashboard](docs/screenshots/home.jpg)

| Per-repo guide | Trends across weeks |
|---|---|
| ![Guide page](docs/screenshots/guide.jpg) | ![Trends page](docs/screenshots/trends.jpg) |

## What you get
- **Dashboard** (`/zh`, `/en`): this week's projects with search, sort and category / Show HN filters.
- **A guide per repo**: detected tech stack (with evidence), how it works, what to learn, *Run it in 5 minutes* (install commands lifted from the README), a 4-step solo build plan, a resume line, ideas to make it your own, similar projects.
- **Trends** (`/trends`): category and language share with week-over-week change, a category × week heatmap, most-used tech (and what's new), difficulty spread, repos that keep coming back.
- **Weekly email**: top 8 trending + a Show HN section; dark and light, phone-friendly, with a plain-text part.
- **RSS** (`/zh/feed.xml`, `/en/feed.xml`), sitemap, Open Graph and hreflang on every page.

## How it works
```
GitHub Trending (overall + python / typescript / rust / go) ─┐
Hacker News "Show HN" (Algolia API, GitHub links only) ───────┤  sources/   (pluggable)
                                                              ▼
                     merge: blend lists, dedupe across sources, remember where each came from
                                                              ▼
       enrich: README + manifests from raw.githubusercontent.com (no API quota, on-disk cache)
                                                              ▼
   analyze: stack (from manifests) · language guess · category (weighted keywords) · quick start
            · guide (Analyzer interface — rules today, an LLM analyzer only has to return the same Guide)
                                                              ▼
        balance: at most 25% of the main list per category, then Show HN appended
                                                              ▼
                            data/weeks/<ISO week>.json  +  data/index.json
                              │                                   │
                  web/ (Next.js, static)                lfg.digest (Jinja → Resend)
```

## Stack
- **Pipeline**: Python 3.12, httpx, BeautifulSoup, Jinja2, pytest
- **Web**: Next.js 15 (App Router, fully static except `/api/subscribe`), TypeScript, Tailwind CSS v4, Vitest
- **Email**: Resend (audience for subscribers)
- **Automation**: GitHub Actions — `weekly.yml` (Monday 00:30 UTC: fetch → commit data → send email) and `ci.yml` (tests, lint, typecheck, build on every push / PR). Vercel redeploys on push.

## Design notes
- **Pluggable sources**: each implements `Source.fetch()`; the first source is the main list, the others are appended as extras. If an extra source fails, the week still ships.
- **Pluggable analyzers**: `RuleBasedAnalyzer` works offline with no API key.
- **Rate-limit aware**: everything comes from `raw.githubusercontent.com` / public HTML / Algolia, not the GitHub REST API (60 req/h unauthenticated).
- **Evidence, not guesses**: every detected technology keeps where it was found (e.g. `package.json: next`); guessed languages say so.
- **No category floods**: one hot topic can't take more than a quarter of the list.
- **Charts don't rely on color alone**: the trends page uses single-hue bars and labeled cells.

## Run it locally
```bash
# pipeline
cd pipeline
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m lfg.run                     # fetch this week → data/weeks/<week>.json
.venv/bin/python -m lfg.run --rebuild 2026-W48  # re-analyze a saved week without refetching
.venv/bin/python -m lfg.digest                  # → data/digest-preview.html / .en.html / .txt
.venv/bin/pytest

# web
cd ../web && npm install
npm run dev        # http://localhost:3000/zh
npm test           # vitest
npm run build
```

## Deploy
**GitHub Pages (zero setup, what this repo uses):** Settings → Pages → Source: **GitHub Actions**. The `pages.yml` workflow builds a static export on every push and after every weekly run → `https://<owner>.github.io/<repo>/`. The email subscribe box shows "coming soon" there (no server for `/api/subscribe`).

**Or Vercel (adds the subscribe API):**
1. **Vercel** → *Add New → Project* → import this repo → set **Root Directory to `web`** → Deploy.
   The site's own URL is picked up automatically at build time (`VERCEL_PROJECT_PRODUCTION_URL`), so sitemap, RSS and share links are right without extra setup. Set `NEXT_PUBLIC_SITE_URL` only if you add a custom domain.
2. **GitHub → Settings → Secrets and variables → Actions**
   - Variable `SITE_URL` = your site URL (used for links in the email).
   - Secrets (only when you want to send email): `RESEND_API_KEY`, `RESEND_AUDIENCE_ID`, `DIGEST_FROM`, optional `DIGEST_TO`.
3. **Vercel → Project → Environment Variables** (only for the subscribe form): `RESEND_API_KEY`, `RESEND_AUDIENCE_ID`.
4. Trigger **Actions → weekly → Run workflow** once to check everything; leave *send* unticked until the email looks right.

## Roadmap
- [ ] Claude-powered analyzer (repo-specific summaries, real Chinese translations)
- [ ] More sources: Product Hunt, arXiv
- [ ] Per-week trend write-up ("why is everyone building browser agents?")
