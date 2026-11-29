"""Detect a repo's tech stack from its dependency manifests. Pure functions, no network."""
from __future__ import annotations

import json
import re
import tomllib

from ..models import Tech

# dependency name (lowercase, matched exactly or by prefix when it ends with "*") -> (display, kind)
JS = {
    "next": ("Next.js", "frontend"), "react": ("React", "frontend"), "vue": ("Vue", "frontend"),
    "nuxt": ("Nuxt", "frontend"), "svelte": ("Svelte", "frontend"), "@sveltejs/kit": ("SvelteKit", "frontend"),
    "solid-js": ("Solid", "frontend"), "astro": ("Astro", "frontend"), "@angular/core": ("Angular", "frontend"),
    "vite": ("Vite", "tooling"), "tailwindcss": ("Tailwind CSS", "frontend"), "@radix-ui/*": ("Radix UI", "frontend"),
    "shadcn": ("shadcn/ui", "frontend"), "framer-motion": ("Framer Motion", "frontend"), "three": ("Three.js", "frontend"),
    "d3": ("D3", "frontend"), "recharts": ("Recharts", "frontend"), "zustand": ("Zustand", "frontend"),
    "@tanstack/react-query": ("TanStack Query", "frontend"), "express": ("Express", "backend"),
    "fastify": ("Fastify", "backend"), "hono": ("Hono", "backend"), "koa": ("Koa", "backend"),
    "@nestjs/core": ("NestJS", "backend"), "trpc": ("tRPC", "backend"), "@trpc/server": ("tRPC", "backend"),
    "socket.io": ("Socket.IO", "backend"), "ws": ("WebSocket", "backend"), "graphql": ("GraphQL", "backend"),
    "prisma": ("Prisma", "data"), "@prisma/client": ("Prisma", "data"), "drizzle-orm": ("Drizzle ORM", "data"),
    "mongoose": ("MongoDB", "data"), "pg": ("PostgreSQL", "data"), "better-sqlite3": ("SQLite", "data"),
    "redis": ("Redis", "data"), "ioredis": ("Redis", "data"), "@supabase/supabase-js": ("Supabase", "data"),
    "firebase": ("Firebase", "data"), "openai": ("OpenAI API", "ai"), "@anthropic-ai/sdk": ("Claude API", "ai"),
    "@anthropic-ai/claude-agent-sdk": ("Claude Agent SDK", "ai"), "ai": ("Vercel AI SDK", "ai"),
    "@ai-sdk/*": ("Vercel AI SDK", "ai"), "langchain": ("LangChain", "ai"), "@langchain/*": ("LangChain", "ai"),
    "@modelcontextprotocol/sdk": ("MCP", "ai"), "@google/genai": ("Gemini API", "ai"), "ollama": ("Ollama", "ai"),
    "playwright": ("Playwright", "testing"), "@playwright/test": ("Playwright", "testing"), "puppeteer": ("Puppeteer", "tooling"),
    "electron": ("Electron", "desktop"), "@tauri-apps/api": ("Tauri", "desktop"), "react-native": ("React Native", "mobile"),
    "expo": ("Expo", "mobile"), "commander": ("Commander (CLI)", "tooling"), "ink": ("Ink (terminal UI)", "tooling"),
    "yargs": ("yargs (CLI)", "tooling"), "zod": ("Zod", "tooling"), "vitest": ("Vitest", "testing"), "jest": ("Jest", "testing"),
    "typescript": ("TypeScript", "language"), "bun-types": ("Bun", "tooling"), "@types/bun": ("Bun", "tooling"),
}
PY = {
    "fastapi": ("FastAPI", "backend"), "flask": ("Flask", "backend"), "django": ("Django", "backend"),
    "uvicorn": ("Uvicorn", "backend"), "pydantic": ("Pydantic", "tooling"), "sqlalchemy": ("SQLAlchemy", "data"),
    "torch": ("PyTorch", "ai"), "tensorflow": ("TensorFlow", "ai"), "jax": ("JAX", "ai"),
    "transformers": ("Hugging Face Transformers", "ai"), "diffusers": ("Diffusers", "ai"), "vllm": ("vLLM", "ai"),
    "openai": ("OpenAI API", "ai"), "anthropic": ("Claude API", "ai"), "claude-agent-sdk": ("Claude Agent SDK", "ai"),
    "langchain*": ("LangChain", "ai"), "langgraph": ("LangGraph", "ai"), "llama-index*": ("LlamaIndex", "ai"),
    "litellm": ("LiteLLM", "ai"), "mcp": ("MCP", "ai"), "fastmcp": ("MCP", "ai"), "chromadb": ("Chroma (vector DB)", "data"),
    "qdrant-client": ("Qdrant (vector DB)", "data"), "faiss*": ("FAISS", "data"), "numpy": ("NumPy", "data"),
    "pandas": ("pandas", "data"), "polars": ("Polars", "data"), "scikit-learn": ("scikit-learn", "ai"),
    "gradio": ("Gradio", "frontend"), "streamlit": ("Streamlit", "frontend"), "playwright": ("Playwright", "testing"),
    "browser-use": ("browser-use", "ai"), "selenium": ("Selenium", "tooling"), "httpx": ("httpx", "tooling"),
    "requests": ("requests", "tooling"), "click": ("Click (CLI)", "tooling"), "typer": ("Typer (CLI)", "tooling"),
    "rich": ("Rich (terminal UI)", "tooling"), "textual": ("Textual (terminal UI)", "tooling"), "celery": ("Celery", "infra"),
    "redis": ("Redis", "data"), "psycopg*": ("PostgreSQL", "data"), "pytest": ("pytest", "testing"),
    "opencv-python*": ("OpenCV", "ai"), "whisper": ("Whisper", "ai"), "openai-whisper": ("Whisper", "ai"),
}
RUST = {
    "tokio": ("Tokio", "backend"), "axum": ("Axum", "backend"), "actix-web": ("Actix Web", "backend"),
    "serde": ("Serde", "tooling"), "clap": ("clap (CLI)", "tooling"), "ratatui": ("Ratatui (terminal UI)", "tooling"),
    "tauri": ("Tauri", "desktop"), "wasm-bindgen": ("WebAssembly", "frontend"), "sqlx": ("SQLx", "data"),
    "candle-core": ("Candle", "ai"), "reqwest": ("reqwest", "tooling"), "bevy": ("Bevy", "frontend"),
}
GO = {
    "github.com/gin-gonic/gin": ("Gin", "backend"), "github.com/labstack/echo*": ("Echo", "backend"),
    "github.com/gofiber/fiber*": ("Fiber", "backend"), "github.com/spf13/cobra": ("Cobra (CLI)", "tooling"),
    "github.com/charmbracelet/bubbletea": ("Bubble Tea (terminal UI)", "tooling"),
    "gorm.io/gorm": ("GORM", "data"), "google.golang.org/grpc": ("gRPC", "backend"),
    "github.com/mark3labs/mcp-go": ("MCP", "ai"),
}
FILE_HINTS = {
    "Dockerfile": ("Docker", "infra"), "docker-compose.yml": ("Docker Compose", "infra"),
    "compose.yaml": ("Docker Compose", "infra"), "Package.swift": ("Swift", "language"),
    "pubspec.yaml": ("Flutter", "mobile"), "deno.json": ("Deno", "tooling"),
    "pom.xml": ("Maven (Java)", "tooling"), "build.gradle": ("Gradle", "tooling"),
    "build.gradle.kts": ("Gradle (Kotlin)", "tooling"), "Gemfile": ("Ruby", "language"),
    "composer.json": ("PHP", "language"),
}


