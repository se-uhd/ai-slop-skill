# Cross-cutting metrics of a review

Step 4 of `SKILL.md` runs the deterministic scans and then computes the metrics. The first section gives the command, the output format, and the test that turns a row into an issue for each scan. The second section gives the target of each metric.

## Deterministic scans

Each scan is one helper script that finds one pattern. Run it as `python3 "<skill-dir>/../../scripts/<scan>.py" <paper-file> [<input.tex> ...]` over the paper file(s), or, for a PDF, over the extracted text saved as a `.txt` file in a temporary directory. Each stdout line is one row, `<file>:<line>:<col>\t<kind>\t<context>`, and the stderr summary gives the count of each kind, as in `scanned 1 file(s); 15 row(s) [em-dash-glyph=15]`. A scan exits 0 once it read a file, with or without rows, and 2 on a usage error or when it could not read any file.

### Glyphs and dashes

- `find_em_dash_glyphs.py` lists each em-dash glyph (`em-dash-glyph`).
- `find_non_ascii_glyphs.py` lists each arrow, curly quote, ellipsis, and non-breaking space (`arrow`, `curly-quote`, `ellipsis`, `non-breaking-space`).
- `find_em_dashes.py` lists each en-dash glyph (`en-dash`) and each run of hyphens that stands for a dash (`hyphens-as-dash`).

Take the dash-density count in step 4 of `SKILL.md` from these rows, not from a visual estimate, adding the `em-dash-glyph` and `hyphens-as-dash` rows. Report every `em-dash-glyph`, `arrow`, `curly-quote`, `ellipsis`, and `non-breaking-space` row as a per-section issue with its ASCII replacement. For `en-dash`, keep the dashes in numeric or page ranges (`pp. 12–18`). For any glyph, skip the occurrences inside quoted source material or a code string. A glyph inside a code *comment* is still an issue, since the comment is prose. A `hyphens-as-dash` row is a warning for the per-mark judgment in **Reserve em-dashes for interruptions and appositives that need setting off** (`G.em-dashes`), not an automatic issue: `---` is the correct em-dash in LaTeX and `--` is a normal ASCII dash in Markdown, so report one only when the dash itself is the wrong mark. For `hyphens-as-dash`, `find_em_dashes.py` already skips command-line options, numeric ranges, table separators, fenced blocks, code spans, `%` comments in `.tex` (so the ` -- ` separator in the `% GROUNDING:` comments that the plugin writes never counts), and runs of four or more hyphens. The glyph rows skip none of these, so clear a glyph inside fenced code or a `% GROUNDING` quote by hand.

### Reference warnings

- `find_sentence_initial_pronouns.py` lists a sentence-initial *This*, *These*, *That*, or *It* followed directly by a verb (`sentence-initial-pronoun`).
- `find_quantifiers_used_as_pronouns.py` lists a sentence-initial *Both*, *Neither*, *Either*, *Each*, *None*, *All*, *Some*, *Most*, *Several*, *Many*, or *Few* followed directly by a verb, and *each*, *both*, *either*, or *neither* at the end of a clause, as in "write a comment for each." (`quantifier-used-as-pronoun`).
- `find_summarizing_nouns.py` lists *such* + noun (`summarizing-noun`).
- `find_stand_ins.py` lists *ones*, *the former / the latter*, *respectively*, *do so*, and *those of / that / which / with* (`stand-in`).
- `find_no_plus_noun_phrases.py` lists *no* + noun after a verb such as *has*, *needs*, *makes*, or *found*, after *there* and a form of *be*, or after *with* (`no-plus-noun-phrase`).

The rows are warnings, not issues. Apply the test of the rule of each scan: identify the referent for `sentence-initial-pronoun` and `summarizing-noun`, attach the noun for `quantifier-used-as-pronoun` unless an exception in `G.bare-quantifiers` applies, put the noun back for `stand-in`, and for `no-plus-noun-phrase`, negate the verb, move the quantifier to a subject that names the set, or make the property the subject of a clause, unless an exception in `G.no-plus-noun` applies. After a verb other than *be* and *have*, *no* before the absent thing itself is an issue too. Report the confirmed rows as per-section issues under that rule (or under author judgment when the referent cannot be determined, per step 3 of `SKILL.md`), and clear a dummy *it* that the scan did not filter. First-mention definites are not scanned. Check them in the per-section pass.

### Repeated sentences: `find_repeated_sentences.py`

The scan lists a sentence that repeats text from an earlier sentence of the same file (`repeated-sentence`), and the context gives the line of the earlier sentence (`line 25 | ...`). It lists a verbatim copy, a copy with a changed ending, and a short sentence pasted twice, and it leaves out a sentence that recurs word for word three or more times, such as a template label. The rows are warnings for **Refer back instead of repeating** (`G.refer-back`). Apply the test in the rule to each: keep a brief reminder that the argument needs, and report a verbatim or near-verbatim copy as an issue, located at the later sentence, with a pointer back to the first as the suggested change. Clear a row inside quoted source material or form text.

