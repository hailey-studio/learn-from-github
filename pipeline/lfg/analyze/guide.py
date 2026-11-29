"""Turn a repo + detected stack into a bilingual learning guide.

`Analyzer` is the seam: RuleBasedAnalyzer works offline with templates; a future ClaudeAnalyzer
should return the same `Guide` so the dashboard and digest need no changes.
"""
from __future__ import annotations

import re
from typing import Protocol

from ..models import Bilingual, Enriched, Guide, RawItem, Tech
from .category import label, resume_noun

# --- per-category templates -------------------------------------------------------------------

T = {
    "agent-skill": dict(
        base=2,
        why=("Skill 和 MCP 是给 AI agent「装插件」：不用训练模型，写清楚说明和几个脚本，Claude Code 这类工具就会多一项本事。门槛低、见效快，一个人一两个周末就能做出能用的东西。",
             "Skills and MCP servers are plugins for AI agents: no model training — clear instructions plus a few scripts give tools like Claude Code a new ability. Low barrier, fast payoff, doable solo in a weekend or two."),
        how=(["一个 SKILL.md：用自然语言写清楚什么时候用、怎么用、注意什么",
              "配套脚本或命令：agent 按说明去调用（比如 Python 脚本、CLI）",
              "MCP server 则是用协议把工具暴露出来，任何支持 MCP 的客户端都能调用",
              "好的 skill 会给 agent 明确的输入输出格式和失败时怎么办"],
             ["A SKILL.md that explains, in plain language, when and how to use it and what to watch out for",
              "Helper scripts or commands the agent calls by following those instructions",
              "An MCP server instead exposes tools over a protocol any MCP client can call",
              "Good skills give the agent explicit input/output formats and what to do on failure"]),
        plan=([("挑一个你重复做的事", "找一件你每周都让 AI 做、每次都要重新解释的事（比如整理笔记、剪视频、查资料）"),
               ("写 SKILL.md", "把步骤、规则、输出格式写清楚，先不写代码，直接在 Claude Code 里试"),
               ("加脚本", "把 agent 容易出错的部分写成脚本（调用 API、处理文件），skill 里说明怎么调用"),
               ("测试和发布", "准备 5 个真实例子测一遍，放到 GitHub，写清楚安装方法和 demo 截图")],
              [("Pick a task you repeat", "Something you ask AI to do weekly and re-explain each time (notes, video edits, research)"),
               ("Write SKILL.md", "Spell out steps, rules and output format — no code yet, try it in Claude Code directly"),
               ("Add scripts", "Turn the error-prone parts (API calls, file handling) into scripts the skill tells the agent to run"),
               ("Test and publish", "Run 5 real examples, push to GitHub with install steps and demo screenshots")]),
        stack=["Markdown (SKILL.md)", "Python 或 TypeScript 脚本", "MCP SDK（可选）"],
        twist=(["为你自己的专业或爱好做一个 skill（比如求职、写小红书、整理论文）",
                "把一个现有 skill 改成中文场景",
                "把 skill 升级成 MCP server，让更多客户端能用"],
               ["Build a skill for your own field or hobby (job hunting, social posts, paper notes)",
                "Adapt an existing skill to Chinese-language use cases",
                "Upgrade a skill into an MCP server so more clients can use it"]),
    ),
    "ai-agent": dict(
        base=4,
        why=("Agent 是现在 AI 圈最热的方向：让模型自己调用工具、多步完成任务。看懂一个真实的 agent 项目，比读十篇博客都有用。",
             "Agents are the hottest corner of AI right now: models that call tools and finish multi-step tasks. Reading a real one beats ten blog posts."),
        how=(["一个循环：模型思考 → 调用工具 → 读结果 → 再思考，直到任务完成",
              "工具（tools）用 JSON schema 描述，模型按 schema 生成调用参数",
              "上下文管理：长任务要压缩历史、记住关键状态",
              "权限和安全：哪些操作要用户确认，哪些可以自动执行"],
             ["A loop: the model thinks → calls a tool → reads the result → repeats until done",
              "Tools are described with JSON schemas; the model fills in the arguments",
              "Context management: long tasks need history compression and saved state",
              "Permissions: which actions need user approval and which run automatically"]),
        plan=([("只做一个工具的 agent", "用 Claude API 的 tool use 写一个最小循环，只接一个工具（比如读文件或搜网页）"),
               ("加 2–3 个工具", "让它能组合工具完成一件具体的事，比如「读我的笔记，整理成待办」"),
               ("加界面", "命令行或一个简单网页，能看到每一步它在想什么、调了什么工具"),
               ("加护栏", "危险操作前让用户确认，记录每一步日志，方便演示和面试时讲")],
              [("A one-tool agent", "Write a minimal loop with Claude API tool use and a single tool (read files or search the web)"),
               ("Add 2–3 tools", "Let it chain tools for one concrete job, e.g. 'read my notes and turn them into todos'"),
               ("Add a UI", "A CLI or simple web page that shows each step: what it thought and which tool it called"),
               ("Add guardrails", "Ask before risky actions and log every step — great for demos and interviews")]),
        stack=["Python 或 TypeScript", "Claude API (tool use)", "SQLite", "Next.js（可选）"],
        twist=(["只为一个很窄的场景做 agent（比如帮留学生改 cover letter），比做通用 agent 更容易做好",
                "把 agent 的每一步做成可视化时间线",
                "做成 MCP server，让 Claude Code 也能调用"],
               ["Target one narrow job (e.g. tailoring cover letters) — easier to make great than a general agent",
                "Visualize each agent step as a timeline",
                "Ship it as an MCP server so Claude Code can call it"]),
    ),
    "llm-app": dict(
        base=3,
        why=("LLM 应用是最容易做出成果、也最容易写进简历的方向：前端 + 后端 + 模型调用，一个人就能跑通。",
             "LLM apps are the fastest path to something demo-able and resume-worthy: frontend + backend + model calls, doable solo."),
        how=(["前端收集输入，后端组装 prompt 再调用模型 API",
              "如果是 RAG：先把文档切块、做 embedding 存进向量库，提问时检索相关片段塞进 prompt",
              "流式输出（streaming）让回答一个字一个字出来",
              "保存对话历史和用户数据"],
             ["The frontend collects input; the backend builds a prompt and calls the model API",
              "For RAG: chunk documents, embed them into a vector store, retrieve relevant chunks at question time",
              "Streaming makes answers appear token by token",
              "Conversation history and user data are persisted"]),
        plan=([("跑通一次模型调用", "写一个最小后端接口，收到问题 → 调 API → 返回答案"),
               ("做核心体验", "做一个界面，支持流式输出；先只服务一种用户、一种场景"),
               ("加数据", "如果需要知识库：上传文件 → 切块 → embedding → 检索"),
               ("打磨和上线", "加登录或本地存储，部署到 Vercel，录一个 30 秒 demo")],
              [("One model call end-to-end", "A minimal backend endpoint: question in → API call → answer out"),
               ("Core experience", "A UI with streaming; serve one user type and one scenario first"),
               ("Add data", "If it needs knowledge: upload → chunk → embed → retrieve"),
               ("Polish and ship", "Add auth or local storage, deploy to Vercel, record a 30-second demo")]),
        stack=["Next.js", "Claude API", "Vercel AI SDK", "Supabase 或 SQLite"],
        twist=(["换一个它没覆盖的用户群（比如中文用户、学生、某个专业）",
                "加一个「引用来源」功能，回答里每句话都能点回原文",
                "做成浏览器插件，在用户已经在的地方出现"],
               ["Serve an audience it ignores (Chinese speakers, students, one profession)",
                "Add citations so every sentence links back to its source",
                "Ship as a browser extension, where users already are"]),
    ),
    "ml-model": dict(
        base=5,
        why=("模型类项目最能看出底层功力。不一定要复刻训练，读懂它的推理流程和数据处理就很有收获。",
             "Model projects show depth. You don't need to retrain it — understanding its inference path and data handling is already valuable."),
        how=(["数据处理：原始数据怎么清洗、切分、转成张量",
              "模型结构：用的是哪种架构，在已有模型上改了什么",
              "训练或微调：损失函数、超参数、需要多少算力",
              "推理和部署：怎么把模型包成 API 或 demo（Gradio / Hugging Face Space）"],
             ["Data: how raw data is cleaned, split and turned into tensors",
              "Architecture: which model family, and what was changed",
              "Training / fine-tuning: loss, hyperparameters, compute needed",
              "Inference & deployment: wrapping the model as an API or demo (Gradio / HF Space)"]),
        plan=([("先跑起来", "按 README 在本地或 Colab 跑通推理，记下每一步在干什么"),
               ("换数据", "用一个你关心的小数据集做推理或轻量微调（LoRA）"),
               ("包成 demo", "用 Gradio 或 Streamlit 做一个能上传、能看结果的页面"),
               ("写清楚结论", "做一页对比：原模型 vs 你的版本，效果、速度、成本")],
              [("Run it first", "Follow the README to run inference locally or in Colab; note what each step does"),
               ("Swap the data", "Run inference or a light LoRA fine-tune on a small dataset you care about"),
               ("Wrap a demo", "A Gradio or Streamlit page to upload input and see results"),
               ("Write up findings", "One page comparing original vs yours: quality, speed, cost")]),
        stack=["Python", "PyTorch", "Hugging Face", "Gradio", "Google Colab"],
        twist=(["只做推理 + 好用的界面，不碰训练",
                "针对中文或某个垂直领域做评测",
                "把模型压缩到能在笔记本上跑"],
               ["Inference + a great UI only, skip training",
                "Benchmark it on Chinese or one niche domain",
                "Shrink it to run on a laptop"]),
    ),
    "devtool": dict(
        base=3,
        why=("开发者工具解决的是程序员自己的痛点，面试官一看就懂它的价值，也很适合讲「我为什么做这个」。",
             "Developer tools solve developers' own pain — interviewers instantly get the value, and it's a great 'why I built this' story."),
        how=(["核心是一个库或引擎，对外暴露简单的 API 或配置",
              "通过插件 / 配置文件扩展功能",
              "大量测试保证稳定，文档和例子决定有没有人用"],
             ["A core library or engine exposing a simple API or config",
              "Extensible via plugins or config files",
              "Heavy testing for stability; docs and examples decide adoption"]),
        plan=([("找到最小痛点", "从它的功能里挑一个你自己真的会用的，只做这一个"),
               ("写核心逻辑 + 测试", "先写测试再写实现，保证核心行为正确"),
               ("做好上手体验", "一条命令安装、一个例子跑通，README 写清楚"),
               ("发布", "发到 npm / PyPI，写一篇「我为什么做这个」")],
              [("Pick the smallest pain", "Choose one feature you'd actually use and build only that"),
               ("Core logic + tests", "Write tests first so the core behavior is solid"),
               ("Great onboarding", "One-command install, one working example, a clear README"),
               ("Publish", "Release to npm / PyPI and write a 'why I built this' post")]),
        stack=["TypeScript 或 Python", "Vitest / pytest", "GitHub Actions"],
        twist=(["做成 VS Code 插件或 Claude Code skill",
                "加 AI：让它自动解释报错或给出修复建议",
                "只服务一种语言或框架，做到最好用"],
               ["Ship it as a VS Code extension or a Claude Code skill",
                "Add AI: explain errors or suggest fixes automatically",
                "Serve one language or framework and be the best at it"]),
    ),
    "cli": dict(
        base=2,
        why=("命令行工具范围小、反馈快，是一个人最容易做完、做精的项目类型。",
             "CLIs are small in scope with fast feedback — the easiest project type to finish and polish solo."),
        how=(["解析命令行参数和子命令",
              "读写本地文件或调用外部 API",
              "终端里的彩色输出、进度条或交互式界面（TUI）",
              "打包成一条命令就能安装"],
             ["Parses arguments and subcommands",
              "Reads/writes local files or calls external APIs",
              "Colored output, progress bars or an interactive TUI",
              "Packaged for one-command install"]),
        plan=([("一个子命令", "只实现最核心的一个命令，能处理正常输入和错误输入"),
               ("让输出好看", "用 Rich / Ink 做彩色输出和进度提示"),
               ("加配置", "支持配置文件和环境变量"),
               ("发布", "发到 PyPI / npm / Homebrew，录一个终端 GIF 放进 README")],
              [("One subcommand", "Implement the single core command, handling good and bad input"),
               ("Make output pretty", "Colors and progress with Rich / Ink"),
               ("Add config", "Support a config file and env vars"),
               ("Publish", "Ship to PyPI / npm / Homebrew and put a terminal GIF in the README")]),
        stack=["Python + Typer + Rich", "或 Node + Commander + Ink"],
        twist=(["加一个 AI 子命令，用自然语言描述你想干嘛",
                "做成 TUI 交互界面",
                "专门为某个工作流（比如写日记、管理求职）做"],
               ["Add an AI subcommand that takes plain-language instructions",
                "Turn it into an interactive TUI",
                "Build it for one workflow (journaling, job hunting…)"]),
    ),
    "web-app": dict(
        base=3,
        why=("完整的 Web 应用最能展示全栈能力：前端、后端、数据库、部署都要碰到。",
             "A full web app shows full-stack skill best: frontend, backend, database and deployment all in one."),
        how=(["前端页面 + 组件库负责界面和交互",
              "后端 API 处理业务逻辑和权限",
              "数据库存用户数据，可能有实时同步",
              "部署：Docker 自托管或部署到云平台"],
             ["Frontend pages + a component library for UI",
              "Backend API for business logic and auth",
              "A database for user data, sometimes with realtime sync",
              "Deployment: self-hosted via Docker or a cloud platform"]),
        plan=([("画出核心页面", "只做最重要的 1–2 个页面，先用假数据"),
               ("接上后端和数据库", "做增删改查和登录"),
               ("做一个亮点功能", "挑它最有意思的一个功能认真做，其他都砍掉"),
               ("上线", "部署到 Vercel + Supabase，邀请 3 个朋友真用一周")],
              [("Sketch the core pages", "Only the 1–2 most important pages, with fake data first"),
               ("Wire backend + DB", "CRUD and sign-in"),
               ("One standout feature", "Pick its most interesting feature and do it well; cut the rest"),
               ("Ship", "Deploy to Vercel + Supabase and get 3 friends to use it for a week")]),
        stack=["Next.js", "Tailwind CSS", "Supabase", "Vercel"],
        twist=(["做成「只给自己用」的版本，去掉团队功能，体验更轻",
                "加一个 AI 功能（自动总结、自动分类）",
                "做成本地优先（local-first），数据存在用户电脑上"],
               ["Make a just-for-me version without team features",
                "Add one AI feature (auto-summary, auto-tagging)",
                "Go local-first: data stays on the user's machine"]),
    ),
    "infra": dict(
        base=5,
        why=("基础设施项目难度高，但能体现系统设计能力，面试系统设计题时很好用。",
             "Infra projects are hard but show system-design thinking — great material for system design interviews."),
        how=(["网络层：怎么收请求、转发、做连接管理",
              "存储层：数据怎么持久化、怎么保证一致性",
              "并发和性能：多线程 / 异步、缓存",
              "可观测性：日志、指标、告警"],
             ["Networking: accepting, routing and managing connections",
              "Storage: persistence and consistency",
              "Concurrency & performance: threads/async, caching",
              "Observability: logs, metrics, alerts"]),
        plan=([("读架构图", "先只看它的架构文档，画出请求从进到出的路径"),
               ("写一个玩具版", "用你熟悉的语言实现最核心的 10% 功能"),
               ("压测", "写一个 benchmark，对比你的版本和原版"),
               ("写设计文档", "记录你做的取舍，这份文档本身就是面试素材")],
              [("Read the architecture", "Study its design docs and draw the request path end to end"),
               ("Build a toy version", "Implement the core 10% in a language you know"),
               ("Benchmark", "Compare your version against the original"),
               ("Write a design doc", "Record your trade-offs — the doc itself is interview material")]),
        stack=["Go 或 Rust", "Docker", "Prometheus + Grafana"],
        twist=(["做一个「教学版」，每一步都有注释和图解",
                "只做一个子模块（比如它的缓存层）",
                "给它做一个可视化监控面板"],
               ["Build a teaching version with comments and diagrams at every step",
                "Rebuild just one module (e.g. its cache layer)",
                "Build a visual monitoring dashboard for it"]),
    ),
    "learning": dict(
        base=1,
        why=("学习资源类项目火，说明很多人在学这个方向。比起复刻，更值得做的是「把它变成一个工具」。",
             "A trending learning resource means many people are studying this area. Rather than copying it, turn it into a tool."),
        how=(["内容按主题整理成 Markdown",
              "社区通过 PR 贡献和维护",
              "有时配套练习题或示例代码"],
             ["Content organized by topic in Markdown",
              "Maintained by community pull requests",
              "Sometimes paired with exercises or sample code"]),
        plan=([("挑一章自己学", "选和你目标岗位最相关的一部分，真的学完"),
               ("做成互动形式", "把静态内容变成测验、闪卡或进度追踪网页"),
               ("加 AI 助教", "接 LLM，针对每一节回答问题、出题"),
               ("分享", "发到小红书 / LinkedIn，讲你怎么用它学习")],
              [("Study one chapter", "Pick the part most relevant to your target role and finish it"),
               ("Make it interactive", "Turn static content into quizzes, flashcards or a progress tracker"),
               ("Add an AI tutor", "Use an LLM to answer questions and generate exercises per section"),
               ("Share it", "Post about how you used it to learn")]),
        stack=["Next.js 或 Astro", "Markdown / MDX", "Claude API（可选）"],
        twist=(["做中文版或双语版", "做成间隔重复（spaced repetition）的复习工具", "按岗位生成个性化学习路线"],
               ["A Chinese or bilingual edition", "A spaced-repetition review tool", "Personalized roadmaps per target role"]),
    ),
    "desktop-mobile": dict(
        base=3,
        why=("桌面和移动 App 能直接装到手机电脑上用，demo 效果最好，也能体现对原生开发的理解。",
             "Desktop and mobile apps are the most tangible demos and show native-platform understanding."),
        how=(["界面层：原生（SwiftUI / Kotlin）或跨平台（Tauri / Electron / React Native / Flutter）",
              "本地存储和系统权限（通知、文件、菜单栏）",
              "打包、签名和分发"],
             ["UI: native (SwiftUI / Kotlin) or cross-platform (Tauri / Electron / React Native / Flutter)",
              "Local storage and OS permissions (notifications, files, menu bar)",
              "Packaging, signing and distribution"]),
        plan=([("一个屏幕", "只做核心的一个界面，跑在模拟器或本机上"),
               ("接本地数据", "数据存本地，重启后还在"),
               ("一个系统能力", "选一个原生功能做好：通知、快捷键、菜单栏、小组件"),
               ("打包分发", "打出可安装的包，放到 GitHub Releases")],
              [("One screen", "Build the single core screen running on a simulator or your machine"),
               ("Local data", "Persist data locally so it survives restarts"),
               ("One OS capability", "Nail one native feature: notifications, hotkeys, menu bar, widgets"),
               ("Package it", "Produce an installable build on GitHub Releases")]),
        stack=["Tauri + React", "或 SwiftUI", "或 Expo (React Native)"],
        twist=(["只做 macOS 菜单栏版，极简", "加 AI 功能，在本地跑小模型", "做成和手机同步的双端"],
               ["A minimal macOS menu-bar version", "Add AI with a small on-device model", "Sync between phone and desktop"]),
    ),
    "security": dict(
        base=4,
        why=("安全项目能体现对系统底层和攻防的理解，是很有区分度的方向。",
             "Security projects show low-level and adversarial understanding — a highly differentiating area."),
        how=(["收集信息或扫描目标（只在授权范围内）",
              "规则或特征库匹配问题",
              "生成报告和修复建议"],
             ["Collect information or scan targets (only with authorization)",
              "Match issues against rules or signatures",
              "Produce reports and remediation advice"]),
        plan=([("搭一个靶场", "在本地用 Docker 起一个故意有漏洞的环境"),
               ("实现一条检测规则", "只检测一种问题，并写清楚原理"),
               ("出报告", "生成一份易读的 HTML / Markdown 报告"),
               ("写文章", "写清楚问题原理和修复方法")],
              [("Set up a lab", "Run an intentionally vulnerable environment locally in Docker"),
               ("One detection rule", "Detect a single issue and document why it matters"),
               ("Generate a report", "Readable HTML / Markdown output"),
               ("Write it up", "Explain the issue and how to fix it")]),
        stack=["Python", "Docker", "pytest"],
        twist=(["做成给非技术用户的隐私体检工具", "用 LLM 解释扫描结果", "专注一种框架的安全检查"],
               ["A privacy checkup for non-technical users", "Use an LLM to explain findings", "Focus on one framework"]),
    ),
}

