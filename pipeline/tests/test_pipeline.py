import json
from pathlib import Path

from lfg.analyze.category import classify
from lfg.analyze.guide import RuleBasedAnalyzer, readme_excerpt, readme_features
from lfg.analyze.stack import deps_from_manifest, detect_stack
from lfg.models import Enriched, RawItem
from lfg.sources.github_trending import parse_trending

FIX = Path(__file__).parent / "fixtures"


def test_parse_trending_fixture():
    items = parse_trending((FIX / "trending.html").read_text())
    assert len(items) == 3
    first = items[0]
    assert first.full_name == "backnotprop/plannotator"
    assert first.url == "https://github.com/backnotprop/plannotator"
    assert first.language == "TypeScript"
    assert first.stars > 1000 and first.stars_period > 0
    assert first.description.startswith("The workspace")
    assert [i.rank for i in items] == [1, 2, 3]


def test_parse_trending_empty_page():
    assert parse_trending("<html></html>") == []


def test_package_json_stack():
    pkg = json.dumps({"dependencies": {"next": "15", "react": "19", "@anthropic-ai/sdk": "1", "@radix-ui/react-dialog": "1"},
                      "devDependencies": {"vitest": "3"}})
    names = [t.name for t in detect_stack({"package.json": pkg}, "TypeScript")]
    assert names[0] == "TypeScript"
    for n in ["Next.js", "React", "Claude API", "Radix UI", "Vitest"]:
        assert n in names
    assert names.index("Claude API") < names.index("Next.js") < names.index("Vitest")  # ai before frontend before testing


def test_python_manifests():
    pyproject = '[project]\nname="x"\ndependencies=["fastapi>=0.1", "anthropic[bedrock]", "torch ; python_version>\'3\'"]\n'
    eco, deps = deps_from_manifest("pyproject.toml", pyproject)
    assert eco == "py" and deps == ["fastapi", "anthropic", "torch"]
    eco, deps = deps_from_manifest("requirements.txt", "# c\nlangchain-core==1\n-e .\nrich\n")
    assert deps == ["langchain-core", "rich"]
    names = [t.name for t in detect_stack({"requirements.txt": "langchain-core\nrich\n"})]
    assert names == ["LangChain", "Rich (terminal UI)"]


def test_go_and_cargo():
    gomod = "module x\n\ngo 1.22\n\nrequire (\n\tgithub.com/spf13/cobra v1.8.0\n\tgorm.io/gorm v1.25.0\n)\n"
    assert [t.name for t in detect_stack({"go.mod": gomod})] == ["GORM", "Cobra (CLI)"]
    cargo = '[package]\nname="x"\n[dependencies]\ntokio = { version = "1" }\nclap = "4"\n'
    assert {t.name for t in detect_stack({"Cargo.toml": cargo})} == {"Tokio", "clap (CLI)"}


def test_bad_manifest_is_ignored():
    assert detect_stack({"package.json": "{not json", "pyproject.toml": "[[["}) == []


def test_classify_prefers_description():
    assert classify("A library of Agent Skills for the Stitch MCP server", "", [], []) == "agent-skill"
    assert classify("Open source personal agent with its own computer", "", [], []) == "ai-agent"
    assert classify("Awesome curated list of system design resources", "", [], []) == "learning"
    # README disclaimers mentioning security shouldn't beat the description
    assert classify("Claude Code skills for traders", "security " * 10, [], []) == "agent-skill"
    assert classify("", "", [], []) == "devtool"


def test_readme_helpers():
    md = ("# Tool\n\n![logo](x.png)\n\nEnglish | Français | Deutsch | Español | Português | 日本語 | 한국어 | Русский | Tiếng Việt\n\n"
          "This tool helps you turn trending repositories into learning guides that "
          "you can actually follow on weekends.\n\n## Features\n\n- **Fast** parsing of pages\n- Bilingual output in zh and en\n"
          "- x\n\n## Install\n\n- pip install\n")
    assert readme_excerpt(md).startswith("This tool helps")
    assert readme_features(md) == ["Fast parsing of pages", "Bilingual output in zh and en"]


