# Shared help data: format 1

One data source for the help section of SimpleGo Pegasus Check on the laptop, on Android and (later) on the SimpleGo Phone. The texts exist once, here. No platform keeps a copy: the laptop engine reads this folder, the Android app packages it as assets straight from here (`assets.srcDir("../../shared")`), the Phone firmware build embeds it from here. A test fails when `index.json` is out of date, so a reader can trust it.

## Files

| File | What it is |
|---|---|
| `<topic>.<lang>.md` | one text, `lang` is `en` or `de`; ten topics |
| `index.json` | the manifest: topics in order, per language file path, SHA-256, title, short title, summary, date, sources, word count; the list of sources. **Generated** by `python tools/build_help_index.py` from the texts and `docs/SOURCES.md` |
| `FORMAT.md` | this file |
| `../ui/mobile.<lang>.json`, `../ui/common.<lang>.json` | the UI texts of the mobile screens and the quick check (flat key to text), and the strings shared with the laptop |
| `../ui/wording-rules.json` | the words no result text may contain |

The topics, in order: `what-is-mercenary-spyware`, `zero-click`, `who-is-targeted`, `warning-signs`, `protect-yourself`, `what-the-check-does`, `what-it-can-and-cannot-find`, `after-a-suspicious-finding`, `glossary` (kind `glossary`), `faq` (kind `faq`). All other topics have kind `article`.

## `index.json`

```json
{
  "format": 1,
  "updated": "2026-12-20",            // the newest date of any text: the App shows it
  "languages": ["en", "de"],
  "topics": [
    { "id": "warning-signs", "order": 3, "kind": "article",
      "files": { "en": { "path": "warning-signs.en.md", "sha256": "...", "title": "...", "short": "...",
                         "summary": "...", "updated": "2026-12-19", "sources": ["S05", "S09"], "words": 412 },
                 "de": { ... } } }
  ],
  "sources": [ { "id": "S05", "title": "...", "url": "https://...", "publisher": "...", "date": "2025-06-12",
                 "status": "fetched" | "excerpt only", "used_for": "..." } ]
}
```

Rules for readers:

1. Read `index.json` first. Refuse `format` values you do not know.
2. Before showing a text, compute its SHA-256 and compare it with the index. A mismatch means the data is damaged or half updated: do not show it.
3. Show the date (`updated`) of the text, and the newest date (`updated` at the top) on the help home.
4. Show the sources of a text as a list of the ids with their titles from `sources`. A source with status "excerpt only" is one that could not be opened when the text was written; it is shown as such.

## A text file

```
---
id: warning-signs
title: Possible warning signs, and why most infections show none
short: Warning signs
summary: What can and cannot tell you something is wrong with a phone.
updated: 2026-12-19
sources: S05, S09, S16
---
Body.
```

The header is `key: value` lines between two `---` lines. The same keys are in `index.json`.

### The body: a small markdown subset

| Element | Syntax |
|---|---|
| paragraph | text lines, separated by an empty line |
| heading | a line starting with `## ` |
| bullet list | lines starting with `- ` |
| numbered list | lines starting with `1. ` |
| bold | `**text**` |
| table | `\| a \| b \|` rows with a `\|---\|---\|` separator row (only in `protect-yourself`) |

Nothing else: no links, no images, no HTML, no nesting. In `glossary` and `faq` every `## ` heading starts an entry (term or question) and the text up to the next heading is its answer.

A reader that cannot draw tables (for example the Phone) shows each table row as a bullet: "first cell. second cell. third cell."

## Languages and tone

English and German have the same topics, the same sources, the same dates. German addresses the reader with "Sie". Every statement about whether spyware survives a restart names its source and date in the line itself (a test checks this in both languages and in the Android tests).

## Sizes (2026-12-20)

About 58 KB of text for both languages together, 24 KB for the index. The largest single text is about 4 KB.

## The SimpleGo Phone as a reader

See `docs/MOBILE.md`, section "SimpleGo Phone". Nothing is built on the Phone yet.