# --- per-tech learning notes --------------------------------------------------------------------

TECH_NOTES = {
    "Next.js": ("看它怎么用 Next.js 组织页面和路由（app/ 目录），哪些是服务端渲染、哪些在浏览器里跑",
                "See how it structures routes with Next.js (the app/ dir) and what renders on the server vs the browser"),
    "React": ("看组件怎么拆分、状态放在哪里", "Notice how components are split and where state lives"),
    "Vue": ("看 Vue 组件和响应式状态怎么组织", "See how Vue components and reactive state are organized"),
    "Tailwind CSS": ("界面用 Tailwind 写，可以直接抄它的样式组合", "UI uses Tailwind — you can borrow its class combos directly"),
    "FastAPI": ("后端是 FastAPI：看路由、Pydantic 模型和依赖注入怎么写", "Backend is FastAPI: study routes, Pydantic models and dependency injection"),
    "Express": ("看 Express 的路由和中间件链", "Study its Express routes and middleware chain"),
    "Hono": ("Hono 是轻量后端框架，能跑在边缘环境", "Hono is a light backend framework that runs on edge runtimes"),
    "Claude API": ("看它怎么调用 Claude API：prompt 怎么写、工具怎么定义", "See how it calls the Claude API: prompts and tool definitions"),
    "Claude Agent SDK": ("用了 Claude Agent SDK，可以学 agent 循环和工具权限是怎么配置的", "Uses the Claude Agent SDK — learn how the agent loop and tool permissions are configured"),
    "OpenAI API": ("看它怎么调用模型 API、怎么处理流式输出", "See how it calls the model API and handles streaming"),
    "MCP": ("用了 MCP（Model Context Protocol）：看它怎么把能力暴露给 AI 客户端", "Uses MCP: see how it exposes capabilities to AI clients"),
    "LangChain": ("用 LangChain 串流程，可以对比自己直接调 API 的写法", "Uses LangChain for orchestration — compare with calling the API directly"),
    "LangGraph": ("用 LangGraph 描述 agent 状态机", "Uses LangGraph to model the agent as a state graph"),
    "Vercel AI SDK": ("用 Vercel AI SDK 做流式对话界面", "Uses the Vercel AI SDK for streaming chat UI"),
    "PyTorch": ("模型用 PyTorch 写，重点看 model 定义和训练循环", "Model is in PyTorch — focus on the model definition and training loop"),
    "Hugging Face Transformers": ("基于 Transformers 加载预训练模型", "Loads pretrained models via Transformers"),
    "Playwright": ("用 Playwright 控制浏览器，可以学自动化和端到端测试", "Drives a browser with Playwright — learn automation and E2E testing"),
    "Prisma": ("数据库用 Prisma，看 schema.prisma 就能理解数据模型", "Uses Prisma — read schema.prisma to understand the data model"),
    "Drizzle ORM": ("数据库用 Drizzle，类型安全的 SQL", "Uses Drizzle for type-safe SQL"),
    "Supabase": ("后端用 Supabase（数据库 + 登录 + 存储一体）", "Uses Supabase for DB + auth + storage in one"),
    "PostgreSQL": ("数据存在 PostgreSQL，看表结构怎么设计", "Data in PostgreSQL — study the table design"),
    "SQLite": ("用 SQLite 做本地存储，一个人做项目的最佳选择", "SQLite for local storage — the best solo-project default"),
    "Docker": ("有 Dockerfile，可以学怎么把服务打包", "Has a Dockerfile — learn how the service is containerized"),
    "Electron": ("桌面端用 Electron：主进程和渲染进程怎么通信", "Desktop via Electron: how main and renderer processes talk"),
    "Tauri": ("桌面端用 Tauri（Rust 壳 + 网页界面），比 Electron 轻很多", "Desktop via Tauri (Rust shell + web UI), much lighter than Electron"),
    "Tokio": ("Rust 异步运行时 Tokio，学 async/await 并发", "Tokio async runtime — learn async/await concurrency in Rust"),
    "Ink (terminal UI)": ("用 Ink 拿 React 写终端界面", "Uses Ink to write terminal UIs in React"),
    "Ratatui (terminal UI)": ("用 Ratatui 写终端界面", "Terminal UI built with Ratatui"),
    "Bubble Tea (terminal UI)": ("用 Bubble Tea 写终端界面（Elm 架构）", "Terminal UI with Bubble Tea (Elm architecture)"),
    "Zod": ("用 Zod 校验数据，前后端共享类型", "Validates data with Zod and shares types across the stack"),
    "Gradio": ("demo 用 Gradio 搭，几行代码就有界面", "Demo built with Gradio — a UI in a few lines"),
    "browser-use": ("用 browser-use 让模型操作浏览器", "Uses browser-use to let the model drive a browser"),
    "TypeScript": ("全项目 TypeScript，看类型怎么定义能学到很多", "TypeScript throughout — the type definitions teach a lot"),
    "Rust": ("用 Rust 写，适合学所有权和性能优化", "Written in Rust — good for learning ownership and performance"),
    "Go": ("用 Go 写，看它的并发（goroutine）和项目结构", "Written in Go — study goroutines and project layout"),
    "Python": ("用 Python 写，上手门槛最低", "Written in Python — the lowest barrier to entry"),
}

