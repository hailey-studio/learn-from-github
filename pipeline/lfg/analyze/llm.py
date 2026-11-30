"""AI-written guides: Claude (official `anthropic` SDK) or DeepSeek (its HTTP API), on top of the rule-based guide.

The rule-based analyzer always runs first and stays the safety net: if the model call fails, is refused,
or returns something that doesn't pass `check_ai_guide`, that repo keeps its rule-based guide and the week
still ships. Only the evidence we actually fetched (metadata, README, dependency files) goes into the prompt,
and the model is told not to claim anything it can't see there.

Pick the analyzer with `python -m lfg.run --analyzer auto|claude|deepseek|rules` (default `auto`: Claude if
ANTHROPIC_API_KEY is set, else DeepSeek if DEEPSEEK_API_KEY is set, else rules).
"""
from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import replace
from typing import Any, Protocol

import httpx

from ..models import Bilingual, Enriched, Guide, RawItem, Tech
from .guide import RuleBasedAnalyzer

README_CHARS = 15_000      # enough for the parts of a README that explain a project
MANIFEST_CHARS = 4_000     # per dependency file
MAX_MANIFESTS = 6

CJK = re.compile(r"[㐀-鿿]")

SYSTEM_PROMPT = """You write the learning guides for "Learn from GitHub", a bilingual (Simplified Chinese + English) site that turns this week's trending GitHub projects into things a self-taught developer can learn from and rebuild alone.

Rules:
- Use only the material in the user message: repository metadata, README excerpt and dependency files. You have not read the source code — never claim specific internals, APIs or architecture that the material doesn't show. When the material is thin, say what can be confirmed ("从 README 能确认的是……" / "From the README we can confirm…") instead of guessing.
- Chinese fields must be natural Simplified Chinese written for a Chinese reader, not a translation of the English. Keep project, library, language and API names in their original English.
- English fields are plain, concrete English.
- Be specific to this project. Avoid generic filler that would fit any repository.
- Return only the JSON object described by the schema."""

_BI_STR = {"type": "object", "properties": {"zh": {"type": "string"}, "en": {"type": "string"}},
           "required": ["zh", "en"], "additionalProperties": False}
_BI_LIST = {"type": "object",
            "properties": {"zh": {"type": "array", "items": {"type": "string"}},
                           "en": {"type": "array", "items": {"type": "string"}}},
            "required": ["zh", "en"], "additionalProperties": False}

GUIDE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "one_liner": _BI_STR,
        "why_it_matters": _BI_STR,
        "how_it_works": _BI_LIST,
        "learn": _BI_LIST,
        "resume_line": _BI_STR,
        "side_project": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "days": {"type": "integer"},
                "pitch": _BI_STR,
                "features": _BI_LIST,
            },
            "required": ["title", "days", "pitch", "features"],
            "additionalProperties": False,
        },
    },
    "required": ["one_liner", "why_it_matters", "how_it_works", "learn", "resume_line", "side_project"],
    "additionalProperties": False,
}

FIELD_GUIDE = """Fields:
- one_liner: one sentence (zh ≤ 50 characters, en ≤ 25 words) saying what the project is. Don't copy the README.
- why_it_matters: 2–3 sentences — the problem it solves and why people care this week (use the star / Hacker News numbers given).
- how_it_works: 3–5 short points describing only what the material confirms.
- learn: 3–5 concrete things a learner can study in this repo (a concept, a library, a file or pattern to look at).
- resume_line: one resume bullet for someone who builds a smaller version of it themselves.
- side_project: a scaled-down project one person can finish in 1–2 days, inspired by this repo. title = a short name of its own (not the original repo's name); days = 1 or 2; pitch = 1–2 sentences; features = 3–5 items."""


class AIGuideError(Exception):
    """The model's answer can't be used; the caller keeps the rule-based guide."""


