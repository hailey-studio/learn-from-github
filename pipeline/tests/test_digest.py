from lfg.analyze.guide import RuleBasedAnalyzer
from lfg.analyze.stack import detect_stack
from lfg.digest.__main__ import render
from lfg.models import Enriched, RawItem
from lfg.run import summarize


def _week():
    item = RawItem(source="github_trending", owner="acme", name="tool<x>", url="https://github.com/acme/tool",
                   description="A CLI <script>alert(1)</script> for agents", language="Python", stars=5000,
                   stars_period=800, rank=1)
    stack = detect_stack({"requirements.txt": "typer\nanthropic\n"}, "Python")
    g = RuleBasedAnalyzer().analyze(item, Enriched(), stack, "cli")
    from dataclasses import asdict
    repo = {**asdict(item), "id": item.full_name, "forks": 0, "topics": [], "stack": [asdict(s) for s in stack],
            "readme_excerpt": "", "guide": asdict(g)}
    return {"week": "2026-W48", "summary": summarize([repo]), "repos": [repo]}


def test_render_both_languages():
    w = _week()
    for lang in ("zh", "en"):
        subject, html = render(w, lang, "https://lfg.example.com/")
        assert "2026-W48" in subject
        assert "https://lfg.example.com/" + lang + "/repo/acme/tool&lt;x&gt;" in html or "/repo/acme/" in html
        assert "<script>alert(1)</script>" not in html  # descriptions are escaped
        assert "+800" in html


def test_learn_prefers_framework_over_language():
    w = _week()
    first = w["repos"][0]["guide"]["learn"]["en"][0]
    assert "Python" not in first.split()[1:3]  # not the generic "Written in Python" note
