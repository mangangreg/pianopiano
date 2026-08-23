"""The `:::` block directives that let a markdown chapter pull in structured data.

Two kinds:

    :::table hellos                  self-closing — renders a vocab table
    :::sentences ciao                self-closing — renders example sentences

    :::note Watch out                container — body is markdown, closed by `:::`
    Buonanotte is only said on parting.
    :::

Directives are lifted out before the markdown converter runs and their rendered
HTML is spliced back in afterwards, so markdown never sees raw HTML and cannot
mangle it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

SELF_CLOSING = {"table", "sentences"}
CONTAINERS = {"note", "warn", "pattern", "aside"}
ALL_DIRECTIVES = SELF_CLOSING | CONTAINERS

_OPEN = re.compile(r"^:::(?P<name>[a-z]+)(?:\s+(?P<args>.*))?$")
_CLOSE = ":::"

# Sentinel that survives markdown conversion untouched.
#
# Deliberately plain alphanumerics: Python-Markdown reserves the STX/ETX
# control characters (\x02/\x03) for its own placeholders and will strip
# anything of ours that uses them. Markdown wraps this lone-line token in a
# <p>, which the regex below absorbs.
_TOKEN = "ppxdirectivex{index}xpp"
_TOKEN_RE = re.compile(r"(?:<p>\s*)?ppxdirectivex(\d+)xpp(?:\s*</p>)?")


@dataclass
class Directive:
    name: str
    args: str
    body: str = ""
    line: int = 0

    @property
    def arg(self) -> str:
        """The whole argument string.

        Kept as one value on purpose: group keys are single tokens, but a
        `:::sentences come stai` headword is not.
        """
        return self.args.strip()


@dataclass
class ParsedBody:
    text: str
    directives: list[Directive] = field(default_factory=list)


def parse(body: str) -> ParsedBody:
    """Replace directive blocks with sentinel tokens, returning both."""
    out: list[str] = []
    found: list[Directive] = []
    lines = body.split("\n")
    index = 0

    while index < len(lines):
        line = lines[index]
        match = _OPEN.match(line.strip())

        if not match or match.group("name") not in ALL_DIRECTIVES:
            out.append(line)
            index += 1
            continue

        name = match.group("name")
        args = (match.group("args") or "").strip()
        directive = Directive(name=name, args=args, line=index + 1)

        if name in CONTAINERS:
            index += 1
            collected: list[str] = []
            while index < len(lines) and lines[index].strip() != _CLOSE:
                collected.append(lines[index])
                index += 1
            if index >= len(lines):
                raise ValueError(
                    f"unclosed :::{name} directive opened on line {directive.line}"
                )
            directive.body = "\n".join(collected).strip("\n")
        index += 1

        out.append("")
        out.append(_TOKEN.format(index=len(found)))
        out.append("")
        found.append(directive)

    return ParsedBody(text="\n".join(out), directives=found)


def splice(html: str, rendered: list[str]) -> str:
    """Put rendered directive HTML back where the sentinels are."""

    def replace(match: re.Match[str]) -> str:
        return rendered[int(match.group(1))]

    return _TOKEN_RE.sub(replace, html)
