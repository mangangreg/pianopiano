"""Content checks that run on every build.

The point of a flat-file site is that content is easy to edit by hand, which
means it is also easy to break by hand. These checks turn a silently wrong
page into a build failure with a filename on it.
"""

from __future__ import annotations

from collections import Counter

from .config import Config
from .models import Page, Sentence


class ContentError(Exception):
    """Raised when content is malformed. Message names the offending file."""


def check_pages(pages: list[Page], config: Config) -> list[str]:
    """Return a list of warnings; raise ContentError on anything fatal."""
    warnings: list[str] = []

    for page in pages:
        seen = Counter(entry.target for entry in page.entries)
        duplicates = [word for word, count in seen.items() if count > 1]
        if duplicates:
            raise ContentError(
                f"{page.source_path}: duplicate headword(s): {', '.join(sorted(duplicates))}"
            )

        for entry in page.entries:
            if entry.register and not config.register(entry.register):
                allowed = ", ".join(sorted(config.registers))
                raise ContentError(
                    f"{page.source_path}: unknown register {entry.register!r} on "
                    f"{entry.target!r} (allowed: {allowed})"
                )
            if not entry.source:
                warnings.append(f"{page.source_path}: {entry.target!r} has no English gloss")

        ungrouped = [entry.target for entry in page.entries if not entry.group]
        if ungrouped:
            warnings.append(
                f"{page.source_path}: {len(ungrouped)} entr(y/ies) with no group, "
                f"so they render nowhere: {', '.join(ungrouped[:5])}"
            )

    return warnings


def check_orphan_groups(page: Page, used_groups: set[str]) -> list[str]:
    """Vocab rows whose group is never pulled in by a :::table directive."""
    defined = {entry.group for entry in page.entries if entry.group}
    orphans = defined - used_groups
    if not orphans:
        return []
    return [
        f"{page.source_path}: group(s) {', '.join(sorted(orphans))} are in the CSV "
        f"but no :::table directive renders them"
    ]


def check_sentences(sentences: list[Sentence], headwords: set[str]) -> list[str]:
    warnings: list[str] = []
    for sentence in sentences:
        for word in sentence.vocab:
            if word not in headwords:
                warnings.append(
                    f"sentences.csv: {sentence.target!r} references unknown vocab {word!r}"
                )
    return warnings
