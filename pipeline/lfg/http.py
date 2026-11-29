"""Shared HTTP client with a small on-disk cache so re-runs don't hammer GitHub."""
from __future__ import annotations

import hashlib
import os
import time
from pathlib import Path

import httpx

CACHE_DIR = Path(os.environ.get("LFG_CACHE_DIR", Path(__file__).resolve().parents[1] / ".cache"))
CACHE_TTL = 6 * 3600
UA = "learn-from-github/0.1 (+https://github.com/trending)"


def client() -> httpx.Client:
    headers = {"User-Agent": UA}
    return httpx.Client(headers=headers, timeout=20, follow_redirects=True)


def _cache_path(url: str) -> Path:
    return CACHE_DIR / hashlib.sha1(url.encode()).hexdigest()


def get_text(c: httpx.Client, url: str, *, headers: dict | None = None, use_cache: bool = True) -> str | None:
    """GET url and return the body, or None on 404. Caches successes and 404s."""
    p = _cache_path(url)
    if use_cache and p.exists() and time.time() - p.stat().st_mtime < CACHE_TTL:
        body = p.read_text(encoding="utf-8", errors="replace")
        return None if body == "\0404" else body
    for attempt in range(3):
        try:
            r = c.get(url, headers=headers)
        except httpx.HTTPError:
            if attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))
            continue
        if r.status_code == 404:
            if use_cache:
                CACHE_DIR.mkdir(parents=True, exist_ok=True)
                p.write_text("\0404", encoding="utf-8")
            return None
        if r.status_code in (429, 500, 502, 503) and attempt < 2:
            time.sleep(2 * (attempt + 1))
            continue
        r.raise_for_status()
        if use_cache:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            p.write_text(r.text, encoding="utf-8")
        return r.text
    return None
