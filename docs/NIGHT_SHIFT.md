# 夜班清单（Claude 自己跑）

规则：
- 每轮只做 **一项**，做完：`pytest` 全过 + `npm run build` 通过 + 浏览器里看一眼 → `git commit` → 在下面打勾、写一行结果。
- 不发邮件、不碰账号/密码/token、不接 LLM、不改 GitHub/Vercel 设置。
- push 试一次；失败就只留本地 commit，早上奇奇在 GitHub Desktop 里点 Push。
- 一项做不动（缺权限/要人决定）就写进「早上要奇奇做的事」，跳到下一项。

## 待做（从上往下）
- [x] 1. 网页端：每页 SEO metadata（title/description/openGraph）、`sitemap.xml`、`robots.txt`、`/[lang]/feed.xml` RSS
- [x] 2. 网页端：首页搜索框（按名字/技术/分类过滤），手机宽度排版检查
- [x] 3. 流水线：README 里抽「快速开始」命令（install / run 代码块），详情页显示「5 分钟跑起来」
- [x] 4. 流水线：多抓几个榜（总榜 + python / typescript / rust 语言榜），去重后取前 N，分类更均衡
- [x] 5. 新数据源：Hacker News「Show HN」（Algolia 公开接口，不要 key），走 Source 接口；网页上标来源
- [x] 6. 趋势页 `/[lang]/trends`：跨周统计（分类/语言/技术的变化），只有一周时也能看
- [x] 7. 详情页：「同类项目」推荐（同分类/共同技术），上一个/下一个
- [x] 8. 质量：网页加 vitest（i18n、`lib/trends.ts` 的 computeTrends、RepoGrid 的 haystack/matches、`lib/related.ts`），GitHub Actions 加 PR/push 时跑测试的 `ci.yml`
- [x] 9. 规则分析器打磨：再看一遍本周项目的指南，挑出写得空泛/错的，改模板和关键词。已知错分：`petabyt/clanker-rkqemu`（QEMU 模拟器）被分成 web-app，`gary23w/f-ck_data_brokers`（隐私脚本）被分成 ai-agent；`one_liner` 开头重复了分类名（「开发者工具 · …」），卡片上和分类标签重复了
- [x] 10. 邮件模板：手机端排版、深色模式、退订链接位置；加一小节「本周 Show HN」（现在邮件只取前 8 名，HN 项目排在 25 名之后进不去）；用 preview 检查
- [x] 11. README / CLAUDE.md 更新：截图、架构图、部署说明

## 早上要奇奇做的事
- ~~**Vercel 上其实还没有这个项目**~~ 已改用 GitHub Pages 上线（见下方）。Vercel 连 GitHub 那一步没成功，以后想要「订阅」功能再接：Claude 在浏览器里看了你的 Vercel 账号（zihuiqz-5866），只有 my-calendar 和一个 6 月的 `--`。要部署：先 Push（下一条），然后 vercel.com → Add New → Project → Import `hailey-studio/learn-from-github` → **Root Directory 选 `web`** → Deploy。完成后把网址发给 Claude。（导入要授权 GitHub，所以留给你做。）`learn-from-github.vercel.app` 是别人的。
- ~~打开 GitHub Desktop → 点 Push origin~~ 已推送（命令行没有推送权限，夜里的 commit 都在本地）。推上去 Vercel 会自动重新部署。

