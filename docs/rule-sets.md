# Rule sets

The writing rules ship as five rule sets. Which of the first three load depends on whether the input is LaTeX source (detected automatically by `scripts/detect_scope.py`) and whether you pass `--scientific`:

| Input | general | scientific | latex |
|---|:---:|:---:|:---:|
| LaTeX source (`.tex`) | yes | yes | yes |
| Anything else, no flag | yes | no | no |
| Anything else, `--scientific` | yes | yes | no |

`rules-general.md` applies to any prose (e.g., vocabulary, punctuation, structure, rhetorical patterns, tone), and it adapts the patterns of the AI trope catalog at [tropes.fyi](https://tropes.fyi) by Ossama Chaib in the words of this plugin. Every rule carries a stable rule ID (`G.semicolons`, `S.significant`, `L.grounding-comments`), which review reports, cross-references, and the self-checks contain with its name. The name of a rule states the rule, and the text after its rule ID adds the criteria, the thresholds, and the exceptions. The core that `/ai-slop:install-global-writing-rules` exports consists of these names. `rules-scientific.md` adds research article conventions (e.g., verb tense by section, citations, statistics, threats to validity). `rules-latex.md` adds LaTeX source mechanics (e.g., LaTeX quotes, `\citeauthor`, `% GROUNDING`, BibTeX). A LaTeX paper is always treated as a research article, so the scientific rule set loads automatically. For a non-LaTeX manuscript (Markdown or PDF), `--scientific` opts into it.

`rules-ste.md` is the optional STE rule set, and `--ste` adds it to any row of the table. It applies part of ASD-STE100 Simplified Technical English: short sentences with the subject and verb near the start, active voice, one topic per paragraph, one meaning per word, verbs instead of nominalizations, and no dropped articles. It changes the ASD-STE100 rules on sentence length and style. Sentence length varies around a target of 25 words, with a tolerance up to 35. Each unit (a reply, a headed section, or a text without headings) carries one stylistic device at most. Quotations and literal strings stay as written. Where the STE rule set and the general rule set set different limits for the same construction, the STE limit applies. The rule IDs of the STE rules start with `T.`.

When an STE rewrite of an existing sentence would lose meaning, precision, or force, the sentence stays as written, and a review lists it for author judgment. Four detectors in `plugins/ai-slop/scripts/` report the warnings that a count or a word pattern can find: `find_long_sentences.py` for sentences over 25 words, `find_consecutive_sentences_of_similar_length.py` for runs of sentences of similar length, `find_passive_verbs.py` for passive verbs, and `find_nominalizations.py` for a light verb followed by an action noun ("make a decision"). They read each table cell as a paragraph of its own, so the rows of a table are not compared with each other.

`rules-economist.md` is the optional Economist rule set, selected by `--economist`.
It distills the core advice in Lane Greene's *Writing with Style: The Economist
Guide* (2023): explain unfamiliar knowledge to intelligent readers, choose plain
and precise words, make actors and actions clear, connect the argument, remove
padding, use a civil tone, and put numbers in context. It also checks numerical
precision and comparability. The rule IDs of these rules start with `E.`, and the rule set includes a
self-check. The plugin does not contain the book, and the skills do not need it
at run time.

Economist mode keeps project and academic conventions, including the default
American spelling and required statistical detail. It does not set a
sentence-length limit, a numerical quota, or an automatic rounding rule. `--economist --ste` combines
both optional rule sets, retaining the stricter STE limits. An unresolved fact or
interpretation goes under author judgment instead of a speculative rewrite.

Examples:

```text
/ai-slop:review-document draft.md --economist
/ai-slop:review-document paper.pdf --scientific --economist
/ai-slop:review-diff main --economist
/ai-slop:review-repo --economist
/ai-slop:install-project-writing-rules --economist
/ai-slop:install-global-writing-rules --economist
```
