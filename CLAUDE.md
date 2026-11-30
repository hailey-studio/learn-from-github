# Learn from GitHub

每周把 GitHub Trending 和 Show HN 上的项目变成「学习指南 + 一个人能做的 side project 方案」。
三块：**data pipeline**（Python）→ **Dashboard**（Next.js，中英双语）→ **周刊邮件**（Resend）。

## 目录
- `pipeline/`：Python 3.12，包名 `lfg`。虚拟环境在 `pipeline/.venv`。
  - `lfg/sources/`：数据源，可插拔，每个实现 `fetch() -> list[RawItem]`，在 `sources/__init__.py` 的 `SOURCES` 注册。**第一个是主榜**（会按分类限额挑 24 个），后面的是附加源（最多 `--extra-limit` 个，排在主榜后面，挂了不影响整周）。
    - `github_trending.py`：总榜 + python/typescript/rust/go 语言榜，`merge_lists` 混合去重，`RawItem.lists` 记住在哪些榜。
    - `hacker_news.py`：Algolia 接口抓 Show HN（只要链接是 GitHub 仓库的），星数和简介从仓库网页读。`RawItem.meta` 里放 `hn_id / hn_points / hn_comments`。
  - `lfg/enrich.py`：从 `raw.githubusercontent.com` 拿 README 和依赖文件。**不走 GitHub API**（未登录每小时 60 次，共享 IP 下常常只剩几次）。
  - `lfg/analyze/`：
    - `stack.py`：从依赖文件认技术栈；`guess_language`（看配置文件）/ `guess_language_from_readme`（看 README 代码块）给没有语言的项目猜语言。
    - `category.py`：加权关键词分类（简介 ×3，README 只轻推）。`RESUME_NOUN` 是简历句里的说法。改关键词后**一定要跑测试**，`test_classify_regressions_w48` 记录了真实错分过的例子。
    - `quickstart.py`：从 README 的 Install / Quick start 段落抽命令（「5 分钟跑起来」）。
    - `guide.py`：`Analyzer` 接口 + `RuleBasedAnalyzer`（规则 + 模板，不调 LLM）。
    - `llm.py`：AI 分析器。`--analyzer auto`（默认）：有 `ANTHROPIC_API_KEY` 用 Claude（官方 SDK，`claude-opus-5-5`，JSON schema 结构化输出 + `fallbacks: "default"` 拒答兜底），否则有 `DEEPSEEK_API_KEY` 用 DeepSeek（httpx），都没有就用规则版。总是先跑规则版，AI 失败 / 拒答 / 校验不过就保留规则版。AI 只改文字（简介、为什么、怎么做、学什么、简历句）并加 `side_project`（1–2 天小项目）；分类、难度、技术栈仍是规则识别。参考了 luorui-14/learn-from-github 的思路（「只根据材料、不许编」「缩小版 side project」），那个仓库没有许可证，**不能复制它的代码**。
    - `tech_notes_extra.py`：约 130 种技术 / 语言的「可以学什么」说明。加了新的技术识别就要在这里补说明，否则 `test_every_detectable_tech_has_a_learning_note` 会失败。
  - `lfg/run.py`：入口。`merge_sources` 跨源去重，`balance` 每类最多 25%。`write_week` 写之前会生成小结并校验，不合格直接报错不写。
  - `lfg/narrative.py`：按数据写「本周小结」（中英文各几句，存在 `summary.narrative`，首页和邮件都用）。有上一周数据时才写涨跌。
  - `lfg/validate.py`：数据校验。`python -m lfg.validate` 检查 `data/` 下全部周和 index.json；CI 和每周任务都会跑。
  - `lfg/verify_live.py`：发邮件前确认线上网站中英文本周页都有全部项目（最多等 10 分钟），不全就不发。
  - `run.py` 保护：主榜少于 `--min-repos`（默认 10）个就不覆盖旧数据；`--smoke` 每个来源只跑 1 个、写到 `data/smoke/`（不进 git），试新分析器用。
  - `lfg/digest/`：周刊邮件。HTML（`template.html`，深色为主、浅色模式客户端有浅色版、手机自适应）+ 纯文本（`render_text`）。`--send` 才真的发。