### Cross-reference warnings (LaTeX only)

Run these scans over the LaTeX root. Each follows `\input` / `\include` itself and resolves labels and references across all files of the paper.

- `find_unreferenced_figures_and_tables.py` lists a figure or table with no label, or with no label that a reference names, at its `\begin` line, with the labels and the start of the caption as context (`unreferenced-figure-or-table`).
- `find_lowercase_cross_references.py` lists a lowercase name such as *section* or *fig.* before a reference that does not print a name (`lowercase-cross-reference`).
- `find_hard_coded_cross_references.py` lists a name before `\autoref`, `\cref`, `\Cref`, or `\zcref`, which print the name themselves, so the output reads "Section Section 3" (`typed-name`), and a name followed by a typed number, or "Appendix A" (`typed-number`).

The rows are warnings. Report a confirmed `lowercase-cross-reference` row as a per-section issue under **Capitalize cross-references** (`S.capitalize-cross-references`) with the capitalized name as the suggested change, and a confirmed `typed-name` row as a per-section issue under **Use cross-reference macros** (`L.cross-reference-macros`) with the doubled name removed. Report a `typed-number` row as an issue under `L.cross-reference-macros` with a `\ref{}` to the label that the number stands for when that label is identifiable, list it under **Items requiring author judgment** otherwise, and clear it when it points to the section or table of another work. For a confirmed `unreferenced-figure-or-table` row under **Refer to every figure and table in the text** (`S.refer-to-every-figure`), look for a sentence that already discusses the content of the figure or table. If one does and the figure or table has a label, report a per-section issue that adds the reference to that sentence, as in "... (Table~\ref{tab:usage})". Otherwise list the figure or table under **Items requiring author judgment**, since only the author can write the sentence about it or decide to remove it. In the **Cross-references (LaTeX only)** block of the report, list each confirmed row by location, pointing to its issue or author-judgment item rather than repeating it. The scans skip `%` comments, `\iffalse` blocks, and verbatim and listing environments, so they list a figure or table that only commented-out text references.

### Sentence warnings (STE mode only)

The context of each row opens with the word count or the matched words.

- `find_long_sentences.py` lists a sentence of more than 25 words, with a quotation, code span, or URL counted as one word (`long-sentence`).
- `find_consecutive_sentences_of_similar_length.py` lists three or more consecutive sentences within 5 words of each other in length (`consecutive-sentences-of-similar-length`).
- `find_passive_verbs.py` lists a passive verb (`passive-verb`).
- `find_nominalizations.py` lists a light verb followed by an action noun (`nominalization`).

The rows are warnings. Apply the tests of the STE rules to each row: split a sentence of more than 35 words, apply the clause test of `T.short-sentences` to a sentence of 26 to 35 words, vary the length of consecutive sentences of similar length, keep a passive only when its actor is unknown, and keep a noun that names a thing rather than an action. Report the confirmed rows as per-section issues. In STE mode, take the sentence-length variance count in step 4 of `SKILL.md` from the `consecutive-sentences-of-similar-length` rows.

## Metrics

- Dash density, counting `em-dash-glyph` and `hyphens-as-dash` rows together (target: ≤ 2 to 3 per page-equivalent of ~350 words, matching the em-dash ceiling in the general rule set, with the count taken from `find_em_dash_glyphs.py` and `find_em_dashes.py`).
- Colon density in running prose (target: ≤ 2 per page-equivalent).
- Capitalization after a colon in running prose (flag a colon when the clause after it is a complete sentence beginning lowercase, except the first item of an enumerated series of independent clauses, which is a list under the capitalization rule and stays lowercase, and flag a colon when the text after it is a fragment or list beginning uppercase).
- Semicolon density in running prose (target: ≤ 1 to 2 per page-equivalent).
- Combined pause-punctuation signal (the combined em-dash + colon + semicolon count per page-equivalent, where a page near all three caps at once is over-punctuated).
- Restricted-word density per paragraph (flag paragraphs with more than 2 to 3 occurrences).
- Sentence-length variance (flag stretches of three or more consecutive sentences within 5 words of each other in length).
- Verb-tense compliance, checked per clause, not per section (only when the scientific rule set is in scope). Do not certify a section from its dominant tense. A present-tense prior-work clause can hide inside an otherwise-correct section. Inspect every sentence with an author name as its subject (`\citeauthor{...}`, "X et al.", "the authors"). An empirical action that the cited study performed should take past or present perfect (compare against the table in the scientific rule set).
- American-vs-British spelling (flag British variants).
- "Significant" audit (flag non-statistical uses).
- STE metrics (only in STE mode): sentences over 35 words, sentences of 26 to 35 words that fail the clause test, consecutive sentences of similar length, passives with a known actor, nominalizations, and units with more than one stylistic device (`T.one-device`).
