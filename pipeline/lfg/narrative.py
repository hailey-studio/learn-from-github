"""A short "what happened this week" write-up, built from the numbers by rules (no LLM).

Each sentence is only emitted when the data supports it, so a quiet week gets a short summary
instead of filler. Output: {"zh": [sentence, ...], "en": [sentence, ...]}.
"""
from __future__ import annotations

from collections import Counter

from .analyze.category import label

TOOLING = {"pytest", "Vitest", "Jest", "ESLint", "Prettier", "Docker", "Ruff", "Black"}


def _share(n: int, total: int) -> int:
    return round(100 * n / total) if total else 0


def _cats(repos: list[dict]) -> Counter:
    return Counter(r["guide"]["category"] for r in repos)


def _techs(repos: list[dict]) -> Counter:
    return Counter(t["name"] for r in repos for t in {(x["name"], x["kind"]): x for x in r["stack"]}.values()
                   if t["kind"] != "language")


def narrative(repos: list[dict], prev: list[dict] | None = None) -> dict[str, list[str]]:
    zh: list[str] = []
    en: list[str] = []
    main = [r for r in repos if r.get("source", "github_trending") != "hn_show"] or repos
    hn = [r for r in repos if r.get("source") == "hn_show"]
    if not main:
        return {"zh": zh, "en": en}

    # 1. What dominated.
    cats = _cats(main).most_common()
    top, n = cats[0]
    zh_top, en_top = label(top, "zh"), label(top, "en")
    line_zh = f"本周热门里最多的是「{zh_top}」，{len(main)} 个里占了 {n} 个（{_share(n, len(main))}%）"
    line_en = f"The biggest group this week is {en_top}: {n} of {len(main)} trending projects ({_share(n, len(main))}%)"
    if len(cats) > 1 and cats[1][1] >= 2:
        k2, n2 = cats[1]
        line_zh += f"，其次是「{label(k2, 'zh')}」（{n2} 个）"
        line_en += f", followed by {label(k2, 'en')} ({n2})"
    zh.append(line_zh + "。")
    en.append(line_en + ".")

    # 2. Change vs last week (only when there is a last week).
    if prev:
        before, now = _cats(prev), _cats(main)
        delta = {k: _share(now[k], len(main)) - _share(before[k], len(prev)) for k in set(now) | set(before)}
        up = max(delta, key=lambda k: (delta[k], now[k]))
        down = min(delta, key=lambda k: (delta[k], -before[k]))
        if delta[up] >= 5:
            zh.append(f"和上周比，「{label(up, 'zh')}」涨得最快（+{delta[up]} 个百分点）"
                      + (f"，「{label(down, 'zh')}」少了 {-delta[down]} 个百分点。" if delta[down] <= -5 else "。"))
            en.append(f"Compared with last week, {label(up, 'en')} grew the most (+{delta[up]} points)"
                      + (f" while {label(down, 'en')} fell {-delta[down]} points." if delta[down] <= -5 else "."))
        new_techs = [t for t, c in _techs(main).most_common() if c >= 2 and t not in _techs(prev)][:3]
        if new_techs:
            zh.append(f"上周还没出现、这周有好几个项目在用的技术：{'、'.join(new_techs)}。")
            en.append(f"New this week and already used by several projects: {', '.join(new_techs)}.")

    # 3. Language and tech.
    langs = Counter(r["language"] for r in main if r.get("language")).most_common(2)
    techs = [t for t, c in _techs(main).most_common() if c >= 2 and t not in TOOLING][:3]
    if langs:
        l1, c1 = langs[0]
        s_zh = f"语言上 {l1} 最多（{c1} 个）"
        s_en = f"{l1} is the most common language ({c1})"
        if len(langs) > 1:
            s_zh += f"，{langs[1][0]} 第二（{langs[1][1]} 个）"
            s_en += f", then {langs[1][0]} ({langs[1][1]})"
        if techs:
            s_zh += f"；最常见的技术是 {'、'.join(techs)}"
            s_en += f"; the most used tech: {', '.join(techs)}"
        zh.append(s_zh + "。")
        en.append(s_en + ".")

    # 4. Where a beginner should start.
    easy = sorted((r for r in repos if r["guide"]["difficulty"] <= 2), key=lambda r: (r["guide"]["difficulty"], r["rank"]))
    if easy:
        pick = easy[0]
        zh.append(f"想动手的话，有 {len(easy)} 个项目难度不超过 2，可以从 {pick['id']} 开始。")
        en.append(f"{len(easy)} projects are rated difficulty 2 or lower — {pick['id']} is a good first one to rebuild.")

    # 5. Show HN.
    if hn:
        best = max(hn, key=lambda r: r.get("meta", {}).get("hn_points", 0))
        pts = best.get("meta", {}).get("hn_points", 0)
        zh.append(f"Show HN 上还有 {len(hn)} 个个人作品，最受欢迎的是 {best['id']}（{pts} 分）。")
        en.append(f"Plus {len(hn)} solo projects from Show HN; the most upvoted is {best['id']} ({pts} points).")
    return {"zh": zh, "en": en}