def build_prompt(item: RawItem, enriched: Enriched, stack: list[Tech]) -> str:
    manifests = list(enriched.manifests.items())[:MAX_MANIFESTS]
    deps = "\n".join(f"\n### {path}\n{text[:MANIFEST_CHARS]}" for path, text in manifests) or "(none found)"
    hn = item.meta.get("hn_points")
    traction = (f"{hn} points and {item.meta.get('hn_comments', 0)} comments on Show HN, {item.stars:,} GitHub stars"
                if hn else f"{item.stars_period:,} new GitHub stars this week, {item.stars:,} in total")
    return f"""Write the guide for this repository.

{FIELD_GUIDE}

## Repository
- Name: {item.full_name}
- URL: {item.url}
- Description: {item.description or "(none)"}
- Primary language: {item.language or "(unknown)"}
- Traction: {traction}
- Topics: {", ".join(enriched.topics) or "(none)"}
- Detected from dependency files: {", ".join(t.name for t in stack) or "(nothing)"}

## README (may be truncated)
{(enriched.readme or "(no README found — keep every claim modest)")[:README_CHARS]}

## Dependency files
{deps}
"""


def check_ai_guide(data: Any) -> dict:
    """Validate the model's JSON beyond what the schema can say. Raises AIGuideError."""
    if not isinstance(data, dict):
        raise AIGuideError("not a JSON object")

    def bi_str(key: str) -> None:
        v = data.get(key)
        if not (isinstance(v, dict) and isinstance(v.get("zh"), str) and isinstance(v.get("en"), str)
                and v["zh"].strip() and v["en"].strip()):
            raise AIGuideError(f"{key}: needs non-empty zh and en")
        if not CJK.search(v["zh"]):
            raise AIGuideError(f"{key}.zh: not Chinese")

    def bi_list(key: str, lo: int, hi: int, v: Any = None) -> None:
        v = data.get(key) if v is None else v
        for lang in ("zh", "en"):
            items = v.get(lang) if isinstance(v, dict) else None
            if not (isinstance(items, list) and lo <= len(items) <= hi and all(isinstance(x, str) and x.strip() for x in items)):
                raise AIGuideError(f"{key}.{lang}: needs {lo}–{hi} non-empty strings")
        if not any(CJK.search(x) for x in v["zh"]):
            raise AIGuideError(f"{key}.zh: not Chinese")

    for k in ("one_liner", "why_it_matters", "resume_line"):
        bi_str(k)
    bi_list("how_it_works", 2, 6)
    bi_list("learn", 2, 6)
    sp = data.get("side_project")
    if not isinstance(sp, dict) or not str(sp.get("title", "")).strip():
        raise AIGuideError("side_project: needs a title")
    if sp.get("days") not in (1, 2):
        sp["days"] = 2  # a wrong estimate isn't worth throwing the whole guide away
    pitch = sp.get("pitch")
    if not (isinstance(pitch, dict) and str(pitch.get("zh", "")).strip() and str(pitch.get("en", "")).strip()):
        raise AIGuideError("side_project.pitch: needs zh and en")
    bi_list("side_project.features", 3, 6, sp.get("features"))
    return data


def merge(base: Guide, ai: dict, label: str, repo: str) -> Guide:
    """AI text replaces the template text; category, difficulty, hours, build plan and twists stay rule-based."""
    tip_zh = f"看 {repo} 最早的几次 commit：最初的版本往往最容易读懂"
    tip_en = f"Read the earliest commits of {repo}: the first version is usually the easiest to follow"
    sp = ai["side_project"]
    return replace(
        base,
        one_liner=Bilingual(**ai["one_liner"]),
        why_it_matters=Bilingual(**ai["why_it_matters"]),
        how_it_works=Bilingual(zh=ai["how_it_works"]["zh"], en=ai["how_it_works"]["en"]),
        learn=Bilingual(zh=ai["learn"]["zh"] + [tip_zh], en=ai["learn"]["en"] + [tip_en]),
        resume_line=Bilingual(**ai["resume_line"]),
        side_project={"title": sp["title"].strip(), "days": sp["days"], "pitch": sp["pitch"], "features": sp["features"]},
        analyzer=label,
    )


class _Backend(Protocol):
    label: str

    def complete(self, prompt: str) -> dict: ...