- `data/`：pipeline 输出，进 git（网页构建时读它）。`data/weeks/<ISO 周>.json`、`data/index.json`。`digest-preview*` 不进 git。
- `web/`：Next.js（App Router，TypeScript，Tailwind v4），全静态（除了 `/api/subscribe`）。
  - 路由：`/[lang]`（本周）、`/[lang]/repo/[owner]/[name]`、`/[lang]/week/[week]`、`/[lang]/archive`、`/[lang]/trends`、`/[lang]/feed.xml`、`/sitemap.xml`、`/robots.txt`。
  - `src/lib/`：`data.ts`（读 JSON，server-only）、`trends.ts`、`related.ts`（同类项目 + `easierAlternatives` 更容易的练手项目）、`search.ts`（纯函数，有 vitest）、`og.tsx`（分享图样式；图片字体没有中文，只放英文）、`i18n.ts`（中英文案，两种语言的 key 必须一致，有测试检查）、`site.ts`（站点网址：`NEXT_PUBLIC_SITE_URL` → Vercel 的 `VERCEL_PROJECT_PRODUCTION_URL` → localhost）。
  - 客户端组件（`"use client"`）的 props 不能传函数，文案要传字符串（需要数字就用 `{n}` 占位）。
  - 分享图是 `og.png/route.tsx` 路由（不是 opengraph-image 约定）：这样静态版会生成真正的 .png，网址也不会重复 basePath。
  - 字体用 `geist` 包（本地文件），**不要改回 `next/font/google`**：构建时连不上 Google 会整站失败。
  - 颜色：`globals.css` 里的文字色都要对背景 ≥ 4.5:1，`contrast.test.ts` 会检查。
  - 构建前 `scripts/copy-data.mjs` 把 `../data` 拷到 `web/data`。
- `.github/workflows/`：`weekly.yml`（每周一抓数据、校验、commit；secrets 里有 AI key 就用 AI 写指南）、`ci.yml`（每次 push / PR 跑全部测试和构建）、`pages.yml`（静态导出发布到 GitHub Pages：`STATIC_EXPORT=1` + `BASE_PATH=/learn-from-github`，构建前删掉 `src/app/api`，push 和每周数据更新后都会自动发布；每周任务触发的那次发布成功后，`email` job 先跑 `lfg.verify_live` 再发邮件，没配 Resend 就跳过）。weekly / pages 失败会用 `.github/scripts/report-run.sh` 自动开 issue，下次成功自动关。
- 线上网址：https://hailey-studio.github.io/learn-from-github/ （GitHub Pages）。Vercel 没接上（需要用户在 Vercel 里连 GitHub 账号）。
- 静态版里网页内不要写死以 `/` 开头的 `<a href>`：用 `next/link`，或者拼上 `process.env.NEXT_PUBLIC_BASE_PATH`。
- `docs/NIGHT_SHIFT.md`：夜里自动做的任务清单和进度记录。`docs/screenshots/`：README 用的截图。

## 常用命令
- `cd pipeline && .venv/bin/python -m lfg.run`：抓本周数据。`--since daily|weekly|monthly`、`--limit 24`、`--extra-limit 6`、`--source github_trending`（只跑某个源）。
- `cd pipeline && .venv/bin/python -m lfg.run --rebuild 2026-W48`：不重新抓榜，只重新读 README、重新分析（改了分析器之后用）。
- `cd pipeline && .venv/bin/python -m lfg.digest`：生成邮件预览（`data/digest-preview.html` / `.en.html` / `.txt`）；加 `--send` 才发。
- `cd pipeline && .venv/bin/pytest`：38 个测试（AI 部分用假的客户端，不花钱），离线（`tests/fixtures/`）。`.venv/bin/python -m lfg.validate`：检查数据。
- `cd web && npm run dev` / `npm test`（vitest，35 个）/ `npm run typecheck` / `npm run lint` / `npm run build`。
- 网页 dev 和 build 不要同时跑（共用 `.next`，会把 dev 弄坏，报 `Cannot find module './586.js'`）；坏了就删 `.next` 重启。

## 注意
- 这台 Mac 的 python.org Python 没装证书：pip 和跑 pipeline 都加 `SSL_CERT_FILE=/etc/ssl/cert.pem`。
- 命令行 `git push` 没权限（403），推送要在 GitHub Desktop 里点 Push。
- 密钥只放 `.env`（不进 git），模板在 `.env.example`。不要替用户发邮件（`--send`）。
- 规则版指南里的项目简介是英文原文（没有 LLM 翻译），界面文字和指南模板是双语的。
- 趋势页的图只用单色 + 文字标签：原来的分类配色色盲检查不过关（紫和蓝分不清），不要在图里靠分类颜色区分。
- 每次改完跑 pytest + `npm test` + `npm run build` 再 commit。
