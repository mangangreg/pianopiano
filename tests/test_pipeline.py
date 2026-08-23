"""Tests for the build pipeline.

These cover the parts most likely to break silently when content is edited by
hand: directive parsing, CSV loading, and the validation rules.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from pianopiano import directives as dx
from pianopiano.build import build, load_site
from pianopiano.config import load_config
from pianopiano.loaders import load_vocab
from pianopiano.models import Page, VocabEntry, slugify
from pianopiano.validate import ContentError, check_pages

ROOT = Path(__file__).resolve().parent.parent


# --- directives ------------------------------------------------------------


def test_self_closing_directive_is_lifted_out():
    parsed = dx.parse("intro\n\n:::table hellos\n\nafter")
    assert len(parsed.directives) == 1
    assert parsed.directives[0].name == "table"
    assert parsed.directives[0].arg == "hellos"
    assert "table hellos" not in parsed.text


def test_directive_argument_keeps_spaces():
    """`:::sentences come stai` is one headword, not two arguments."""
    parsed = dx.parse(":::sentences come stai")
    assert parsed.directives[0].arg == "come stai"


def test_container_directive_captures_body():
    parsed = dx.parse(":::warn Watch out\nline one\nline two\n:::")
    directive = parsed.directives[0]
    assert directive.name == "warn"
    assert directive.args == "Watch out"
    assert directive.body == "line one\nline two"


def test_unclosed_container_directive_raises():
    with pytest.raises(ValueError, match="unclosed"):
        dx.parse(":::note Oops\nno terminator here")


def test_unknown_directive_is_left_as_text():
    parsed = dx.parse(":::nonsense whatever")
    assert parsed.directives == []
    assert ":::nonsense" in parsed.text


def test_splice_puts_html_back():
    parsed = dx.parse(":::table hellos")
    html = "<p>" + parsed.text.strip() + "</p>"
    assert dx.splice(html, ["<table></table>"]) == "<table></table>"


def test_sentinel_avoids_markdown_control_characters():
    """Python-Markdown reserves the STX/ETX characters for its own placeholders."""
    parsed = dx.parse(":::table hellos")
    assert "\x02" not in parsed.text and "\x03" not in parsed.text


# --- models and loaders ----------------------------------------------------


def test_slugify():
    assert slugify("Come ti chiami?") == "come-ti-chiami"
    assert slugify("a presto") == "a-presto"


def test_load_vocab_splits_tags(tmp_path):
    path = tmp_path / "sample.csv"
    path.write_text(
        "italian,english,group,tags\nciao,hi,hellos,essential|fixed\n", encoding="utf-8"
    )
    entries = load_vocab(path, "sample")
    assert entries[0].tags == ("essential", "fixed")
    assert entries[0].target == "ciao"


def test_load_vocab_skips_blank_rows(tmp_path):
    path = tmp_path / "sample.csv"
    path.write_text("italian,english,group\n,,\nciao,hi,hellos\n", encoding="utf-8")
    assert len(load_vocab(path, "sample")) == 1


# --- validation ------------------------------------------------------------


def _page_with(entries):
    return Page(slug="t", kind="vocab", title="T", entries=entries, source_path="t.csv")


def test_duplicate_headwords_are_fatal():
    config = load_config(ROOT)
    entries = [
        VocabEntry(target="ciao", source="hi", section="t", group="g"),
        VocabEntry(target="ciao", source="bye", section="t", group="g"),
    ]
    with pytest.raises(ContentError, match="duplicate"):
        check_pages([_page_with(entries)], config)


def test_unknown_register_is_fatal():
    config = load_config(ROOT)
    entries = [
        VocabEntry(target="ciao", source="hi", section="t", group="g", register="casual")
    ]
    with pytest.raises(ContentError, match="unknown register"):
        check_pages([_page_with(entries)], config)


def test_ungrouped_entry_warns_but_builds():
    config = load_config(ROOT)
    entries = [VocabEntry(target="ciao", source="hi", section="t", group="")]
    warnings = check_pages([_page_with(entries)], config)
    assert any("no group" in warning for warning in warnings)


# --- the real content ------------------------------------------------------


def test_site_loads_clean():
    config = load_config(ROOT)
    site = load_site(ROOT, config)
    assert site.chapters, "expected at least one vocab chapter"
    assert site.warnings == [], f"content warnings: {site.warnings}"


def test_every_csv_group_is_rendered():
    """A word whose group no :::table pulls in would be invisible on the site."""
    config = load_config(ROOT)
    site = load_site(ROOT, config)
    for chapter in site.chapters:
        body = Path(chapter.source_path).read_text(encoding="utf-8")
        used = {d.arg for d in dx.parse(body).directives if d.name == "table"}
        defined = {entry.group for entry in chapter.entries if entry.group}
        assert defined <= used, f"{chapter.slug}: unrendered groups {defined - used}"


def test_sentence_vocab_references_resolve():
    config = load_config(ROOT)
    site = load_site(ROOT, config)
    headwords = {entry.target for entry in site.all_entries}
    for sentence in site.sentences:
        for word in sentence.vocab:
            assert word in headwords, f"{sentence.target}: unknown vocab {word!r}"


def test_build_produces_pages(tmp_path):
    site = build(ROOT, tmp_path / "out")
    out = tmp_path / "out"
    assert (out / "index.html").exists()
    assert (out / "flashcards" / "index.html").exists()
    for chapter in site.chapters:
        html = (out / "vocab" / chapter.slug / "index.html").read_text(encoding="utf-8")
        assert 'table class="vocab"' in html, f"{chapter.slug} rendered no vocab table"
        assert "ppxdirectivex" not in html, f"{chapter.slug} has an unspliced directive"
        assert "&lt;h2" not in html, f"{chapter.slug} escaped its own HTML"


def test_base_url_prefixes_asset_links(tmp_path):
    build(ROOT, tmp_path / "out", base_url="/pianopiano")
    html = (tmp_path / "out" / "index.html").read_text(encoding="utf-8")
    assert "/pianopiano/static/css/site.css" in html


def test_search_index_covers_every_word(tmp_path):
    import json

    site = build(ROOT, tmp_path / "out")
    index = json.loads((tmp_path / "out" / "search-index.json").read_text(encoding="utf-8"))
    words = {item["t"] for item in index if item["k"] == "word"}
    assert {entry.target for entry in site.all_entries} <= words
