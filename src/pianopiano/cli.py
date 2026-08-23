"""Command line entry point: `uv run pianopiano build|serve`."""

from __future__ import annotations

import argparse
import functools
import http.server
import socketserver
import sys
import time
from pathlib import Path

from .build import build
from .validate import ContentError


def _root(args) -> Path:
    return Path(args.root).resolve()


def _run_build(args) -> int:
    root = _root(args)
    out = Path(args.out) if args.out else root / "dist"
    try:
        site = build(root, out, base_url=args.base_url)
    except ContentError as error:
        print(f"content error: {error}", file=sys.stderr)
        return 1

    for warning in site.warnings:
        print(f"warning: {warning}", file=sys.stderr)

    words = sum(len(chapter.entries) for chapter in site.chapters)
    print(
        f"built {len(site.chapters)} chapter(s), {len(site.articles)} article(s), "
        f"{words} word(s), {len(site.sentences)} sentence(s) -> {out}"
    )
    return 0


def _sources(root: Path) -> list[Path]:
    globs = ("content/**/*.md", "data/**/*.csv", "templates/**/*", "static/**/*", "config.toml")
    return [p for pattern in globs for p in root.glob(pattern) if p.is_file()]


def _fingerprint(root: Path) -> float:
    return max((p.stat().st_mtime for p in _sources(root)), default=0.0)


def _run_serve(args) -> int:
    root = _root(args)
    out = Path(args.out) if args.out else root / "dist"
    if _run_build(args):
        return 1

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out))
    socketserver.TCPServer.allow_reuse_address = True

    with socketserver.TCPServer(("", args.port), handler) as httpd:
        print(f"serving {out} at http://localhost:{args.port}  (ctrl-c to stop)")
        stamp = _fingerprint(root)
        httpd.timeout = 0.5
        try:
            while True:
                httpd.handle_request()
                if args.watch and (current := _fingerprint(root)) != stamp:
                    stamp = current
                    print("change detected, rebuilding…")
                    _run_build(args)
        except KeyboardInterrupt:
            print("\nstopped")
    return 0


def main(argv: list[str] | None = None) -> int:
    # Shared options, accepted either before or after the subcommand so that
    # `pianopiano build --out dist` and `pianopiano --out dist build` both work.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", default=".", help="project root (default: cwd)")
    common.add_argument("--out", default=None, help="output directory (default: <root>/dist)")
    common.add_argument(
        "--base-url", default=None,
        help="override [site].base_url, e.g. /pianopiano for a project Pages site",
    )

    parser = argparse.ArgumentParser(prog="pianopiano", description=__doc__, parents=[common])
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("build", help="build the static site", parents=[common])

    serve = sub.add_parser("serve", help="build, then serve locally", parents=[common])
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--watch", action="store_true", help="rebuild when sources change")

    args = parser.parse_args(argv)
    if args.command == "build":
        return _run_build(args)
    return _run_serve(args)


if __name__ == "__main__":
    raise SystemExit(main())