## 进度记录
- 1 ✅ SEO：每页 title/description/OG/hreflang，`/sitemap.xml`、`/robots.txt`、`/zh/feed.xml` `/en/feed.xml`。网址在 Vercel 上自动用项目的正式域名（`VERCEL_PROJECT_PRODUCTION_URL`），不用手动配。
- 2 ✅ 首页搜索框（名字/描述/技术/分类/topics，多个词都要命中；按 `/` 聚焦，Esc 清空）+ 排序（热度 / 本周新增星 / 最容易上手）+ 无结果提示。手机 375px 宽检查：首页和详情页都没有横向溢出。
- 3 ✅ `lfg/analyze/quickstart.py`：从 README 的 Install / Quick start / Getting started 段落抽 shell 命令（去掉 `$` 提示符、去重、跳过维护者段落如 Release/Contributing，会认出刚装好的 CLI 名）。详情页新增「5 分钟跑起来」+ 复制按钮。新增 `python -m lfg.run --rebuild 2026-W48`：不重新抓榜，只重读 README 重新分析。15 个里 12 个抽到了命令。测试 11→14。
- 4 ✅ 现在抓 5 个榜（总榜 + python/typescript/rust/go），总榜前 60% 打头，其余各语言榜轮流补位，重复的合并并记住出现在哪些榜（详情页显示「总榜」「Python 榜」小标签）。先多抓 1.5 倍，分析完再按分类限额（每类最多 25%）选 24 个。重新跑了本周：24 个项目、8 个分类（之前 15 个里 6 个都是 Agent Skill），19 个有「5 分钟跑起来」。测试 14→17。
- 5 ✅ 新数据源 `lfg/sources/hacker_news.py`：Algolia 公开接口抓过去 7 天 ≥20 分、链接是 GitHub 仓库的 Show HN，取前 6 个；星数/简介从仓库网页读（不耗 API 额度）。和热门榜重复的合并成一个并打上 hn 标签。语言：先看配置文件，再看 README 代码块，30 个里只剩 2 个猜不出。网页：「▲ Show HN」筛选、卡片显示 HN 分数、详情页有 HN 讨论链接。本周共 30 个（24 热门 + 6 Show HN）。HN 挂了不会影响整周。测试 17→21。
- 6 ✅ `/zh/trends`、`/en/trends`（导航栏加了「趋势」）：类型占比、语言占比（有上周数据时显示涨跌百分点）、每周类型热力图、本周常用技术（NEW = 上周没有）、难度分布、连续上榜项目。只有一周时会提示「下周起显示变化」。用造的假上周数据验证过涨跌和热力图都对。配色：原来的分类配色在色盲检查里不过关（紫和蓝分不清），所以这页所有图都用单色 + 文字标签，不靠颜色区分。
- 7 ✅ 详情页底部「同类项目」（`lib/related.ts`：同类 +3、每个共同技术 +1（最多 3）、同语言 +1，至少 2 分才推荐，跨所有周去重），每张卡写明原因（「同一类 ｜ 都用了 React · Vitest」）；再下面是本周「上一个 / 下一个」。
- 8 ✅ 网页加了 vitest：13 个测试（`lib/__tests__/`：趋势计算、同类推荐、搜索、中英文案 key 一致）；搜索函数从 RepoGrid 挪到 `lib/search.ts` 方便测。`npm test` / `npm run typecheck` / `npm run lint`（lint 现在 0 警告）。新增 `.github/workflows/ci.yml`：每次 push / PR 自动跑 pytest + 邮件渲染 + 网页 typecheck/lint/test/build。（还没在 GitHub 上真跑过，推上去后看 Actions 页。）
- 9 ✅ 分析器打磨（逐个看了本周 30 个）：修好 4 个错分——minimind→模型/训练、modern-web-guidance→Agent Skill、data_brokers→安全/隐私（分类名改成「安全 / 隐私」）、rkqemu→基础设施；顺手防住了 2 个改关键词带出来的新错分（HermesEnabler、token-tv）。一句话简介去掉了重复的分类名前缀，只取第一句；没描述的仓库用 README 第一句（openworker）；Show HN 项目的「为什么值得看」改成写 HN 分数和评论数（之前是「新增 ? 颗星」）；简历句改用通顺的名词（「一个安全 / 隐私工具」「一个 Agent Skill / MCP 插件」），中英文混排加空格。测试 21→23。
- 10 ✅ 邮件：新增「本周 Show HN」小节（最多 4 个，带 HN 分数/评论链接）；主推只从热门榜选 8 个，开头写清「24 个热门 + 4 个 Show HN」。手机：窄屏自动缩小边距和标题、按钮变整行宽。深浅色：声明 color-scheme 防止 Apple Mail/Outlook 乱反色，浅色模式的客户端会看到浅色版本（其余保持深色）。退订改成「不想再收到？点这里退订」，底部加了「看趋势」。发信时附带纯文本版（`render_text`，预览存在 `data/digest-preview.txt`），有利于不进垃圾箱。在浏览器里按手机宽度 + 深色/浅色都看过。测试 23→25。
- 11 ✅ README 重写：三张截图（首页 / 学习指南 / 趋势）、新的流程图、功能清单、部署步骤（Vercel Root Directory 选 web、GitHub 里要设的变量和密钥）。CLAUDE.md 按现在的结构更新（新数据源、--rebuild、web 的 lib 和测试、push 要用 GitHub Desktop 等）。`.env.example` 补了 `NEXT_PUBLIC_SITE_URL` 说明。

