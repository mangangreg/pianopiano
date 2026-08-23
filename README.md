# 🎹🎹 pianopiano

A companion website for learning Italian.

Goals:

- Keep a mental map of language that I learn, as I go
- Reference page for everything learned so far (vocab in particular), broken into different sections
- Writeups of grammar rules
- SRS flashcards

## Running it

Needs [uv](https://docs.astral.sh/uv/). Python 3.13 is fetched automatically.

```bash
uv sync
uv run pianopiano serve --watch     # http://localhost:8000, rebuilds on save
uv run pianopiano build             # one-off build into dist/
uv run pytest -q                    # tests
```

## Adding vocabulary

A chapter is two files that share a slug: a CSV of words and a markdown file of
prose that pulls tables out of it.

**1. Add words** to `data/vocab/greetings.csv`:

```csv
italian,english,group,literal,phonetic,pos,register,notes,tags
ciao,hi / bye,hellos,,CHOW,interj.,fam.,"Informal for both *hello* and *goodbye*.",essential
```

- `group` decides which table on the page the word appears in.
- `phonetic` is an informal respelling with the stress in caps (`bwon-JOR-no`),
  not IPA. Leave it blank and the column disappears.
- `register` is `fam`, `form`, `neutral`, or blank.
- `notes` takes inline markdown — italicise Italian with `*asterisks*`.

**2. Write the prose** in `content/vocab/greetings.md`. No `#` heading; the
title comes from the frontmatter. Sections start at `##` and are numbered
automatically.

````markdown
---
title: Greetings
title_target: I saluti
summary: The everyday words for hello, goodbye, and asking how someone is.
order: 1
objectives:
  - Greet someone appropriately for the time of day
---

## Hellos

Italian greetings change with the time of day, not just with formality.

:::table hellos

:::warn Buonanotte is not a hello
*Buonanotte* is said only when parting for the night.
:::
````

Directives, each starting at column 0:

| Directive | Does |
| --- | --- |
| `:::table hellos` | Renders the vocab table for that group |
| `:::sentences come stai` | Renders example sentences for that headword |
| `:::note` / `:::warn` / `:::pattern` / `:::aside` | A boxed note, closed by a bare `:::` line |

**3. Add example sentences** to `data/sentences.csv`. The `vocab` column is a
pipe-separated list of headwords the sentence demonstrates, and each must match
an `italian` value in a vocab CSV — the build fails if one doesn't.

## Adding a grammar article

One markdown file in `content/grammar/`, same frontmatter, no CSV. Write tables
as ordinary markdown tables.

## How it fits together

```
data/vocab/*.csv  ─┐
content/vocab/*.md ─┼─→ build ─→ dist/  ─→ GitHub Pages
data/sentences.csv ─┘
```

`src/pianopiano/` is the generator; `templates/` and `static/` are the site's
skin; `config.toml` holds everything language-specific, so pointing this at a
language other than Italian is meant to be a config change rather than a code
change.

The build validates as it goes: unknown register values, duplicate headwords,
sentences referencing words that don't exist, and vocab groups that no table
renders. Content mistakes fail the build rather than producing a quietly wrong
reference page.
