"""Data shapes shared by the pipeline, the dashboard (via JSON) and the digest."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any


@dataclass
class RawItem:
    """One item as a source reports it, before enrichment."""
    source: str                 # "github_trending"
    owner: str
    name: str
    url: str
    description: str = ""
    language: str | None = None
    stars: int = 0
    forks: int = 0
    stars_period: int = 0       # stars gained in the trending window
    rank: int = 0
    lists: list[str] = field(default_factory=list)  # e.g. ["all", "python", "hn"] — which lists it was on
    meta: dict = field(default_factory=dict)        # source extras, e.g. {"hn_id": "…", "hn_points": 85}

    @property
    def full_name(self) -> str:
        return f"{self.owner}/{self.name}"


@dataclass
class Tech:
    name: str
    kind: str                   # frontend | backend | ai | data | infra | tooling | desktop | mobile | language | testing
    evidence: str               # e.g. "package.json: next"


@dataclass
class Enriched:
    readme: str = ""
    manifests: dict[str, str] = field(default_factory=dict)  # path -> text
    topics: list[str] = field(default_factory=list)


@dataclass
class Bilingual:
    zh: Any
    en: Any


@dataclass
class Guide:
    """What the dashboard and the email show for one repo. Every analyzer returns this."""
    category: str                       # key from analyze.category.CATEGORIES
    difficulty: int                     # 1..5
    hours: Bilingual                    # rough solo time estimate, e.g. "2 个周末" / "2 weekends"
    one_liner: Bilingual
    why_it_matters: Bilingual
    how_it_works: Bilingual             # list[str]
    learn: Bilingual                    # list[str]
    build_plan: Bilingual               # list[{"title": str, "detail": str}]
    starter_stack: Bilingual            # list[str]
    resume_line: Bilingual
    twist_ideas: Bilingual              # list[str]
    analyzer: str                       # "rules" | "claude:<model>" | "deepseek:<model>"
    # AI analyzers only: a repo-specific small project one person can build in 1–2 days.
    # {"title": str, "days": int, "pitch": {"zh","en"}, "features": {"zh": [...], "en": [...]}}
    side_project: dict | None = None


@dataclass
class RepoReport:
    id: str
    owner: str
    name: str
    url: str
    source: str
    rank: int
    description: str
    language: str | None
    stars: int
    forks: int
    stars_period: int
    topics: list[str]
    stack: list[Tech]
    readme_excerpt: str
    guide: Guide
    quickstart: list[dict] = field(default_factory=list)
    lists: list[str] = field(default_factory=list)
    meta: dict = field(default_factory=dict)  # [{"label": heading, "code": shell}]

    def to_dict(self) -> dict:
        return asdict(self)