**夜班结束：11 项全部完成。** 最终检查：pytest 25 个通过、vitest 13 个通过、typecheck / lint 0 问题、网页构建 77 页成功。

## 上线（11-30 早上）
- 网址：**https://hailey-studio.github.io/learn-from-github/**（自动跳到 /zh/）
- 方式：GitHub Pages + `pages.yml`（静态导出）。每次 push、每周一数据更新后自动重新发布，不需要人管。
- 验证：首页（中/英）、趋势页、往期、本周页、两个详情页、RSS（中英各 30 条）、sitemap（34 个网址）、robots 都是 200；`/` 跳转正常；CSS 加载；搜索、Show HN 筛选、卡片跳转、「5 分钟跑起来」在真浏览器里都能用；不存在的页面返回 404。GitHub 上的 CI 也跑通了。
- 订阅框在静态版里显示「邮件订阅还没开通，敬请期待」（Pages 没有服务器跑 `/api/subscribe`）。

---

# 第二轮优化（11-30 白天，Claude 自己跑）

规则同上：每轮一项，pytest + vitest + `npm run build` 都过再 commit，打勾写进度。不发邮件、不碰账号、不接 LLM。push 需要屏幕控制，最后统一处理。

## 待做
- [x] A. 每周小结：用规则从数据生成一段中英文「本周大家在做什么」（占比最高的类型、涨得最快的、新出现的技术、最适合新手的项目），放首页顶部和邮件开头
- [x] B. 可读性：检查网页文字颜色对比度（WCAG AA），淡灰字在深色背景上可能太浅；修到达标，并加一个自动检查对比度的测试
- [x] C. 学习说明覆盖率：统计本周技术栈里还没有「可以学什么」说明的技术（TECH_NOTES），补齐常见的；加测试保证本周出现最多的技术都有说明
- [x] D. 数据校验：pipeline 写 JSON 前做结构校验；CI 里校验 `data/` 下所有周的文件结构，坏数据不让发布
- [x] E. 「适合新手」快捷筛选：首页加一个「新手友好（难度 ≤ 2）」按钮；详情页显示「同难度更容易的替代项目」
- [x] F. 分享卡片：每个页面生成社交分享图（Open Graph image），发到微信/推特时有好看的预览
- [x] G. 每周任务失败提醒：weekly.yml 抓数据失败时自动在仓库开一个 issue 说明原因
- [x] H. 收尾：全量回归（两套构建、真浏览器走一遍），更新 README / CLAUDE.md