def test_rule_guide_is_bilingual_and_complete():
    item = RawItem(source="github_trending", owner="a", name="b", url="https://github.com/a/b",
                   description="Agent skills for video editing", language="Python", stars=1200, stars_period=300)
    stack = detect_stack({"requirements.txt": "anthropic\n"}, "Python")
    g = RuleBasedAnalyzer().analyze(item, Enriched(), stack, "agent-skill")
    assert g.analyzer == "rules" and 1 <= g.difficulty <= 5
    for field in ["hours", "one_liner", "why_it_matters", "how_it_works", "learn", "build_plan",
                  "starter_stack", "resume_line", "twist_ideas"]:
        b = getattr(g, field)
        assert b.zh and b.en, field
    assert len(g.build_plan.zh) == len(g.build_plan.en) == 4
    assert "300" in g.why_it_matters.zh and "a/b" in g.resume_line.en
    assert any("Claude API" in x for x in g.learn.en)


def test_quickstart_prefers_install_section():
    from lfg.analyze.quickstart import quickstart

    readme = """# Cool tool
![badge](https://x/y.svg)

```js
import { cool } from "cool";
cool();
```

## 🚀 Quick Start

```bash
$ npm install -g cool-tool
$ cool init my-app
```

Output looks like:

```
Created my-app/
  index.ts
```

## Development

```sh
git clone https://github.com/a/cool
cd cool
pnpm i
pnpm dev
```

## Usage

```bash
npm install -g cool-tool
cool init my-app
```
"""
    blocks = quickstart(readme)
    assert [b["label"] for b in blocks] == ["Quick Start", "Development"]
    assert blocks[0]["code"] == "npm install -g cool-tool\ncool init my-app"  # prompts stripped, duplicate dropped
    assert "git clone" in blocks[1]["code"]


def test_quickstart_ignores_code_and_output():
    from lfg.analyze.quickstart import quickstart

    readme = "## Example\n\n```python\nimport x\n```\n\n```\nhello world\n```\n"
    assert quickstart(readme) == []
    assert quickstart("") == []


def test_quickstart_skips_maintainer_sections():
    from lfg.analyze.quickstart import quickstart

    readme = "## Release maintenance\n\n```bash\n./scripts/bump.sh patch\n```\n\n## 0 of 216\n\n```bash\ngit clone x\ncd x\n```\n"
    assert quickstart(readme) == [{"label": "", "code": "git clone x\ncd x"}]


def _items(prefix, n, lang=None):
    return [RawItem(source="github_trending", owner=prefix, name=f"r{i}", url="", language=lang, rank=i + 1) for i in range(n)]


def test_merge_lists_blends_and_dedupes():
    from lfg.sources.github_trending import merge_lists

    overall = _items("all", 10)
    py = [RawItem(source="github_trending", owner="all", name="r0", url="")] + _items("py", 5, "Python")  # all/r0 is on both
    rs = _items("rs", 5, "Rust")
    out = merge_lists({"": overall, "python": py, "rust": rs}, limit=10)
    names = [i.full_name for i in out]
    assert len(out) == 10 and len(set(names)) == 10
    assert names[:6] == [f"all/r{i}" for i in range(6)]          # 60% from the overall list, in order
    assert names[6:] == ["py/r0", "rs/r0", "py/r1", "rs/r1"]     # then round-robin, skipping the duplicate
    assert out[0].lists == ["all", "python"]
    assert [i.rank for i in out] == list(range(1, 11))


def test_merge_lists_overall_only():
    from lfg.sources.github_trending import merge_lists

    out = merge_lists({"": _items("all", 30)}, limit=25)
    assert len(out) == 25 and out[-1].full_name == "all/r24"


def test_balance_caps_one_category():
    from types import SimpleNamespace

    from lfg.run import balance

    def rep(i, cat):
        return SimpleNamespace(id=f"x/{i}", rank=i, guide=SimpleNamespace(category=cat))

    reports = [rep(i, "agent-skill") for i in range(6)] + [rep(i, f"cat{i}") for i in range(6, 10)]
    out = balance(reports, limit=6, cap_ratio=0.35)  # cap = 2
    assert [r.id for r in out] == ["x/0", "x/1", "x/6", "x/7", "x/8", "x/9"]
    assert [r.rank for r in out] == [1, 2, 3, 4, 5, 6]
    # Not enough other projects → top up from the overflow, keeping the original order.
    out = balance([rep(i, "agent-skill") for i in range(5)], limit=4)
    assert [r.id for r in out] == ["x/0", "x/1", "x/2", "x/3"]


