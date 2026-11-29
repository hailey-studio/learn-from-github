# Learn from GitHub

**Every week, turn GitHub Trending into learning guides and solo side-project plans.**
每周把 GitHub 热门项目变成「学习指南 + 一个人能做的项目方案」，中英双语。

- **Dashboard**: this week's trending repos, what people are building, and a guide per repo: tech stack, how it works, what to learn, a 4-step solo build plan, a resume line, and ideas to make it your own.
- **Weekly digest**: a newsletter-style email every Monday; each repo links back to its guide.
- **Data pipeline**: GitHub Trending → README + dependency manifests → stack detection → categorization → bilingual guide → JSON.

```
GitHub Trending ──▶ sources/ ──▶ enrich (README, package.json, pyproject, Cargo, go.mod…)
                                   │
                                   ▼
                     analyze: stack · category · guide (Analyzer interface)
                                   │
                         data/weeks/2026-W48.json
                          │                    │
                    web/ (Next.js)      digest (Jinja → Resend)
```

## Stack
- **Pipeline**: Python 3.12, httpx, BeautifulSoup, Jinja2, pytest
- **Web**: Next.js 15 (App Router, static generation), TypeScript, Tailwind CSS v4
- **Email**: Resend (audience for subscribers, `/api/subscribe` route)
- **Automation**: GitHub Actions weekly cron → commits data → Vercel redeploys

## Design notes
- **Pluggable sources**: every source implements `Source.fetch()`; adding Hacker News or arXiv is one file.
- **Pluggable analyzers**: `RuleBasedAnalyzer` works offline with no API key; an LLM analyzer only has to return the same `Guide` shape.
- **Rate-limit aware**: enrichment reads `raw.githubusercontent.com` instead of the REST API (60 req/h unauthenticated), with an on-disk cache.
- **Stack detection from manifests**, not guesses: every detected tech keeps its evidence (e.g. `package.json: next`).

## Run it
```bash
# pipeline
cd pipeline
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m lfg.run            # → data/weeks/<week>.json
.venv/bin/python -m lfg.digest         # → data/digest-preview.html
.venv/bin/pytest

# web
cd ../web && npm install && npm run dev   # http://localhost:3000/zh
```

To send emails, copy `.env.example` to `.env` and fill in the Resend values, then `python -m lfg.digest --send --to you@example.com`.

## Roadmap
- [ ] Claude-powered analyzer (repo-specific summaries, real Chinese translations)
- [ ] More sources: Hacker News, Product Hunt, arXiv
- [ ] Cross-week trend analysis ("why is everyone building browser agents?")
