"""Site configuration loading.

All language-specific strings live in config.toml so that pointing this
framework at another language is a config change, not a code change.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from .models import Register


@dataclass(frozen=True)
class NavItem:
    slug: str
    title: str
    builder: str

    @property
    def url(self) -> str:
        return f"/{self.slug}/"


@dataclass(frozen=True)
class Config:
    site: dict
    language: dict
    labels: dict
    registers: dict[str, Register]
    nav: tuple[NavItem, ...]
    root: Path

    @property
    def base_url(self) -> str:
        return str(self.site.get("base_url", "")).rstrip("/")

    def url(self, path: str) -> str:
        """Prefix a site-absolute path with base_url (for project Pages sites)."""
        if not path.startswith("/"):
            path = "/" + path
        return f"{self.base_url}{path}"

    def register(self, key: str) -> Register | None:
        return self.registers.get(key)


def load_config(root: Path, base_url_override: str | None = None) -> Config:
    raw = tomllib.loads((root / "config.toml").read_text(encoding="utf-8"))

    registers = {
        key: Register(key=key, label=val["label"], title=val["title"], style=val["style"])
        for key, val in raw.get("registers", {}).items()
    }
    nav = tuple(
        NavItem(slug=item["slug"], title=item["title"], builder=item["builder"])
        for item in raw.get("nav", [])
    )
    site = dict(raw.get("site", {}))
    if base_url_override is not None:
        site["base_url"] = base_url_override

    return Config(
        site=site,
        language=dict(raw.get("language", {})),
        labels=dict(raw.get("labels", {})),
        registers=registers,
        nav=nav,
        root=root,
    )
