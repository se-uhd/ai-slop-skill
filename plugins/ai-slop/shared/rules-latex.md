# Writing rules: LaTeX rule set

This rule set adds mechanics for LaTeX source on top of `rules-general.md` and
`rules-scientific.md`. Load all three when reviewing or editing a `.tex`
manuscript. The rules here cover markup that only exists in LaTeX, and several
of them are the LaTeX expression of a principle stated more generally in a lower
rule set. The rationale behind the rules that a reader might push back on is in
`rules-rationale.md`, which the skills do not load.

## Quotation marks

- **Write LaTeX quotation marks** (`L.quotes`). Double quotes: <code>``...''</code> (two backticks to open, two apostrophes to close). Single quotes: <code>`...'</code> (one backtick to open, one apostrophe to close). Straight quotes render as two closing quotes in typeset output.

## Dashes

- **Write em-dashes without spaces** (`L.unspaced-em-dashes`). Write `word---word` in LaTeX source, with no spaces around the `---`. The unspaced form is the American typographic convention (`G.american-english`). This rule governs spacing only, and `G.em-dashes` and `G.em-dash-glyphs` govern whether a dash belongs there. In a verbatim quote, keep the spacing of the source.

## Caption punctuation

- **End a run-in caption with a period** (`L.caption-punctuation`). Run-in paragraph captions should end with a period. These are `\paragraph{Title.}`, `\subparagraph{Title.}`, and the LaTeX-template pattern `\textbf{Title.}` used to lead a paragraph. The caption is a self-contained label, and the body that follows is a separate sentence on the captioned topic. Substitute a colon when the caption grammatically introduces what follows: a list (`itemize` / `enumerate` / a `(1) ... (2) ... (3) ...` numbered structure), a definition or paraphrase that completes the phrase of the caption, or a run of examples. AI text systematically defaults to `.` here. A document class can supply the period itself. In `acmart`, `\paragraph{Title}` renders as "Title." because the class appends a period unless the caption already ends in punctuation, so a caption without one is correct as written and is not a violation. A colon or a question mark still renders as written, so the colon rule applies unchanged. The class adds nothing to a `\textbf{}` caption. Display headings (`\section{}`, `\subsection{}`, `\subsubsection{}`) should not end with a punctuation mark.

## Cross-references

- **Use cross-reference macros** (`L.cross-reference-macros`). Use `\autoref{}` with capitalized autoref names, `\Cref{}`, or explicit references such as `Section~\ref{sec:...}`, never lowercase "section 3" or a hard-coded number (`S.capitalize-cross-references`). Point to content stated elsewhere with these macros instead of restating it (`S.no-restatement`).

## Citations

- **Prefer `\citeauthor{}` over spelled-out author names** (`L.citeauthor`). When referring to authors in running text, use `\citeauthor{key}` (and `\citeyear{key}` where a year is needed) rather than typing names directly. The macro keeps author names synchronized with the BibTeX entry and avoids misspelled or misordered names. Write `\citeauthor{smith2020}` instead of "Smith et al." The same applies to possessives (`\citeauthor{smith2020}'s framework`) and to full author names at first mention.
- **Leave a grounding comment on every new citation** (`L.grounding-comments`). The grounding comment contains the evidence for `S.ground-claims` in the source. Add a LaTeX comment leading with the `% GROUNDING` marker after the `\cite{}` with a direct quote supporting the claim. Two placements of the key are accepted and the tooling recognizes both: `% GROUNDING: "..."` (or `% GROUNDING: <key> -- "..."`), and `% GROUNDING <key>: "..."` with the key named before the colon. Prefer the per-key form for a sentence with several cited keys, since each key gets its own grounded quote on its own line. These comments leave an audit trail for co-authors. The quote must come from the retrieved source, never from memory. Where the source cannot be retrieved, write the TODO stub `% GROUNDING: TODO verify <key>` instead. A review must list every `\cite{}` still missing a grounding comment as a grounding to-do.

## Editorial comments

- **Keep metacommentary in comment macros** (`L.editorial-comments`). Under `G.no-metacommentary`, put author-voice asides and notes-to-self inside editorial comment macros (`\todo{}`, or author-note macros that the project defines) or `%` comments, where they do not render, rather than in body text.

## BibTeX

- **Verify every entry** (`L.verify-bibtex`). Verify each `.bib` entry as `S.verify-references` and `S.no-invented-fields` require before it goes into the file, and keep the capitalization of the original title. A review must run the automated reference verification, which flags unresolvable DOIs and mismatches of title, year, or venue. Its output is advisory. Confirm before acting, and never call a reference fabricated on the basis of a visual check.

## Self-check before presenting text (LaTeX)

Apply these in addition to the self-checks of the general and the scientific rule set:

1. **Caption punctuation** (`L.caption-punctuation`). Check the end of each `\paragraph{}`, `\subparagraph{}`, and run-in `\textbf{}` caption against what follows it, and of each display heading.
2. **LaTeX quotation marks** (`L.quotes`). Replace straight `"` and `'` with <code>``...''</code> and <code>`...'</code>.
3. **Cross-reference macros** (`L.cross-reference-macros`). Check that each cross-reference uses a macro and a capitalized name.
4. **Author names** (`L.citeauthor`). Replace spelled-out author names in running text with `\citeauthor{}`.
5. **Grounding comments** (`L.grounding-comments`). List each `\cite{}` without a complete grounding comment as a grounding to-do.
6. **Metacommentary placement** (`L.editorial-comments`). Move author-voice asides and notes-to-self out of body text.
7. **BibTeX verification (if applicable)** (`L.verify-bibtex`). Verify each entry, and run the reference verification of `/ai-slop:review-document`.
8. **Em-dash spacing** (`L.unspaced-em-dashes`). Replace a spaced ` --- ` with `word---word` outside verbatim quotes.