class ClaudeBackend:
    """Claude through the official SDK, with JSON-schema structured output and server-side refusal fallback."""

    def __init__(self, model: str | None = None, client: Any = None):
        self.model = model or os.environ.get("LFG_CLAUDE_MODEL", "claude-opus-5-5")
        self.label = f"claude:{self.model}"
        if client is None:
            import anthropic  # optional dependency: pip install -e ".[ai]"

            client = anthropic.Anthropic(timeout=180.0, max_retries=3)
        self.client = client

    def complete(self, prompt: str) -> dict:
        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=8000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",  # if this model declines on policy grounds, the API retries on a suitable model
            system=SYSTEM_PROMPT,
            output_config={"effort": "medium", "format": {"type": "json_schema", "schema": GUIDE_SCHEMA}},
            messages=[{"role": "user", "content": prompt}],
        )
        if response.stop_reason == "refusal":
            raise AIGuideError("model declined")
        if response.stop_reason == "max_tokens":
            raise AIGuideError("answer was cut off")
        text = next((b.text for b in response.content if b.type == "text"), "")
        try:
            return json.loads(text)
        except ValueError as exc:
            raise AIGuideError(f"invalid JSON: {exc}") from exc


class DeepSeekBackend:
    """DeepSeek's chat completions endpoint (JSON mode). Base URL and model are configurable."""

    def __init__(self, model: str | None = None, post: Any = None):
        self.model = model or os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
        self.base_url = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
        self.label = f"deepseek:{self.model}"
        self.key = os.environ.get("DEEPSEEK_API_KEY", "")
        self.post = post or (lambda url, **kw: httpx.post(url, timeout=180, **kw))

    def complete(self, prompt: str) -> dict:
        schema_hint = "Return one JSON object with exactly this JSON Schema:\n" + json.dumps(GUIDE_SCHEMA)
        r = self.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
            json={
                "model": self.model,
                "messages": [{"role": "system", "content": SYSTEM_PROMPT + "\n\n" + schema_hint},
                             {"role": "user", "content": prompt}],
                "response_format": {"type": "json_object"},
                "max_tokens": 8000,
            },
        )
        if r.status_code != 200:
            raise AIGuideError(f"HTTP {r.status_code}: {r.text[:200]}")
        try:
            content = r.json()["choices"][0]["message"]["content"]
            return json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip()))
        except (KeyError, IndexError, ValueError) as exc:
            raise AIGuideError(f"unexpected response: {exc}") from exc


class LLMAnalyzer:
    """Rule-based guide first, then let the model rewrite the text; any failure keeps the rule-based guide."""

    key = "llm"

    def __init__(self, backend: _Backend, attempts: int = 2):
        self.backend = backend
        self.rules = RuleBasedAnalyzer()
        self.attempts = attempts

    def analyze(self, item: RawItem, enriched: Enriched, stack: list[Tech], category: str) -> Guide:
        base = self.rules.analyze(item, enriched, stack, category)
        prompt = build_prompt(item, enriched, stack)
        last: Exception | None = None
        for _ in range(self.attempts):
            try:
                return merge(base, check_ai_guide(self.backend.complete(prompt)), self.backend.label, item.full_name)
            except AIGuideError as exc:   # bad answer → ask once more
                last = exc
            except Exception as exc:      # network / API error → the SDK already retried; don't hammer it
                last = exc
                break
        print(f"  ! {item.full_name}: AI guide failed ({last}); using the rule-based guide", file=sys.stderr)
        return base


def claude_analyzer() -> LLMAnalyzer:
    return LLMAnalyzer(ClaudeBackend())


def deepseek_analyzer() -> LLMAnalyzer:
    return LLMAnalyzer(DeepSeekBackend())


def auto_analyzer():
    """Claude if ANTHROPIC_API_KEY is set, else DeepSeek if DEEPSEEK_API_KEY is set, else the rule-based analyzer."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            return claude_analyzer()
        except ImportError:
            print("ANTHROPIC_API_KEY is set but the SDK isn't installed (pip install -e '.[ai]'); trying others",
                  file=sys.stderr)
    if os.environ.get("DEEPSEEK_API_KEY"):
        return deepseek_analyzer()
    return RuleBasedAnalyzer()
