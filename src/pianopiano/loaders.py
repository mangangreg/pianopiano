"""Reading flat files off disk.

Vocab and sentences are CSV; chapters and articles are markdown with a YAML
frontmatter block. Nothing here knows about HTML.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import yaml

from .models import Sentence, VocabEntry

VOCAB_COLUMNS = (
    "italian", "english", "group", "literal", "phonetic", "pos", "register", "notes", "tags",
)
SENTENCE_COLUMNS = ("italian", "english", "literal", "vocab", "section", "notes")


def _split_list(value: str) -> tuple[str, ...]:
    """Split a `a | b | c` cell into a tuple, dropping blanks."""
    return tuple(part.strip() for part in (value or "").split("|") if part.strip())


def load_vocab(path: Path, section: str) -> list[VocabEntry]:
    """Load one vocab CSV. Unknown columns are ignored; missing ones default blank."""
    entries: list[VocabEntry] = []
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            target = (row.get("italian") or "").strip()
            if not target or target.startswith("#"):
                continue
            entries.append(
                VocabEntry(
                    target=target,
                    source=(row.get("english") or "").strip(),
                    section=section,
                    group=(row.get("group") or "").strip(),
                    literal=(row.get("literal") or "").strip(),
                    phonetic=(row.get("phonetic") or "").strip(),
                    pos=(row.get("pos") or "").strip(),
                    register=(row.get("register") or "").strip(),
                    notes=(row.get("notes") or "").strip(),
                    tags=_split_list(row.get("tags", "")),
                )
            )
    return entries


def load_sentences(path: Path) -> list[Sentence]:
    if not path.exists():
        return []
    sentences: list[Sentence] = []
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            target = (row.get("italian") or "").strip()
            if not target or target.startswith("#"):
                continue
            sentences.append(
                Sentence(
                    target=target,
                    source=(row.get("english") or "").strip(),
                    literal=(row.get("literal") or "").strip(),
                    vocab=_split_list(row.get("vocab", "")),
                    section=(row.get("section") or "").strip(),
                    notes=(row.get("notes") or "").strip(),
                )
            )
    return sentences


@dataclass
class MarkdownFile:
    """A markdown source file, split into its frontmatter and body."""

    path: Path
    meta: dict
    body: str

    @property
    def slug(self) -> str:
        return str(self.meta.get("slug") or self.path.stem)


def load_markdown(path: Path) -> MarkdownFile:
    """Parse `---\\nyaml\\n---\\nbody`. A file with no frontmatter is all body."""
    text = path.read_text(encoding="utf-8")
    meta: dict = {}
    body = text

    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            meta = yaml.safe_load(parts[1]) or {}
            body = parts[2].lstrip("\n")
            if not isinstance(meta, dict):
                raise ValueError(f"{path}: frontmatter must be a mapping")

    return MarkdownFile(path=path, meta=meta, body=body)


def ordered_markdown(directory: Path) -> list[MarkdownFile]:
    """Load every .md in a directory, ordered by frontmatter `order` then filename."""
    files = [load_markdown(p) for p in sorted(directory.glob("*.md"))]
    return sorted(files, key=lambda f: (f.meta.get("order", 9999), f.path.name))