def test_hn_parse_hits_fixture():
    from lfg.sources.hacker_news import parse_hits

    items = parse_hits(json.loads((FIX / "hn_show.json").read_text()), min_points=20)
    assert len(items) == 9                                   # only github.com/owner/repo links
    assert all(i.source == "hn_show" and i.lists == ["hn"] for i in items)
    pts = [i.meta["hn_points"] for i in items]
    assert pts == sorted(pts, reverse=True) and [i.rank for i in items] == list(range(1, 10))
    assert not items[0].description.lower().startswith("show hn")


def test_hn_helpers():
    from lfg.sources.hacker_news import clean_title, parse_repo_page, repo_from_url

    assert repo_from_url("https://github.com/a-b/c.d/") == ("a-b", "c.d")
    assert repo_from_url("https://github.com/a/b.git") == ("a", "b")
    assert repo_from_url("https://github.com/a/b#readme") == ("a", "b")
    assert repo_from_url("https://github.com/a/b/tree/main/x") is None
    assert repo_from_url("https://github.com/orgs/foo") is None
    assert repo_from_url("https://example.com/a/b") is None
    assert clean_title("Show HN: Peat – Postgres") == "Peat – Postgres"
    html = ('<meta property="og:description" content="Fast &amp; small DB">'
            '<span><strong>32.1k</strong></span><span> stars</span> <span><strong>2,900</strong></span><span> forks</span>')
    assert parse_repo_page(html) == {"stars": 32100, "forks": 2900, "description": "Fast & small DB"}
    assert "description" not in parse_repo_page('<meta property="og:description" content="Contribute to a/b development by…">')


def test_merge_sources_folds_duplicates_into_first():
    from lfg.run import merge_sources

    t = RawItem(source="github_trending", owner="a", name="b", url="", lists=["all"])
    h1 = RawItem(source="hn_show", owner="A", name="B", url="", lists=["hn"], meta={"hn_points": 50})
    h2 = RawItem(source="hn_show", owner="c", name="d", url="", lists=["hn"])
    trending, hn = merge_sources([[t], [h1, h2]])
    assert trending == [t] and hn == [h2]
    assert t.lists == ["all", "hn"] and t.meta == {"hn_points": 50}


def test_guess_language_and_description_suffix():
    from lfg.analyze.stack import guess_language
    from lfg.sources.hacker_news import parse_repo_page

    assert guess_language({"Cargo.toml": "", "package.json": "{}"}) == "Rust"
    assert guess_language({"package.json": '{"devDependencies": {"typescript": "5"}}'}) == "TypeScript"
    assert guess_language({"package.json": "{}"}) == "JavaScript"
    assert guess_language({}) is None
    from lfg.analyze.stack import guess_language_from_readme
    assert guess_language_from_readme("```c\nint x;\n```\n```bash\nmake\n```\n```c\nx++;\n```") == "C"
    assert guess_language_from_readme("```python\n```\n```rust\n```") is None   # tie
    assert guess_language_from_readme("no code") is None
    page = '<meta property="og:description" content="Drag files into iOS simulators - rxliuli/sim-drop">'
    assert parse_repo_page(page)["description"] == "Drag files into iOS simulators"
    page = '<meta property="og:description" content="Qemu board. Contribute to a/b development by creating an account on GitHub.">'
    assert parse_repo_page(page)["description"] == "Qemu board"


def test_classify_regressions_w48():
    # Real descriptions that were misfiled in 2026-W48.
    assert classify("Train your own 64M LLM from scratch in 2 hours.", "", [], []) == "ml-model"
    assert classify("Keep your coding agent up to date with the latest web best practices", "", [], []) == "agent-skill"
    assert classify("f*ck_data_brokers.py is a free, open-source Python script that sends opt-out and deletion "
                    "requests to data brokers on your behalf.", "", [], []) == "security"
    assert classify("Rockchip RK3588 platform implemented in Qemu", "", [], []) == "infra"
    # …without dragging these along (README-only "security"/"firmware" mentions):
    assert classify("Enable Hermès Watch Faces on any Apple Watch devices",
                    "Works on macOS. Note on security and privacy: nothing leaves the device.", [], []) == "desktop-mobile"


