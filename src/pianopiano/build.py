"""Build orchestration: flat files in, static site out."""

from __future__ import annotations

import json
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

from . import directives as dx
from . import validate
from .config import Config, load_config
from .loaders import load_markdown, load_sentences, load_vocab, ordered_markdown
from .models import Page, Sentence, VocabEntry
from .render import Renderer


@dataclass
class Site:
    config: Config
    chapters: list[Page]
    articles: list[Page]
    sentences: list[Sentence]
    warnings: list[str]

    @property
    def all_entries(self) -> list[VocabEntry]:
        return [entry for chapter in self.chapters for entry in chapter.entries]


def _page_from_markdown(md, kind: str, number: int, entries: list[VocabEntry]) -> Page:
    meta = md.meta
    return Page(
        slug=md.slug,
        kind=kind,
        title=str(meta.get("title") or md.slug.replace("-", " ").title()),
        title_target=str(meta.get("title_target") or ""),
        summary=str(meta.get("summary") or ""),
        objectives=list(meta.get("objectives") or []),
        number=number,
        entries=entries,
        source_path=str(md.path),
    )


def load_site(root: Path, config: Config) -> Site:
    warnings: list[str] = []
    sentences = load_sentences(root / "data" / "sentences.csv")

    chapters: list[Page] = []
    for number, md in enumerate(ordered_markdown(root / "content" / "vocab"), start=1):
        csv_path = root / "data" / "vocab" / f"{md.slug}.csv"
        entries = load_vocab(csv_path, md.slug) if csv_path.exists() else []
        if not entries:
            warnings.append(f"{md.path}: no vocab CSV at data/vocab/{md.slug}.csv")
        chapters.append(_page_from_markdown(md, "vocab", number, entries))

    articles: list[Page] = []
    for number, md in enumerate(ordered_markdown(root / "content" / "grammar"), start=1):
        articles.append(_page_from_markdown(md, "grammar", number, []))

    warnings += validate.check_pages(chapters, config)
    headwords = {entry.target for chapter in chapters for entry in chapter.entries}
    warnings += validate.check_sentences(sentences, headwords)

    return Site(
        config=config,
        chapters=chapters,
        articles=articles,
        sentences=sentences,
        warnings=warnings,
    )


def _clear(out: Path) -> None:
    """Empty the output directory, tolerating filesystems that forbid deletes.

    Some sandboxed mounts refuse unlink/rmdir. Falling back to overwriting in
    place keeps the build usable there; stale files may linger, which a real
    filesystem clears on the next build.
    """
    if not out.exists():
        return
    try:
        shutil.rmtree(out)
    except PermissionError:
        print(f"warning: cannot delete {out}, overwriting in place", file=sys.stderr)


def _write(path: Path, html: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")


def _search_index(site: Site) -> list[dict]:
    index: list[dict] = []
    for chapter in site.chapters:
        index.append(
            {"k": "chapter", "t": chapter.title, "s": chapter.title_target, "u": chapter.url}
        )
        for entry in chapter.entries:
            index.append(
                {
                    "k": "word",
                    "t": entry.target,
                    "s": entry.source,
                    "u": f"{chapter.url}#{entry.slug}",
                    "c": chapter.title,
                }
            )
    for article in site.articles:
        index.append(
            {"k": "article", "t": article.title, "s": article.summary[:80], "u": article.url}
        )
    return index


def build(root: Path, out: Path, base_url: str | None = None) -> Site:
    config = load_config(root, base_url)
    site = load_site(root, config)
    renderer = Renderer(config, root / "templates")

    _clear(out)
    out.mkdir(parents=True, exist_ok=True)

    # Chapter and article bodies.
    for page in [*site.chapters, *site.articles]:
        md = load_markdown(Path(page.source_path))
        page.body_html, page.headings = renderer.render_body(
            md.body, page.entries, site.sentences, page
        )
        if page.kind == "vocab":
            used = {
                directive.arg
                for directive in dx.parse(md.body).directives
                if directive.name == "table"
            }
            site.warnings += validate.check_orphan_groups(page, used)

    common = {"chapters": site.chapters, "articles": site.articles}

    _write(
        out / "index.html",
        renderer.render_template("index.html.j2", current="", **common),
    )
    _write(
        out / "vocab" / "index.html",
        renderer.render_template("contents.html.j2", current="vocab",
                                 pages=site.chapters, kind="vocab", **common),
    )
    _write(
        out / "grammar" / "index.html",
        renderer.render_template("contents.html.j2", current="grammar",
                                 pages=site.articles, kind="grammar", **common),
    )
    _write(
        out / "flashcards" / "index.html",
        renderer.render_template("flashcards.html.j2", current="flashcards", **common),
    )

    for page in site.chapters:
        _write(
            out / "vocab" / page.slug / "index.html",
            renderer.render_template("chapter.html.j2", page=page, current="vocab", **common),
        )
    for page in site.articles:
        _write(
            out / "grammar" / page.slug / "index.html",
            renderer.render_template("article.html.j2", page=page, current="grammar", **common),
        )

    shutil.copytree(root / "static", out / "static", dirs_exist_ok=True)
    (out / "search-index.json").write_text(
        json.dumps(_search_index(site), ensure_ascii=False), encoding="utf-8"
    )
    (out / ".nojekyll").write_text("", encoding="utf-8")

    return site
