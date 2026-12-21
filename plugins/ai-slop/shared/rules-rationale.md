# Rationale for the writing rules

This file records the *why* behind the rules in the rule sets
(`rules-general.md`, `rules-scientific.md`, `rules-latex.md`, and the optional
`rules-economist.md` and `rules-ste.md`). It is documentation only. The
`ai-slop:review-document`, `ai-slop:review-diff`, `ai-slop:review-repo`,
`ai-slop:install-project-writing-rules`, and
`ai-slop:install-global-writing-rules` skills load the rule sets that their
scope calls for. `ai-slop:apply-review-report` and `ai-slop:ground-citations`
reference only the rule sets (the first applies a finished report, and the
second reads the grounding convention of the LaTeX rule set). The glossary
skills, such as `ai-slop:write-glossary`, read the general terminology rules
and the project glossary. None of them read this file. Keeping the
justification here lets the rule sets carry only the operative directive, example,
and exception for each rule, while the explanatory background that does not
change how a rule is applied is kept in one place that a maintainer can consult.

Not every rule has an entry. The mechanical rules carry their own short
justification in the rule set or need none. When a rule with an entry here
changes, update both: the directive in the relevant rule set and the
justification here. The sections below are grouped by topic. Each topic belongs to
the general rule set (any prose), the scientific rule set (research articles), the
LaTeX rule set (markup mechanics), the Economist rule set (core Economist style
advice, on request), or the STE rule set (Simplified Technical English, on
request), and several cross-cutting topics have a
principle in the general or the scientific rule set and its mechanics in the LaTeX rule set.

## Context before replacement

**Use the rules as diagnostics, and judge each passage before changing it** (`G.context-first`) protects the
argument from edits that satisfy a local wording test but weaken the passage.
A sentence can contain more than facts: a writer can use it to state a purpose, distinguish
competing claims, connect evidence to an inference, or establish the level of
abstraction for what follows. Preserving the facts alone does not preserve
those functions.

For example, "Our goal is to move loop engineering from a practitioner term to
an empirically grounded object of study, through three research questions"
is a statement of a research purpose. Replacing it with "We ask how loop engineering is
defined, where it is adopted, and how loop autonomy affects development"
removes that purpose and repeats the questions below it. The abstraction
in the original contributes meaning; it is not empty filler under `G.be-concrete`.
Likewise, "an ecosystem formed" can summarize publications and tools that
the next sentences identify, and "despite believing the opposite" can clearly
refer to a slowdown stated in the same sentence. Neither phrase requires expansion
just because a more explicit alternative exists.

The test still identifies real problems. If "its aspects" follows a discussion
of both the method and the practice, and the paragraph does not establish which
one is meant, the competing readings warrant a finding. If a generic summary
stands alone without its particulars, the missing referent matters.
A contrast that corrects a competing claim carries argumentative content; a
formulaic contrast with an alternative nobody raised may add only rhetoric.
The context determines the difference.

Counts help a reviewer decide where to look.
They do not establish that an individual passage is unclear or that its author
used an LLM. Concrete conventions, such as American spelling or required
citation syntax, remain requirements, but a review should report a correction
for a convention as a convention, not as a defect in meaning or reading flow.

The thresholds of the general rule set, such as two or three em-dashes per
page-equivalent of about 350 words or one-third passive sentences in a
paragraph, are conventions of the plugin and not values from a study. A
reviewer uses them in the same way as the counts above, to find the passages
to judge. The hooks do not apply these thresholds. Each limit that the hooks
or the Markdown checks of this repository enforce has a stated reason: the entry for `T.short-sentences` explains the 35-word limit
of the STE rule set, and `scripts/markdown_limits.toml` gives the `source` of
each Markdown limit.

## Sources

The rules draw on these bodies of evidence:

- Empirical studies of AI-to-human word-frequency ratios, which identify the
  vocabulary, transitions, and punctuation marks that large language models
  over-produce relative to human authors.
