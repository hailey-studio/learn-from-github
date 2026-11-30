"""Check that the published website already shows this week's data before the email goes out.

    python -m lfg.verify_live                  # uses SITE_URL and data/index.json; waits up to 10 minutes

The email links to every project page, so sending before the deploy finishes would send people to
last week's site (or a 404). Exit 0 = every project of the latest week is linked from its week page in
both languages; exit 1 = still missing after the wait (the caller should not send).
"""
from __future__ import annotations

import json
import os
import sys
import time
from collections.abc import Callable
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


def missing_on_page(html: str, repos: list[dict], lang: str) -> list[str]:
    """Repo ids whose detail-page link isn't in the week page's HTML (case-insensitive, any base path)."""
    lower = html.lower()
    return [r["id"] for r in repos if f"/{lang}/repo/{r['owner']}/{r['name']}".lower() not in lower]


def verify(site: str, week: dict, fetch: Callable[[str], str | None], attempts: int = 20, wait: float = 30.0,
           sleep: Callable[[float], None] = time.sleep) -> list[str]:
    """Poll both language versions of the week page until every repo shows up. Returns what is still missing."""
    site = site.rstrip("/")
    missing: list[str] = []
    for attempt in range(1, attempts + 1):
        missing = []
        for lang in ("zh", "en"):
            url = f"{site}/{lang}/week/{week['week']}/"
            html = fetch(url)
            if html is None:
                missing.append(f"{url} (not reachable yet)")
                continue
            missing += [f"{lang}:{m}" for m in missing_on_page(html, week["repos"], lang)]
        if not missing:
            print(f"live site has all {len(week['repos'])} projects of {week['week']} (attempt {attempt})", file=sys.stderr)
            return []
        print(f"attempt {attempt}/{attempts}: {len(missing)} missing, e.g. {missing[0]}", file=sys.stderr)
        if attempt < attempts:
            sleep(wait)
    return missing


def _fetch(url: str) -> str | None:
    try:
        r = httpx.get(url, timeout=20, follow_redirects=True, headers={"Cache-Control": "no-cache"})
    except httpx.HTTPError:
        return None
    return r.text if r.status_code == 200 else None


def main() -> int:
    site = os.environ.get("SITE_URL")
    if not site:
        print("SITE_URL is not set", file=sys.stderr)
        return 2
    idx = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    week = json.loads((DATA / "weeks" / f"{idx['latest']}.json").read_text(encoding="utf-8"))
    missing = verify(site, week, _fetch)
    if missing:
        print(f"✗ the live site is still missing {len(missing)} item(s); not safe to send the email", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