from .tech_notes_extra import EXTRA_NOTES  # noqa: E402

TECH_NOTES = {**EXTRA_NOTES, **TECH_NOTES}  # the hand-tuned core notes win on overlap

HARD_LANGS = {"Rust", "C++", "C", "Zig", "Go", "CUDA", "Haskell", "OCaml"}

HOURS = {
    1: ("一个周末", "One weekend"),
    2: ("1–2 个周末", "1–2 weekends"),
    3: ("2–3 周（每天 1–2 小时）", "2–3 weeks (1–2 h/day)"),
    4: ("1 个月左右（只做核心功能）", "About a month (core features only)"),
    5: ("1–2 个月（建议只复刻一个模块）", "1–2 months (rebuild one module)"),
}


# --- README helpers -----------------------------------------------------------------------------

def readme_text(readme: str) -> str:
    """Strip markdown/HTML noise so we can show a readable excerpt."""
    t = re.sub(r"<!--.*?-->", " ", readme, flags=re.S)
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    return t


def readme_excerpt(readme: str, limit: int = 600) -> str:
    for para in re.split(r"\n\s*\n", readme_text(readme)):
        p = " ".join(para.split())
        letters = sum(ch.isalpha() for ch in p)
        if (len(p) > 80 and not p.startswith(("#", "|", "[", "-", "*", ">")) and p.count("http") < 2
                and p.count("|") + p.count("·") + p.count("•") < 3 and letters > 0.6 * len(p)):
            return p[:limit] + ("…" if len(p) > limit else "")
    return ""


