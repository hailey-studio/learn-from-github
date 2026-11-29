"""GitHub Trending has no API, so we parse https://github.com/trending."""
from __future__ import annotations

import re

import httpx
from bs4 import BeautifulSoup

from ..http import get_text
from ..models import RawItem


def _int(text: str) -> int:
    m = re.search(r"[\d,]+", text or "")
    return int(m.group().replace(",", "")) if m else 0


def parse_trending(html: str) -> list[RawItem]:
    soup = BeautifulSoup(html, "html.parser")
    items: list[RawItem] = []
    for rank, row in enumerate(soup.select("article.Box-row"), start=1):
        a = row.select_one("h2 a")
        if not a or not a.get("href"):
            continue
        parts = a["href"].strip("/").split("/")
        if len(parts) != 2:
            continue
        owner, name = parts
        desc_el = row.select_one("p")
        lang_el = row.select_one('[itemprop="programmingLanguage"]')
        stars_el = row.select_one('a[href$="/stargazers"]')
        forks_el = row.select_one('a[href$="/forks"]')
        period_el = row.select_one("span.float-sm-right") or row.find(
            "span", string=re.compile(r"stars? (today|this week|this month)"))
        items.append(RawItem(
            source="github_trending",
            owner=owner,
            name=name,
            url=f"https://github.com/{owner}/{name}",
            description=" ".join(desc_el.get_text().split()) if desc_el else "",
            language=lang_el.get_text(strip=True) if lang_el else None,
            stars=_int(stars_el.get_text()) if stars_el else 0,
            forks=_int(forks_el.get_text()) if forks_el else 0,
            stars_period=_int(period_el.get_text()) if period_el else 0,
            rank=rank,
        ))
    return items


class GitHubTrending:
    key = "github_trending"

    def fetch(self, c: httpx.Client, *, since: str = "weekly", limit: int = 25) -> list[RawItem]:
        html = get_text(c, f"https://github.com/trending?since={since}")
        return parse_trending(html or "")[:limit]
