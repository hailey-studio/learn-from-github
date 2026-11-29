"""Hacker News "Show HN" posts that link to a GitHub repo, via the public Algolia API (no key needed).

Show HN is where people post things they built themselves, so it complements GitHub Trending's
big-company repos with solo / small-team projects — exactly the kind worth learning from.
"""
from __future__ import annotations

import json
import re
import time

import httpx

from ..http import get_text
from ..models import RawItem

API = "https://hn.algolia.com/api/v1/search"
WINDOW_DAYS = {"daily": 1, "weekly": 7, "monthly": 30}
REPO_URL = re.compile(r"^https?://(?:www\.)?github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?/?(?:[#?].*)?$")
NOT_REPOS = {"orgs", "sponsors", "topics", "features", "marketplace", "settings", "apps", "collections"}


def repo_from_url(url: str | None) -> tuple[str, str] | None:
    """github.com/owner/repo (optionally with a trailing slash, .git, #readme) → (owner, repo)."""
    m = REPO_URL.match(url or "")
    if not m or m.group(1).lower() in NOT_REPOS:
        return None
    return m.group(1), m.group(2)


def clean_title(title: str) -> str:
    """'Show HN: Peat – a fork of Neon…' → 'Peat – a fork of Neon…'."""
    return re.sub(r"^\s*show\s+hn\s*[:：-]\s*", "", title or "", flags=re.I).strip()


def parse_hits(payload: dict, min_points: int = 20) -> list[RawItem]:
    """Algolia search JSON → one RawItem per GitHub repo, best HN score first."""
    best: dict[str, dict] = {}
    for h in payload.get("hits", []):
        repo = repo_from_url(h.get("url"))
        if not repo or (h.get("points") or 0) < min_points:
            continue
        key = f"{repo[0]}/{repo[1]}".lower()
        if key not in best or h["points"] > best[key]["points"]:
            best[key] = {**h, "_repo": repo}
    items = []
    for rank, h in enumerate(sorted(best.values(), key=lambda h: -h["points"]), start=1):
        owner, name = h["_repo"]
        items.append(RawItem(
            source="hn_show", owner=owner, name=name, url=f"https://github.com/{owner}/{name}",
            description=clean_title(h.get("title", "")), rank=rank, lists=["hn"],
            meta={"hn_id": str(h["objectID"]), "hn_points": h["points"], "hn_comments": h.get("num_comments") or 0,
                  "hn_title": h.get("title", "")},
        ))
    return items


def _num(s: str) -> int:
    s = s.strip().lower().replace(",", "")
    mult = 1000 if s.endswith("k") else 1_000_000 if s.endswith("m") else 1
    try:
        return int(float(s.rstrip("km")) * mult)
    except ValueError:
        return 0


def parse_repo_page(html: str) -> dict:
    """Best-effort star / fork count and description from a github.com repo page (no API quota)."""
    out: dict = {}
    if m := re.search(r"<strong>([\d.,]+[km]?)</strong>\s*(?:</span>\s*<span>)?\s*stars?\b", html, re.I):
        out["stars"] = _num(m.group(1))
    if m := re.search(r"<strong>([\d.,]+[km]?)</strong>\s*(?:</span>\s*<span>)?\s*forks?\b", html, re.I):
        out["forks"] = _num(m.group(1))
    if m := re.search(r'<meta property="og:description" content="([^"]*)"', html):
        desc = re.sub(r"\s+", " ", m.group(1)).strip()
        # GitHub falls back to "Contribute to x/y development by creating an account…" when there's no description.
        # og:description is "<description> - owner/repo" or "<description>. Contribute to owner/repo development by …".
        desc = re.sub(r"\.?\s*Contribute to [\w.-]+/[\w.-]+ development by creating an account on GitHub\.?$", "", desc)
        desc = re.sub(r"\s+-\s+[\w.-]+/[\w.-]+$", "", desc).strip()
        if desc and not desc.startswith("Contribute to "):
            out["description"] = desc.replace("&amp;", "&").replace("&#39;", "'").replace("&quot;", '"')
    return out


class HackerNewsShow:
    key = "hn_show"

    def __init__(self, min_points: int = 20):
        self.min_points = min_points

    def fetch(self, c: httpx.Client, *, since: str = "weekly", limit: int = 6) -> list[RawItem]:
        after = int(time.time()) - WINDOW_DAYS.get(since, 7) * 86400
        # Round to the hour so the on-disk cache can actually hit on re-runs.
        after -= after % 3600
        url = f"{API}?tags=show_hn&numericFilters=created_at_i%3E{after},points%3E{self.min_points - 1}&hitsPerPage=200"
        body = get_text(c, url)
        items = parse_hits(json.loads(body) if body else {}, self.min_points)[:limit]
        for it in items:
            page = get_text(c, it.url)
            if page is None:  # repo deleted / renamed / private
                it.meta["missing"] = True
                continue
            info = parse_repo_page(page)
            it.stars, it.forks = info.get("stars", 0), info.get("forks", 0)
            if info.get("description"):
                it.description = info["description"]
        return [it for it in items if not it.meta.get("missing")]
