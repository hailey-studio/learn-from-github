# Learn from GitHub

每周把 GitHub Trending 上的热门项目变成「学习指南 + 一个人能做的 side project 方案」。
三块：**data pipeline**（Python）→ **Dashboard**（Next.js，中英双语）→ **周刊邮件**（Resend）。

## 目录
- `pipeline/`：Python 3.12，包名 `lfg`。虚拟环境在 `pipeline/.venv`。
  - `lfg/sources/`：数据源，可插拔。每个源实现 `Source.fetch() -> list[RawItem]`。现在只有 `github_trending.py`。加新源（Hacker News、arXiv…）就加一个文件，在 `sources/__init__.py` 的 `SOURCES` 里注册。
  - `lfg/enrich.py`：从 `raw.githubusercontent.com` 拿 README 和依赖文件（package.json、pyproject.toml、Cargo.toml、go.mod…）。**不走 GitHub API**（未登录每小时 60 次，共享 IP 下经常只剩几次）；有 `GITHUB_TOKEN` 时才额外用 API 拿 topics。
  - `lfg/analyze/`：`stack.py` 从依赖认技术栈，`category.py` 判断项目类型，`guide.py` 生成中英文学习指南。
  - `lfg/analyze/guide.py` 里的 `Analyzer` 是接口：现在用 `RuleBasedAnalyzer`（规则 + 模板，不调 LLM）。以后接 Claude 就加一个 `ClaudeAnalyzer`，输出同样的 `Guide` 结构，网页和邮件都不用改。
  - `lfg/digest/`：周刊邮件（Jinja 模板 → HTML），`--send` 才真的用 Resend 发。
  - `lfg/run.py`：入口。`python -m lfg.run` 抓数据写到 `data/`。
- `data/`：pipeline 的输出，进 git（网页构建时读它）。`data/weeks/2026-W48.json`、`data/index.json`。
- `web/`：Next.js（App Router，TypeScript，Tailwind）。`/zh/...` 和 `/en/...` 两套路由。构建前 `scripts/copy-data.mjs` 把 `../data` 拷到 `web/data`。`/api/subscribe` 把邮箱加进 Resend audience。

## 常用命令
- `cd pipeline && .venv/bin/python -m lfg.run`：抓本周 trending，生成数据。`--since daily|weekly|monthly`，`--limit N`。
- `cd pipeline && .venv/bin/python -m lfg.digest`：生成周刊预览 `data/digest-preview.html`；加 `--send` 发出去。
- `cd pipeline && .venv/bin/pytest`：测试（离线，用 `tests/fixtures/`）。
- `cd web && npm run dev` / `npm run build`。

## 注意
- 这台 Mac 的 python.org Python 没装证书：pip 要加 `SSL_CERT_FILE=/etc/ssl/cert.pem`。
- 密钥只放 `.env`（不进 git），模板在 `.env.example`。
- 规则版指南里的项目简介是英文原文（没有 LLM 翻译），界面文字和指南模板是双语的。
- 每次改完跑测试再 commit。
