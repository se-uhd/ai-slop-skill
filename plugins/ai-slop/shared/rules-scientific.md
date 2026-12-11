# Writing rules: scientific layer

This layer adds conventions for empirical research articles on top of
`rules-general.md`. Load it together with the general layer when reviewing or
writing a paper. Add `rules-latex.md` on top when the source is LaTeX. The
rules here draw on APA style (7th ed.) and IEEE/ACM conventions for SE
publications. The rationale behind the rules that a reader might push back on
is in `rules-rationale.md`, which the skills do not load.

## Research-coded phrases to avoid

**Research-coded phrases** (`S.research-coded-phrases`). Tropes.fyi covers general AI vocabulary. The phrases below recur specifically in academic abstracts, introductions, and discussions. Do not use them.

- "aims to explore", as in "This study aims to explore how teams review generated code" -> "We study how teams review generated code"
- "sheds light on", as in "sheds light on review delays" -> "explains review delays"
- "provides valuable insights into" (state the actual finding), as in "provides valuable insights into review delays" -> "shows that reviews of generated code take twice as long"
- "this highlights the fact that", as in "This highlights the fact that most projects lack tests" -> "Most projects lack tests"
- "has emerged as", as in "Code review has emerged as a core practice" -> "Code review is a core practice"
- "extends far beyond", as in "The impact extends far beyond code quality" -> "The change also affects onboarding and release planning"
- "navigating the complexities of", as in "navigating the complexities of dependency management" -> "managing dependencies"
- "plays a crucial / pivotal / significant role", as in "Testing plays a crucial role in reliability" -> "Reliability depends on testing"
- "paving the way for", as in "paving the way for automated repair" -> "which enables automated repair"
- "keyed to" (use "specific to" or "for"), as in "a threshold keyed to each project" -> "a threshold specific to each project"
- "a growing body of work" and "recent studies suggest" (see `S.cite-specific-works`)

## The word "significant"

**Reserve "significant" for statistics** (`S.significant`). In empirical SE, "significant" has a precise statistical meaning. Using it as a generic intensifier ("a significant contribution," "significant improvements") creates ambiguity about whether a statistical test was performed. Reserve "significant / significantly / significance" for reporting statistical results (e.g., "statistically significant at *p* < 0.05"). For non-statistical emphasis, use large, substantial, considerable, or important, as in "a significant contribution" -> "an important contribution" and "significant improvements" -> "large improvements".

## Voice

- **Use "we" consistently** (`S.we`). Use first-person plural throughout. A single-author paper must use "I" throughout, or the venue's convention where it prescribes one. Do not mix the two.

## Verb tense by section

**Verb tense by section** (`S.tense-by-section`). Choose the verb tense by section. The table below follows APA conventions and standard practice in empirical SE:

| Section | Default tense | Example |
|---|---|---|
| Abstract / Context | Present | "Developers increasingly rely on AI code generators." |
| Abstract / Objective | Present | "We investigate how teams detect..." |
| Abstract / Method | Past | "We surveyed 450 developers and analyzed..." |
| Abstract / Results | Past | "Response rates differed across groups." |
| Abstract / Conclusions | Present | "These results indicate that current tools..." |
| Introduction (general facts) | Present | "Code review is a core practice in modern SE." |
| Introduction (specific prior work) | Past or present perfect | "Smith et al. found..." / "Researchers have examined..." |
| Method | Past | "We recruited participants through..." |
| Results | Past | "Participants rated the tool 4.2 out of 5 on average." |
| Discussion (interpreting results) | Present | "These results suggest that..." |
| Discussion (summarizing own results) | Past | "We observed a strong correlation..." |
| Conclusion / implications | Present | "Practitioners can use these findings to..." |
| Future work | Present or modal verbs | "Future studies should examine..." |

A shift from past to present within a paragraph is acceptable when moving from what was found to what it means. Make the shift deliberate, not accidental.

**Present tense for the paper, past tense for the study** (`S.paper-vs-study`). Statements about what the paper *is* or *does* (e.g., its contributions, definitions, scope, structure) should take present tense, because the paper exists in the reader's hands now. Statements about empirical actions performed during the study should take past tense. Both tenses can appear in one contributions list without inconsistency:

