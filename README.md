# Learn from GitHub

**Every week, turn GitHub Trending and Show HN into learning guides and solo side-project plans.**
每周把 GitHub 热门项目和 Show HN 新作变成「学习指南 + 一个人能做的项目方案」，中英双语。

**Live: https://hailey-studio.github.io/learn-from-github/**

![This week's dashboard](docs/screenshots/home.jpg)

| Per-repo guide | Trends across weeks |
|---|---|
| ![Guide page](docs/screenshots/guide.jpg) | ![Trends page](docs/screenshots/trends.jpg) |

## What you get
- **Dashboard** (`/zh`, `/en`): a rule-written *this week in short* summary, then this week's projects with search, sort and category / Show HN / beginner-friendly filters.
- **A guide per repo**: detected tech stack (with evidence), how it works, what to learn, *Run it in 5 minutes* (install commands lifted from the README), a 4-step solo build plan, a resume line, ideas to make it your own, easier warm-up projects (for hard repos) and similar projects.
- **Trends** (`/trends`): category and language share with week-over-week change, a category × week heatmap, most-used tech (and what's new), difficulty spread, repos that keep coming back.
- **Weekly email**: the weekly summary, top 8 trending + a Show HN section; dark and light, phone-friendly, with a plain-text part.
- **RSS** (`/zh/feed.xml`, `/en/feed.xml`), sitemap, hreflang, and a generated 1200×630 share image for every page.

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
          narrative + validate: weekly summary sentences; refuse to write malformed data
                                                              ▼
                            data/weeks/<ISO week>.json  +  data/index.json
                              │                                   │
                  web/ (Next.js, static)                lfg.digest (Jinja → Resend)
```

## Stack
- **Pipeline**: Python 3.12, httpx, BeautifulSoup, Jinja2, pytest
- **Web**: Next.js 15 (App Router, fully static except `/api/subscribe`), TypeScript, Tailwind CSS v4, Vitest
- **Email**: Resend (audience for subscribers)
- **Automation**: GitHub Actions — `weekly.yml` (Monday 00:30 UTC: fetch → validate → commit data → send email once Resend is configured), `pages.yml` (static export → GitHub Pages after every push and weekly run) and `ci.yml` (tests, data validation, lint, typecheck, build on every push / PR). A failed weekly or Pages run opens an issue and closes it again on the next success.

## Design notes
- **Pluggable sources**: each implements `Source.fetch()`; the first source is the main list, the others are appended as extras. If an extra source fails, the week still ships.
- **Pluggable analyzers**: `RuleBasedAnalyzer` works offline with no API key. Add `ANTHROPIC_API_KEY` (Claude, default `claude-opus-5-5`, structured JSON output + server-side refusal fallback) or `DEEPSEEK_API_KEY` and the guides are written by the model instead — real Chinese text, evidence-only (README + dependency files), plus a repo-specific *build it in 1–2 days* project. The rule-based guide is always computed first and kept whenever the model call fails, is refused, or doesn't validate.
- **Safe weekly runs**: fewer than 10 surviving projects → the previous week stays up; `--smoke` tries one project per source without touching the published data; the email is only sent after the live site shows every project of the new week.
- **Rate-limit aware**: everything comes from `raw.githubusercontent.com` / public HTML / Algolia, not the GitHub REST API (60 req/h unauthenticated).
- **Evidence, not guesses**: every detected technology keeps where it was found (e.g. `package.json: next`); guessed languages say so.
- **No category floods**: one hot topic can't take more than a quarter of the list.
- **Charts don't rely on color alone**: the trends page uses single-hue bars and labeled cells; every text color meets WCAG AA (4.5:1), enforced by a test.
- **Bad data never ships**: `lfg.validate` runs before writing, in the weekly job and in CI.
- **Builds don't need the network**: fonts ship with the `geist` package instead of being fetched from Google Fonts.
- **Every detectable technology has a learning note** (≈130), enforced by a test.

## Run it locally
```bash
# pipeline
cd pipeline
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m lfg.run                     # fetch this week → data/weeks/<week>.json
.venv/bin/python -m lfg.run --rebuild 2026-W48  # re-analyze a saved week without refetching
.venv/bin/python -m lfg.run --smoke             # 1 project per source → data/smoke/, nothing published
.venv/bin/python -m lfg.run --analyzer claude   # force an analyzer: auto (default) | rules | claude | deepseek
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
   - Secret for AI-written guides (optional): `ANTHROPIC_API_KEY` or `DEEPSEEK_API_KEY`.
3. **Vercel → Project → Environment Variables** (only for the subscribe form): `RESEND_API_KEY`, `RESEND_AUDIENCE_ID`.
4. Trigger **Actions → weekly → Run workflow** once to check everything; leave *send* unticked until the email looks right.

## Roadmap
- [x] AI analyzer (Claude / DeepSeek) — switch on by adding an API key
- [ ] Show the 1–2 day project in the email too
- [ ] More sources: Product Hunt, arXiv
- [x] Weekly summary (rule-based) — an LLM version could explain *why* a trend is happening
