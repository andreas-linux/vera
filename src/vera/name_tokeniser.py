"""
Deterministic name tokeniser for strict mode (ruling V-089 (b)).

Finds every named-entity span in a sentence without parsing it: corpus names
written in any case first (longest match), then runs of capitalised words
joined by name particles ("Treaty of Kelmar"). A capital at the start of the
sentence, or after a colon, semicolon, quotation mark or bracket, starts a
name only when the word is not a function word or an adverb. Months and days
are never names.

Strict mode looks up every span this finds, in addition to the parser's
subjects and candidates, so a name the parser folded into a class term
("Every map of Rivendell held in Auckland ...") is still checked. The
tokeniser can only add lookups; it never removes one.

Ported from the throwaway Q-007 spike (05_spikes/q007_subject_extraction/,
functions tokenise and name_spans), with its word lists. Not imported from
there. Added to the spike's function words: "both", "such", "another",
"whether" (a sentence-initial "Both the X and the Y ..." was read as a name,
C005 P078), and the quantifier openers of L-36 to L-38 ("exactly", "fewer",
"almost", "nearly").
"""
import re
from typing import Iterable, List, Sequence, Tuple

FUNCTION = frozenset("""
a an the it its this that these those there here they them their he she his her we our you your i
in on at by for from with without within into onto over under after before during since until
of to as about against between among through across along around near outside inside beyond
if unless when whenever while whereas although though because so then and or but nor neither either
not no never only all every each some most few many several any none nobody everyone everybody
both such another whether
exactly fewer almost nearly
according contrary despite notwithstanding unlike like measured having citing given following
based compared seen viewed written published listed taken known called named
is are was were be been being has have had do does did will would can could may might must shall should
yes however also indeed moreover furthermore meanwhile today yesterday later earlier once
what which who whom whose where why how
""".split())
ADVERBS = frozenset("""historically briefly generally carefully notably originally officially reportedly
apparently formerly recently previously usually typically traditionally currently initially finally
eventually subsequently clearly certainly probably possibly surely""".split())
MONTHS_DAYS = frozenset("""january february march april may june july august september october november
december monday tuesday wednesday thursday friday saturday sunday""".split())
CONNECT = frozenset({"of", "the", "de", "du", "von", "van", "der", "for", "la", "le", "al"})
_BOUNDARY = frozenset({":", '"', "“", "(", ";"})

_WORD = re.compile(r"[^\W\d_](?:[\wĀ-ſ]|['’\-](?=[^\W\d_]))*|\d+(?:[.,]\d+)*|[^\w\s]")


def tokenise(text: str) -> List[str]:
    """Words (letters with macrons, internal hyphen or apostrophe), numbers and
    punctuation marks; a possessive 's is split off as its own token."""
    out: List[str] = []
    for m in _WORD.finditer(text):
        t = m.group(0)
        low = t.lower()
        if len(t) > 2 and (low.endswith("'s") or low.endswith("’s")):
            out += [t[:-2], "'s"]
        else:
            out.append(t)
    return out


def _is_cap(t: str) -> bool:
    return t[:1].isupper()


def _is_word(t: str) -> bool:
    return t[:1].isalpha()


def build_lexicon(names: Iterable[str]) -> List[List[str]]:
    """Token lists of corpus names (and aliases), longest first."""
    lex = [tokenise(n) for n in names if n and n.strip()]
    lex = [t for t in lex if t]
    lex.sort(key=len, reverse=True)
    return lex


def name_spans(toks: Sequence[str], lex: Sequence[Sequence[str]]) -> List[Tuple[int, int]]:
    """Token spans (start, end) of names, sorted by position."""
    n = len(toks)
    taken = [False] * n
    spans: List[Tuple[int, int]] = []
    low = [t.lower() for t in toks]
    lex_low = [[x.lower() for x in lt] for lt in lex]

    def acronyms_match(lt: Sequence[str], i: int) -> bool:
        # An acronym in the corpus ("WHO") matches only the same capitals in
        # the text: the pronoun "who" is not the organisation (fix run, 23 Dec
        # 2026; strict mode looked "who" up and so let a sentence that names
        # nothing pass, C007 P119).
        return all(not (x.isupper() and len(x) > 1) or toks[i + j] == x for j, x in enumerate(lt))

    for i in range(n):
        if taken[i]:
            continue
        for lt, orig in zip(lex_low, lex):
            k = len(lt)
            if low[i:i + k] == lt and not any(taken[i:i + k]) and acronyms_match(orig, i):
                spans.append((i, i + k))
                for j in range(i, i + k):
                    taken[j] = True
                break
    i = 0
    while i < n:
        t = toks[i]
        if taken[i] or not _is_word(t) or not _is_cap(t) or low[i] in MONTHS_DAYS or t == "I":
            i += 1
            continue
        boundary = i == 0 or toks[i - 1] in _BOUNDARY
        adverb = low[i] in ADVERBS or (low[i].endswith("ly") and i + 1 < n and toks[i + 1] == ",")
        if boundary and (low[i] in FUNCTION or adverb):
            i += 1
            continue
        j = i + 1
        while j < n and not taken[j]:
            if _is_word(toks[j]) and _is_cap(toks[j]) and low[j] not in MONTHS_DAYS:
                j += 1
            elif low[j] in CONNECT and j + 1 < n and _is_word(toks[j + 1]) and _is_cap(toks[j + 1]) \
                    and not taken[j + 1]:
                j += 2
            else:
                break
        spans.append((i, j))
        i = j
    spans.sort()
    return spans


def find_names(text: str, lex: Sequence[Sequence[str]]) -> List[str]:
    """Every name span in the sentence as text, in order, without repeats."""
    toks = tokenise(text)
    if toks and toks[-1] in {".", "!", "?"}:
        toks = toks[:-1]
    out: List[str] = []
    seen = set()
    for a, b in name_spans(toks, lex):
        name = " ".join(toks[a:b]).replace(" - ", "-").replace(" 's", "'s")
        key = name.casefold()
        if key not in seen:
            seen.add(key)
            out.append(name)
    return out