> (1) We **document** eight configuration mechanisms ... *(what the paper contains)*
> (2) We **analyzed** the adoption of these mechanisms in 2,853 repositories ... *(empirical action)*
> (3) We **analyzed** the adoption of \textsc{Context Files}, ... *(empirical action)*

Other present-tense verbs that describe the paper itself: *we define, we propose, we present, we introduce, we show, we argue, we contribute*. Other past-tense verbs that describe the study: *we surveyed, we measured, we coded, we interviewed, we observed*.

The same distinction governs cited prior work. An action that the authors performed in the study (e.g., they *surveyed*, *found*, *measured*) should take past or present perfect, while a claim that they make in the paper (e.g., they *argue*, *propose*, *define*) can stay present. Do not mix the two within one attribution clause: "they *surveyed* ... and *found* ...", not "they *survey* ... and *found* ...".

Structured abstracts (e.g., EMSE with Context / Objective / Method / Results / Conclusions headings) should follow the same tense logic per subsection.

## Structure

- **No lists in prose** (`S.no-lists`). Use running text, not bullet points, in the paper body. Put structured data in tables and figures.
- **Avoid restatement across sections** (`S.no-restatement`). Do not restate method details in Results, repeat findings verbatim in Discussion, recap the same motivation in both Introduction and Related Work, or formally re-introduce the same supplementary package (e.g., replication material, appendix) across multiple sections. State each once and cross-reference it. References to specific contents of an already-introduced resource (e.g., "the full codebook is in Appendix B") are fine. The abstract is exempt. It compresses the whole paper, so its overlap with the body is expected (see **The body must stand independent of the abstract** (`S.body-independent`)).
- **The body must stand independent of the abstract** (`S.body-independent`). The abstract is read on its own, since indexers, search engines, and abstract-only listings use it without the paper and a reader of the body may skip it, so no section of the body may rely on it. Anything that the abstract introduces (an acronym, abbreviation, coined or defined term, or piece of notation) is local to the abstract and counts as not yet introduced in the body. Introduce it again at its first occurrence in the body, whatever section that is, expanding the acronym, defining the term, or declaring the notation as though the abstract were not there. The body must read completely with the abstract deleted. Do not flag a definition, acronym expansion, or term introduction in the body as a duplicate of one in the abstract.

## Citations

- **No vague citation clusters** (`S.citation-clusters`). Never write "several studies have shown [1,2,3,4,5]" or "prior work has found [X to Z]." If citing more than two works together, state what each contributes, as in "Several studies have shown that tests are flaky [1,2,3,4,5]." -> "Two surveys found flaky tests in most projects [1, 2], and three tool studies traced the failures to timing [3, 4, 5]." A citation adds nothing when the reader cannot tell why it is there.
- **Cite specific works** (`S.cite-specific-works`). Name the works and what each found instead of "a growing body of work" or "recent studies suggest", as in "Recent studies suggest that flaky tests are common" -> "Smith et al. [8] found flaky tests in 40% of the projects that they studied". A quantity word has to match the citations that carry it: "several studies" in front of two references, or "widely reported" in front of one, inflates the evidence. Count the references and pick the word that fits, or name the works, as in "several studies [3, 4]" -> "two studies [3, 4]".
- **Do not use a citation as a noun** (`S.no-citation-nouns`). A citation marker points to an entry of the reference list and is not a name, so it must not be the subject or the object of a verb or the object of a preposition ("[8] found flaky tests in 40% of the projects" -> "Smith et al. [8] found flaky tests in 40% of the projects", "as shown in [8]" -> "as Smith et al. [8] showed"). Attach the marker to the names of the authors, to the title, or to a noun that describes the work ("the tool demo paper [6]"). The same applies to a parenthetical author-year citation ("(Smith et al., 2020) found").
- **Ground every claim you attribute to a citation** (`S.ground-claims`). Verify that what you claim is actually in the cited work. Read the whole paper when its full text is available, not just the abstract. The abstract compresses away the caveats, scope conditions, and negative results that decide whether a claim holds. Fall back to the relevant section only when the full text cannot be obtained.
- **Avoid citations in the abstract** (`S.no-abstract-citations`). ACM, EMSE, and many IEEE-journal author guidelines prohibit references in abstracts. The abstract is intended to stand alone without bibliographic dependencies. When a proposed rewrite would put a reference into the abstract, rephrase to drop it. The underlying claim can move to the introduction.

