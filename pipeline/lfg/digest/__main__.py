"""Weekly digest: render the latest week as an email; optionally send it with Resend.

    python -m lfg.digest                 # write data/digest-preview.html (zh) and data/digest-preview.en.html
    python -m lfg.digest --send          # send to every contact in RESEND_AUDIENCE_ID (+ DIGEST_TO)
    python -m lfg.digest --send --to me@example.com   # send only to one address (testing)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..analyze.category import CATEGORIES

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"

COLORS = {"agent-skill": "#a78bfa", "ai-agent": "#7c9cff", "llm-app": "#5eead4", "ml-model": "#f472b6",
          "devtool": "#fbbf24", "cli": "#a3e635", "web-app": "#38bdf8", "infra": "#fb923c", "learning": "#4ade80",
          "desktop-mobile": "#e879f9", "security": "#f87171"}

TEXT = {
    "zh": dict(title="本周 GitHub 上大家在做什么", trend="本周热门类型", learn="可以学：", difficulty="难度",
               cta="看完整学习指南", all="在网页上看全部项目", trends="看趋势", unsubscribe="点这里退订",
               unsub_lead="不想再收到？",
               footer="你收到这封邮件，是因为你订阅了 Learn from GitHub 周刊。",
               intro="本周 {n} 个热门项目，一共新增 {stars:,} 颗星。挑了最值得看的 {k} 个，每个都附了「一个人怎么做出类似的」。",
               intro_hn="另外还有 {h} 个 Show HN 上大家自己做的新项目。",
               hn_title="本周 Show HN", hn_note="Hacker News 上开发者自己做出来、拿出来展示的项目——比大厂项目更像你一个人能做的规模。",
               hn_points="{p} 分 · {c} 条评论",
               subject="Learn from GitHub · {week}：{top}"),
    "en": dict(title="What GitHub is building this week", trend="Trending project types", learn="Learn:",
               difficulty="Difficulty", cta="Read the full guide", all="See every project on the web",
               trends="See the trends", unsubscribe="Unsubscribe here", unsub_lead="Had enough?",
               footer="You're getting this because you subscribed to Learn from GitHub weekly.",
               intro="{n} trending projects this week, {stars:,} new stars. Here are the {k} most worth your time, each with a solo build plan.",
               intro_hn="Plus {h} things people built themselves, from Show HN.",
               hn_title="Show HN this week", hn_note="Projects developers built and showed on Hacker News — closer to what one person can build than big-company repos.",
               hn_points="{p} points · {c} comments",
               subject="Learn from GitHub · {week}: {top}"),
}


def pick(week: dict, top_k: int = 8, hn_k: int = 4) -> tuple[list[dict], list[dict]]:
    """Main picks = the trending list's top k; Show HN gets its own short section (it ranks after trending)."""
    trending = [r for r in week["repos"] if r.get("source", "github_trending") != "hn_show"]
    show_hn = [r for r in week["repos"] if r.get("source") == "hn_show" and r.get("meta", {}).get("hn_id")]
    return trending[:top_k], show_hn[:hn_k]


def _texts(week: dict, lang: str, top_k: int, hn_k: int):
    t = dict(TEXT[lang])
    repos, show_hn = pick(week, top_k, hn_k)
    n_trending = sum(1 for r in week["repos"] if r.get("source", "github_trending") != "hn_show")
    t["intro"] = t["intro"].format(n=n_trending, stars=week["summary"]["total_new_stars"], k=len(repos))
    if show_hn:
        t["intro"] += ("" if lang == "zh" else " ") + t["intro_hn"].format(h=len(show_hn))
    subject = t["subject"].format(week=week["week"], top=", ".join(r["name"] for r in repos[:3]))
    return t, repos, show_hn, subject


def _summary_text(week: dict, lang: str) -> str:
    sentences = week.get("summary", {}).get("narrative", {}).get(lang, [])
    return ("" if lang == "zh" else " ").join(sentences)


def _cat_label(k: str, lang: str) -> str:
    zh, en, _ = CATEGORIES.get(k, (k, k, {}))
    return zh if lang == "zh" else en


def render(week: dict, lang: str, site: str, top_k: int = 8, unsubscribe: str = "{{{RESEND_UNSUBSCRIBE_URL}}}",
           hn_k: int = 4) -> tuple[str, str]:
    env = Environment(loader=FileSystemLoader(Path(__file__).parent), autoescape=select_autoescape(["html"]))
    t, repos, show_hn, subject = _texts(week, lang, top_k, hn_k)

    html = env.get_template("template.html").render(
        lang=lang, t=t, week=week["week"], repos=repos, show_hn=show_hn, site=site.rstrip("/"), colors=COLORS,
        cat_label=lambda k: _cat_label(k, lang), categories=list(week["summary"]["categories"].items()),
        subject=subject, unsubscribe=unsubscribe, preheader=t["intro"], summary_text=_summary_text(week, lang),
    )
    return subject, html


