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


# The overall list is dominated by whatever is hot this week (lately: agent skills), so we also read a
# few language lists and blend them in. "" = the overall list.
DEFAULT_LANGS = ("", "python", "typescript", "rust", "go")


def merge_lists(lists: dict[str, list[RawItem]], limit: int, overall_share: float = 0.6) -> list[RawItem]:
    """Blend trending lists: the top of the overall list first, then round-robin over the language lists.

    Duplicates are merged (an item remembers every list it appeared on). Ranks are reassigned 1..n.
    """
    seen: dict[str, RawItem] = {}
    for key, items in lists.items():
        for it in items:
            k = it.full_name.lower()
            if k in seen:
                seen[k].lists.append(key or "all")
            else:
                it.lists = [key or "all"]
                seen[k] = it

    picked: list[RawItem] = []
    taken: set[str] = set()

    def take(it: RawItem) -> None:
        k = it.full_name.lower()
        if k not in taken and len(picked) < limit:
            taken.add(k)
            picked.append(seen[k])

    overall = lists.get("", [])
    extras = [v for k, v in lists.items() if k]
    n_overall = len(overall) if not extras else max(1, round(limit * overall_share))
    for it in overall[:n_overall]:
        take(it)
    # Round-robin the language lists so each language gets its best few in. Each turn takes that list's best
    # item not already picked, so a list whose top repo is also on the overall list doesn't lose its turn.
    queues = [[it for it in items] for items in extras]
    while len(picked) < limit and any(queues):
        for q in queues:
            while q and q[0].full_name.lower() in taken:
                q.pop(0)
            if q:
                take(q.pop(0))
    for it in overall[n_overall:]:  # still room? fall back to the rest of the overall list
        take(it)
    for r, it in enumerate(picked, start=1):
        it.rank = r
    return picked


class GitHubTrending:
    key = "github_trending"

    def __init__(self, languages: tuple[str, ...] = DEFAULT_LANGS):
        self.languages = languages

    def fetch(self, c: httpx.Client, *, since: str = "weekly", limit: int = 25) -> list[RawItem]:
        lists: dict[str, list[RawItem]] = {}
        for lang in self.languages:
            path = f"/{lang}" if lang else ""
            html = get_text(c, f"https://github.com/trending{path}?since={since}")
            lists[lang] = parse_trending(html or "")
        return merge_lists(lists, limit)
