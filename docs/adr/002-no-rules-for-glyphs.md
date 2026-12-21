# Should the writing rules forbid typographic glyphs, such as the em-dash glyph and curly quotes?

## Decision Metadata

### Status

Accepted

### Date

2026-12-21

### Involved

* Sebastian Baltes (decision)
* Claude Code (analysis and implementation)

## Context

Up to 2026-12_rev17, the general rule set had two rules for glyphs. **Type dashes in their ASCII form in source** (`G.em-dash-glyphs`) asked for `--` or `---` in place of `—`, and **Type arrows, quotes, and ellipses in ASCII** (`G.ascii-glyphs`) asked for `->`, straight quotes, and three periods. The rules assumed that a person does not type these glyphs, so a glyph in a source file marked generated text. The assumption does not hold:

* A person types the glyphs on a keyboard, such as `„` with ⌥⇧W and `“` with ⌥[ on the macOS layout ABC-QWERTZ.
* Word inserts curly quotes in place of straight quotes, and a person copies text from Word into Markdown.
* German text needs the quotation marks `„...“`.
* Markdown renders `--` as two hyphens, and an HTML entity such as `&mdash;` makes the source hard to read.
* pdflatex compiles `—`, `→`, `…`, and a non-breaking space. Only `„` needs `\usepackage[T1]{fontenc}`.

The runners blocked the commits of the user and the edits of an agent for such glyphs ([ADR-001](001-hooks-that-remind-of-the-writing-rules.md)).

## Considered Options

* Keep the rules for every format.
* Keep the rules only for LaTeX source.
* Remove the rules.

## Decision(s)

The third option, because a glyph does not mark AI slop when a person types it or a word processor inserts it, and the choice between a glyph and its ASCII form does not change what a reader understands.

* **Reserve em-dashes for interruptions and appositives that need setting off** (`G.em-dashes`) applies to every mark that stands for a dash: the glyph `—`, `--`, a spaced hyphen, and `---` in LaTeX. Rewriting `—` as `--` therefore does not fix a dash.
* `find_em_dashes.py` reports the em-dash glyph as the kind `em-dash`, so the dash density of a review counts the glyph and `--` together.
* `find_em_dash_glyphs.py` and `find_non_ascii_glyphs.py` are removed.

## Consequences

* The core of the general rule set has two fewer rules.
* A review no longer reports a glyph as a violation.
* The general rule set does not cover the trope catalog entry "Unicode decoration", and the baseline of the trope catalog records the reason.
* **Write LaTeX quotation marks** (`L.quotes`) still applies to LaTeX source, since straight quotes render as two closing quotes there.
