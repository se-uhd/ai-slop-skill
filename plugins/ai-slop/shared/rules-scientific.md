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
- "a growing body of work" (cite the actual works), as in "A growing body of work studies flaky tests" -> "Two studies [12, 15] classify flaky tests by root cause"
- "recent studies suggest" (say who found what), as in "Recent studies suggest that flaky tests are common" -> "Smith et al. [8] found flaky tests in 40% of the projects that they studied"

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

The same distinction governs cited prior work. An action that a study performed (e.g., it *surveyed*, *found*, *measured*) should take past or present perfect, while a claim that its paper makes (e.g., it *argues*, *proposes*, *defines*) can stay present. Do not mix the two within one attribution clause: "they *surveyed* ... and *found* ...", not "they *survey* ... and *found* ...".

Structured abstracts (e.g., EMSE with Context / Objective / Method / Results / Conclusions headings) should follow the same tense logic per subsection.

## Structure

- **No lists in prose** (`S.no-lists`). Use running text, not bullet points, in the paper body. Put structured data in tables and figures.
- **Avoid restatement across sections** (`S.no-restatement`). Do not restate method details in Results, repeat findings verbatim in Discussion, recap the same motivation in both Introduction and Related Work, or formally re-introduce the same supplementary package (e.g., replication material, appendix) across multiple sections. State each once and cross-reference it. References to specific contents of an already-introduced resource (e.g., "the full codebook is in Appendix B") are fine. The abstract is exempt. It compresses the whole paper, so its overlap with the body is expected (see **The body must stand independent of the abstract** (`S.body-independent`)).
- **The body must stand independent of the abstract** (`S.body-independent`). The abstract is read on its own, since indexers, search engines, and abstract-only listings use it without the paper and a reader of the body may skip it, so no section of the body may rely on it. Anything that the abstract introduces (an acronym, abbreviation, coined or defined term, or piece of notation) is local to the abstract and counts as not yet introduced in the body. Introduce it again at its first occurrence in the body, whatever section that is, expanding the acronym, defining the term, or declaring the notation as though the abstract were not there. The body must read completely with the abstract deleted. Do not flag a definition, acronym expansion, or term introduction in the body as a duplicate of one in the abstract.

## Citations

- **No vague citation clusters** (`S.citation-clusters`). Never write "several studies have shown [1,2,3,4,5]" or "prior work has found [X to Z]." If citing more than two works together, state what each contributes, as in "Several studies have shown that tests are flaky [1,2,3,4,5]." -> "Two surveys found flaky tests in most projects [1, 2], and three tool studies traced the failures to timing [3, 4, 5]." A citation that does not tell the reader why it is there adds nothing.
- **Cite specific works** (`S.cite-specific-works`). Replace "a growing body of work" with the actual works. Replace "recent studies suggest" with who found what. A quantity word has to match the citations that carry it: "several studies" in front of two references, or "widely reported" in front of one, inflates the evidence. Count the references and pick the word that fits, or name the works, as in "several studies [3, 4]" -> "two studies [3, 4]".
- **Ground every claim you attribute to a citation** (`S.ground-claims`). Verify that the cited work actually says what you claim. Read the whole paper when its full text is available, not just the abstract. The abstract compresses away the caveats, scope conditions, and negative results that decide whether a claim holds. Fall back to the relevant section only when the full text cannot be obtained.
- **Avoid citations in the abstract** (`S.no-abstract-citations`). ACM, EMSE, and many IEEE-journal author guidelines prohibit references in abstracts. The abstract is intended to stand alone without bibliographic dependencies. When a proposed rewrite would put a reference into the abstract, rephrase to drop it. The underlying claim can move to the introduction. Check the venue's author guidelines before adding any reference to an abstract. The safe default is to keep abstracts citation-free.

## Related work

- **Analyze, do not compliment** (`S.analyze-prior-work`). Say what prior work did, how it relates to this paper, and where gaps remain. No complimentary summaries ("X et al. present a comprehensive framework for test selection" -> "X et al. select tests by coverage, which misses tests that fail only under load").
- **State the gap you fill** (`S.state-the-gap`). Every related work discussion should make clear why the cited work leaves room for the current paper.

## References

- **Verify every reference** (`S.verify-references`). AI-generated references frequently contain wrong years, wrong venues, invented page numbers, or hallucinated DOIs. Check each one against a reliable source (DBLP, the publisher page via DOI, or the actual paper) before it goes into the manuscript. DBLP's curated record is the preferred source for CS/SE venues. Fall back to the publisher/DOI metadata when DBLP holds only a preprint of a paper that has since been published.
- **Do not invent fields** (`S.no-invented-fields`). If a bibliographic field (e.g., pages, volume) cannot be confirmed, omit it. A missing field is better than a wrong one.

## Numbers and statistics

Rules below follow APA 7th edition conventions where they align with SE practice. Where APA and IEEE/ACM conventions diverge, we follow IEEE/ACM.

### Writing numbers in text