def test_guide_text_quality():
    from lfg.analyze.guide import first_sentence

    item = RawItem(source="hn_show", owner="o", name="r", url="", stars=1700, description=(
        "A tiny tool for renaming files. It does many other things that are described at great length in the rest of this sentence."),
        meta={"hn_points": 249, "hn_comments": 55})
    g = RuleBasedAnalyzer().analyze(item, Enriched(), [], "ai-agent")
    assert g.one_liner.en == "A tiny tool for renaming files." and "·" not in g.one_liner.zh      # no category prefix
    assert "Hacker News" in g.why_it_matters.zh and "249" in g.why_it_matters.en and "?" not in g.why_it_matters.zh
    assert "一个 AI Agent" in g.resume_line.zh                                   # space before a Latin label
    g2 = RuleBasedAnalyzer().analyze(item, Enriched(), [], "devtool")
    assert "一个开发者工具" in g2.resume_line.zh                                  # none before Chinese

    empty = RawItem(source="github_trending", owner="o", name="r", url="")
    readme = "# r\n\n" + "OpenWorker is a framework for building reliable AI workers that run on your laptop. " * 2
    g3 = RuleBasedAnalyzer().analyze(empty, Enriched(readme=readme), [], "ai-agent")
    assert g3.one_liner.en.startswith("OpenWorker is a framework")                # README fills a missing description
    assert first_sentence("word " * 60, 40).endswith("…") and len(first_sentence("word " * 60, 40)) <= 41


def _rep(i, cat, lang="Python", diff=3, techs=(), source="github_trending", meta=None):
    return {"id": f"o/r{i}", "rank": i, "source": source, "language": lang, "meta": meta or {},
            "stack": [{"name": t, "kind": "frontend"} for t in techs], "guide": {"category": cat, "difficulty": diff}}


def test_narrative_single_week():
    from lfg.narrative import narrative

    repos = [_rep(1, "agent-skill", techs=["React", "Vite"]), _rep(2, "agent-skill", "TypeScript", 1, ["React", "Vite"]),
             _rep(3, "cli", "Go"), _rep(4, "cli", "Go", 2),
             _rep(5, "web-app", source="hn_show", meta={"hn_points": 90})]
    n = narrative(repos)
    zh, en = " ".join(n["zh"]), " ".join(n["en"])
    assert "Agent Skill / MCP" in zh and "4 个里占了 2 个（50%）" in zh and "其次是「命令行工具」" in zh
    assert "Go" in zh and "React" in zh                     # top language / tech
    assert "o/r2" in zh and "2 个项目难度不超过 2" in zh       # easiest, best rank first
    assert "Show HN" in zh and "o/r5" in zh and "90" in en
    assert "上周" not in zh and len(n["zh"]) == len(n["en"])  # no comparison without a previous week


def test_narrative_compares_with_previous_week():
    from lfg.narrative import narrative

    prev = [_rep(i, "cli") for i in range(1, 5)]
    now = [_rep(1, "ai-agent", techs=["Bun"]), _rep(2, "ai-agent", techs=["Bun"]), _rep(3, "ai-agent"), _rep(4, "cli")]
    zh = " ".join(narrative(now, prev)["zh"])
    assert "「AI Agent」涨得最快（+75 个百分点）" in zh and "「命令行工具」少了 75 个百分点" in zh
    assert "Bun" in zh


def test_every_detectable_tech_has_a_learning_note():
    """Every technology stack.py can report (and every language it can guess) gets a 'what to learn' note."""
    from lfg.analyze import stack as S
    from lfg.analyze.guide import TECH_NOTES

    names = {v[0] for tbl in (S.JS, S.PY, S.RUST, S.GO) for v in tbl.values()}
    names |= {v[0] for v in S.FILE_HINTS.values()}
    names |= {lang for _, lang in S.LANG_FROM_MANIFEST} | set(S.FENCE_LANG.values())
    names |= {"TypeScript", "JavaScript", "Python", "Go", "Rust", "C", "C++", "Swift", "Ruby", "Shell", "Objective-C"}
    missing = sorted(n for n in names if n not in TECH_NOTES)
    assert not missing, f"add notes to lfg/analyze/tech_notes_extra.py for: {missing}"
    for name, (zh, en) in TECH_NOTES.items():
        assert zh.strip() and en.strip(), name