def render_text(week: dict, lang: str, site: str, top_k: int = 8, unsubscribe: str = "{{{RESEND_UNSUBSCRIBE_URL}}}",
                hn_k: int = 4) -> str:
    """Plain-text alternative (some clients and spam filters look for one)."""
    t, repos, show_hn, _ = _texts(week, lang, top_k, hn_k)
    site = site.rstrip("/")
    out = [f"Learn from GitHub · {week['week']}", t["title"], "", t["intro"], ""]
    if _summary_text(week, lang):
        out += [_summary_text(week, lang), ""]
    for r in repos:
        out += [f"#{r['rank']} {r['id']}  [{_cat_label(r['guide']['category'], lang)}]",
                f"   {r['guide']['one_liner'][lang] or r['description']}",
                f"   {t['learn']} {r['guide']['learn'][lang][0]}",
                f"   {site}/{lang}/repo/{r['owner']}/{r['name']}", ""]
    if show_hn:
        out += [f"— {t['hn_title']} —", ""]
        for r in show_hn:
            out += [f"{r['id']}  ({t['hn_points'].format(p=r['meta']['hn_points'], c=r['meta'].get('hn_comments', 0))})",
                    f"   {r['guide']['one_liner'][lang] or r['description']}",
                    f"   {site}/{lang}/repo/{r['owner']}/{r['name']}", ""]
    out += [f"{t['all']}: {site}/{lang}", f"{t['trends']}: {site}/{lang}/trends", "", t["footer"],
            f"{t['unsub_lead']} {t['unsubscribe']}: {unsubscribe}"]
    return "\n".join(out) + "\n"


def audience_contacts(resend, audience_id: str) -> list[dict]:
    res = resend.Contacts.list(audience_id=audience_id)
    data = res.get("data", []) if isinstance(res, dict) else getattr(res, "data", [])
    return [c for c in data if not c.get("unsubscribed")]


def main(argv: list[str] | None = None) -> int:
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--send", action="store_true", help="actually send with Resend")
    ap.add_argument("--to", action="append", help="send only to these addresses (testing)")
    ap.add_argument("--week", help="ISO week like 2026-W48 (default: latest)")
    args = ap.parse_args(argv)

    site = os.environ.get("SITE_URL", "http://localhost:3217")
    idx = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    week = json.loads((DATA / "weeks" / f"{args.week or idx['latest']}.json").read_text(encoding="utf-8"))

    for lang, name in (("zh", "digest-preview.html"), ("en", "digest-preview.en.html")):
        subject, html = render(week, lang, site, unsubscribe="#")
        (DATA / name).write_text(html, encoding="utf-8")
        (DATA / name.replace(".html", ".txt")).write_text(render_text(week, lang, site, unsubscribe="#"), encoding="utf-8")
        print(f"preview [{lang}] {subject} → data/{name}", file=sys.stderr)

    if not args.send:
        return 0

    key = os.environ.get("RESEND_API_KEY")
    sender = os.environ.get("DIGEST_FROM")
    if not key or not sender:
        print("Set RESEND_API_KEY and DIGEST_FROM in .env to send.", file=sys.stderr)
        return 2
    import resend
    resend.api_key = key

    recipients: list[tuple[str, str]] = []  # (email, lang)
    if args.to:
        recipients = [(e, "zh") for e in args.to]
    else:
        if os.environ.get("RESEND_AUDIENCE_ID"):
            for c in audience_contacts(resend, os.environ["RESEND_AUDIENCE_ID"]):
                recipients.append((c["email"], "en" if c.get("first_name") == "en" else "zh"))
        for e in filter(None, (x.strip() for x in os.environ.get("DIGEST_TO", "").split(","))):
            recipients.append((e, "zh"))
    seen: set[str] = set()
    sent = 0
    for email, lang in recipients:
        if email.lower() in seen:
            continue
        seen.add(email.lower())
        subject, html = render(week, lang, site)
        resend.Emails.send({"from": sender, "to": [email], "subject": subject, "html": html,
                            "text": render_text(week, lang, site)})
        sent += 1
    print(f"sent {sent} emails", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