def _lookup(table: dict, dep: str):
    dep = dep.lower()
    if dep in table:
        return table[dep]
    for k, v in table.items():
        if k.endswith("*") and dep.startswith(k[:-1]):
            return v
    return None


def _py_name(spec: str) -> str:
    return re.split(r"[\s<>=!~\[;@(]", spec.strip(), maxsplit=1)[0]


def deps_from_manifest(path: str, text: str) -> tuple[str, list[str]]:
    """Return (ecosystem, dependency names) for one manifest file."""
    base = path.rsplit("/", 1)[-1]
    try:
        if base == "package.json":
            d = json.loads(text)
            names = list((d.get("dependencies") or {}).keys()) + list((d.get("devDependencies") or {}).keys())
            return "js", names
        if base == "requirements.txt":
            return "py", [_py_name(l) for l in text.splitlines() if l.strip() and not l.lstrip().startswith(("#", "-"))]
        if base == "pyproject.toml":
            d = tomllib.loads(text)
            specs = list(d.get("project", {}).get("dependencies", []))
            for group in (d.get("project", {}).get("optional-dependencies") or {}).values():
                specs += group
            poetry = d.get("tool", {}).get("poetry", {}).get("dependencies", {})
            names = [_py_name(s) for s in specs] + [k for k in poetry if k.lower() != "python"]
            return "py", names
        if base == "setup.py":
            return "py", [_py_name(m) for m in re.findall(r"['\"]([A-Za-z0-9_.\-]+[^'\"]*)['\"]",
                                                         text.split("install_requires", 1)[-1][:2000])]
        if base == "Cargo.toml":
            d = tomllib.loads(text)
            names = list(d.get("dependencies", {}).keys()) + list(d.get("workspace", {}).get("dependencies", {}).keys())
            return "rust", names
        if base == "go.mod":
            return "go", re.findall(r"^\s*(?:require\s+)?([a-z0-9.\-]+\.[a-z]+/[^\s]+)\s+v", text, re.M)
    except (ValueError, tomllib.TOMLDecodeError):
        pass
    return "", []


