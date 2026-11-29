"""Pull the "get it running" shell commands out of a README.

Strategy: walk fenced code blocks in document order, remember the heading each one sits under,
and keep blocks that look like commands a newcomer would type (install / clone / run).
Blocks under an Install / Quick start / Getting started heading win over stray ones.
"""
from __future__ import annotations

import re

SHELL_LANGS = {"", "bash", "sh", "shell", "zsh", "console", "terminal", "shellsession", "cmd", "powershell", "ps1", "fish"}

# Headings that usually hold setup instructions (English + Chinese).
HEADING_RE = re.compile(
    r"install|quick\s*-?\s*start|getting\s+started|get\s+started|setup|set\s+up|usage|run(ning)?\b|try\s+it|"
    r"local\s+dev|development|安装|快速开始|快速上手|开始使用|使用|运行|部署",
    re.I,
)
# Sections for maintainers, not newcomers.
SKIP_HEADING_RE = re.compile(
    r"releas|maintain|contribut|publish|changelog|benchmark|\btest|customi[sz]|api\s+setup|troubleshoot|uninstall|"
    r"upgrad|migrat|贡献|发布",
    re.I,
)
# A line that starts with one of these is a command, not output or code.
COMMAND_RE = re.compile(
    r"^(sudo\s+)?(npm|npx|pnpm|pnpx|yarn|bun|bunx|deno|node|pip3?|pipx|uv|uvx|poetry|conda|python3?|brew|cargo|"
    r"go|git|docker|docker-compose|podman|kubectl|helm|curl|wget|make|just|claude|gh|apt(-get)?|winget|scoop|"
    r"choco|nix|mise|asdf|rustup|bash|sh|cd|cp|export|source|mkdir|chmod|\./|\.\\|iwr|irm)\b",
    re.I,
)
FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*([\w+#.-]*)[^\n]*$")
HEADING_LINE_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
HTML_HEADING_RE = re.compile(r"<h[1-6][^>]*>(.*?)</h[1-6]>", re.I | re.S)

MAX_BLOCKS = 3
MAX_LINES = 8


def _clean_heading(h: str) -> str:
    h = re.sub(r"<[^>]+>", "", h)
    h = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", h)          # images / badges
    h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h)       # links → text
    h = re.sub(r":[a-z0-9_+-]+:", "", h)                # :rocket:
    h = re.sub(r"[*_`]", "", h)
    h = re.sub(r"^[^\w一-鿿]+", "", h)           # leading emoji / punctuation
    h = h.strip()
    letters = sum(ch.isalpha() for ch in h)
    if letters < 3 or letters < len(h.replace(" ", "")) * 0.5:  # "0 of 216", "v2.1.0"
        return ""
    return h[:60]


def _blocks(readme: str):
    """Yield (heading, lang, lines) for each fenced block."""
    heading = ""
    lines = readme.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        m = HEADING_LINE_RE.match(line)
        if m:
            heading = _clean_heading(m.group(2))
        else:
            hm = HTML_HEADING_RE.search(line)
            if hm:
                heading = _clean_heading(hm.group(1))
        f = FENCE_RE.match(line)
        if f:
            fence, lang = f.group(2), f.group(3).lower()
            body: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(fence[0] * len(fence)):
                body.append(lines[i])
                i += 1
            yield heading, lang, body
        i += 1


def _normalize(body: list[str]) -> list[str]:
    out: list[str] = []
    indent = min((len(l) - len(l.lstrip()) for l in body if l.strip()), default=0)
    for l in body:
        l = l[indent:].rstrip()
        l = re.sub(r"^(\$|>|PS>|PS [^>]*>)\s+", "", l)  # prompts
        out.append(l)
    while out and not out[0].strip():
        out.pop(0)
    while out and not out[-1].strip():
        out.pop()
    return out


INSTALL_RE = re.compile(
    r"\b(?:npm\s+(?:i|install)\s+(?:-g|--global)|pnpm\s+(?:add|i)\s+-g|yarn\s+global\s+add|bun\s+(?:add|i)\s+-g|"
    r"pipx?\s+install|uv\s+tool\s+install|cargo\s+install|brew\s+install|go\s+install)\s+(?:--?\S+\s+)*"
    r"(?:@[\w.-]+/)?([\w.-]+)",
    re.I,
)


def installed_names(readme: str) -> set[str]:
    """CLI names a README installs (e.g. `npm i -g cool-tool` → cool-tool, cool), so `cool init` counts as a command."""
    names: set[str] = set()
    for m in INSTALL_RE.finditer(readme):
        n = m.group(1).lower().split("@")[0]
        n = n.rsplit("/", 1)[-1]
        if n and n not in {"-", "."}:
            names.add(n)
            names.add(re.split(r"[-_.]", n)[0])  # cool-tool → cool
    return {n for n in names if len(n) >= 2}


def _is_command(line: str, extra: set[str]) -> bool:
    line = line.lstrip()
    if COMMAND_RE.match(line):
        return True
    first = re.split(r"\s", line, 1)[0].lower()
    return first in extra


def _is_commands(lang: str, lines: list[str], extra: set[str] = frozenset(), in_setup: bool = False) -> bool:
    if lang not in SHELL_LANGS or not lines:
        return False
    real = [l for l in lines if l.strip() and not l.lstrip().startswith("#")]
    if not real:
        return False
    cmd = sum(_is_command(l, extra) for l in real)
    # Most non-comment lines must be commands (continuation lines ending in "\" count with their head).
    cont = sum(l.rstrip().endswith("\\") for l in real)
    need = 0.5 if in_setup else 0.6
    return cmd >= 1 and (cmd + cont) / len(real) >= need


def quickstart(readme: str) -> list[dict]:
    """Return up to MAX_BLOCKS {"label": heading, "code": commands} blocks, best first, in README order."""
    if not readme:
        return []
    found: list[tuple[int, int, dict]] = []
    seen: set[str] = set()
    extra = installed_names(readme)
    for pos, (heading, lang, body) in enumerate(_blocks(readme)):
        if heading and SKIP_HEADING_RE.search(heading):
            continue
        lines = _normalize(body)
        in_setup = bool(HEADING_RE.search(heading))
        if not _is_commands(lang, lines, extra, in_setup) or len(lines) > 20:
            continue
        code = "\n".join(lines[:MAX_LINES]).strip("\n")
        first = next(l for l in lines if l.strip() and not l.lstrip().startswith("#"))
        key = re.sub(r"\s+", " ", first.split("#")[0]).strip()
        if key in seen:  # same opening command → same instructions, keep the first
            continue
        seen.add(key)
        score = 2 if in_setup else 0
        if re.search(r"\b(install|add|clone|init|create)\b", code):
            score += 1
        found.append((score, pos, {"label": heading, "code": code}))
    # Prefer setup-section blocks, but keep the README's own order among the ones we keep.
    best = sorted(found, key=lambda x: (-x[0], x[1]))[:MAX_BLOCKS]
    return [b for _, _, b in sorted(best, key=lambda x: x[1])]