## Related work

- **Analyze, do not compliment** (`S.analyze-prior-work`). Describe what prior work did, how it relates to this paper, and where gaps remain. No complimentary summaries ("X et al. present a comprehensive framework for test selection" -> "X et al. select tests by coverage, which misses tests that fail only under load").
- **State the gap you fill** (`S.state-the-gap`). Every related work discussion should make clear why the cited work leaves room for the current paper.

## References

- **Verify every reference** (`S.verify-references`). AI-generated references frequently contain wrong years, wrong venues, invented page numbers, or hallucinated DOIs. Before a reference goes into the manuscript, confirm the author names and their order, the exact title, the year, the venue, the volume, number, and pages, and the DOI. Use DBLP first, since its records for CS/SE venues are curated, then the publisher page that the DOI resolves to, also when DBLP holds only a preprint of a paper that has since been published, and Google Scholar or a web search only as a last resort, cross-checked against the paper.
- **Do not invent fields** (`S.no-invented-fields`). If a bibliographic field (e.g., pages, volume) cannot be confirmed, omit it. A missing field is better than a wrong one.

## Numbers and statistics

Rules below follow APA 7th edition conventions where they align with SE practice. Where APA and IEEE/ACM conventions diverge, we follow IEEE/ACM.

### Writing numbers in text

- **Spell out numbers below ten in running text** (`S.spell-out-below-ten`). Exceptions: when paired with a unit (5 MB), in a series that includes numbers ten or above ("3, 7, and 15 participants"), in statistical results, as percentages (8%), and for ages, scores, and exact sums of money.
- **Never start a sentence with a numeral** (`S.no-initial-numeral`). Spell it out or restructure: "Twelve participants..." not "12 participants..."
- **Use numerals for numbers ten and above** (`S.numerals-from-ten`).
- **Use commas in numbers above 999** (`S.thousands-separator`) (1,000 not 1000), except in page numbers, binary code, serial numbers, temperatures, acoustic frequencies, and degrees of freedom.

### Decimal places and rounding

- **Round to aid comprehension, not to pad precision** (`S.rounding`). Use two decimal places by default for most statistics (e.g., correlations, *t*, *F*, chi-square). Use one decimal place for means and standard deviations when that is sufficient to show meaningful differences. Rescale measurements if they would otherwise require more than two decimal places.
- **Use consistent decimal places** (`S.consistent-decimals`) within a table or result set. Do not mix one and three decimal places in the same column.

### Reporting statistical results

- **Report effect sizes alongside p-values** (`S.effect-sizes`). A *p*-value alone does not tell the reader whether a result matters practically. Include Cohen's *d*, *r*, eta-squared, or the appropriate effect size measure for your test.
- **Report exact p-values** (`S.exact-p-values`) to two or three decimal places (e.g., *p* = 0.034), not as inequalities (*p* < 0.05), unless *p* < 0.001.
- **Always include leading zeros** (`S.leading-zeros`) before decimal values (e.g., *p* = 0.034, *r* = 0.82, *d* = 0.45). SE papers follow IEEE/ACM conventions, not APA, on this point.
- **Confidence intervals** (`S.confidence-intervals`). Report as "95% CI [lower, upper]" using square brackets.
- **Use *N* for total sample size, *n* for subgroup sizes** (`S.sample-size-symbols`). Italicize both symbols.
- **Italicize statistical symbols** (`S.italic-symbols`) that are Latin letters: *M*, *SD*, *t*, *F*, *p*, *n*, *N*, *d*, *r*, *R²*, *df*. Do not italicize Greek letters (e.g., α, β, χ²) or abbreviations that are not variables (e.g., ANOVA, CI, OR).
- **Spell out statistical terms when used as nouns in running text** (`S.spell-out-statistics`). Write "the mean was 4.2" not "the *M* was 4.2." Use the symbol form inside parentheses: (*M* = 4.2, *SD* = 1.1).
- **Do not repeat in text what a table already shows** (`S.no-table-repetition`). Highlight key findings and refer the reader to the table for full results.