def _valid_week():
    import json as _json
    return _json.loads((Path(__file__).parents[2] / "data" / "weeks" / "2026-W48.json").read_text(encoding="utf-8"))


def test_validate_accepts_real_week_and_catches_breakage():
    import copy

    from lfg.validate import validate_week

    good = _valid_week()
    assert validate_week(good) == []

    def broken(fn):
        doc = copy.deepcopy(good)
        fn(doc)
        return " | ".join(validate_week(doc))

    assert "difficulty: must be 1–5" in broken(lambda d: d["repos"][0]["guide"].update(difficulty=9))
    assert "unknown 'nonsense'" in broken(lambda d: d["repos"][0]["guide"].update(category="nonsense"))
    assert "one_liner.zh: empty" in broken(lambda d: d["repos"][0]["guide"]["one_liner"].update(zh=""))
    assert "needs both zh and en" in broken(lambda d: d["repos"][0]["guide"].update(learn={"zh": ["x"]}))
    assert "ranks must be" in broken(lambda d: d["repos"][1].update(rank=7))
    assert "duplicate repo ids" in broken(lambda d: d["repos"][1].update(id=d["repos"][0]["id"]))
    assert "!= owner/name" in broken(lambda d: d["repos"][0].update(id="x/y"))
    assert "no repos" in broken(lambda d: d.update(repos=[]))
    assert "stars: expected int" in broken(lambda d: d["repos"][0].update(stars="12k"))
    hn = next(i for i, r in enumerate(good["repos"]) if r["source"] == "hn_show")
    assert "Show HN item without" in broken(lambda d: d["repos"][hn].update(meta={}))


def test_validate_all_checks_index(tmp_path):
    import json as _json

    from lfg.validate import validate_all

    (tmp_path / "weeks").mkdir()
    week = _valid_week()
    (tmp_path / "weeks" / "2026-W48.json").write_text(_json.dumps(week), encoding="utf-8")
    idx = {"latest": "2026-W48", "weeks": [{"week": "2026-W48", "count": len(week["repos"])}]}
    (tmp_path / "index.json").write_text(_json.dumps(idx), encoding="utf-8")
    assert validate_all(tmp_path) == []

    idx["weeks"].append({"week": "2026-W47", "count": 3})
    (tmp_path / "index.json").write_text(_json.dumps(idx), encoding="utf-8")
    assert any("2026-W47.json is missing" in m for m in validate_all(tmp_path))


def test_write_week_refuses_bad_data(tmp_path, monkeypatch):
    import pytest

    import lfg.run as run

    monkeypatch.setattr(run, "DATA", tmp_path)
    bad = _valid_week()["repos"][:1]
    bad[0]["guide"]["difficulty"] = 0
    with pytest.raises(ValueError, match="refusing to write"):
        run.write_week("2026-W48", "weekly", ["github_trending"], bad, __import__("datetime").datetime.now())
    assert not (tmp_path / "weeks" / "2026-W48.json").exists()


def _fake_source(n, key="github_trending"):
    class Src:
        def fetch(self, c, *, since, limit):
            return [RawItem(source=key, owner="o", name=f"r{i}", url=f"https://github.com/o/r{i}",
                            description="A command-line tool for things", language="Python", rank=i + 1)
                    for i in range(min(n, limit))]
    return Src()


def _patch_run(monkeypatch, tmp_path, n):
    import lfg.run as run
    from lfg.models import Enriched

    monkeypatch.setattr(run, "DATA", tmp_path)
    monkeypatch.setattr(run, "SOURCES", {"github_trending": _fake_source(n)})
    monkeypatch.setattr(run, "enrich", lambda c, item: Enriched(readme="", manifests={}))
    return run


