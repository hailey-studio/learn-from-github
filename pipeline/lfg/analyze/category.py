"""Classify a repo into one project type by weighted keyword scoring."""
from __future__ import annotations

import re

from ..models import Tech

# key -> (zh label, en label, keyword weights)
CATEGORIES: dict[str, tuple[str, str, dict[str, int]]] = {
    "agent-skill": ("Agent Skill / MCP", "Agent skill / MCP", {
        "skill": 6, "skills": 6, "agent skills": 8, "mcp server": 8, "mcp": 4, "for coding agents": 8,
        "coding agents": 4, "your agent": 4, "your coding agent": 8, "teach your agent": 8, "claude code": 3, "plugin": 3, "plugins": 3, "skill.md": 6}),
    "ai-agent": ("AI Agent", "AI agent", {
        "agent": 3, "agents": 3, "agentic": 4, "autonomous": 4, "personal agent": 8, "coding agent": 4,
        "computer use": 5, "browser agent": 6, "multi-agent": 5, "subagent": 3, "tool use": 3, "its own computer": 6}),
    "llm-app": ("LLM 应用", "LLM app", {
        "llm": 3, "chatbot": 4, "chat": 2, "rag": 5, "retrieval": 3, "gpt": 2, "prompt": 3, "embedding": 3,
        "openai": 2, "claude": 2, "gemini": 2, "knowledge base": 4, "assistant": 2, "copilot": 3}),
    "ml-model": ("模型 / 训练", "Model / training", {
        "model": 2, "training": 4, "fine-tune": 5, "finetune": 5, "inference": 3, "diffusion": 5, "weights": 4,
        "dataset": 3, "benchmark": 3, "transformer": 3, "from scratch": 4, "train your own": 8, "pretrain": 5,
        "pre-training": 5, "train": 3, "tts": 5, "speech": 3, "vision": 3, "paper": 3, "cuda": 4}),
    "devtool": ("开发者工具", "Developer tool", {
        "developer": 3, "devtool": 5, "debug": 3, "lint": 4, "test": 2, "framework": 2, "sdk": 4, "library": 2,
        "editor": 3, "ide": 3, "vscode": 4, "git": 2, "code review": 6, "compiler": 4, "design system": 6,
        "component library": 6, "components": 2, "protocol": 3}),
    "cli": ("命令行工具", "CLI tool", {
        "cli": 5, "command-line": 5, "command line": 5, "terminal": 4, "shell": 3, "tui": 5}),
    "web-app": ("Web 应用", "Web app", {
        "web app": 5, "dashboard": 4, "self-hosted": 4, "platform": 2, "saas": 4, "open-source alternative": 5,
        "alternative to": 4, "workspace": 3, "notion": 3, "website": 3, "ui": 1}),
    "infra": ("基础设施", "Infrastructure", {
        "kubernetes": 5, "docker": 3, "database": 4, "server": 2, "proxy": 4, "deploy": 3, "cloud": 2,
        "observability": 5, "monitoring": 4, "storage": 3, "distributed": 4, "gateway": 4, "vpn": 4,
        "emulator": 5, "qemu": 6, "virtual machine": 5, "hypervisor": 6,
        "postgres": 4, "graph database": 6}),
    "learning": ("学习资源", "Learning resource", {
        "awesome": 6, "tutorial": 5, "course": 5, "guide": 4, "roadmap": 5, "interview": 5, "book": 4,
        "learn": 3, "curated": 5, "list of": 4, "cheatsheet": 5, "examples": 3, "system design": 5}),
    "desktop-mobile": ("桌面 / 移动 App", "Desktop / mobile app", {
        "macos": 4, "ios": 4, "android": 4, "desktop": 4, "windows": 2, "mobile": 4, "menu bar": 5, "app": 1,
        "apple watch": 6, "watchos": 6, "iphone": 4, "ipad": 4, "finder": 3, "browser for the mac": 6}),
    "security": ("安全 / 隐私", "Security / privacy", {
        "security": 5, "pentest": 6, "vulnerability": 5, "exploit": 5, "osint": 6, "privacy": 5, "encryption": 4,
        "data broker": 8, "data brokers": 8, "opt-out": 6, "personal data": 5, "tracking": 3, "deletion request": 6}),
}

KIND_BOOST = {"ai": {"ai-agent": 1, "llm-app": 2, "ml-model": 1}, "desktop": {"desktop-mobile": 4},
              "mobile": {"desktop-mobile": 4}, "frontend": {"web-app": 1}}


def _hits(word: str, text: str) -> int:
    return len(re.findall(r"(?<![a-z])" + re.escape(word) + r"(?![a-z])", text))


def classify(description: str, readme: str, stack: list[Tech], topics: list[str]) -> str:
    """The one-line description is the strongest signal (×3); README body only nudges (capped)."""
    head = " ".join([description, " ".join(topics)]).lower()
    body = readme[:3000].lower()
    scores = {k: 0 for k in CATEGORIES}
    for key, (_, _, words) in CATEGORIES.items():
        for w, weight in words.items():
            scores[key] += weight * (3 * min(_hits(w, head), 2) + min(_hits(w, body), 2))
    for t in stack:
        for key, b in KIND_BOOST.get(t.kind, {}).items():
            scores[key] += b
        if t.name in ("Click (CLI)", "Typer (CLI)", "Commander (CLI)", "clap (CLI)", "Cobra (CLI)", "Ink (terminal UI)",
                      "Ratatui (terminal UI)", "Bubble Tea (terminal UI)", "Textual (terminal UI)"):
            scores["cli"] += 3
    best = max(scores, key=lambda k: scores[k])
    return best if scores[best] > 0 else "devtool"


# How the category reads as the object of "built a …" in a resume line.
RESUME_NOUN: dict[str, tuple[str, str]] = {
    "agent-skill": ("Agent Skill / MCP 插件", "agent skill / MCP server"),
    "ai-agent": ("AI Agent", "AI agent"),
    "llm-app": ("LLM 应用", "LLM app"),
    "ml-model": ("模型训练项目", "model-training project"),
    "devtool": ("开发者工具", "developer tool"),
    "cli": ("命令行工具", "CLI tool"),
    "web-app": ("Web 应用", "web app"),
    "infra": ("基础设施项目", "infrastructure project"),
    "learning": ("学习资源项目", "learning resource"),
    "desktop-mobile": ("桌面 / 移动 App", "desktop / mobile app"),
    "security": ("安全 / 隐私工具", "security / privacy tool"),
}


def resume_noun(key: str, lang: str) -> str:
    zh, en = RESUME_NOUN.get(key, (label(key, "zh"), label(key, "en").lower()))
    return zh if lang == "zh" else en


def label(key: str, lang: str) -> str:
    zh, en, _ = CATEGORIES[key]
    return zh if lang == "zh" else en
