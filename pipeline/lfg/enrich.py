"""Pull README and dependency manifests for a repo from raw.githubusercontent.com (no API quota)."""
from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor

import httpx

from .http import get_text
from .models import Enriched, RawItem

README_NAMES = ["README.md", "readme.md", "Readme.md", "README.MD", "README.rst", "README"]
MANIFESTS = [
    "package.json", "pyproject.toml", "requirements.txt", "setup.py", "Cargo.toml", "go.mod",
    "Gemfile", "composer.json", "pom.xml", "build.gradle", "build.gradle.kts", "Package.swift",
    "pubspec.yaml", "Dockerfile", "docker-compose.yml", "compose.yaml", "deno.json",
]
# Common monorepo sub-packages worth a look when the root package.json is just a workspace.
SUBDIRS = ["frontend", "backend", "web", "app", "server", "client", "apps/web", "packages/core"]


def _raw(c: httpx.Client, full: str, path: str) -> str | None:
    return get_text(c, f"https://raw.githubusercontent.com/{full}/HEAD/{path}")


def enrich(c: httpx.Client, item: RawItem) -> Enriched:
    full = item.full_name
    out = Enriched()

    for n in README_NAMES:
        text = _raw(c, full, n)
        if text:
            out.readme = text
            break

    with ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(lambda p: (p, _raw(c, full, p)), MANIFESTS))
    out.manifests = {p: t for p, t in results if t}

    pkg = out.manifests.get("package.json")
    if pkg:
        try:
            data = json.loads(pkg)
        except ValueError:
            data = {}
        if data.get("workspaces") or not (data.get("dependencies") or data.get("devDependencies")):
            paths = [f"{d}/package.json" for d in SUBDIRS] + [f"{d}/pyproject.toml" for d in ("backend", "server")]
            with ThreadPoolExecutor(max_workers=8) as ex:
                for p, t in ex.map(lambda p: (p, _raw(c, full, p)), paths):
                    if t:
                        out.manifests[p] = t

    token = os.environ.get("GITHUB_TOKEN")
    if token:
        body = get_text(c, f"https://api.github.com/repos/{full}",
                        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
        if body:
            try:
                out.topics = json.loads(body).get("topics", [])
            except ValueError:
                pass
    return out