def test_too_few_projects_keeps_previous_data(monkeypatch, tmp_path):
    run = _patch_run(monkeypatch, tmp_path, 4)
    assert run.main(["--min-repos", "10", "--analyzer", "rules"]) == 1
    assert not (tmp_path / "weeks").exists()                    # nothing overwritten
    assert run.main(["--min-repos", "3", "--analyzer", "rules"]) == 0
    assert len(list((tmp_path / "weeks").glob("*.json"))) == 1


def test_smoke_writes_only_the_smoke_file(monkeypatch, tmp_path):
    import json as _json

    run = _patch_run(monkeypatch, tmp_path, 20)
    assert run.main(["--smoke", "--analyzer", "rules"]) == 0
    files = list((tmp_path / "smoke").glob("*.json"))
    assert len(files) == 1 and len(_json.loads(files[0].read_text())["repos"]) == 1
    assert not (tmp_path / "weeks").exists() and not (tmp_path / "index.json").exists()


def test_verify_live_waits_for_every_project():
    from lfg.verify_live import missing_on_page, verify

    week = {"week": "2026-W49", "repos": [{"id": "A/x", "owner": "A", "name": "x"}, {"id": "b/y", "owner": "b", "name": "y"}]}
    full = '<a href="/learn-from-github/{l}/repo/a/x/">x</a><a href="/learn-from-github/{l}/repo/b/y/">y</a>'
    assert missing_on_page(full.format(l="zh"), week["repos"], "zh") == []         # case-insensitive, any base path
    assert missing_on_page('<a href="/zh/repo/b/y/">', week["repos"], "zh") == ["A/x"]

    pages = iter([None, None, full.format(l="zh"), '<a href="/en/repo/b/y/">', full.format(l="zh"), full.format(l="en")])
    naps = []
    left = verify("https://x.dev/", week, lambda url: next(pages), attempts=5, wait=1, sleep=naps.append)
    assert left == [] and len(naps) == 2                                             # succeeded on the 3rd try

    never = verify("https://x.dev", week, lambda url: None, attempts=3, wait=1, sleep=lambda s: None)
    assert len(never) == 2 and "not reachable" in never[0]


# ---- AI analyzer (no network: fake Claude client / fake HTTP) ------------------------------------

def _ai_answer(**over):
    data = {
        "one_liner": {"zh": "一个把终端变成看板的小工具", "en": "A tiny tool that turns your terminal into a board"},
        "why_it_matters": {"zh": "这周涨了很多星，说明大家需要更轻的任务管理。", "en": "It gained many stars this week."},
        "how_it_works": {"zh": ["读取本地 Markdown 文件", "用 Ink 渲染界面"], "en": ["Reads local Markdown", "Renders with Ink"]},
        "learn": {"zh": ["学 Ink 怎么写终端界面", "看它怎么解析 Markdown"], "en": ["How Ink renders TUIs", "How it parses Markdown"]},
        "resume_line": {"zh": "独立做了一个终端看板工具", "en": "Built a terminal kanban tool"},
        "side_project": {"title": "MiniBoard", "days": 1, "pitch": {"zh": "一天做一个只有三列的终端看板。", "en": "A three-column terminal board."},
                         "features": {"zh": ["三列看板", "快捷键移动卡片", "保存到 JSON"], "en": ["Three columns", "Keyboard moves", "Saves to JSON"]}},
    }
    data.update(over)
    return data


class _FakeClaude:
    """Mimics client.beta.messages.create; returns queued answers (dict → JSON text, str → raw text, Exception → raise)."""

    def __init__(self, *answers, stop_reason="end_turn"):
        from types import SimpleNamespace as NS
        self.answers, self.calls, self.stop_reason, self.NS = list(answers), [], stop_reason, NS
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        a = self.answers.pop(0)
        if isinstance(a, Exception):
            raise a
        text = a if isinstance(a, str) else json.dumps(a, ensure_ascii=False)
        return self.NS(stop_reason=self.stop_reason, content=[self.NS(type="text", text=text)])


def _item():
    return RawItem(source="github_trending", owner="o", name="board", url="https://github.com/o/board",
                   description="Kanban in your terminal", language="TypeScript", stars=900, stars_period=300, rank=1)