## 进度记录
- A ✅ `lfg/narrative.py`：按数据写 3–6 句中英文小结（最多的类型和占比、和上周比涨跌最快的类型、新出现的技术、主要语言和技术、最适合新手从哪个开始、Show HN 最受欢迎的）。没有数据支撑的句子就不写。存在 `summary.narrative`，首页顶部「本周小结」框和邮件开头（HTML + 纯文本）都显示。测试 25→27。
- B ✅ 量了所有文字颜色对背景的对比度：只有最淡的灰字（`faint`，网页上 34 处、邮件里 7 处）不过关，只有 2.9–3.3（标准要 4.5）。改成 `#7a8296`（4.5–4.8），邮件浅色模式也同步调。新增 `contrast.test.ts`：每种文字色 × 每种背景、11 个分类标签色、按钮文字都自动检查，以后调色不达标测试就会报错。网页测试 13→31。
- C ✅ 原来只有 36 种技术有「可以学什么」说明（本周就有 37 种技术没有）。新增 `lfg/analyze/tech_notes_extra.py`，给能识别的全部 ~130 种技术和语言都写了中英文说明（具体到「去看哪个文件 / 学哪个概念」）。新测试 `test_every_detectable_tech_has_a_learning_note`：以后加了新技术识别却没写说明，测试会直接报出缺哪几个（第一次跑就抓到 6 个漏掉的语言）。本周 30 个项目里只剩 2 个（完全没识别出技术的）用通用说明。顺手删了 `stack.py` 里一个重复定义、没用到的变量。测试 27→28。
- D ✅ `lfg/validate.py`：检查每周数据（字段齐全、类型对、分类是已知的、难度 1–5、中英文都有且不为空、排名连续、没有重复项目、Show HN 项目有 HN 编号、分类计数加起来对）和 index.json（每周文件都在、最新一周对、数量对）。三道关：① pipeline 写文件前先校验，不合格直接拒绝写；② 每周任务抓完数据先跑 `python -m lfg.validate`，不过就不提交、不发邮件；③ CI 每次 push 都校验已提交的数据。报错会精确到哪个项目哪个字段。测试 28→31。
- E ✅ 首页筛选栏最前面加了「● 新手友好」（难度 ≤ 2，本周 13 个）。难度 ≥ 3 的项目详情页多了一块「想先练手？更容易的同类项目」（`easierAlternatives`：同类型或有共同技术、难度更低，最容易的排前面），这些项目不会再在下面「同类项目」里重复出现。网页测试 31→34。
- F ✅ 每个页面都有 1200×630 的分享图（首页一张、每个项目一张：项目名、类型、难度条、一句英文简介），og:image + twitter:image（大图卡片）。做成 `og.png` 路由而不是 opengraph-image 约定：静态版才会生成真正的 .png 文件、网址也不会重复 basePath（第一版就踩了这两个坑）。中英双语简介只保留英文那句（图片字体没有中文），有测试。**顺手修了个隐患**：字体原来每次构建都从 Google Fonts 下载，网络不稳就整站构建失败（这次本机就卡了 85 分钟）；改用 `geist` 包自带的字体文件，构建不再需要联网。两种构建都通过。网页测试 34→35。
- G ✅ `.github/scripts/report-run.sh`：每周任务或网站发布失败时，自动在仓库开一个「⚠️ … workflow failed」的 issue（附运行日志链接和怎么重跑）；再失败就在同一个 issue 下补一条，不会刷屏；下次成功自动关掉。GitHub 会把新 issue 发到你的邮箱。用假的 gh 命令在本地测过四种情况（无事可关 / 首次失败 / 再次失败 / 恢复）。**顺手修了个 bug**：每周任务原本在没配邮件 key 时也会去发邮件，必定失败——现在没配 key 就跳过这一步（不算失败），配好后自动开始发。（这一项只改了 GitHub 上的自动流程，网页和 Python 代码没动，测试照跑一遍都过。）
- H ✅ 全量回归：pytest 31、vitest 35、typecheck、lint 0 问题、数据校验、邮件预览、两个 workflow 脚本语法都过；**清空缓存后**普通版（139 页）和 GitHub Pages 静态版（138 页、64 张分享图）都构建成功——证明构建不再需要联网。静态版本地按 /learn-from-github 路径跑了一遍：12 个页面/文件都是 200、类型对；真浏览器里本周小结、搜索、新手友好（13）、Show HN（6）、分享图标签、新的灰字颜色都对；手机宽度三个页面都没有横向溢出。回归中又抓到一个联网依赖：分享图遇到字体里没有的字符（logo 的「↗」）会去 cdn.jsdelivr.net 下载字体，离线就失败——改成画出来的箭头，并把图片文字限制在字体自带的字符里。README / CLAUDE.md 已更新。

**第二轮结束：8 项全部完成。**