def first_sentence(text: str, limit: int = 160) -> str:
    """First sentence of a description/README paragraph, cut at a word boundary if it's still long."""
    text = re.sub(r"(\*\*|__|`)", "", " ".join((text or "").split()))
    m = re.match(r"(.+?[.!?。！？])(\s|$)", text)
    s = m.group(1) if m and len(m.group(1)) >= 20 else text
    if len(s) > limit:
        s = s[:limit].rsplit(" ", 1)[0].rstrip(",;:—-") + "…"
    return s


def _join_label(prefix: str, label_zh: str) -> str:
    """'一个' + 'AI Agent' → '一个 AI Agent'; '一个' + '开发者工具' → '一个开发者工具'."""
    return f"{prefix} {label_zh}" if label_zh[:1].isascii() else f"{prefix}{label_zh}"


def readme_features(readme: str, n: int = 5) -> list[str]:
    """Bullet points under a Features/Highlights heading, if the README has one."""
    text = readme_text(readme)
    m = re.search(r"^#{1,4}\s*[^\n]*(features|highlights|what it does|why|key capabilities|功能|特性)[^\n]*\n(.*?)(?=^#{1,4}\s|\Z)",
                  text, flags=re.I | re.M | re.S)
    if not m:
        return []
    out = []
    for line in m.group(2).splitlines():
        line = line.strip()
        if re.match(r"^[-*+]\s+", line):
            item = re.sub(r"^[-*+]\s+", "", line)
            item = re.sub(r"[*_`]", "", item).strip()
            item = re.sub(r"^:[a-z_]+:\s*", "", item)
            if 8 < len(item) < 200:
                out.append(item)
        if len(out) >= n:
            break
    return out