- **Spell out numbers below ten in running text** (`S.spell-out-below-ten`). Exceptions: when paired with a unit (5 MB), in a series that includes numbers ten or above ("3, 7, and 15 participants"), in statistical results, as percentages (8%), and for ages, scores, and exact sums of money.
- **Never start a sentence with a numeral** (`S.no-initial-numeral`). Spell it out or restructure: "Twelve participants..." not "12 participants..."
- **Use numerals for numbers ten and above** (`S.numerals-from-ten`), for all measurements with units, for statistical values, for ages, for scores, and for exact sums of money.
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
- **Captions must be specific** (`S.specific-captions`). "Overview of our approach" says nothing. State what is shown: "Distribution of response times by participant group." Do not editorialize. Save interpretation for the text.
- **Refer to every figure and table in the text** (`S.refer-to-every-figure`). If a figure or table is not discussed in the body, it should not be in the paper.
- **Number figures and tables sequentially** (`S.sequential-numbering`). Do not skip numbers or reuse them.

## Threats to validity

- **Be specific to your study** (`S.specific-threats`). Name the specific bias, explain why it applies here, and describe the mitigation. Do not write generic threats that apply to any study of the same type.
- **No performative hedging** (`S.no-performative-hedging`). If a threat is real, explain the mitigation. If it is not real, leave it out.

## Self-check before presenting text (scientific)

Apply these in addition to the general-layer self-check:

1. **"Significant" audit** (`S.significant`). If any use of "significant / significantly / significance" is not reporting a statistical test, replace it.
2. **Citations** (`S.citation-clusters`, `S.cite-specific-works`, `S.no-abstract-citations`). Verify that any citation cluster with three or more references explains what each cited work contributes. Replace "a growing body of work" and "recent studies suggest" with the works and their findings, match each quantity word to the number of references that it introduces, and move any reference out of the abstract.
3. **Grounding** (`S.ground-claims`). Verify that each claim attributed to a citation is supported by the cited work, not just plausibly associated with it. Read the whole paper where its full text is available, not just the abstract.
4. **Related work** (`S.analyze-prior-work`, `S.state-the-gap`). Scan for complimentary language ("seminal," "pioneering," "impressive") that describes prior work without analyzing it. Rewrite to be analytical. Check that the discussion states why the cited work leaves room for this paper.
5. **Threats specificity (if applicable)** (`S.specific-threats`, `S.no-performative-hedging`). Verify that each threat names a specific risk to this study and describes a concrete mitigation. Remove generic threats and any threat that does not apply to this study.
6. **Tense and person** (`S.tense-by-section`, `S.paper-vs-study`, `S.we`). Check the tense of every clause with a citation or author name as its subject. An empirical action that a cited study performed should take past or present perfect, not present. Do not judge a section correct from its dominant tense alone. A present-tense clause about prior work can appear in a section that is otherwise correct. Fix unmotivated tense shifts within a paragraph. Check that the paper uses "we" throughout, or "I" throughout in a single-author paper, unless the venue prescribes another convention.
7. **Statistical formatting** (`S.exact-p-values`, `S.effect-sizes`, `S.leading-zeros`, `S.italic-symbols`, `S.sample-size-symbols`, `S.rounding`, `S.consistent-decimals`, `S.confidence-intervals`, `S.spell-out-statistics`, `S.no-table-repetition`). Verify exact *p*-values (not *p* < 0.05 unless *p* < 0.001), check that effect sizes accompany *p*-values, confirm leading zeros before all decimal values, and verify that statistical symbols are italicized where required. Check decimal places against the rounding defaults and for consistency within a table or result set, confidence intervals in the form "95% CI [lower, upper]", *N* for the total sample and *n* for a subgroup, statistical terms spelled out as nouns in running text, and text that repeats what a table shows.
8. **Figures and tables** (`S.specific-captions`, `S.capitalize-cross-references`, `S.refer-to-every-figure`, `S.sequential-numbering`). Rewrite vague captions ("Overview of our approach," "Experimental results") to state what the figure or table actually shows. Check that the text refers to every figure and table, that cross-references are capitalized ("Section 3", "Figure 2"), and that figures and tables are numbered without gaps or repeats.
9. **Structure** (`S.no-restatement`, `S.no-lists`). Scan for method details, findings, or formal introductions of supplementary resources stated in full in more than one section. Replace duplicated content with a cross-reference to the section where it is first stated. Convert a bulleted list in the body into running text, or into a table for structured data.
10. **Reference verification** (`S.verify-references`, `S.no-invented-fields`). Verify each reference against a reliable source (DBLP, the publisher page via DOI, or the actual paper). Confirm author names, title, year, and venue. Omit any field that cannot be confirmed.
11. **Abstract independence** (`S.body-independent`). Verify that the body re-introduces every term, acronym, abbreviation, definition, or notation first seen in the abstract, at its first body occurrence (any section). The body must read completely without the abstract. Do not flag these re-introductions as redundant.
12. **Numbers in text** (`S.spell-out-below-ten`, `S.no-initial-numeral`, `S.numerals-from-ten`, `S.thousands-separator`). Check each number in running text against the rules under **Writing numbers in text**, including their exceptions, and spell out or restructure a sentence that starts with a numeral.
13. **Research-coded phrases** (`S.research-coded-phrases`). Replace each phrase listed under **Research-coded phrases to avoid** with the plain statement that its example rewrite shows.
