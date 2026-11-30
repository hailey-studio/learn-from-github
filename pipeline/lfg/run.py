"""Pipeline entry point: fetch → enrich → analyze → write data/weeks/<ISO week>.json."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from .analyze.category import classify
from .analyze.guide import first_sentence, readme_excerpt
from .analyze.llm import auto_analyzer, claude_analyzer, deepseek_analyzer
from .analyze.guide import RuleBasedAnalyzer
from .analyze.quickstart import quickstart
from .analyze.stack import detect_stack, guess_language, guess_language_from_readme
from .enrich import enrich
from .http import client
from .models import RawItem, RepoReport
from .narrative import narrative
from .validate import validate_week
from .sources import SOURCES

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


# Callables so optional dependencies (the anthropic SDK) are only imported when that analyzer is chosen.
ANALYZERS = {"auto": auto_analyzer, "rules": RuleBasedAnalyzer, "claude": claude_analyzer, "deepseek": deepseek_analyzer}


def _rel(path: Path) -> str:
    """Path relative to the repo for log lines (falls back to absolute, e.g. for test temp dirs)."""
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def week_id(dt: datetime) -> str:
    y, w, _ = dt.isocalendar()
    return f"{y}-W{w:02d}"


def build_report(c, item: RawItem, analyzer) -> RepoReport:
    e = enrich(c, item)
    if not item.description:  # some repos have no GitHub description; borrow the README's first sentence
        item = replace(item, description=first_sentence(readme_excerpt(e.readme)))
    # Sources other than Trending don't know the language; guess it from the manifests.
    language, evidence = item.language, "GitHub language"
    if not language and (language := guess_language(e.manifests)):
        evidence = "guessed from manifest files"
    elif not language and (language := guess_language_from_readme(e.readme)):
        evidence = "guessed from README code blocks"
    stack = detect_stack(e.manifests, language, evidence)
    category = classify(item.description, e.readme, stack, e.topics)
    guide = analyzer.analyze(item, e, stack, category)
    return RepoReport(
        id=item.full_name, owner=item.owner, name=item.name, url=item.url, source=item.source, rank=item.rank,
        description=item.description, language=language, stars=item.stars, forks=item.forks,
        stars_period=item.stars_period, topics=e.topics, stack=stack, readme_excerpt=readme_excerpt(e.readme),
        guide=guide, quickstart=quickstart(e.readme), lists=list(item.lists), meta=dict(item.meta),
    )


def merge_sources(per_source: list[list[RawItem]]) -> list[list[RawItem]]:
    """Drop repos that an earlier source already has, folding their lists/meta into the earlier copy.
    (e.g. a Show HN repo that is also trending stays in the trending list, tagged with "hn".)"""
    seen: dict[str, RawItem] = {}
    out: list[list[RawItem]] = []
    for items in per_source:
        kept = []
        for it in items:
            k = it.full_name.lower()
            if k in seen:
                first = seen[k]
                first.lists += [l for l in it.lists if l not in first.lists]
                first.meta = {**it.meta, **first.meta}
            else:
                seen[k] = it
                kept.append(it)
        out.append(kept)
    return out


def balance(reports: list[RepoReport], limit: int, cap_ratio: float = 0.25) -> list[RepoReport]:
    """Keep at most cap_ratio of the list in any one category (so one hot topic can't fill the week),
    then top up with the overflow if there aren't enough other projects. Order is preserved; ranks reassigned."""
    cap = max(2, round(limit * cap_ratio))
    counts: Counter[str] = Counter()
    keep, overflow = [], []
    for r in reports:
        if counts[r.guide.category] < cap:
            counts[r.guide.category] += 1
            keep.append(r)
        else:
            overflow.append(r)
    keep = keep[:limit]
    if len(keep) < limit:
        chosen = {id(r) for r in keep} | {id(r) for r in overflow[: limit - len(keep)]}
        keep = [r for r in reports if id(r) in chosen]
    for i, r in enumerate(keep, start=1):
        r.rank = i
    return keep


def summarize(reports: list[dict]) -> dict:
    cats = Counter(r["guide"]["category"] for r in reports)
    langs = Counter(r["language"] for r in reports if r["language"])
    techs = Counter(t["name"] for r in reports for t in r["stack"] if t["kind"] not in ("language",))
    return {
        "categories": dict(cats.most_common()),
        "languages": dict(langs.most_common()),
        "techs": techs.most_common(12),
        "total_new_stars": sum(r["stars_period"] for r in reports),
    }


def previous_week(week: str) -> list[dict] | None:
    """Repos of the newest saved week before `week`, for week-over-week comparisons."""
    older = sorted(p.stem for p in (DATA / "weeks").glob("*.json") if p.stem < week)
    if not older:
        return None
    return json.loads((DATA / "weeks" / f"{older[-1]}.json").read_text(encoding="utf-8"))["repos"]


def write_week(week: str, since: str, sources: list[str], reports: list[dict], now: datetime) -> Path:
    (DATA / "weeks").mkdir(parents=True, exist_ok=True)
    summary = summarize(reports)
    summary["narrative"] = narrative(reports, previous_week(week))
    doc = {"week": week, "since": since, "sources": sources, "generated_at": now.isoformat(timespec="seconds"),
           "summary": summary, "repos": reports}
    problems = validate_week(json.loads(json.dumps(doc)))  # round-trip so we check exactly what lands on disk
    if problems:
        raise ValueError(f"refusing to write {week}: " + "; ".join(problems[:10]))
    path = DATA / "weeks" / f"{week}.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    idx_path = DATA / "index.json"
    idx = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {"weeks": []}
    entry = {"week": week, "generated_at": doc["generated_at"], "count": len(reports),
             "top": [r["id"] for r in reports[:3]]}
    idx["weeks"] = sorted([w for w in idx["weeks"] if w["week"] != week] + [entry], key=lambda w: w["week"], reverse=True)
    idx["latest"] = idx["weeks"][0]["week"]
    idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _raw_from_report(r: dict) -> RawItem:
    return RawItem(source=r["source"], owner=r["owner"], name=r["name"], url=r["url"], description=r["description"],
                   language=r["language"], stars=r["stars"], forks=r["forks"], stars_period=r["stars_period"],
                   rank=r["rank"], lists=list(r.get("lists", [])), meta=dict(r.get("meta", {})))


def rebuild(week: str, analyzer) -> int:
    path = DATA / "weeks" / f"{week}.json"
    if not path.exists():
        print(f"no such week: {_rel(path)}", file=sys.stderr)
        return 1
    doc = json.loads(path.read_text(encoding="utf-8"))
    old = {r["id"]: r for r in doc["repos"]}
    with client() as c:
        def one(r):
            try:
                return build_report(c, _raw_from_report(r), analyzer).to_dict()
            except Exception as exc:  # keep the old entry rather than dropping the repo
                print(f"  ! {r['id']}: {exc} (kept previous)", file=sys.stderr)
                return old[r["id"]]

        with ThreadPoolExecutor(max_workers=4) as ex:
            reports = list(ex.map(one, doc["repos"]))
    generated = datetime.fromisoformat(doc["generated_at"])
    write_week(week, doc["since"], doc["sources"], reports, generated)
    print(f"rebuilt {_rel(path)} ({len(reports)} repos)", file=sys.stderr)
    return 0


def write_smoke(week: str, reports: list[RepoReport]) -> int:
    """Smoke-test output: a separate file, never data/weeks or index.json, so trying a new analyzer is safe."""
    out = DATA / "smoke" / f"{week}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    docs = [r.to_dict() for r in reports]
    out.write_text(json.dumps({"week": week, "repos": docs}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for r in reports:
        g = r.guide
        print(f"\n== {r.id}  [{g.category} · d{g.difficulty} · analyzer={g.analyzer}]", file=sys.stderr)
        print(f"   {g.one_liner.zh}", file=sys.stderr)
        print(f"   {g.why_it_matters.zh[:160]}", file=sys.stderr)
    print(f"\nsmoke test: {len(reports)} project(s) → {_rel(out)} (data/weeks untouched)", file=sys.stderr)
    return 0 if reports else 1


def main(argv: list[str] | None = None) -> int:
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser(description="Fetch trending projects and build learning guides.")
    ap.add_argument("--since", default="weekly", choices=["daily", "weekly", "monthly"])
    ap.add_argument("--limit", type=int, default=24, help="size of the main (trending) list")
    ap.add_argument("--extra-limit", type=int, default=6, help="max items from each extra source, e.g. Show HN")
    ap.add_argument("--source", action="append", choices=list(SOURCES), help="default: all sources")
    ap.add_argument("--analyzer", default="auto", choices=list(ANALYZERS),
                    help="auto = Claude if ANTHROPIC_API_KEY is set, else DeepSeek if DEEPSEEK_API_KEY, else rules")
    ap.add_argument("--min-repos", type=int, default=10,
                    help="refuse to replace the week if fewer main-list projects survive (keeps last good data)")
    ap.add_argument("--smoke", action="store_true",
                    help="quick check: 1 project per source, written to data/smoke/<week>.json; data/weeks untouched")
    ap.add_argument("--rebuild", metavar="WEEK", help="re-enrich and re-analyze the repos already in data/weeks/WEEK.json "
                    "(keeps that week's list and star counts; use after improving the analyzer)")
    args = ap.parse_args(argv)
    if args.rebuild:
        return rebuild(args.rebuild, ANALYZERS[args.analyzer]())

    now = datetime.now(timezone.utc)
    analyzer = ANALYZERS[args.analyzer]()
    print(f"analyzer: {getattr(getattr(analyzer, 'backend', None), 'label', None) or 'rules'}", file=sys.stderr)
    sources = args.source or list(SOURCES)
    with client() as c:
        per_source: list[list[RawItem]] = []
        for i, key in enumerate(sources):
            # Over-fetch the main list so balance() has something to swap in when one category dominates.
            limit = 1 if args.smoke else round(args.limit * 1.5) if i == 0 else args.extra_limit
            try:
                got = SOURCES[key].fetch(c, since=args.since, limit=limit)
            except Exception as exc:  # an extra source being down shouldn't cost us the week
                if i == 0:
                    raise
                print(f"[{key}] failed: {exc}", file=sys.stderr)
                got = []
            print(f"[{key}] {len(got)} items", file=sys.stderr)
            per_source.append(got)
        per_source = merge_sources(per_source)
        items = [it for group in per_source for it in group]
        if not per_source[0]:
            print("No items fetched — GitHub may have changed its trending markup.", file=sys.stderr)
            return 1

        def one(item):
            try:
                return build_report(c, item, analyzer)
            except Exception as exc:  # one bad repo shouldn't kill the run
                print(f"  ! {item.full_name}: {exc}", file=sys.stderr)
                return None

        with ThreadPoolExecutor(max_workers=4) as ex:
            built = [r for r in ex.map(one, items) if r]
    main_key = sources[0]
    if args.smoke:
        return write_smoke(week_id(now), built)
    reports = balance([r for r in built if r.source == main_key], args.limit)
    if len(reports) < args.min_repos:
        print(f"Only {len(reports)} main-list projects survived (need {args.min_repos}); keeping the previous data.",
              file=sys.stderr)
        return 1
    extras = [r for r in built if r.source != main_key]
    for i, r in enumerate(extras, start=len(reports) + 1):
        r.rank = i
    reports += extras
    for r in reports:
        print(f"  {r.rank:>2}. {r.id:<40} {r.guide.category:<15} d{r.guide.difficulty}  {len(r.stack)} techs",
              file=sys.stderr)
    path = write_week(week_id(now), args.since, sources, [r.to_dict() for r in reports], now)
    print(f"wrote {_rel(path)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
