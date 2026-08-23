# pianopiano — notes for Claude

A static Italian-learning reference site. Flat files in, HTML out. Python 3.13
with uv; no JavaScript build step.

## Commands

```bash
uv sync                          # install
uv run pianopiano build          # build to dist/
uv run pianopiano serve --watch  # build, serve on :8000, rebuild on change
uv run pytest -q                 # tests
```

## Architecture

Content is authored as flat files and joined at build time:

| Kind | Lives in | Notes |
| --- | --- | --- |
| Vocab data | `data/vocab/<slug>.csv` | One CSV per chapter |
| Chapter prose | `content/vocab/<slug>.md` | Same slug as its CSV |
| Grammar articles | `content/grammar/<slug>.md` | No CSV behind them |
| Sentences | `data/sentences.csv` | Reference vocab headwords |

`src/pianopiano/` holds the pipeline: `loaders` reads flat files, `directives`
parses the `:::` blocks, `render` produces HTML, `validate` enforces content
rules, `build` orchestrates, `cli` is the entry point.

The rendering order for a page is: split frontmatter, lift `:::` directives out
into sentinel tokens, run markdown, splice rendered directive HTML back in,
then number the h2 headings and collect the in-page TOC.

Two non-obvious constraints, both learned the hard way:

- The directive sentinel must not use the `\x02`/`\x03` control characters.
  Python-Markdown reserves them for its own placeholders and will eat ours.
- `page.body_html` is `Markup`, not `str`. Jinja autoescape is on, and a plain
  string body renders as visible HTML source.

## Authoring

Vocab CSV columns: `italian,english,group,literal,phonetic,pos,register,notes,tags`.

- `group` ties a row to a `:::table <group>` directive in the matching markdown.
  A group in the CSV that no directive renders is a build warning.
- `phonetic` is an informal respelling with the stressed syllable capitalised
  (`bwon-JOR-no`), not IPA. Optional — the column disappears if no row uses it.
- `register` must be a key from `[registers]` in `config.toml` (`fam`, `form`,
  `neutral`) or blank. Anything else fails the build.
- `tags` is pipe-separated.
- `notes` accepts inline markdown; italicise Italian words with `*asterisks*`.

Markdown chapters use no `#` h1 — the template renders the title. Sections start
at `##` and are auto-numbered (1.1, 1.2…) by the build.

Directives, each `:::` at column 0:

```
:::table hellos              renders the vocab table for that group
:::sentences come stai       renders sentences referencing that headword

:::warn Watch out            container; closed by a bare ::: line
Buonanotte is only said on parting.
:::
```

Container kinds: `note`, `warn`, `pattern`, `aside`. Text after the kind is an
optional custom label.

## Conventions

- Everything language-specific belongs in `config.toml`, not in templates or
  code — the goal is that pointing this at another language is a config change.
- Content errors should fail the build with a filename in the message. Silent
  wrongness on a language reference is worse than a broken build.
- Keep the site static. Flashcard review state, when it lands, goes in the
  browser rather than on a server.
