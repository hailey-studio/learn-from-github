from __future__ import annotations

from typing import Protocol

import httpx

from ..models import RawItem


class Source(Protocol):
    """A place we pull trending projects from. Add Hacker News, arXiv, etc. by implementing this."""
    key: str

    def fetch(self, c: httpx.Client, *, since: str, limit: int) -> list[RawItem]: ...