# --- analyzers ----------------------------------------------------------------------------------

class Analyzer(Protocol):
    key: str

    def analyze(self, item: RawItem, enriched: Enriched, stack: list[Tech], category: str) -> Guide: ...


def difficulty(category: str, stack: list[Tech]) -> int:
    d = T[category]["base"]
    kinds = {t.kind for t in stack if t.kind not in ("language", "tooling", "testing")}
    if len(kinds) >= 4:
        d += 1
    if any(t.name in HARD_LANGS for t in stack if t.kind == "language"):
        d += 1
    if len(stack) <= 2 and category not in ("ml-model", "infra"):
        d -= 1
    return max(1, min(5, d))


class RuleBasedAnalyzer:
    key = "rules"

    def analyze(self, item: RawItem, enriched: Enriched, stack: list[Tech], category: str) -> Guide:
        t = T[category]
        names = [s.name for s in stack]
        d = difficulty(category, stack)
        desc = item.description or first_sentence(readme_excerpt(enriched.readme)) or "(no description)"
        hn = item.meta.get("hn_points")
        if hn:  # Show HN items have no "stars this week"; their signal is the HN score
            pulse_zh = f"在 Hacker News 的 Show HN 拿了 {hn} 分、{item.meta.get('hn_comments', 0)} 条评论（GitHub 上 {item.stars:,} 颗星）。"
            pulse_en = (f"{hn} points and {item.meta.get('hn_comments', 0)} comments on Show HN "
                        f"({item.stars:,} GitHub stars).")
        elif item.stars_period:
            pulse_zh = f"这周新增 {item.stars_period:,} 颗星（总共 {item.stars:,}）。"
            pulse_en = f"{item.stars_period:,} new stars in this window ({item.stars:,} total)."
        else:
            pulse_zh, pulse_en = f"GitHub 上 {item.stars:,} 颗星。", f"{item.stars:,} GitHub stars."

        features = readme_features(enriched.readme)
        how_zh, how_en = list(t["how"][0]), list(t["how"][1])
        if features:
            how_zh = [f"README 里的功能：{f}" for f in features[:3]] + how_zh[:2]
            how_en = [f"From the README: {f}" for f in features[:3]] + how_en[:2]

        learn_zh, learn_en = [], []
        # specific frameworks first, the language note last — it's the least informative
        ordered = [s.name for s in stack if s.kind != "language"] + [s.name for s in stack if s.kind == "language"]
        for n in ordered:
            if n in TECH_NOTES and len(learn_zh) < 5:
                learn_zh.append(TECH_NOTES[n][0])
                learn_en.append(TECH_NOTES[n][1])
        if not learn_zh:
            learn_zh = ["先读 README 和目录结构，找到入口文件（main / index / app）", "看 issues 里最多人讨论的问题，了解它的难点"]
            learn_en = ["Read the README and folder layout; find the entry file (main / index / app)",
                        "Skim the most-discussed issues to learn where the hard parts are"]
        learn_zh.append(f"看 {item.full_name} 最早的几次 commit：最初的版本往往最容易读懂")
        learn_en.append(f"Read the earliest commits of {item.full_name}: the first version is usually the easiest to follow")

        top = [n for n in names if n not in ("TypeScript", "JavaScript")][:3] or names[:3]
        stack_txt = ", ".join(top) if top else "a modern stack"
        stack_txt_zh = ", ".join(top) if top else "自选技术栈"
        short = first_sentence(desc, 90).rstrip(".")

        plan_zh = [{"title": a, "detail": b} for a, b in t["plan"][0]]
        plan_en = [{"title": a, "detail": b} for a, b in t["plan"][1]]
        starter = list(t["stack"])
        lang = item.language
        if lang and not any(lang.lower() in s.lower() for s in starter):
            starter_en = [f"{lang} (same as the original)"] + starter
            starter_zh = [f"{lang}（和原项目一样）"] + starter
        else:
            starter_en = starter_zh = starter

        return Guide(
            category=category,
            difficulty=d,
            hours=Bilingual(*HOURS[d]),
            # The category is already shown as a tag next to it, so the one-liner is just the project's own words.
            one_liner=Bilingual(zh=first_sentence(desc), en=first_sentence(desc)),
            why_it_matters=Bilingual(zh=f"{pulse_zh}{t['why'][0]}", en=f"{pulse_en} {t['why'][1]}"),
            how_it_works=Bilingual(zh=how_zh, en=how_en),
            learn=Bilingual(zh=learn_zh, en=learn_en),
            build_plan=Bilingual(zh=plan_zh, en=plan_en),
            starter_stack=Bilingual(zh=[s.replace(" 或 ", " / ").replace("或 ", "") for s in starter_zh],
                                    en=[s.replace(" 或 ", " / ").replace("或 ", "").replace("（可选）", " (optional)") for s in starter_en]),
            resume_line=Bilingual(
                zh=f"受 {item.full_name} 启发，独立设计并实现了{_join_label('一个', resume_noun(category, 'zh'))}（{stack_txt_zh}）：{short}",
                en=f"Designed and built a solo {resume_noun(category, 'en')} inspired by {item.full_name} using {stack_txt}: {short}"),
            twist_ideas=Bilingual(zh=t["twist"][0], en=t["twist"][1]),
            analyzer=self.key,
        )


ANALYZERS = {"rules": RuleBasedAnalyzer}
