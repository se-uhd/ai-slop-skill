#!/usr/bin/env python3
"""detect_verbs.py: the verb test of the detectors of pronouns.

find_sentence_initial_pronouns.py and find_quantifiers_used_as_pronouns.py
list a pronoun at the start of a sentence that a verb follows directly, since
a pronoun before its noun ("These tests were") is anchored. This module holds
the pattern of such a sentence start, the verb lists, and `verb_fits`, which
tells whether a word agrees as a verb with the pronoun before it.
find_no_plus_noun_phrases.py reads the prepositions.
"""
import re

# Pronouns that take a plural verb. The others take a third-person singular
# verb, and None takes either agreement.
PLURAL_PRONOUNS = frozenset({'These', 'Both', 'All', 'Some', 'Most', 'Several', 'Many', 'Few'})

# Verbs that follow a pronoun, by form. Third-person singular forms follow
# This / That / It, base forms follow These, and past forms follow any.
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

# After a singular pronoun, a word ending in -s is a verb unless one of these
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

PREPOSITIONS = frozenset("""
about across after against among at before between by during for from in into
like of on onto over per through to toward towards under with within without
""".split())

# A sentence start: line start (optionally a Markdown list marker or heading, or
# a LaTeX \item), or sentence-final punctuation plus any closing quote/bracket
# and whitespace.
SENTENCE_START = (
    r'(?:^\s*(?:[-*+]\s+|\d+[.)]\s+|#+\s+)?|\\item\s+|[.!?;:]["\')\]]*\s+)'
)


def pronoun_before_verb_re(pronouns):
    """Return the pattern of a sentence start, optional opening quotes or
    brackets, one of the pronouns (group `pron`), optional adverbs (group
    `adv`), and the next word (group `verb`)."""
    return re.compile(
        SENTENCE_START
        + r'[(\["\'`]*'
        + r'(?P<pron>' + '|'.join(pronouns) + r')\b'
        + r'(?P<adv>(?:,?\s*(?:' + ADVERB_RE + r'),?)*)'
        + r'\s+(?P<verb>[A-Za-z]+)\b'
    )


def looks_3sg(word):
    """True for a lowercase word of four or more letters that ends in -s like
    a third-person verb ("produces", "yields"), and not like a noun or an
    adjective ("process", "previous", "analysis", "semantics", "series")."""
    return (len(word) >= 4 and word.islower() and word.endswith('s')
            and not word.endswith(NOUN_ENDINGS) and word not in NOUNS_ENDING_IN_S)


def verb_fits(pron, verb):
    """True when `verb` is a verb form that agrees with `pron`. After a plural
    pronoun, the lists stay closed, because a plural noun ends in -s as well
    ("These tests")."""
    if verb in VERBS_PAST:
        return True
    if pron in PLURAL_PRONOUNS:
        return verb in VERBS_BASE
    if pron == 'None':
        return verb in VERBS_3SG or verb in VERBS_BASE or looks_3sg(verb)
    return verb in VERBS_3SG or looks_3sg(verb)