def test_claude_analyzer_merges_ai_text_and_keeps_rule_fields():
    from lfg.analyze.llm import ClaudeBackend, LLMAnalyzer, check_ai_guide

    fake = _FakeClaude(_ai_answer())
    g = LLMAnalyzer(ClaudeBackend(client=fake)).analyze(_item(), Enriched(readme="# Board\nKanban."), [], "cli")
    assert g.analyzer == "claude:claude-opus-5-5"
    assert g.one_liner.zh == "一个把终端变成看板的小工具" and g.side_project["title"] == "MiniBoard"
    assert g.learn.zh[-1].startswith("看 o/board 最早")                   # rule tip kept at the end
    assert g.category == "cli" and 1 <= g.difficulty <= 5 and g.build_plan.zh  # rule-based fields untouched
    call = fake.calls[0]
    assert call["model"] == "claude-opus-5-5" and call["fallbacks"] == "default"
    assert call["output_config"]["format"]["type"] == "json_schema" and call["output_config"]["effort"] == "medium"
    assert "Kanban in your terminal" in call["messages"][0]["content"]
    check_ai_guide(_ai_answer())  # the fixture itself is valid


def test_ai_failures_fall_back_to_rules():
    from lfg.analyze.llm import ClaudeBackend, LLMAnalyzer

    def run(fake):
        return LLMAnalyzer(ClaudeBackend(client=fake)).analyze(_item(), Enriched(), [], "cli")

    # 1st answer invalid (English in a zh field), 2nd fine → retried and used
    bad = _ai_answer(one_liner={"zh": "English only", "en": "x"})
    fake = _FakeClaude(bad, _ai_answer())
    assert run(fake).analyzer.startswith("claude") and len(fake.calls) == 2
    # two broken answers → rule-based guide
    assert run(_FakeClaude("not json", "{}")).analyzer == "rules"
    # refusal → rule-based guide
    assert run(_FakeClaude(_ai_answer(), _ai_answer(), stop_reason="refusal")).analyzer == "rules"
    # API/network error → no second call, rule-based guide
    fake = _FakeClaude(RuntimeError("boom"), _ai_answer())
    assert run(fake).analyzer == "rules" and len(fake.calls) == 1


def test_check_ai_guide_rules():
    import pytest

    from lfg.analyze.llm import AIGuideError, check_ai_guide

    with pytest.raises(AIGuideError, match="learn.zh"):
        check_ai_guide(_ai_answer(learn={"zh": ["只有一条"], "en": ["one"]}))
    with pytest.raises(AIGuideError, match="features"):
        sp = _ai_answer()["side_project"] | {"features": {"zh": ["一"], "en": ["one"]}}
        check_ai_guide(_ai_answer(side_project=sp))
    fixed = check_ai_guide(_ai_answer(side_project=_ai_answer()["side_project"] | {"days": 9}))
    assert fixed["side_project"]["days"] == 2  # bad estimate is clamped, not fatal


def test_deepseek_backend_and_auto_selection(monkeypatch):
    from types import SimpleNamespace as NS

    from lfg.analyze.guide import RuleBasedAnalyzer
    from lfg.analyze.llm import DeepSeekBackend, LLMAnalyzer, auto_analyzer

    sent = {}

    def post(url, **kw):
        sent.update(url=url, **kw)
        body = {"choices": [{"message": {"content": "```json\n" + json.dumps(_ai_answer(), ensure_ascii=False) + "\n```"}}]}
        return NS(status_code=200, json=lambda: body, text="")

    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")
    g = LLMAnalyzer(DeepSeekBackend(post=post)).analyze(_item(), Enriched(), [], "cli")
    assert g.analyzer == "deepseek:deepseek-chat" and g.side_project["title"] == "MiniBoard"
    assert sent["url"].endswith("/chat/completions") and sent["json"]["response_format"] == {"type": "json_object"}
    assert sent["headers"]["Authorization"] == "Bearer sk-test"

    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert isinstance(auto_analyzer().backend, DeepSeekBackend)
    monkeypatch.delenv("DEEPSEEK_API_KEY")
    assert isinstance(auto_analyzer(), RuleBasedAnalyzer)
