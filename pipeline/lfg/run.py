"""Pipeline entry point: fetch → enrich → analyze → write data/weeks/<ISO week>.json."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from .analyze.category import classify
from .analyze.guide import ANALYZERS, readme_excerpt
from .analyze.stack import detect_stack
from .enrich import enrich
from .http import client
from .models import RawItem, RepoReport
from .sources import SOURCES

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


def week_id(dt: datetime) -> str:
    y, w, _ = dt.isocalendar()
    return f"{y}-W{w:02d}"


def build_report(c, item: RawItem, analyzer) -> RepoReport:
    e = enrich(c, item)
    stack = detect_stack(e.manifests, item.language)
    category = classify(item.description, e.readme, stack, e.topics)
    guide = analyzer.analyze(item, e, stack, category)
    return RepoReport(
        id=item.full_name, owner=item.owner, name=item.name, url=item.url, source=item.source, rank=item.rank,
        description=item.description, language=item.language, stars=item.stars, forks=item.forks,
        stars_period=item.stars_period, topics=e.topics, stack=stack, readme_excerpt=readme_excerpt(e.readme),
        guide=guide,
    )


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


def write_week(week: str, since: str, sources: list[str], reports: list[dict], now: datetime) -> Path:
    (DATA / "weeks").mkdir(parents=True, exist_ok=True)
    doc = {"week": week, "since": since, "sources": sources, "generated_at": now.isoformat(timespec="seconds"),
           "summary": summarize(reports), "repos": reports}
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


def main(argv: list[str] | None = None) -> int:
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser(description="Fetch trending projects and build learning guides.")
    ap.add_argument("--since", default="weekly", choices=["daily", "weekly", "monthly"])
    ap.add_argument("--limit", type=int, default=25)
    ap.add_argument("--source", action="append", choices=list(SOURCES), help="default: all sources")
    ap.add_argument("--analyzer", default="rules", choices=list(ANALYZERS))
    args = ap.parse_args(argv)

    now = datetime.now(timezone.utc)
    analyzer = ANALYZERS[args.analyzer]()
    sources = args.source or list(SOURCES)
    with client() as c:
        items: list[RawItem] = []
        for key in sources:
            got = SOURCES[key].fetch(c, since=args.since, limit=args.limit)
            print(f"[{key}] {len(got)} items", file=sys.stderr)
            items += got
        if not items:
            print("No items fetched — GitHub may have changed its trending markup.", file=sys.stderr)
            return 1

        def one(item):
            try:
                return build_report(c, item, analyzer)
            except Exception as exc:  # one bad repo shouldn't kill the run
                print(f"  ! {item.full_name}: {exc}", file=sys.stderr)
                return None

        with ThreadPoolExecutor(max_workers=4) as ex:
            reports = [r for r in ex.map(one, items) if r]
    for r in reports:
        print(f"  {r.rank:>2}. {r.id:<40} {r.guide.category:<15} d{r.guide.difficulty}  {len(r.stack)} techs",
              file=sys.stderr)
    path = write_week(week_id(now), args.since, sources, [r.to_dict() for r in reports], now)
    print(f"wrote {path.relative_to(ROOT)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
