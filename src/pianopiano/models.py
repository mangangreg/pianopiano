"""Data models.

Everything the site renders is one of these. They are deliberately dumb:
loading and validation happen elsewhere, so a model instance is always
already-valid content.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_SLUG_STRIP = re.compile(r"[^a-z0-9]+")


def slugify(text: str) -> str:
    """'Come ti chiami?' -> 'come-ti-chiami'."""
    return _SLUG_STRIP.sub("-", text.strip().lower()).strip("-")


@dataclass(frozen=True)
class Register:
    """A formality level, e.g. familiar / formal / neutral."""

    key: str
    label: str
    title: str
    style: str


@dataclass(frozen=True)
class VocabEntry:
    """One word or fixed expression in the target language."""

    target: str          # the Italian word, e.g. "buongiorno"
    source: str          # the English gloss, e.g. "good morning"
    section: str         # slug of the section it belongs to
    group: str = ""      # sub-grouping within the section, e.g. "hellos"
    literal: str = ""    # literal translation, when it differs usefully
    phonetic: str = ""   # informal respelling, e.g. "bwon-JOR-no"
    pos: str = ""        # part of speech, e.g. "interj." / "n.m."
    register: str = ""   # key into config [registers]
    notes: str = ""      # short usage note (inline markdown allowed)
    tags: tuple[str, ...] = ()

    @property
    def slug(self) -> str:
        return slugify(self.target)


@dataclass(frozen=True)
class Sentence:
    """A phrase that demonstrates one or more vocab entries."""

    target: str
    source: str
    literal: str = ""
    vocab: tuple[str, ...] = ()   # target-language headwords this illustrates
    section: str = ""
    notes: str = ""


@dataclass
class Heading:
    """An h2 in a chapter body, used to build the in-page TOC."""

    id: str
    text: str
    number: str


@dataclass
class Page:
    """A rendered chapter or article."""

    slug: str
    kind: str                    # "vocab" | "grammar"
    title: str                   # "Greetings"
    title_target: str = ""       # "I saluti"
    summary: str = ""
    objectives: list[str] = field(default_factory=list)
    number: int = 0              # chapter number, 1-based
    body_html: str = ""
    headings: list[Heading] = field(default_factory=list)
    entries: list[VocabEntry] = field(default_factory=list)
    source_path: str = ""

    @property
    def url(self) -> str:
        return f"/{self.kind}/{self.slug}/"

    @property
    def number_label(self) -> str:
        return f"{self.number:02d}"
