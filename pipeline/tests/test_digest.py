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


def _with_hn(w):
    import copy
    hn = copy.deepcopy(w["repos"][0])
    hn.update(id="me/side", owner="me", name="side", source="hn_show", rank=2,
              meta={"hn_id": "4242", "hn_points": 120, "hn_comments": 33})
    return {**w, "repos": w["repos"] + [hn]}


def test_show_hn_gets_its_own_section():
    from lfg.digest.__main__ import pick, render_text

    w = _with_hn(_week())
    main, hn = pick(w, top_k=8)
    assert [r["id"] for r in main] == ["acme/tool<x>"] and [r["id"] for r in hn] == ["me/side"]
    for lang in ("zh", "en"):
        _, html = render(w, lang, "https://x.dev")
        assert "news.ycombinator.com/item?id=4242" in html and "120" in html
        assert "https://x.dev/" + lang + "/trends" in html
        assert 'name="color-scheme"' in html and "@media (max-width: 520px)" in html
        text = render_text(w, lang, "https://x.dev", unsubscribe="U")
        assert "me/side" in text and "https://x.dev/" + lang + "/repo/me/side" in text and text.rstrip().endswith("U")
        assert "<a " not in text and "<td" not in text and "&nbsp;" not in text  # plain text, no template markup
    assert "Show HN" in render(w, "en", "https://x.dev")[1]


def test_no_show_hn_section_when_none():
    _, html = render(_week(), "en", "https://x.dev")
    assert "news.ycombinator.com" not in html