## Figures, tables, and cross-references

- **Capitalize cross-references** (`S.capitalize-cross-references`). Write "Section 3", "Figure 2", "Table 1", never lowercase.
- **Captions must be specific** (`S.specific-captions`). "Overview of our approach" is uninformative. State what is shown: "Distribution of response times by participant group." Do not editorialize. Save interpretation for the text.
- **Refer to every figure and table in the text** (`S.refer-to-every-figure`). If a figure or table is not discussed in the body, it should not be in the paper.
- **Number figures and tables sequentially** (`S.sequential-numbering`). Do not skip numbers or reuse them.

## Threats to validity

- **Be specific to your study** (`S.specific-threats`). Name the specific bias, explain why it applies here, and describe the mitigation. Do not write generic threats that apply to any study of the same type.
- **No performative hedging** (`S.no-performative-hedging`). If a threat is real, explain the mitigation. If it is not real, leave it out.

## Self-check before presenting text (scientific)

Apply these in addition to the general-layer self-check:

1. **"Significant" audit** (`S.significant`). Check each "significant", "significantly", and "significance" for a statistical test.
2. **Citations** (`S.citation-clusters`, `S.cite-specific-works`, `S.no-citation-nouns`, `S.no-abstract-citations`). Check each cluster of three or more references, each mention of unnamed prior work, each quantity word before references, each citation marker used as a noun, and each reference in the abstract.
3. **Grounding** (`S.ground-claims`). Verify each claim attributed to a citation against the cited work.
4. **Related work** (`S.analyze-prior-work`, `S.state-the-gap`). Scan for complimentary language about prior work ("seminal," "pioneering," "impressive"), and check that the gap that the paper fills is stated.
5. **Threats specificity (if applicable)** (`S.specific-threats`, `S.no-performative-hedging`). Check that each threat is a specific risk to this study and comes with its mitigation.
6. **Tense and person** (`S.tense-by-section`, `S.paper-vs-study`, `S.we`). Check the tense of each clause with an author name as its subject, since a section with the right dominant tense can still hold one in the wrong tense, and check the person of the authors.
7. **Statistical formatting** (`S.exact-p-values`, `S.effect-sizes`, `S.leading-zeros`, `S.italic-symbols`, `S.sample-size-symbols`, `S.rounding`, `S.consistent-decimals`, `S.confidence-intervals`, `S.spell-out-statistics`, `S.no-table-repetition`). Check the *p*-values, effect sizes, leading zeros, italic symbols, *N* and *n*, decimal places, confidence intervals, statistical terms used as nouns, and text that repeats a table.
8. **Figures and tables** (`S.specific-captions`, `S.capitalize-cross-references`, `S.refer-to-every-figure`, `S.sequential-numbering`). Check each caption, the capitalization of each cross-reference, a reference in the text to each figure and table, and their numbering.
9. **Structure** (`S.no-restatement`, `S.no-lists`). Scan for content stated in full in more than one section, and for bulleted lists in the body.
10. **Reference verification** (`S.verify-references`, `S.no-invented-fields`). Verify each reference, and omit each field that cannot be confirmed.
11. **Abstract independence** (`S.body-independent`). Check that the body introduces again each term, acronym, definition, or notation first seen in the abstract.
12. **Numbers in text** (`S.spell-out-below-ten`, `S.no-initial-numeral`, `S.numerals-from-ten`, `S.thousands-separator`). Check each number in running text and each sentence that starts with a numeral.
13. **Research-coded phrases** (`S.research-coded-phrases`). Replace each phrase listed under **Research-coded phrases to avoid**.