- A psycholinguistic study of LLM output across chat, agentic coding, and
  essays (Clark, Martin, and Mahowald, "Why is AI-generated language so hard
  to understand?", arXiv:2610.29162, 2026). Relative to paraphrases of the
  same content and to human corpora, frontier models over-use reduced object
  relatives, denominal verbs, inanimate subjects with animate verbs, long
  dependencies, chains of three or more nouns, and rare word pairs, and a
  training experiment shows that a length penalty alone produces the
  preference for the shorter member of a syntactic alternation. The entries
  below list it as a source where a rule targets one of these compressed forms.
- APA style (7th edition), for number formatting, statistical reporting, and
  verb tense by section.
- IEEE and ACM author conventions for software-engineering venues, which take
  precedence over APA wherever the two diverge (most visibly on leading zeros
  before decimals).
- ASD-STE100 Simplified Technical English, for the optional STE rule set. The
  rule set adapts its rules on sentences, voice, paragraphs, word meanings, and
  articles, and leaves out its dictionary of approved words.
- ISO 704, *Terminology work: Principles and methods* (editions 2009 and
  2022), for the form of definitions (`G.definition-form`) and the entries of
  `GLOSSARY.md` (`shared/glossary-format.md`).

The general rule set adapts the patterns of the AI trope catalog at tropes.fyi
by Ossama Chaib (e.g., negative parallelism, magic adverbs, the "serves as"
dodge), in the words of this plugin and with its exceptions. Up to 2026-12_rev9,
the skills fetched the trope catalog at runtime and a rule settled the conflicts
between the trope catalog and the rule sets. An adapted rule has one wording, one
rule ID, and the exceptions of the plugin, so a review report cites it like any
other rule. The skills do
not need the network for it, and text from a web page no longer enters the prompt
of a review. `scripts/check_trope_catalog.py` keeps the adaptation current.
Before each release, it compares the live trope catalog with a baseline of the
hash of each entry and the rule IDs of the rules that adapt it, and it reports each
new, changed, or removed entry for a decision. The baseline does not contain text
of the trope catalog.

## Language

- **Use American English consistently** (`G.american-english`). SE venues expect it. Co-authors and spell-checkers set to
  the wrong locale are the usual source of British spellings. The check
  targets spellings that others introduce rather than the author's own prose.
- **Treat "data" as singular** (`G.data-singular`). Both the singular and plural agreement are accepted in
  style guides. The project fixes one form so the manuscript reads consistently.
  The choice is conventional, not grammatical.

## Restricted words

The listed words (`G.restricted-words`) are legitimate in formal writing but appear far more often
in AI-generated text than in human prose, and the excess makes a paragraph read
as machine-written even when no single word is wrong. The table gives plainer
substitutes so that each remaining use is a deliberate choice.

"Significant" (`S.significant`) gets its own rule in the scientific rule set because in empirical work it carries a precise
statistical meaning. Used as a generic intensifier it creates ambiguity about
whether a statistical test was actually run, so it is reserved for reporting
statistical results.

"Navigate" is restricted only in its metaphorical sense (e.g., navigating complexity, challenges, or a landscape), because that sense reads as AI prose. Its literal sense, moving through a UI, website, menu, or file tree, is precise and not flagged. "Worked example" is listed under **Replace stock phrases such as "worked example" and "famously"** (`G.phrases-to-avoid`) because the "worked" qualifier is usually empty padding that "example" already carries, with the lone exception of a fully solved problem presented step by step.

"Need not" and "need only" (`G.phrases-to-avoid`) are grammatical in formal English. The bare modal *need* declined sharply in written British English between 1961 and 1992 (Leech, "Modality on the move", 2003), which makes it a marked choice in current prose. "Need not" is two words shorter than "does not have to", so the length pressure of post-training described under `G.keep-that` favors it. A reader of "need not" also has to infer whether it means "is not required to" or "is not necessarily", and each plain form names one sense. The frame "X need not be a Y" can state the requirement as a category. "The folder need not be a complete copy of the server" leaves the reader to work out which property of a copy is meant, and "contain every file on the server" names it.

Several pressures converge on one connective (`G.consequence-connectives`). In general English corpora "so" outnumbers therefore, hence, and thus by a wide margin, and those three concentrate in academic, legal, and mathematical prose, a thin slice of the training text. Preference tuning adds to the base rate, because raters comparing two answers favor the one that reads as approachable and "therefore" reads as stiff. Post-training also narrows the variety of the choice, which means the top-ranked option is selected almost every time, where human writers use several for the same relation without deciding to. "So" is also the loosest in meaning, covering strict entailment, loose consequence, and a plain change of topic, where "therefore" asserts that the conclusion follows and can be shown wrong. Because "so" is rarely wrong in any one position, training leaves it with high probability in many. Sentence-initial "So," has a separate source, the spoken answer opener of the interview transcripts and question-and-answer text that instruction tuning is trained on.

Which word the concentration falls on follows the register that the prompt sets. A chat answer or a blog draft gets "so", and a prompt for a paper gets "therefore" and "thus", because the same preference for the locally most likely option operates inside whichever register the model has adopted. A rule that replaced every "so" would therefore replace one monotony with another in an academic draft. That is why the rule counts the family together and makes substitution the last fix. Deletion helps only when the relation remains clear without extra effort. A consequence marker can distinguish an inference from a chronological sequence, and removing it can make the argument harder to follow. Sentence-initial position alone does not make a connective empty.

The **Use plain, literal language** (`G.plain-language`) rules extend the same logic from single listed words to classes that the table cannot enumerate: invented compounds and verb-to-noun coinages, colorful or insider synonyms for plain words, and figurative language. A closed list cannot catch these because the offenders are unbounded, so the rules define a criterion (keep the word only for precision that the plain form loses) and carry a short seed list for recall. The seed list also catches words that a reviewer with the writer's habit would miss. Three of the seeds, "surface", "gate", and "shepherd", are nouns used as verbs, the denominal verbs that Clark, Martin, and Mahowald (2026) find over-used relative to paraphrases of the same content, where a model takes "calendar it" over "put it on the calendar" because the conversion saves words. The coinage rule covers the conversion in both directions for that reason. A literal match identifies a warning that the reviewer might otherwise miss. The reviewer must still explain its effect in context under `G.context-first`; familiar wording is not a defect by itself. "Shape" is on the seed list although it is an everyday word. In prose about documents and rules, the noun and the verb stand for a property that is not named in the text, such as a format, an order, or a wording, and the plain word names that property. Statistics and array code use "shape" in a defined sense, which the rule allows. "Cut" is on the seed list in the sense of creating or publishing, as in "cut a release", a common phrase in release engineering. Its first meaning is "remove", the sense of **Cut padding at the sentence level** (`G.sentence-padding`), so "cut a new reference" can mean that a reference was deleted.

"Gate" and "checkpoint" used vaguely for checks (`G.plain-words`) leave the reader to infer what must pass. A "green checkpoint" means only that some check passed at some point, and the reader cannot tell which build, test, or command ran. Naming the check or requirement makes the statement more informative. The examples illustrate this choice without prescribing a fixed replacement. Established technical senses, such as a *logic gate* or a model checkpoint that training resumes from, remain covered by the precision exception.

Personification (`G.no-figurative-language`) comes from the conversational register. Talk about software gives tools motives ("git wants a commit message", "the compiler is complaining"), and a model tuned for chat carries that register into formal prose. A motive is also shorter than a mechanism. "The sentence wants a comma" leaves out the rule that requires the comma, and "the model wants to agree" leaves out that the training objective rewards agreement. A reader can check a mechanism or a behavior and cannot check a motive, which is why the fix names one of the two. In a paper about language models the pattern is also a claim: "the model believes" or "the model refuses" asserts an internal state that the study did not measure. The rule is stated on the predicate because a list of subjects leaves out most instances. The same verbs attach to sentences, sections, figures, rules, and methods as to code and models. A verb that names a defined behavior (a socket listens, a model learns) stays, because every reader resolves it to the operation. The author metonymy of academic prose (the paper argues, Section 3 shows) does not stay, although readers resolve it to the authors. It is the same construction, an inanimate subject with a verb of speech or thought, and it hides who makes a claim. A review or a related-work section has to keep apart what the authors claim and what their evidence shows, and "the paper shows" merges the two. Clark, Martin, and Mahowald (2026) measure the construction directly, as an inanimate subject with a verb that takes an animate one, and find it above the human baseline for all nine frontier models and above the paraphrase baseline for almost all of them in all three settings. Their account is the same compression. "The asymmetry bites" stands in for "the asymmetry causes an issue", and the shorter form costs the reader a violated selectional restriction and the reanalysis that follows. Their examples run through bodily actions, memory, and commitment ("eating its own tail", "forgot its sibling", "the docstring promises"), which is why the rule lists those classes beside desire, belief, duty, speech, and thought. A figure or table that shows or lists what it displays stays, because displaying is what it does.

## Terminology consistency

A reader who sees "code review," "code inspection," and
"review process" cannot tell whether these name one concept or three. One term
per concept (`G.one-term`) removes the doubt. Where terms name distinct concepts,
define the difference and retain both (`G.distinct-synonyms`).

**Define a term by its broader concept and what sets it apart**
(`G.definition-form`) applies ISO 704, the standard on the principles of
terminology work. In ISO 704:2022 (3.3), this form is called the intensional
definition, which contains "the immediate superordinate concept and the
delimiting characteristic(s)", and according to the note of the clause, it is preferred to the other types of
definitions. ISO 704:2009 gives the reasons that the rule relies on. A
definition provides "the minimum amount of information" that distinguishes a
concept from related concepts (6.2), so an account of how the concept works is
an explanation and not a definition (6.4.5). The substitution principle (6.3.4)
gives a criterion that a reader can apply without knowledge of the field: a valid
definition "can replace a designation in discourse without loss of or change
in meaning". The same criterion exposes a circular definition (6.5.2), and the
standard does not allow a negative definition except for opposite concepts (6.5.4).
The glossary format (`shared/glossary-format.md`) applies these clauses to the
entries of `GLOSSARY.md` and follows the conventions of a terminological entry
there: the definition has no leading article (6.3.2), and supplementary
information goes into notes (6.4).

## Reference and clause boundaries

Both rule sections target an asymmetry between language models and readers. Models resolve a pronoun, a
summarizing noun, a definite article, a stand-in word, or a dropped *that*
against the whole context, where every possible antecedent and the intended
category are equally present. Readers have the written text and a window of one
or two sentences. Function words and head nouns are redundancy for the benefit
of readers, and generators tuned for fluency and concision strip redundancy.

- **Reference** (`G.anchor-pronouns`, `G.summarizing-nouns`, `G.definite-article`). Bare *This* joins a claim to the comment on it ("This
  highlights..."). The head noun requires an editorial choice that the bare
  form defers. *It* over the repeated noun follows general anti-repetition advice
  that the terminology rule does not allow. Models weigh an antecedent three
  sentences back as easily as a noun in the previous clause. The mismatched
  summarizing noun ("such tools" after a list of tasks)
  is the same mechanism one level up. The noun names the category that the writer
  had in mind, not the category that the text introduced. The first-mention
  *the* is the same mechanism applied to articles. *The* claims that the reader
  can already identify the referent, and generators treat as already known whatever is fixed in their own
  plan. Habits from the training data add to this tendency: "the" before any noun
  followed by a purpose phrase ("the tools needed to ...") and the high rate of
  "the" in academic prose generally. A definite that places the reader in a
  situation ("In the code review, you assess ...") makes the same claim about
  a scene, and the reader has to supply a situation that the text never
  introduced. Such a sentence can pass for a generic statement, which the rule
  exempts, so the rule covers it explicitly. In German, the article can be part of a
  contraction (*im*, *zum*, *beim*), which does not look like an article.
- **Keep stand-in references clear** (`G.stand-ins`). By the time the model reaches "among the ___" in "detect
  flaky tests among the generated ones", it has already committed to "detect
  flaky tests" and cannot go back to restructure the clause, so the only way
  left to avoid repeating *tests* is a stand-in at the current position. The
  advice not to repeat a word is enforced one token at a time, and "among the
  [adjective] ones" is itself a frequent chunk. Human editors rewrite the
  clause instead. The reader of the unedited version has to find the noun and
  work out the relation.
- **Attach the noun to a quantifier used as a pronoun** (`G.bare-quantifiers`). *Both*, *Neither*, and *Each* work as
  a determiner and as a pronoun, and the pronoun saves the noun that the previous
  sentence supplied. The anti-repetition pressure that selects *It* over the
  repeated noun selects the bare quantifier too, and the length pressure of
  post-training described under `G.keep-that` selects the shorter member of the
  alternation. The form is common where a model reports the results of checks
  that it ran ("Both are 1,128 bytes. Neither is a symbolic link."), one short
  sentence per result, each without its noun. The rule requires the noun by
  default, where `G.anchor-pronouns` requires it only when the referent is
  unclear, because the determiner is the ordinary form of a quantifier in edited
  prose and the noun costs one word. The same ellipsis after a preposition or
  in object position ("write a comment for each") is common in edited prose,
  and the reader resolves it at once when the quantifier has one possible referent.
  The rule requires the noun there only when a nearer noun could also be the
  referent, because the reader then has to rule out the nearer noun first.
  Agreement determines the possible referents. *Each* takes a plural set, and the
  German *jedem* fits a masculine and a neuter noun in the dative, so "zu
  jedem" after "drei Fehler in Listing 1" can point at the listing as well as
  at the defects.
- **Keep *that* in formal prose** (`G.keep-that`). Leaving out *that* is standard in conversation and fiction and
  rare in academic prose (Biber et al., *Longman Grammar of Spoken and Written
  English*). Its appearance in formal text is a conversational default imported
  by the model, reinforced by the copyediting advice to cut *that*. In "the results
  show the effect persists", the reader first takes "the effect" as the object
  of "show" and has to re-read once "persists" arrives.
  A third source is the length pressure of post-training. Clark, Martin, and
  Mahowald (2026) find that frontier models use fewer object relatives with
  *that* and more without than paraphrases of their own output, and that a
  length penalty during reinforcement learning makes a model drop the optional
  *that* almost categorically, including after adjectives and in purpose
  clauses that the training never showed. That transfer is why the rule covers
  the adjective complement and "so that" beside the relative and the reporting
  verb.
- **Rewrite *whose* clauses on things** (`G.whose-on-things`). *Whose* is the only relative pronoun that attaches
  a property of the head noun in one word. *With* needs a noun phrase for the
  property, a participle needs a verb that the head can take, and a conditional
  needs the sentence restructured from its start. Once the model has written
  "report only entries", the condition has to follow *entries*, and *whose* is
  the one form in that position that fits any property and any predicate, so
  it is selected for the same reason as a stand-in word above.
  Specifications, standards, and legal prose, all common in the training data,
  use it the same way. Usage guides have accepted *whose* for things since
  Fowler, and the Longman Grammar's corpus counts (Biber et al.) show it as rare
  in every register, academic prose included, so the rule is a criterion per instance and a
  density signal rather than a ban. Human editors plan the sentence whole and
  make the property the subject or use a verb.
- **Prefer an of-phrase to 's on things** (`G.possessive-on-things`). The 's genitive is two
  words shorter than the of-phrase and keeps the possessor, usually the noun
  already under discussion, in front of the new information, so a model tuned
  for concision and topic continuity selects it for every relation that a
  genitive can carry. Corpus studies of genitive variation (Rosenbach 2002;
  Hinrichs and Szmrecsanyi 2007) find that short, topical possessors favor 's
  and that press English extended it to inanimate possessors over the
  twentieth century, and press and web text dominate the training data.
  The length pressure of post-training points the same way. In the training
  experiment of Clark, Martin, and Mahowald (2026), a length penalty without
  KL regularization made a model prefer "the old house's roof" to "the roof
  of the old house", an alternation that the training items never contained.
  The habit shows as a displaced of-form rather than as a high density. Before the
  revision in 2026-10_rev5, the prose of this plugin used "report's" 14 times
  and "of the report" once. Usage guides allow 's on things, so the rule tests
  each instance for the relation that it compresses (a part, an attribute, or
  content) and keeps the form for a person, a named tool, a fixed phrase, and a
  topical possessor. Human editors write the of-phrase or a preposition when
  the relation is not ownership, which also removes the mild personification
  that gives a sentence a purpose or a section a claim of its own.

- **Restate *no* + noun phrase as a negated clause** (`G.no-plus-noun`). Once the
  model has written "systems that have", a negation can enter the clause only
  through the object, so *no* falls on the noun phrase and the predicate that the
  author meant ("is not publicly available") is compressed into an adjective in
  front of the noun. The entries for *whose* and the stand-in word above are about
  the same mechanism. The choice between the two forms of negation also depends
  on the verb. Corpus studies of the alternation find that *no*-negation ("I have
  no money") is favored after *be* and *have*, and *not*-negation ("I don't have
  any money") after lexical verbs (Tottie, *Negation in English Speech and
  Writing*, 1991; see the summary in Childs, "Integrating syntactic theory and
  variationist analysis", *Glossa*, 2017). A model that states a claim with
  *have* and a nominalization ("has an effect on") instead of a lexical verb
  ("affects") writes "has no effect on" where the plain form is "does not
  affect". Much of the excess of *no* is a consequence of the light verb. The
  length pressure of post-training described under `G.keep-that` explains the
  forms in which *no* is shorter than the clause, such as "systems that have no
  public code" against "systems for which the code is not publicly available".
  It does not explain the light-verb forms or *there is no*, since "has no effect
  on" is longer than "does not affect" and "there is no way to verify the quote"
  is longer than "the quote cannot be verified". "There is no", "has no", "with
  no", and "no such" are also frames that the model can continue with any noun.
  For the reader, "no public code" leaves open whether the code exists, and
  "there is no way to" leaves open who cannot. The trope catalog
  of tropes.fyi lists "a planning tool with no fixed unit" among its quotable
  one-liners, where the compression lets a claim read as a definition. Usage
  guides allow *no* + noun, and "there is no evidence that" is the standard form
  of a negative result, so the rule tests the noun phrase for a lifted adjective,
  a *such*, a nominalization, or a generic noun, and keeps *no* before the thing
  itself after *be* and *have*. After a lexical verb, writers favor
  *not*-negation, as the corpus studies above found, so the rule negates the
  verb there even when the noun names the thing itself: "the review found no issue" becomes "the review did
  not find an issue". On the object, *no* also comes last. "The messages break
  no rule" has a positive verb, and the reader learns at its last noun phrase
  that nothing broke. On the subject, *no* comes first, and the reader reads
  the claim as negative from its first word, so "no key appears twice" stays.
  Where the subject names the set, the quantifier can move to it: "none of the
  messages breaks a rule".
- **Be concrete** (`G.be-concrete`). The generic noun is the referential form of the pressure described under
  **Mark a consequence with a connective only where the reader needs it** (`G.consequence-connectives`). At the position where the noun is emitted,
  "thing" fits every continuation and the specific noun commits to one, and an option that cannot be
  wrong accumulates probability across many positions. Preference tuning sharpens it, because a rater
  can mark a specific noun wrong and cannot mark "aspect" wrong. Under the rule, the empty noun is a
  symptom. Where the generator reached past what it had, the specific noun was never available, and
  substituting one hides the gap instead of closing it, which is why an unfillable blank goes to
  author judgment. No density signal applies, because thing, element, item, and factor are ordinary
  technical vocabulary. A vague change verb leaves the same gap. "The requirements shifted"
  leaves open whether a requirement was added, removed, or revised. Replacing "shifted" with
  "changed" keeps that ambiguity. The operation or resulting behavior must be named in the revision,
  and a reviewer must flag an unknown operation for author judgment rather than invent it.
  A verb of saying leaves a gap of the same kind. "The authors do not say whether the tool is
  available" leaves open whether they do not state it, do not report it, or do not discuss it,
  and the specific verb names the act.
  Version history belongs where the reader needs a comparison, an upgrade instruction, or
  enough detail to reproduce or understand a change. Current-use instructions usually need
  the current behavior alone. A sentence about an actual relocation must contain its source and
  destination, while physical movement and established technical senses remain precise
  uses of the words.
- **Unstack noun chains** (`G.noun-stacks`). A chain of nouns is the shortest
  way to write a relation, because it drops every preposition, article, and
  verb that would name it, and models under a length pressure select it for
  the reason that they select the reduced relative and the 's genitive. Clark,
  Martin, and Mahowald (2026) count chains of three or more nouns and find most
  frontier models above the human baseline in chat and above paraphrases of
  their own output in chat and coding, with little change in essays. The
  reading studies that they cite show the cost. Readers have to resolve the
  bracketing, as in the headline "Squad Helps Dog Bite Victim", and read a
  novel compound more slowly than a familiar one. Technical registers stack
  nouns as terms ("software engineering research", "unit test generation"),
  and in a research article most chains of three are terms that the reader
  resolves at once, which is why the rule tests whether a chain is a term or
  a compression made for the occasion, and why a count is no signal under the rule. Human
  writers coin a chain rarely and define it when they do.

## Voice and verb tense

The tense table (`S.tense-by-section`, `S.paper-vs-study`) follows APA conventions and standard SE practice. The
paper-versus-study distinction (present tense for what the paper *is* and does,
past tense for empirical actions performed during the study) lets a
contributions list mix "we document" and "we analyzed" without inconsistency.
The paper exists at the time of reading, while the study happened in the past.
A single-author paper takes "I" (`S.we`) because "we" with one author
misstates who did the work, and a venue that wants "we" regardless states this in
its guidelines, which then take precedence.

**Mark a requirement with a modal verb or an imperative** (`G.mark-requirements`)
targets a normative generic. A generic sentence such as "Bishops move
diagonally" has the form of a generalization about a kind, but a rule makes it
true, not the cases that anyone observed. Carlson ("Truth conditions of
generic sentences: Two contrasting views", in *The Generic Book*, 1995) calls
this the rules-and-regulations reading of a generic. Requirements engineering
draws the same line with the mood of the verb. Zave and Jackson ("Four dark
corners of requirements engineering", ACM TOSEM 6(1), 1997) separate
statements in the indicative mood, about the environment as it is,
from statements in the optative mood, about what the system is
required to bring about. A requirement in the indicative mood hides which of
the two it is. When a comment in the code base has eight lines, the reader of
"The KDoc comment of a type has at most six lines" cannot tell whether the
comment or the sentence is wrong.

The present tense also hides the strength of a requirement. RFC 2119 defines
MUST, SHOULD, and MAY for specifications, and ISO and IEEE standards use
*shall*, *should*, and *may*. Readers act differently on a requirement, a
recommendation, and a permission, and the present tense does not show which
of them a sentence is. A norm with *normally* ("a paragraph normally
has more than two sentences") sets a default with exceptions,
which *should* expresses plainly.

German statutes use the present tense for obligations ("Das Gericht
entscheidet durch Beschluss"), so a reader could object that the form is an
established convention for norms. In a statute, every sentence is a norm, and
its readers know it. Style guides, contribution guides, and instruction
files for agents mix requirements with descriptions of tools and with
reasons, as the rule sets of this plugin do, and there the mood of the verb
is often the only mark of the difference. The present tense stays in a
description of the behavior of a system, in a definition, and in a convention
that the writer reports. A constitutive rule, which defines what counts as what
("a release is a commit with a tag"), is a definition and also stays in the
present tense. An imperative marks a requirement as well as *must* does, and
the rule sets use it for the writer or the reviewer who acts.

**Use the plural for a generalization from observation** (`G.generic-plural`)
targets the reverse case, an observation in the form of a rule. Lawler
(*Studies in English Generics*, 1973) noted that an indefinite singular
generic fits a property that defines the kind ("A madrigal is polyphonic")
and not an incidental one ("A madrigal is popular"), while the bare plural
takes both ("Madrigals are popular"). Cohen ("On the generic use of
indefinite singulars", *Journal of Semantics* 18(3), 2001) explains the
contrast. A bare plural generic can express a rule or an inductive
generalization from cases, and an indefinite singular generic can only
express a rule. A writer who reports what the developers in a study did and
writes "A developer reruns the build" therefore states the finding as a rule
about developers. The reader cannot tell the finding from a norm, which is
the confusion that `G.mark-requirements` addresses from the other side, and
the sentence does not have a place for the share of developers that the data
supports. A generic definite ("The developer reruns the build") does not have
the restriction to rules, but it hides the share in the same way, so the rule
does not accept it as the fix.

The same work explains the exceptions. A when-clause, an if-clause, or an
adverb such as *always* makes an indefinite singular generic acceptable with
an incidental property (Cohen 2001), so a condition on one instance keeps the
singular. A definition and the behavior that a system implements are rules,
and the singular states them accurately, as in the documentation of the
scripts of this plugin ("A warning does not change the exit code"). A plural requirement can be
read as one obligation of the whole group ("Reviewers must submit a report"),
and the singular puts the obligation on each member.

The maintainers do not know of a study that compares how often AI text and
human text use the singular generic. In the prose of this plugin, most
sentences with an indefinite singular subject were definitions, requirements,
and descriptions of what the scripts do, which the rule keeps. In observations
about language models, readers, human writers and editors, style guides, and
abstracts, the revision for this rule changed the subject to the plural in 13
sentences with an indefinite singular and in 3 with a generic definite. One
plausible cause is the register of instructions, specifications, and
documentation, in which the rule reading is correct and the singular is the
usual form, and models that write in that register carry the form into
descriptions. Another possible cause is the pronoun. The Chicago Manual of
Style lists the plural among its techniques for gender-neutral writing, and a
model that uses singular *they* without hesitation does not have this reason
to switch to the plural.

## Punctuation

Most punctuation rules exist because AI text uses
mid-sentence pause marks (em-dashes, colons, semicolons) far more than human
text, and restricting one mark merely displaces the load onto the others. The
primary criterion is per mark, asking whether each pause is the right choice, and the
per-page counts are a secondary signal of over-reliance, since a raw count
cannot tell a well-placed dash from a misplaced one.

- **Reserve em-dashes for interruptions and appositives that need setting off** (`G.em-dashes`). An em-dash (and the parenthesis that it is often swapped for) usually
  signals a sentence that carries too much. Splitting into two sentences is the
  fix. The exceptions (comma-bearing appositives, nested-parenthesis avoidance,
  quoted material) are cases where commas or parentheses would be ambiguous or
  nested, or where the dash belongs to a quotation, so they do not count as
  over-reliance.
- **Type dashes in their ASCII form in source** (`G.em-dash-glyphs`). Word processors autocorrect `--` into `—`.
  Code editors do not, so a literal `—` in Markdown, source, or `.tex` (where the
  em-dash is `---`) rarely comes from a human and usually marks pasted or
  generated text. The rule explicitly excludes swapping the glyph as a fix
  for the dash, because a reviewer could otherwise resolve the finding by rewriting
  `—` as `--` while the sentence keeps the same mid-sentence break. The trope catalog
  of tropes.fyi now lists `--` as the substitute that AI text uses, so the density signal
  counts the dash rather than the character.
- **Type arrows, quotes, and ellipses in ASCII** (`G.ascii-glyphs`). Curly
  quotes and the ellipsis character are typographically correct, and word
  processors insert them. In a source file that a renderer or a typesetter
  processes, the ASCII forms are the convention, the renderer can produce the
  typographic forms, and the glyphs mark text that was pasted or generated.
- **Use a colon only before a list, a definition, or a payoff** (`G.colons`). AI text defaults to colons for a generic mid-sentence pause and
  reflexively puts a colon before a list, which is why both are flagged
  even when each individual colon is defensible.
- **End a sentence that introduces a list with a colon** (`G.introducer-colon`). AI text systematically puts a period at the end of a
  clause that introduces a list or a continuation, for reasons that reinforce one another.
  Periods vastly outnumber colons after clause-final tokens in the training data.
  The visual break of a blank line or list markers makes a period look complete
  and takes the place of the colon. With a period, the writer states nothing
  about what follows, which RLHF tends to reward. The mechanical
  test in the introducer-punctuation rule resolves each case without relying on
  this background.
- **End a run-in caption with a period** (`L.caption-punctuation`). The run-in caption default (`.`, switching to `:` before
  a list or grammatical continuation) follows the same bias toward
  the period in the training data. The `acmart` exception was checked by
  compiling the class. `\paragraph{Title}` renders "Title.", `\paragraph{Title.}`
  renders a single period, and a caption ending in a colon or a question mark
  renders as written. A period added in the source at the request of a review therefore
  changes nothing on the page, and an earlier review of an `acmart` paper had to
  withdraw each violation that asked for this period by hand.
- **Capitalize a complete sentence after a colon** (`G.colon-capitalization`). Because AI text reliably lowercases the
  first word after a colon regardless of whether a full sentence follows, the
  project convention to capitalize after a colon followed by a complete sentence
  catches a frequent tic.
- **Default to a period instead of a semicolon** (`G.semicolons`). Like colons and em-dashes, semicolons become filler punctuation
  in AI text. Two sentences usually read more clearly.
- **Name the relation with a connective** (`G.connectives`). The pause-mark rules above define
  which marks to remove. This rule supplies the connective that those marks
  replace. AI text tends to mark a logical relation with a generic mid-sentence
  pause (a dash or colon) rather than the explicit connective, so `e.g.`/`such as` and
  `i.e.`/`that is`/`namely` are comparatively under-produced even though they are
  routine in academic prose. Recommending them where the mark introduces an example or
  a restatement therefore removes an over-used pause and restores
  a construction that AI text under-uses, and the under-use is itself a tell. The rule is deliberately
  dependent on meaning (illustrates vs. renames vs. sets up a payoff clause) so it does not
  become a mechanical swap of each dash for `e.g.` that merely shifts the load onto a new formula.
- **Let sentence length follow the argument** (`G.sentence-length`). Uniform length can make a passage
  monotonous, but length variation is useful only when it improves the reading.
  A longer sentence can express a relation that a sequence of short sentences
  leaves implicit. Inspect the rhythm in context rather than alternating lengths
  to satisfy a metric (`G.connected-prose`).
- **Leave noun-noun modifiers unhyphenated** (`G.compound-hyphens`). AI text over-hyphenates noun-noun stacks
  placed before another noun ("code-generation benchmarks"). The hyphen is needed
  only when dropping it invites a real misread, typically when one element
  is a participle that could re-attach as a verb.

## Structure

- **Build connected prose** (`G.connected-prose`). Local edits can preserve every fact
  while removing the explanation of how the facts relate. Replacing pause marks
  with periods and deleting transitions can produce a chain of short statements
  that forces readers to reconstruct the argument. Keeping a useful conjunction
  or carrying an established topic into the next sentence can make a passage
  easier to follow than shortening each sentence independently.

  For example, "Earlier studies examined Java projects. Then we added Python
  projects. The purpose was to test whether the findings hold in another
  language" becomes "Earlier studies examined Java projects. To test whether
  their findings hold in another language, we added Python projects." The
  revision connects the existing evidence to the stated purpose without adding
  a motivation that the original did not give. Merely substituting "next" for
  "then" would leave the purpose detached from the action.

  Across paragraphs, the same principle connects the question to the method and
  the evidence to the conclusion. The storyline of a research article comes from that
  development, with uncertainty and limitations intact. The genre determines the
  order. Procedures can still use chronological steps, and independent items can
  still form a list. The check concerns a missing connection that readers need,
  not the presence of a particular transition word.

  The rule targets drafts as well as edits. AI text often chains statements
  about one topic, each true and each on topic, without the relation that would
  make them an argument. Each sentence opens with a new subject, and an
  additive transition such as *additionally* stands where a relation would be.
  Fragments for emphasis (`G.no-fragments`) and filler transitions such as "It
  is worth noting" (`G.sentence-padding`) are visible forms of this habit, and
  the criteria of the rule expose the missing relation behind them. Gopen and Swan ("The Science of Scientific Writing",
  *American Scientist* 78(6), 1990) put the old information that links a
  sentence to the one before at its start and the new information at its end,
  which the repair in the rule adopts. The test of changing places follows from
  the same idea: the order of a developed paragraph carries meaning, and the
  order of a list does not.

  A script does not find the gap reliably. A prototype listed runs of four or
  more sentences without a connective or a reference among their first words.
  In the README, the docs, `AGENTS.md`, and this file, it listed 69 runs, most
  of them numbered steps or connected argument, and it missed a constructed
  example of the habit because one of its sentences had *that* among its first
  four words. The rule therefore relies on the criteria that a reader applies.
- **Formulaic openings and closings** (`G.no-formulaic-openings`, `G.no-formulaic-closings`). "In today's...", "In summary," and similar
  stock phrases appear often in AI text and do not add content. They are allowed
  only where they consolidate content.
- **List as many items as there are** (`G.no-rule-of-three`). AI text groups items in threes by habit. The rule
  forces the count to match the actual number of items.
- **Announce a count only when the reader tracks it** (`G.no-announced-counts`). Models open with the number of
  items that they are about to produce ("Three factors decide the design.",
  "for three reasons"), a signpost that reads as planning made visible rather than as
  content. The count is useful only where the reader checks items against
  it, which is why the rule keeps it for specifications, checklists, study
  designs, and contribution lists, and removes it from running prose. The
  back-reference test ("the third of these") is the mechanical form of that
  distinction, and the reviewer does not have to judge the writer's intent.
- **Set a list as a list, or open each paragraph with its own claim** (`G.no-prose-listicle`). Models that are told to stop
  emitting bullet lists produce a chain of paragraphs opened by ordinals ("The
  first wall is... The second wall is..."), so banning lists alone displaces
  the list into the paragraphs instead of removing it. Dropping the ordinals
  alone can leave the same disconnected claims. Where the material develops an
  argument, the revision must make clear how the claims relate. Ordinals remain
  useful for actual stages and numbered items within a paragraph.
- **Give independent claims their own sentences** (`G.no-list-cramming`). AI text maximizes information per
  sentence, flattening what should be several sentences into one colon- or
  dash-led chain of semicolon-joined clauses. The pile-up reads as machine prose
  and makes the reader hold several claims in one sentence. Splitting lets each
  claim carry its own citation cleanly, but the new sentences must retain the
  relations among the claims. Adding `First, ... Second, ...` by default would
  replace the crowded sentence with a mechanical sequence. Splitting also
  resolves an edge case of the rule on capitalization after a colon, where a
  colon introducing a series of independent clauses falls
  between the two halves of that rule (capitalize a sentence, lowercase a list).
  Once the clauses are separate sentences, the question does not arise.
- **Write paragraphs of more than two sentences in running prose** (`G.paragraph-length`). A sequence of one- or two-sentence
  paragraphs can separate a claim from the explanation, evidence, or qualification
  that develops it. Extending the rule to two-sentence paragraphs prevents a
  two-sentence pattern from becoming the default. Short paragraphs remain useful
  for a distinct structural purpose, such as a transition or an introduction to a
  figure. The paragraph break must serve that purpose. A topic
  sentence alone does not establish a reason to separate it from its development.
  Paragraphs should therefore develop a point fully, with short paragraphs as
  exceptions. Adding a filler sentence or splitting an existing sentence to meet
  a minimum would preserve the same fragmentation. The rule instead requires
  combining related material or developing a point with information already
  present, and leaves list items, captions, and complete short replies to their
  own formats.
- **Cut padding at the paragraph level** (`G.paragraph-padding`). The windup rule
  targets a sentence with an announcement of what its own paragraph then does. Read at
  section level, it would remove every orienting paragraph and leave a heading
  followed directly by a subheading, so the reader would reach the first
  subsection without learning the claim of the section or how its parts relate.
  The rule therefore exempts the section-opening paragraph when it
  contains the claim of the section ("The two analyses for RQ2 disagree. We
  explain why.") or carries what the headings do not. Generic-truth sentences,
  aphorisms, and evaluative sentences are handled like restricted words,
  hedges, and one-sentence paragraphs. In each case, density is a signal, and a
  single use is not banned. One such sentence can open a section or mark that
  a result matters. Several such sentences in one paragraph are filler.
- **Concision and continuity** (`G.sentence-padding`, `G.paragraph-padding`).
  A transition can connect an established claim to the next point without
  introducing a new fact. That function is substantive when readers need it to
  understand the progression. The subtractive test therefore includes continuity
  alongside meaning, emphasis, and precision. A shorter passage is worse when
  readers must supply connections that were explicit in the original.
- **Put the point before its evidence** (`G.point-first`). An inductive order,
  in which the evidence comes first, is legitimate where the reader has to
  follow a derivation, as in teaching or in a proof, and the rule keeps it where
  the genre requires it. The rule targets a summary of evidence that precedes a
  conclusion or a request that the reader could have read first, as in a
  message to a colleague.
- **Reformulate, do not delete** (`G.reformulate`). The concision and hedging rules license
  deletion, which a model can over-apply by resolving any flagged statement
  through removal. This rule limits deletion. Deletion is for content that adds
  nothing, while substantive claims, examples, and qualifications should be rewritten
  so the author's meaning survives the fix. Deleting a substantive statement is
  appropriate only on explicit author request.

## Rhetorical patterns

- **Contrast a claim only with a claim that someone holds** (`G.negative-parallelism`).
  Contrast is a legitimate way to correct a claim, so the rule keeps a contrast
  with a claim that the text names or that the readers hold. It targets a
  claim that the text introduces only to reject it. In the trope catalog at
  tropes.fyi, Ossama Chaib calls this pattern the most commonly identified tell
  of AI text.
- **Vary the openings of consecutive sentences** (`G.repeated-openings`).
  Anaphora is a device of classical rhetoric, and a speech can use it on
  purpose. In expository prose, three identical openings in a row usually hold
  items that a series or a list states in fewer words, so the rule keeps
  parallel openings only for items of one kind that the reader compares.
- **Use the plain word where a striking phrase would recur** (`G.no-callbacks`).
  Repetition gives a text cohesion, and `G.one-term` requires one term for one
  concept. The rule targets only a figurative or striking phrase that returns
  as a motif, which a reader notices as a device. A term or a plain word may
  recur as often as the text needs it.
- **Write headings in sentence case, as the name of a topic or a task** (`G.headings`). A heading that opens
  with *What*, *Where*, or *Why* ("Where the time goes") is a clause that
  withholds the name of the topic, and a reader who skims a table of contents
  looks for the topic. In procedural documentation, the reader looks for a task, so the rule
  keeps an imperative heading such as "Install the hooks". The Google developer documentation style guide and the
  Microsoft Writing Style Guide recommend sentence case for headings. Some
  venues prescribe title case, as the APA style does, so the rule defers to a
  venue or a project that prescribes a heading style.

## Citations

- **Grounding** (`S.ground-claims`, `L.grounding-comments`). AI-generated citations frequently misattribute claims, so each
  new citation must carry a `% GROUNDING` comment with a supporting quote. The audit
  trail lets co-authors verify without re-reading the source. The grounding check
  reads the whole cited paper when its full text is available, not just the
  abstract. Abstracts drop the caveats, scope conditions, and negative results
  on which the support for a claim depends, so a sentence that matches the
  abstract can still be wrong about what the study found.
- **Do not use a citation as a noun** (`S.no-citation-nouns`). A numeric marker carries no
  information until the reader looks it up, so "[8] found" sends the reader to the reference
  list to learn who found it, and the sentence uses the number as the name of the work. The
  names of the authors cost a few words and keep the sentence readable without the list.
- **Avoid citations in the abstract** (`S.no-abstract-citations`). Because many ACM, EMSE, and IEEE author
  guidelines require the abstract to stand alone, references should move to the
  introduction.
- **The body must stand independent of the abstract** (`S.body-independent`). The abstract is read
  independently by readers, indexers, and search engines, and a reader of the body may
  skip it, so no section of the body can depend on it. Anything that the abstract
  introduces, whether an acronym, term, definition, or notation, must be introduced
  again at its first occurrence in the body. The re-introduction is a requirement
  rather than a duplicate. For the same reason, the abstract is exempt from the
  cross-section restatement rule. (Acronyms are the common case.)

## Numbers, statistics, figures, threats, and BibTeX

These sections are largely mechanical applications of APA 7th edition and
IEEE/ACM house style. The justification is conformance to those guidelines rather
than an AI-specific tic. The exceptions are leading zeros before decimals, which
follow IEEE/ACM rather than APA, and BibTeX verification, which exists because
AI-generated entries frequently carry wrong years, venues, page numbers, or
hallucinated DOIs.

## Economist rule set

The optional `rules-economist.md` distills the introduction and first five
chapters of Lane Greene's *Writing with Style: The Economist Guide* (2023).
It focuses on editorial decisions rather than the alphabetical rulings and
house mechanics in the later chapters. The plugin does not contain the book, and
the skills do not need it at run time. The rules and examples are written for this plugin.

- **Preserve project and research conventions** (`E.precedence`). The book
  distinguishes useful writing principles from choices made for consistency
  within a publication. Selecting this rule set does not silently replace
  American spelling, the Oxford comma, or scientific reporting with Economist
  conventions. It also retains the general rule on *that* and project glossary
  terms, despite the book allowing some omissions and transparent synonyms.
  With STE selected too, the stricter STE limits remain in force.
- **Assume intelligence, explain unfamiliar knowledge** (`E.reader-knowledge`).
  The relevant distinction is between an intelligent reader and a specialist
  in the subject. Defining every everyday word is patronizing, but an
  unexplained acronym or institutional name can make an otherwise clear
  argument hard to follow. In a research paper, established terms and defined
  constructs should retain their meaning even when a lay paraphrase is also given.
- **Choose familiar words without blurring meaning** (`E.precise-words`).
  Plain language helps only when the substitute means the same thing. A
  measured association is not automatically an action, and a technical
  category is not interchangeable with one vivid example. The rule set therefore
  requires accurate equivalents instead of importing a list of preferred
  substitutions from the book.
- **Make actors and actions clear** (`E.actors-and-actions`). The book favors
  active voice but allows passives for focus, information order, and unknown
  or irrelevant actors. This agrees with `G.active-voice`. Economist mode alone
  does not apply the narrower STE exception or invent a missing actor. Each
  rewrite example keeps the actor identified in the source.
- **Make sentences easy to follow on first reading** (`E.sentence-flow`). The
  book prefers crisp syntax and varied pacing without a universal word cap.
  Nested clauses and long gaps between subject and verb matter more than a
  length count. A clear long sentence can remain, and a short one can need
  repair. STE sentence limits apply only when STE is also selected.
  Clark, Martin, and Mahowald (2026) find longer syntactic dependencies,
  standardized for sentence length, in the chat output of most frontier
  models than in human conversation, a smaller shift in coding, and none in
  essays, which is why the general rule set does not carry a rule on the gap
  and this rule set does.
- **Edit the argument before polishing sentences** (`E.structure-and-pace`).
  Editing begins with whether the document makes its intended case. A concise
  paragraph can still be in the wrong place or skip a step. Academic articles
  must keep their required structure and evidential detail. They do not need an
  anecdotal opening or a magazine narrative to meet this rule.
- **Remove words that do not add meaning** (`E.concision`). A word is
  removable only if the reader does not lose meaning or a needed connection. Negative phrasing
  sometimes expresses a weaker claim than its apparent positive equivalent.
  Shortening it must not strengthen the evidence. Clause markers and
  qualifications can be necessary even when omission is grammatical.
- **Persuade with evidence and a civil tone** (`E.reasoned-tone`). Directness
  means stating what the evidence supports. It permits neither inflated
  certainty nor false balance. Giving an objection fair weight and describing
  harm plainly can strengthen an argument without insults or euphemisms.
- **Use imagery to clarify a specific relation** (`E.imagery`). The book
  encourages original imagery and sometimes extended comparisons. The plugin
  keeps the narrower `G.no-figurative-language` limits, with STE narrowing them
  further when selected. The purpose is clear explanation, not compulsory
  wit, new metaphors, or imitation of a publication's voice.
- **Give numbers a basis for comparison** (`E.number-context`). Large figures
  and relative changes can mislead without units, baselines, periods, and
  comparable measures. These checks help general prose as well as research
  papers. When essential context is missing, follow `E.keep-original`, without
  an invented denominator or a guessed kind of average. The reviewer should not
  ask for context that is irrelevant to the claim.
- **Match numerical detail to its purpose** (`E.number-precision`). The advice of the book
  is to limit numerical density and to round for general readers. A
  fixed quota or automatic conversion to fractions would discard information
  needed in empirical papers, so the rule set uses purpose and required precision
  instead. It retains scientific reporting and distinguishes statistical
  significance, practical importance, and causation.
- **Keep the best version of the author's argument** (`E.keep-original`).
  In the editing chapter, editing means improving the document that the author
  intended, rather than substituting the editor's preferred document. This
  agrees with `G.context-first`. In a review, unresolved facts and interpretations
  belong under author judgment, where `/ai-slop:apply-review-report` cannot apply a speculative
  change. In other tasks, preserve the uncertain passage and raise necessary
  queries outside the document. The report format does not apply to ordinary replies.

## STE rule set

The STE rule set (`rules-ste.md`) loads only on request. Its rules come from
ASD-STE100, a standard that makes technical documentation easier to
understand for readers whose first language is not English. The entries below
cover where the rule set departs from full STE and how it fits with the general
rule set.

- **Keep most sentences short** (`T.short-sentences`). ASD-STE100 limits a sentence
  in procedural text to 20 words and a sentence in descriptive text to 25. The
  rule set takes 25 as a target for all text and allows up to 35. A word count is
  approximate. A statistics parenthetical adds words that a reader skims, and a
  citation adds none, so a cutoff at 25 would pass or flag a sentence on a
  difference of one or two counted words. The count also stands in for the
  criterion that matters, whether the reader must hold several clauses before
  the point. A 28-word sentence can meet that criterion, and a 20-word sentence
  can fail it. Between 26 and 35 words, a reviewer must apply the criterion, and above 35
  the sentence must be split. The upper bound is the top of the range for a long sentence in
  **Let sentence length follow the argument** (`G.sentence-length`), so the two rule sets agree on
  length. A quotation or a literal string counts as one word
  (`T.quotations`, `T.literals`). The writer cannot shorten either one, so
  counting their words would flag sentences that cannot be fixed.
- **Vary sentence length** (`T.vary-length`). A strict STE rewrite yields runs of short
  sentences of similar length. Uniform length is the low burstiness that the
  general rule set lists as a mark of machine-written text (`G.sentence-length`),
  so a strict rewrite makes prose plainer and more obviously generated at the
  same time. The changed rule requires contrast within the length band. Its
  example pairs a five-word sentence with a 24-word one, which stays within the
  STE target.
- **Use active voice** (`T.active-voice`). A passive sentence can leave out its
  actor, and in technical text the actor is often what the reader needs to
  know. The rule set keeps one exception, the unknown actor, because the writer of
  an active sentence would then have to invent an actor. The other exceptions in the general rule set,
  an irrelevant actor and a passive that reads better, are the judgments under
  which a writer leaves out an actor that the reader needs.
- **Replace nominalizations with verbs** (`T.verbs-not-nouns`). "Make a decision" spends three
  words on what "decide" expresses in one, and "validation of the input is
  performed" drops the actor along with the verb. `find_nominalizations.py`
  lists a light verb followed by an action noun because a reviewer reading for
  fluency passes over the pattern.
- **Keep articles** (`T.keep-articles`). STE does not let a writer drop articles to
  shorten a sentence. The rule covers commit messages and code comments too,
  although the general rule set exempts that informal text from **Keep *that* in
  formal prose** (`G.keep-that`). A dropped *that* costs the reader a re-read. A
  dropped article can remove the information whether a noun is new, generic, or
  already known, and the reader cannot recover it from word order.
- **Use one stylistic device per unit, at most** (`T.one-device`). STE approves each word in
  one literal meaning and leaves little room for a stylistic device. A cap
  instead of a ban keeps one analogy or aside where it helps a reader, and it
  still rules out the stacked metaphors, asides, and vivid sentences common in
  AI prose. The cap narrows **Do not personify, and use figures of speech only with a clear purpose**
  (`G.no-figurative-language`) instead of overriding it, so STE mode never
  allows an idiom that the general rule set removes. The units (a reply, a headed
  section, a text without headings) are the spans that a reader takes in as
  one piece.
- **Keep a sentence that a rewrite would weaken** (`T.keep-original`). An STE rewrite can drop a
  qualification that depends on two clauses at once, or flatten the emphasis
  that an argument needs. Forcing the rewrite would make the text less
  accurate, while STE exists to make technical text less ambiguous. The rule set
  does not leave a marker on a kept sentence. A marker in the source goes stale once
  someone edits the sentence, and each sentence that a review will not rewrite
  already appears in the review as an item for author judgment.
