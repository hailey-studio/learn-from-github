"""Check data/ before it is written or published, so a bad run can't break the website or the email.

    python -m lfg.validate        # check every week file + index.json; exit 1 and list problems if any

No third-party schema library: the rules are few and the messages say exactly which repo / field is wrong.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .analyze.category import CATEGORIES

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

WEEK_RE = re.compile(r"^\d{4}-W\d{2}$")
BI_STR = ["hours", "one_liner", "why_it_matters", "resume_line"]
BI_LIST = ["how_it_works", "learn", "build_plan", "starter_stack", "twist_ideas"]


def _bi(errors: list[str], where: str, value, kind: type) -> None:
    if not isinstance(value, dict) or set(value) < {"zh", "en"}:
        errors.append(f"{where}: needs both zh and en")
        return
    for lang in ("zh", "en"):
        v = value[lang]
        if not isinstance(v, kind):
            errors.append(f"{where}.{lang}: expected {kind.__name__}")
        elif not v:
            errors.append(f"{where}.{lang}: empty")


def validate_repo(r: dict, where: str) -> list[str]:
    e: list[str] = []
    for key, typ in [("id", str), ("owner", str), ("name", str), ("url", str), ("source", str), ("rank", int),
                     ("description", str), ("stars", int), ("forks", int), ("stars_period", int),
                     ("topics", list), ("stack", list), ("readme_excerpt", str), ("guide", dict)]:
        if not isinstance(r.get(key), typ) or isinstance(r.get(key), bool):
            e.append(f"{where}.{key}: expected {typ.__name__}")
    if e:
        return e
    if r["id"] != f"{r['owner']}/{r['name']}":
        e.append(f"{where}.id: {r['id']!r} != owner/name")
    if not r["url"].startswith("https://github.com/"):
        e.append(f"{where}.url: not a GitHub URL")
    if r["rank"] < 1 or min(r["stars"], r["forks"], r["stars_period"]) < 0:
        e.append(f"{where}: rank must be ≥ 1 and counts ≥ 0")
    for i, t in enumerate(r["stack"]):
        if not (isinstance(t, dict) and t.get("name") and t.get("kind") and "evidence" in t):
            e.append(f"{where}.stack[{i}]: needs name, kind, evidence")
    g = r["guide"]
    if g.get("category") not in CATEGORIES:
        e.append(f"{where}.guide.category: unknown {g.get('category')!r}")
    if not (isinstance(g.get("difficulty"), int) and 1 <= g["difficulty"] <= 5):
        e.append(f"{where}.guide.difficulty: must be 1–5")
    for k in BI_STR:
        _bi(e, f"{where}.guide.{k}", g.get(k), str)
    for k in BI_LIST:
        _bi(e, f"{where}.guide.{k}", g.get(k), list)
    for lang in ("zh", "en"):
        for i, step in enumerate((g.get("build_plan") or {}).get(lang) or []):
            if not (isinstance(step, dict) and step.get("title") and step.get("detail")):
                e.append(f"{where}.guide.build_plan.{lang}[{i}]: needs title and detail")
    for i, b in enumerate(r.get("quickstart", [])):
        if not (isinstance(b, dict) and isinstance(b.get("label"), str) and b.get("code")):
            e.append(f"{where}.quickstart[{i}]: needs label and code")
    sp = g.get("side_project")
    if sp is not None:
        if not (isinstance(sp, dict) and sp.get("title") and sp.get("days") in (1, 2)):
            e.append(f"{where}.guide.side_project: needs title and days 1–2")
        else:
            _bi(e, f"{where}.guide.side_project.pitch", sp.get("pitch"), str)
            _bi(e, f"{where}.guide.side_project.features", sp.get("features"), list)
    if r["source"] == "hn_show" and not r.get("meta", {}).get("hn_id"):
        e.append(f"{where}.meta.hn_id: Show HN item without its HN id")
    return e


def validate_week(doc: dict) -> list[str]:
    e: list[str] = []
    week = doc.get("week", "?")
    if not WEEK_RE.match(str(week)):
        e.append(f"week: bad id {week!r}")
    for key in ("since", "sources", "generated_at", "summary", "repos"):
        if key not in doc:
            e.append(f"{week}: missing {key}")
    repos = doc.get("repos") or []
    if not repos:
        e.append(f"{week}: no repos")
    ids = [r.get("id", "").lower() for r in repos]
    if len(set(ids)) != len(ids):
        e.append(f"{week}: duplicate repo ids")
    ranks = [r.get("rank") for r in repos]
    if ranks != list(range(1, len(repos) + 1)):
        e.append(f"{week}: ranks must be 1..{len(repos)} in order")
    for r in repos:
        e += validate_repo(r, f"{week}/{r.get('id', '?')}")
    s = doc.get("summary", {})
    if sum(s.get("categories", {}).values()) != len(repos):
        e.append(f"{week}.summary.categories: counts don't add up to {len(repos)}")
    return e


def validate_all(data: Path = DATA) -> list[str]:
    e: list[str] = []
    idx_path = data / "index.json"
    if not idx_path.exists():
        return ["index.json missing"]
    idx = json.loads(idx_path.read_text(encoding="utf-8"))
    listed = [w["week"] for w in idx.get("weeks", [])]
    if listed != sorted(listed, reverse=True):
        e.append("index.json: weeks must be newest first")
    if idx.get("latest") != (listed[0] if listed else None):
        e.append("index.json: latest must be the newest week")
    files = {p.stem for p in (data / "weeks").glob("*.json")}
    for w in listed:
        if w not in files:
            e.append(f"index.json lists {w} but data/weeks/{w}.json is missing")
    for w in sorted(files - set(listed)):
        e.append(f"data/weeks/{w}.json is not listed in index.json")
    for w in idx.get("weeks", []):
        if w["week"] not in files:
            continue
        try:
            doc = json.loads((data / "weeks" / f"{w['week']}.json").read_text(encoding="utf-8"))
        except ValueError as exc:
            e.append(f"{w['week']}: invalid JSON ({exc})")
            continue
        e += validate_week(doc)
        if w.get("count") != len(doc.get("repos", [])):
            e.append(f"index.json: {w['week']} count {w.get('count')} != {len(doc.get('repos', []))} repos")
    return e


def main() -> int:
    errors = validate_all()
    for msg in errors[:50]:
        print(f"✗ {msg}", file=sys.stderr)
    if errors:
        print(f"{len(errors)} problem(s) in data/", file=sys.stderr)
        return 1
    print("data/ OK", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
