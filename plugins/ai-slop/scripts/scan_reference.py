#!/usr/bin/env python3
"""scan_reference.py <file> [<file> ...]

Recall aid for the **Reference** rules and for **Restate *no* + noun phrase as
a negated clause** in the general layer. The per-section review pass is an LLM
reading prose, and it misses unanchored references the same way it undercounts
Unicode glyphs. A sentence-initial "This shows that ..." reads fluently, so the
reviewer does not stop on it, and the same holds for "has no effect on". This
scan lists every candidate so the reviewer applies the test of its rule to each
one. It prints one tab-separated line per candidate to stdout:

    <file>:<line>:<col>\\t<kind>\\t<context>

`<col>` is the 1-based character column of the pronoun, of "such", of the
stand-in, or of "no", so two candidates on one line are two rows. `<context>`
is the whole line, whitespace collapsed and capped at 120 characters.

Kinds:

  - bare-demonstrative: a sentence-initial This / These / That / It followed
                        directly by a verb (an auxiliary, a modal, or one of the
                        commentary verbs in the lists VERBS_3SG, VERBS_BASE,
                        and VERBS_PAST, optionally after an adverb such as
                        "also" or "in turn"). After This, That, or It, any
                        other lowercase word of four or more letters that ends
                        in -s counts as a verb too ("This produces"), unless
                        its ending marks a noun or an adjective (-ss, -us, -is,
                        -os, -as, -ics, as in "This process", "This previous",
                        "This analysis") or it is one of NOUNS_ENDING_IN_S.
                        After These the lists stay closed, because a plural
                        noun ends in -s as well ("These tests"). A
                        demonstrative followed by a noun ("These tests were")
                        is anchored and is not listed.
  - bare-quantifier:    a sentence-initial quantifier used as a pronoun (Both,
                        Neither, Either, Each, None, All, Some, Most, Several,
                        Many, Few) followed directly by a verb, under the same
                        verb test. After Neither, Either, Each, and None, a
                        lowercase -s word counts as a verb as it does after This
                        ("Each requires"), and after a plural quantifier the
                        lists stay closed, as after These ("Both files"). A
                        quantifier followed by its noun ("Neither file is") or
                        by "of" ("None of the reports") is anchored and is not
                        listed. The kind also lists each, both, either, or
                        neither after another word at the end of a clause, that
                        is, before a comma, a period, a semicolon, a colon, a
                        question mark, an exclamation mark, or a closing
                        parenthesis ("write a comment for each."). Either and
                        neither are adverbs after a word that is not a
                        preposition ("It does not pass either.") and are not
                        listed then, and a quantifier after and, or, but, or
                        nor ("the scan, the review, or both.") is not listed.
  - such-noun:          "such" + noun anywhere in running prose ("such tools",
                        "such an approach"). Whether the text has instantiated
                        the category is the reviewer's judgment. The scan only
                        guarantees recall. "such as" and "such that" are not
                        matched.
  - stand-in:           a word standing in for a noun the sentence could name
                        (ones, the former, the latter, respectively, do / does /
                        did / doing / done so, and "those" followed by of /
                        that / which / with). "one" is not scanned, because
                        the numeral and the generic "one" would outnumber the
                        real stand-ins.
  - no-noun:            "no" + noun phrase after a verb, after "there" and a
                        form of be ("there is", "there will be"), or after
                        "with": "has no effect on", "the messages break no
                        rule", "there is no way to", "with no loss of
                        precision". Every word before "no" that NOT_VERBS does
                        not name counts as a verb. NOT_VERBS names the forms
                        of be, the modals, the prepositions other than "with",
                        conjunctions, and words that start a clause, after
                        which "no" is on a subject ("because no key appears
                        twice") or after be ("a count is no signal"). Whether
                        the row breaks the rule is the reviewer's judgment
                        under `G.no-plus-noun`. "no" before a word in
                        NOT_NOUNS ("no longer", "no one", "no different") is
                        not listed, and neither are "no evidence" and "no
                        significant", which the rule keeps. A sentence-initial
                        "No" quantifies over a set ("No key appears twice")
                        and is not listed. A "no such" that this kind lists is
                        not listed as such-noun as well, since the fix of the
                        rule names the category that "such" points back to.

This scan is a CANDIDATE finder, not a verdict, exactly like scan_glyphs.py. The
caller must apply the test and exceptions in the rule before reporting. Skipped up
front, because they are never findings: LaTeX comment lines and trailing `%`
comments in `.tex` files, fenced code blocks (nesting honored), LaTeX verbatim / lstlisting /
minted / comment environments, and the common dummy-it frames ("It is possible
that", "It is unclear whether", "It follows that", "It turns out", "It remains to
be seen", with the full cue list in DUMMY_IT_CUES). "That is," and "That said," are
connectives, not references, and are skipped too.

A one-line summary is always printed to stderr:

    scanned 1 file(s); 7 reference candidate(s) [bare-demonstrative=3 bare-quantifier=1 such-noun=1 stand-in=1 no-noun=1]

Exits 0 when at least one input file was read, whether or not candidates were
found. Exits 2 on a usage error: no arguments, or none of the given paths could
be read. Non-empty stdout signals candidates, and empty stdout means none.

Known limitations:
  - Matching is case-sensitive on the capitalized forms, and a sentence start is
    detected from punctuation on the same line (or the line start). A "This" at
    the start of a hard-wrapped LaTeX line mid-sentence is therefore listed. The
    test applies to it either way, so the extra row costs the reviewer one
    glance.
  - A dummy "it" outside the cue list ("It seems odd that") is listed. The
    reviewer skips it.
  - A past participle used as an adjective after a demonstrative ("This limited
    scope") can be listed as a verb, and "the latter" as an adjective ("the
    latter half") is listed like the stand-in. The reviewer clears both.
  - First-mention definite articles (the third Reference rule) are not scanned.
    Telling a first mention from an anaphoric "the" needs discourse tracking, and
    "the + noun + to/that" alone is too noisy to list.
  - A quantifier at the end of a clause is found only before a punctuation
    mark, so one at the end of a hard-wrapped line without a mark is not
    listed. "each" after a measure ("three lines each") is listed, and the
    reviewer clears it.
  - A no-noun candidate is found within one line, so a verb at the end of a
    hard-wrapped line and "no" at the start of the next is not listed. "no"
    before the absent thing itself after have ("has no tests") is listed, and
    the reviewer keeps it under the exception of the rule. A noun before the
    subject of a relative clause without "that" ("a page no reader opens")
    counts as a verb, and the reviewer clears the row.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scan_io import FenceTracker, report_unreadable  # noqa: E402

KINDS = ('bare-demonstrative', 'bare-quantifier', 'such-noun', 'stand-in', 'no-noun')

# Quantifiers that work as a pronoun at the start of a sentence. The singular
# ones take the verb test of This, the plural ones that of These, and None
# takes either agreement.
QUANTIFIERS = ('Both', 'Neither', 'Either', 'Each', 'None', 'All', 'Some', 'Most',
               'Several', 'Many', 'Few')
PLURAL = frozenset({'These', 'Both', 'All', 'Some', 'Most', 'Several', 'Many', 'Few'})

# Verbs that follow a bare demonstrative, by form. Third-person singular forms
# follow This / That / It, base forms follow These, and past forms follow any.
VERBS_3SG = frozenset("""
shows suggests indicates means makes allows enables leads highlights underscores
reflects raises implies demonstrates confirms matters holds follows requires
reduces increases limits affects explains results poses introduces motivates
supports illustrates contrasts aligns echoes helps creates opens calls ensures
prevents causes gives provides offers yields points differs applies involves
corresponds seems appears remains becomes represents constitutes stems arises
occurs depends relies hinges turns comes goes works fails
is was has does did can could may might must shall should will would
""".split())
VERBS_BASE = frozenset("""
show suggest indicate mean make allow enable lead highlight underscore reflect
raise imply demonstrate confirm matter hold follow require reduce increase limit
affect explain result pose introduce motivate support illustrate contrast align
echo help create open call ensure prevent cause give provide offer yield point
differ apply involve correspond seem appear remain become represent constitute
stem arise occur depend rely hinge turn come go work fail
are were have do did can could may might must shall should will would
""".split())
VERBS_PAST = frozenset("""
showed suggested indicated meant made allowed enabled led highlighted underscored
reflected raised implied demonstrated confirmed mattered held followed required
reduced increased limited affected explained resulted posed introduced motivated
supported illustrated contrasted aligned echoed helped created opened called
ensured prevented caused gave provided offered yielded pointed differed applied
involved corresponded seemed appeared remained became represented constituted
stemmed arose occurred depended relied hinged turned came went worked failed
""".split())

# After This, That, or It, a word ending in -s is a verb unless one of these
# endings or words marks it as a noun or an adjective (see looks_3sg).
NOUN_ENDINGS = ('ss', 'us', 'is', 'os', 'as', 'ics')
NOUNS_ENDING_IN_S = frozenset({'series', 'species', 'news', 'lens'})

# Adverbs that may sit between the pronoun and its verb ("This also shows",
# "This, in turn, makes"), and between a dummy "It is" and its cue ("It is also
# worth noting").
ADVERBS = (
    'also', 'thus', 'then', 'therefore', 'however', 'still', 'in turn', 'alone',
    'clearly', 'likely', 'partly', 'largely', 'mainly', 'often', 'only',
    'ultimately', 'directly', 'further', 'already', 'again', 'indeed', 'arguably',
    'certainly', 'perhaps', 'not', 'now', 'generally', 'widely', 'well', 'quite',
    'rather', 'very', 'entirely', 'hardly', 'no longer', 'always', 'sometimes',
)
ADVERB_RE = '|'.join(re.escape(a) for a in ADVERBS)

# Words that mark an extraposition or weather "it" when they follow the verb:
# "It is possible that", "It is unclear whether", "It turns out", "It follows that".
DUMMY_IT_CUES = (
    'that', 'whether', 'to', 'out', 'possible', 'impossible', 'likely', 'unlikely',
    'clear', 'unclear', 'worth', 'important', 'necessary', 'essential', 'hard',
    'difficult', 'easy', 'plausible', 'tempting', 'reasonable', 'surprising',
    'unsurprising', 'notable', 'noteworthy', 'obvious', 'evident', 'true', 'false',
    'the case', 'no surprise', 'an open question', 'unknown', 'uncertain',
    'natural', 'common', 'rare', 'useful', 'helpful', 'instructive', 'interesting',
    'striking', 'remarkable', 'crucial', 'conceivable', 'doubtful', 'questionable',
    'known', 'well known', 'well-known', 'time', 'raining',
)
DUMMY_RE = re.compile(
    r'^(?:(?:' + ADVERB_RE + r'),?\s+)*(?:' + '|'.join(re.escape(c) for c in DUMMY_IT_CUES) + r')\b'
)

# A sentence start: line start (optionally a Markdown list marker or heading, or
# a LaTeX \item), or sentence-final punctuation plus any closing quote/bracket
# and whitespace. Then optional opening quotes/brackets, the pronoun (a
# demonstrative or a quantifier), optional adverbs, and the candidate verb.
SENTENCE_START = (
    r'(?:^\s*(?:[-*+]\s+|\d+[.)]\s+|#+\s+)?|\\item\s+|[.!?;:]["\')\]]*\s+)'
)
PRONOUN_RE = re.compile(
    SENTENCE_START
    + r'[(\["\'`]*'
    + r'(?P<pron>This|These|That|It|' + '|'.join(QUANTIFIERS) + r')\b'
    + r'(?P<adv>(?:,?\s*(?:' + ADVERB_RE + r'),?)*)'
    + r'\s+(?P<verb>[A-Za-z]+)\b'
)
# each, both, either, or neither used as a pronoun at the end of a clause
# ("write a comment for each."). Either and neither count only after a
# preposition, because elsewhere they are adverbs ("It does not pass either.").
CLAUSE_END_QUANTIFIER_RE = re.compile(
    r'\b(?P<before>[A-Za-z]+)\s+(?P<q>each|both|either|neither)(?=["\'`*_\]]*[.,;:!?)])'
)
PREPOSITIONS = frozenset("""
about across after against among at before between by during for from in into
like of on onto over per through to toward towards under with within without
""".split())
CONJUNCTIONS = frozenset({'and', 'or', 'but', 'nor'})
SUCH_RE = re.compile(r'\b(?P<such>[Ss]uch)\s+(?:an?\s+)?(?!as\b|that\b)[A-Za-z][\w-]*')
STAND_IN_RE = re.compile(
    r'\b(?P<standin>[Oo]nes|[Tt]he former|[Tt]he latter|[Rr]espectively|(?:[Dd]o|[Dd]oes|[Dd]id|[Dd]oing|[Dd]one) so'
    r'|[Tt]hose (?:of|that|which|with))\b'
)

# The words before "no" after which "no" is not the object of a verb: the
# forms of be, the modals, the prepositions other than "with", conjunctions,
# and words that start a clause. After them, "no" is on a subject ("because no
# key appears twice") or after be ("a count is no signal"), which
# G.no-plus-noun keeps. Every other word before "no" counts as a verb.
NOT_VERBS = frozenset("""
am is are was were be been being isn't aren't wasn't weren't
there's here's it's that's what's
will would can could shall should may might must
and or but nor so yet than as because since if when whenever where wherever
while whereas though although unless until once whether that which who whom
whose then almost nearly virtually practically
""".split()) | (PREPOSITIONS - {'with'})
# Words after "no" that do not start a noun phrase, including those after a
# mention of the word ("the form with no is shorter"), and the forms that
# G.no-plus-noun keeps ("there is no evidence that", "no significant difference").
NOT_NOUNS = frozenset("""
longer more less matter sooner later one different better worse fewer
is are was were be and or but nor than as to in on at by for of if
evidence significant
""".split())
# "there" and a form of be, with up to two words between them, or one word
# before "no" that NOT_VERBS does not name.
NO_NOUN_RE = re.compile(
    r"(?:(?i:\bthere(?:['\u2019]s|\s+(?:\w+\s+){0,2}?(?:is|are|was|were|be|been)))"
    r"|(?<![\w'\u2019-])(?P<before>[A-Za-z][A-Za-z'\u2019]*))\s+"
    r"(?P<no>no)\s+(?P<word>[A-Za-z][\w-]*)"
)

LATEX_SKIP_ENVS = ('verbatim', 'lstlisting', 'minted', 'comment')
LATEX_BEGIN_RE = re.compile(r'\\begin\{(' + '|'.join(LATEX_SKIP_ENVS) + r')\*?\}')
LATEX_END_RE = re.compile(r'\\end\{(' + '|'.join(LATEX_SKIP_ENVS) + r')\*?\}')
LATEX_COMMENT_RE = re.compile(r'(?<!\\)%.*$')


def truncate(text, limit=120):
    """Collapse runs of whitespace in `text` and cap the result at `limit`
    characters, ending with '...' on truncation."""
    text = ' '.join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + '...'


def looks_3sg(word):
    """True for a lowercase word of four or more letters that ends in -s like
    a third-person verb ("produces", "yields"), and not like a noun or an
    adjective ("process", "previous", "analysis", "semantics", "series")."""
    return (len(word) >= 4 and word.islower() and word.endswith('s')
            and not word.endswith(NOUN_ENDINGS) and word not in NOUNS_ENDING_IN_S)


def verb_fits(pron, verb):
    """True when `verb` is a verb form that agrees with `pron`."""
    if verb in VERBS_PAST:
        return True
    if pron in PLURAL:
        return verb in VERBS_BASE
    if pron == 'None':
        return verb in VERBS_3SG or verb in VERBS_BASE or looks_3sg(verb)
    return verb in VERBS_3SG or looks_3sg(verb)


def is_dummy_it(pron, verb, rest):
    """True for the listed extraposition frames ("It is possible that ...")."""
    if pron != 'It':
        return False
    return bool(DUMMY_RE.match(rest.lstrip()))


def is_connective(pron, verb, rest):
    """'That is,' and 'That said,' are connectives, not references."""
    if pron != 'That':
        return False
    if verb == 'said':
        return True
    return verb == 'is' and rest.lstrip().startswith((',', 'to say'))


def prose_lines(path, text):
    """Yield (line_idx, line, prose) for lines to scan, where `prose` is the
    line with any LaTeX comment removed. Skips fenced code and skip-listed LaTeX
    environments. `line` is the original for context and column numbers."""
    is_tex = Path(path).suffix.lower() == '.tex'
    fences = FenceTracker()
    in_env = False
    for idx, line in enumerate(text.splitlines()):
        if fences.feed(line):
            continue
        if is_tex:
            if in_env:
                if LATEX_END_RE.search(line):
                    in_env = False
                continue
            if LATEX_BEGIN_RE.search(line):
                in_env = True
                continue
            prose = LATEX_COMMENT_RE.sub('', line)
            if not prose.strip():
                continue
        else:
            prose = line
        yield idx, line, prose


def scan_file(path, stats):
    """Scan one file, print one TSV row per candidate to stdout, and update
    `stats` in place."""
    try:
        text = Path(path).read_text(encoding='utf-8', errors='replace')
    except OSError as e:
        report_unreadable(path, e)
        return
    stats['files'] += 1
    for line_idx, line, prose in prose_lines(path, text):
        rows = []
        for m in PRONOUN_RE.finditer(prose):
            pron, verb, rest = m.group('pron'), m.group('verb'), prose[m.end():]
            if not verb_fits(pron, verb):
                continue
            if is_dummy_it(pron, verb, rest) or is_connective(pron, verb, rest):
                continue
            kind = 'bare-quantifier' if pron in QUANTIFIERS else 'bare-demonstrative'
            rows.append((m.start('pron'), kind))
        for m in CLAUSE_END_QUANTIFIER_RE.finditer(prose):
            before, q = m.group('before').lower(), m.group('q')
            if before in CONJUNCTIONS:
                continue
            if q in ('either', 'neither') and before not in PREPOSITIONS:
                continue
            rows.append((m.start('q'), 'bare-quantifier'))
        listed_such = set()
        for m in NO_NOUN_RE.finditer(prose):
            if m.group('word').lower() in NOT_NOUNS:
                continue
            before = m.group('before')
            if before and before.lower().replace('’', "'") in NOT_VERBS:
                continue
            rows.append((m.start('no'), 'no-noun'))
            listed_such.add(m.start('word'))
        for m in SUCH_RE.finditer(prose):
            if m.start('such') not in listed_such:
                rows.append((m.start('such'), 'such-noun'))
        for m in STAND_IN_RE.finditer(prose):
            rows.append((m.start('standin'), 'stand-in'))
        if not rows:
            continue
        context = truncate(line)
        for col, kind in sorted(rows):
            stats['counts'][kind] += 1
            print(f"{path}:{line_idx + 1}:{col + 1}\t{kind}\t{context}")


def main(argv):
    if len(argv) < 2:
        print("usage: scan_reference.py <file> [<file> ...]", file=sys.stderr)
        return 2
    stats = {'files': 0, 'counts': {k: 0 for k in KINDS}}
    paths = argv[1:]
    for path in paths:
        scan_file(path, stats)
    total = sum(stats['counts'].values())
    breakdown = ' '.join(f"{k}={stats['counts'][k]}" for k in KINDS)
    print(
        f"scanned {stats['files']} file(s); {total} reference candidate(s) [{breakdown}]",
        file=sys.stderr,
    )
    if stats['files'] == 0:
        print(
            f"error: none of the {len(paths)} path(s) given could be read; nothing was scanned",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