LANG_FROM_MANIFEST = {"package.json": "JavaScript/TypeScript", "pyproject.toml": "Python", "requirements.txt": "Python",
                      "setup.py": "Python", "Cargo.toml": "Rust", "go.mod": "Go"}
TABLES = {"js": JS, "py": PY, "rust": RUST, "go": GO}


# When the source doesn't report a language (e.g. Show HN), guess it from which manifest exists.
# Order matters: a Rust/Go/Python project often ships a package.json for docs or tooling.
LANG_FROM_MANIFEST = [
    ("Cargo.toml", "Rust"), ("go.mod", "Go"), ("pyproject.toml", "Python"), ("setup.py", "Python"),
    ("requirements.txt", "Python"), ("Package.swift", "Swift"), ("pubspec.yaml", "Dart"), ("Gemfile", "Ruby"),
    ("composer.json", "PHP"), ("build.gradle.kts", "Kotlin"), ("pom.xml", "Java"), ("build.gradle", "Java"),
    ("deno.json", "TypeScript"),
]


def guess_language(manifests: dict[str, str]) -> str | None:
    roots = {p for p in manifests if "/" not in p}
    for path, lang in LANG_FROM_MANIFEST:
        if path in roots:
            return lang
    pkg = next((t for p, t in manifests.items() if p.endswith("package.json")), None)
    if pkg is not None:
        return "TypeScript" if '"typescript"' in pkg or "tsc" in pkg else "JavaScript"
    return None


FENCE_LANG = {
    "python": "Python", "py": "Python", "c": "C", "cpp": "C++", "c++": "C++", "cc": "C++", "swift": "Swift",
    "rust": "Rust", "rs": "Rust", "go": "Go", "golang": "Go", "ts": "TypeScript", "typescript": "TypeScript",
    "tsx": "TypeScript", "js": "JavaScript", "javascript": "JavaScript", "java": "Java", "kotlin": "Kotlin",
    "kt": "Kotlin", "ruby": "Ruby", "rb": "Ruby", "zig": "Zig", "php": "PHP", "dart": "Dart", "lua": "Lua",
    "elixir": "Elixir", "haskell": "Haskell", "ocaml": "OCaml", "scala": "Scala", "csharp": "C#", "cs": "C#",
}


def guess_language_from_readme(readme: str) -> str | None:
    """Most common programming language among the README's fenced code blocks (shell/json/yaml don't count)."""
    from collections import Counter

    counts = Counter(FENCE_LANG[m.lower()] for m in re.findall(r"^\s*(?:```|~~~)\s*([\w+#]+)", readme, re.M)
                     if m.lower() in FENCE_LANG)
    if not counts:
        return None
    (top, n), *rest = counts.most_common(2) + [(None, 0)]
    return top if n > rest[0][1] else None  # ties are too ambiguous


def detect_stack(manifests: dict[str, str], primary_language: str | None = None,
                 language_evidence: str = "GitHub language") -> list[Tech]:
    found: dict[str, Tech] = {}

    def add(name: str, kind: str, evidence: str):
        if name not in found:
            found[name] = Tech(name=name, kind=kind, evidence=evidence)

    if primary_language:
        add(primary_language, "language", language_evidence)
    for path, text in manifests.items():
        base = path.rsplit("/", 1)[-1]
        if base in FILE_HINTS:
            add(*FILE_HINTS[base], evidence=path)
        eco, deps = deps_from_manifest(path, text)
        table = TABLES.get(eco)
        if not table:
            continue
        for dep in deps:
            hit = _lookup(table, dep)
            if hit:
                add(hit[0], hit[1], f"{path}: {dep}")
    # TypeScript duplicates the GitHub language; React is implied by Next.js — keep both, they're informative.
    order = ["language", "ai", "frontend", "backend", "data", "desktop", "mobile", "infra", "tooling", "testing"]
    return sorted(found.values(), key=lambda t: order.index(t.kind) if t.kind in order else 99)
