"""Turning content into HTML.

The pipeline for one page:

    frontmatter/body split   (loaders)
    -> lift out ::: directives   (directives)
    -> markdown -> HTML
    -> splice rendered directive HTML back in
    -> number the h2s and collect the in-page TOC
"""

from __future__ import annotations

import re
from pathlib import Path

import markdown
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

from . import directives as dx
from .config import Config
from .models import Heading, Page, Sentence, VocabEntry

MD_EXTENSIONS = ["tables", "attr_list", "toc", "sane_lists", "smarty"]

_H2 = re.compile(r'<h2 id="(?P<id>[^"]+)">(?P<text>.*?)</h2>', re.DOTALL)
_TAGS = re.compile(r"<[^>]+>")


class Renderer:
    def __init__(self, config: Config, template_dir: Path):
        self.config = config
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=True,
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self.env.globals.update(
            config=config,
            site=config.site,
            lang=config.language,
            labels=config.labels,
            nav=config.nav,
            url=config.url,
            register_of=config.register,
        )
        self.env.filters["md"] = self.inline_markdown
        self._md = markdown.Markdown(extensions=MD_EXTENSIONS)

    # -- markdown helpers -------------------------------------------------

    def inline_markdown(self, text: str) -> Markup:
        """Render a short string of markdown without the wrapping <p>."""
        if not text:
            return Markup("")
        self._md.reset()
        html = self._md.convert(text).strip()
        if html.startswith("<p>") and html.endswith("</p>") and html.count("<p>") == 1:
            html = html[3:-4]
        return Markup(html)

    def block_markdown(self, text: str) -> Markup:
        self._md.reset()
        return Markup(self._md.convert(text))

    # -- directives -------------------------------------------------------

    def render_directive(
        self,
        directive: dx.Directive,
        entries: list[VocabEntry],
        sentences: list[Sentence],
        page_slug: str,
    ) -> str:
        if directive.name == "table":
            group = directive.arg
            rows = [entry for entry in entries if entry.group == group]
            if not rows:
                raise ValueError(
                    f"{page_slug}: :::table {group!r} matched no vocab rows "
                    f"(line {directive.line})"
                )
            return self.env.get_template("partials/vocab_table.html.j2").render(
                entries=rows, group=group
            )

        if directive.name == "sentences":
            key = directive.arg
            rows = [
                sentence
                for sentence in sentences
                if key in sentence.vocab or sentence.section == key or not key
            ]
            if not rows:
                raise ValueError(
                    f"{page_slug}: :::sentences {key!r} matched nothing "
                    f"(line {directive.line})"
                )
            return self.env.get_template("partials/sentences.html.j2").render(
                sentences=rows
            )

        # container directives: note / warn / pattern / aside
        return self.env.get_template("partials/note.html.j2").render(
            kind=directive.name,
            label=directive.args or None,
            body=self.block_markdown(directive.body),
        )

    # -- pages ------------------------------------------------------------

    def render_body(
        self,
        body: str,
        entries: list[VocabEntry],
        sentences: list[Sentence],
        page: Page,
    ) -> tuple[Markup, list[Heading]]:
        parsed = dx.parse(body)
        rendered = [
            self.render_directive(directive, entries, sentences, page.slug)
            for directive in parsed.directives
        ]
        self._md.reset()
        html = self._md.convert(parsed.text)
        html = dx.splice(html, rendered)
        html, headings = self._number_headings(html, page.number)
        # Markup(): this is rendered HTML, not user text, so autoescape must
        # pass it through untouched when the template interpolates it.
        return Markup(html), headings

    @staticmethod
    def _number_headings(html: str, chapter: int) -> tuple[str, list[Heading]]:
        """Rewrite `<h2>Hellos</h2>` as `<h2><b>1.1</b> Hellos</h2>` and index it."""
        headings: list[Heading] = []

        def replace(match: re.Match[str]) -> str:
            number = f"{chapter}.{len(headings) + 1}"
            text = match.group("text")
            headings.append(
                Heading(id=match.group("id"), text=_TAGS.sub("", text).strip(), number=number)
            )
            return f'<h2 id="{match.group("id")}"><b>{number}</b> {text}</h2>'

        return _H2.sub(replace, html), headings

    def render_template(self, name: str, **context) -> str:
        return self.env.get_template(name).render(**context)
