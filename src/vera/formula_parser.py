"""
V.E.R.A. Formula Parser
========================
Reads one English sentence into an NTP formula.

The parser works by patterns, not by a full grammar. Each sentence form it
knows is read according to a written convention (see
docs/SENTENCE_CONVENTIONS.md). A sentence it cannot read at all is reported
as not evaluated. When no rule finds the subject, a fallback guesses it, and
the result is marked as guessed.

Role:
- Feeds the formula to the Krampitz analyser, which decides e or n
- Extracts the subjects, and other named entities, for the E! Corpus lookup
- Marks a subject that came from the fallback guess (``subject_guessed``)

Copyright (C) 2026 V.E.R.A. Open Source Initiative

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program. If not, see <https://www.gnu.org/licenses/>.
"""

import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Dict, Any, Set
from enum import Enum, auto

# Import from Krampitz Analyzer
from .krampitz_analyzer import (
    Formula, Predicate, Negation, InnerNegation,
    Conjunction, Disjunction, Implication, Biconditional,
    Universal, Existential, KrampitzAnalyzer, Characteristic
)


# =============================================================================
# Parse Result Types
# =============================================================================

class ParseStatus(Enum):
    """Status of parsing attempt."""
    SUCCESS = auto()
    PARTIAL = auto()  # Parsed but with uncertainty
    AMBIGUOUS = auto()  # Multiple interpretations possible
    FAILED = auto()


class StatementType(Enum):
    """Classification of natural language statement types."""
    UNIVERSAL_AFFIRMATIVE = auto()   # All X are Y
    UNIVERSAL_NEGATIVE = auto()       # No X are Y
    PARTICULAR_AFFIRMATIVE = auto()   # Some X are Y
    PARTICULAR_NEGATIVE = auto()      # Some X are not Y
    SINGULAR_AFFIRMATIVE = auto()     # X is Y
    SINGULAR_NEGATIVE = auto()        # X is not Y
    CONDITIONAL = auto()              # If X then Y
    CONJUNCTION = auto()              # X and Y
    DISJUNCTION = auto()              # X or Y
    EXISTENCE_CLAIM = auto()          # X exists / There is X
    IDENTITY = auto()                 # X is Y (identity)
    PROPERTY_QUERY = auto()           # What is the X of Y?
    UNKNOWN = auto()


@dataclass
class ParseResult:
    """Result of parsing a natural language statement."""
    status: ParseStatus
    formula: Optional[Formula]
    statement_type: StatementType
    original_text: str
    subjects: List[str]
    predicates: List[str]
    confidence: float  # 0.0 to 1.0
    warnings: List[str] = field(default_factory=list)
    alternatives: List['ParseResult'] = field(default_factory=list)
    # Capitalised entity candidates present in the text but NOT extracted
    # as subjects. Surfaced so the pipeline can flag what was not verified
    # (defect P1-C). Full multi-entity claim extraction remains the
    # CONTRIBUTING-flagged research problem.
    entity_candidates: List[str] = field(default_factory=list)
    # Subjects that are descriptive noun phrases (definite descriptions),
    # not entity constants. The pipeline uses this to state the real
    # refusal reason instead of presenting a plain corpus miss (P1-D).
    descriptive_subjects: List[str] = field(default_factory=list)
    # True when the subject came from the fallback guess (no pattern
    # matched), on the whole sentence or on a reduced main clause (V-081).
    # Marks the result only; it changes no outcome.
    subject_guessed: bool = False
    # Names that stood in text the parser removed to reach the main clause
    # (a trailing or inserted comma clause, a clause without commas, a
    # bracketed aside). Their content is not parsed, so they must still be
    # looked up: the pipeline checks them even when the main clause is
    # n-type (V-116, V-088; C010 P170). Not set for the consequent of a
    # conditional opener ("Whenever A, B"): a conditional is n (R6) and
    # presupposes nothing of its consequent.
    removed_clause_names: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.name,
            "formula": str(self.formula) if self.formula else None,
            "statement_type": self.statement_type.name,
            "original_text": self.original_text,
            "subjects": self.subjects,
            "predicates": self.predicates,
            "confidence": self.confidence,
            "warnings": self.warnings,
            "entity_candidates": self.entity_candidates,
            "descriptive_subjects": self.descriptive_subjects,
            "subject_guessed": self.subject_guessed,
            "removed_clause_names": self.removed_clause_names,
        }


# =============================================================================
# Pattern Definitions
# =============================================================================

@dataclass
class PatternRule:
    """A pattern matching rule for natural language."""
    pattern: str  # Regex pattern
    statement_type: StatementType
    extractor: str  # Name of extraction method
    priority: int = 0  # Higher = checked first
    

# A name token: anything but whitespace and clause punctuation, so that
# hyphenated, apostrophised and abbreviated names ("Skłodowska-Curie",
# "O'Brien", "A. Einstein") stay whole (defect SX).
_TOK = r"[^\s,;:()?]+"

# Words that end a subject noun phrase when no pattern matched (defect SX).
_AUXILIARIES = {
    "is", "are", "was", "were", "has", "have", "had", "does", "do", "did",
    "will", "would", "can", "could", "may", "might", "must", "shall", "should",
}

# Adverbs that open a sentence. A closed list: "Italy" and "Kelly" also end
# in -ly, so the ending alone cannot decide.
_ADVERB_OPENERS = (
    "briefly", "historically", "recently", "originally", "formerly", "currently",
    "previously", "initially", "finally", "generally", "certainly", "clearly",
    "notably", "reportedly", "apparently", "usually", "typically", "officially",
    "subsequently", "eventually", "similarly", "additionally", "traditionally",
)

# Cardinal numerals for the numeral quantifiers (ruling L-34). Digits only up
# to three places, so a year ("1066 marks ...") is not read as a count. "one"
# is left out ("One of the ...", "One copy ..." is not a ruled form).
_NUMERAL = (r"(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|"
            r"fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|"
            r"fifty|sixty|seventy|eighty|ninety|hundred|a\s+hundred|\d{1,3})")

# Pattern rules ordered by specificity (most specific first)
PATTERN_RULES = [
    # "There is no P called X", "There is no such P as X" (ruling L-19,
    # V-063; Q-001 item 4): denial of the existence of X, ~E!(x), n (as L-10).
    # "as" only after "such": L-19 names "no such P as X", and a bare "as"
    # is also a conjunction ("There was no doubt as Hogwarts grew that ...",
    # a false allow found by the queue run of 24 Dec, V-088).
    PatternRule(
        r"^there\s+(?:is|are|exists?|was|were)\s+no\s+"
        r"(?:such\s+(?:\w+[\w-]*\s+){1,3}?as|(?:such\s+)?(?:\w+[\w-]*\s+){1,3}?(?:called|named))\s+(.+)$",
        StatementType.SINGULAR_NEGATIVE,
        "extract_existence_denial_called",
        priority=103
    ),
    # "There is no X in/on Y" with a named X (ruling L-43, V-112): existence
    # denial as L-19, ~E!(x), n. The extractor takes only a capitalised name
    # directly after "no", followed by nothing or by a place phrase; present
    # tense only, and nothing that ties it to a time.
    PatternRule(
        r"^there\s+(?:is|are|exists?)\s+no\s+(.+)$",
        StatementType.SINGULAR_NEGATIVE,
        "extract_existence_denial_named",
        priority=102
    ),
    # "X exists only in fiction" (ruling L-30, V-080): ~E!(x), n, as
    # "X does not exist" (L-10). Only nouns that name fictional status, so
    # "X exists only in Wellington" (a place) is not taken. Q-001, C007 P292.
    PatternRule(
        r"^(?:the\s+)?(" + _TOK + r"(?:\s+" + _TOK + r")*?)\s+exists?\s+only\s+in\s+"
        r"(?:fiction|myths?|mythology|legends?|folklore|the\s+imagination)$",
        StatementType.SINGULAR_NEGATIVE,
        "extract_fiction_only",
        priority=101
    ),
    # "A, nor is Y", "A, nor did Y" (ellipsis): the elided clause is A with Y
    # as its subject; read by the conjunction rule (Q-001, rulings L-1, L-10).
    # "A, but B" (R5): a conjunction of two asserted clauses, loaded if either
    # is. It was cut off as a trailing clause, so B's loading was lost: C011
    # P250 and C009 P078 ("Few teachers ... ride bicycles, but most pupils
    # walk.") were read from A alone. Only one comma in the sentence and no
    # other clause punctuation, so the place where B begins is marked; the
    # extractor gives up (and the old route applies) unless both conjuncts
    # parse.
    PatternRule(
        r"^([^,;:]+),\s+but\s+([^,;:]+)$",
        StatementType.CONJUNCTION,
        "extract_but_conjunction",
        priority=104
    ),
    PatternRule(
        r"^(.+?),\s+(nor\s+(?:is|are|was|were|does|do|did|has|have|had|can|could|will|would)\s+.+)$",
        StatementType.CONJUNCTION,
        "extract_conjunction",
        priority=41
    ),
    # Existence claims
    PatternRule(
        r"^there\s+(?:is|are|exists?)\s+(?:a|an|the)\s+.+?\s+(?:called|named)\s+(?:the\s+)?(" + _TOK + r"(?:\s+" + _TOK + r")*)$",
        StatementType.EXISTENCE_CLAIM,
        "extract_existence",
        priority=101
    ),
    PatternRule(
        r"^(?:does\s+)?(?:the\s+)?(" + _TOK + r"(?:\s+" + _TOK + r")*?)\s+exist(?:s)?(?:\?)?$",
        StatementType.EXISTENCE_CLAIM,
        "extract_existence",
        priority=100
    ),
    PatternRule(
        r"^there\s+(?:is|are|exists?)\s+(?:a\s+|an\s+|the\s+)?(\w+(?:\s+\w+)*)$",
        StatementType.EXISTENCE_CLAIM,
        "extract_existence",
        priority=100
    ),
    
    # Universal statements
    PatternRule(
        r"^all\s+(\w+(?:\s+\w+)*)\s+(?:are|have|is)\s+(\w+(?:\s+\w+)*)$",
        StatementType.UNIVERSAL_AFFIRMATIVE,
        "extract_universal_affirmative",
        priority=90
    ),
    PatternRule(
        r"^every\s+(\w+(?:\s+\w+)*)\s+(?:is|has|are)\s+(?:a\s+|an\s+)?(\w+(?:\s+\w+)*)$",
        StatementType.UNIVERSAL_AFFIRMATIVE,
        "extract_universal_affirmative",
        priority=90
    ),
    PatternRule(
        r"^no\s+(\w+(?:\s+\w+)*)\s+(?:are|is|have)\s+(\w+(?:\s+\w+)*)$",
        StatementType.UNIVERSAL_NEGATIVE,
        "extract_universal_negative",
        priority=90
    ),
    PatternRule(
        r"^(\w+(?:\s+\w+)*)\s+(?:are\s+)?never\s+(\w+(?:\s+\w+)*)$",
        StatementType.UNIVERSAL_NEGATIVE,
        "extract_universal_never",
        priority=85
    ),
    # "X never V ...", "X has never been ...", "... that Y never V ..." (ruling
    # L-13, V-069): with a named subject (or a definite description) before
    # "never", any verb, tense or auxiliary, the sentence is the inner
    # negation of a predication about that subject. Generic subjects
    # ("Swans never fly") are left to the universal rule above.
    PatternRule(
        r"^([^,;:]+?)\s+(?:(is|are|was|were|has|have|had|does|do|did|will|would|can|could|may|might|must|shall|should)\s+)?never\s+([^,;:]+)$",
        StatementType.SINGULAR_NEGATIVE,
        "extract_never",
        priority=87
    ),

    # "X was never P": denial of a property of one subject, so inner
    # negation exactly as "X was not P" (ruling L-13). The generic
    # "Swans are never blue" stays with the universal rule above.
    PatternRule(
        r"^(?:the\s+)?(" + _TOK + r"(?:\s+" + _TOK + r")*?)\s+(?:is|was|were|has|had|did|does)\s+never\s+(?:been\s+)?(?:a\s+|an\s+)?(" + _TOK + r"(?:\s+" + _TOK + r")*)$",
        StatementType.SINGULAR_NEGATIVE,
        "extract_singular_negative",
        priority=86
    ),
    # "X and Y have never P", "X have never P" (C001 P259): the plural
    # auxiliary with a named subject is the same inner negation. Only a
    # subject that is a name is taken; "Swans have never ..." stays with
    # the universal rule above.
    PatternRule(
        r"^(?:the\s+)?(" + _TOK + r"(?:\s+" + _TOK + r")*?)\s+(?:have|do|are)\s+never\s+(?:been\s+)?(?:a\s+|an\s+)?(" + _TOK + r"(?:\s+" + _TOK + r")*)$",
        StatementType.SINGULAR_NEGATIVE,
        "extract_named_never",
        priority=86
    ),
    # "Nobody (who ...) V-s", "No one at X has V-ed ..." (ruling L-22,
    # V-072; Q-001 item 2): Ax(Person(x) > ~P(x)), n. The restrictor and the
    # predicate are not split; the loading does not depend on where they meet.
    PatternRule(
        r"^(?:nobody|no\s+one|no-one)\s+(?!-)(.+)$",
        StatementType.UNIVERSAL_NEGATIVE,
        "extract_nobody",
        priority=88
    ),
    # "Neither X nor Y is P" with names (ruling L-15, V-059): ~P(x) & ~P(y),
    # loaded. "Neither S nor S are P" over bare plurals (ruling L-32, V-091):
    # two quantified negations, n. Q-001 item 4. Mixed or unclear subjects
    # are left to the other rules.
    PatternRule(
        r"^neither\s+(.+?)\s+nor\s+(.+)$",
        StatementType.CONJUNCTION,
        "extract_neither_nor",
        priority=89
    ),
    # Partitives "Most of the S ...", "Eight of the S ...", "Almost all of the
    # S ..." (ruling L-44, V-113): read as the plain quantifier ("Most S
    # ..."); the class term is not an entity and L-31 does not apply under a
    # quantifier. A numeral after "the" ("Two of the three clocks") and
    # "One of the" are not ruled forms and are left alone.
    PatternRule(
        r"^((?:most|many|few|several|some|all|each|none|almost\s+all|nearly\s+all|"
        r"(?:at\s+least|at\s+most|exactly|fewer\s+than|no\s+more\s+than)\s+" + _NUMERAL + r"|"
        + _NUMERAL + r"))\s+of\s+the\s+(?!" + _NUMERAL + r"\b)(\w.+)$",
        StatementType.PARTICULAR_AFFIRMATIVE,
        "extract_partitive",
        priority=97
    ),
    # Numeral quantifiers (ruling L-34, V-093; Q-001 item 3). "At most n S
    # ...", "No more than n S ...": not loaded. "At least n S ...", "Twelve S
    # ...": loaded like "Some S ...", and read through the "Some" rules.
    PatternRule(
        # "Fewer than n S" (ruling L-37, V-105): not loaded, as "At most".
        r"^(?:at\s+most|no\s+more\s+than|fewer\s+than)\s+(" + _NUMERAL + r")\s+(\w+)\s+(.+)$",
        StatementType.UNIVERSAL_NEGATIVE,
        "extract_numeral_upper",
        priority=95
    ),
    # "Unlike X, Y is not P" (ruling L-24, V-074): P(x) & ¬P(y), loaded, X
    # and Y both checked. Only when the main clause reads as a negated
    # predication of a name; any other main clause is not the ruled form.
    PatternRule(
        r"^unlike\s+([^,]+),\s+(.+)$",
        StatementType.CONJUNCTION,
        "extract_unlike",
        priority=98
    ),
    PatternRule(
        # "Exactly n S" (ruling L-36, V-104): loaded, like "Twelve S".
        r"^(?:at\s+least\s+|exactly\s+)?(" + _NUMERAL + r")\s+(\w+\s+.+)$",
        StatementType.PARTICULAR_AFFIRMATIVE,
        "extract_numeral_lower",
        priority=95
    ),
    # "Not all S are P", "Not every S ..." (ruling L-17, V-061): outer
    # negation of the universal, loaded. Read by parsing the universal and
    # negating it. Q-001 item 3, C008 P248.
    PatternRule(
        r"^not\s+((?:all|every)\s+.+)$",
        StatementType.PARTICULAR_NEGATIVE,
        "extract_not_all",
        priority=96
    ),
    # Quantified statements with a verb other than the copula ("Every
    # archive contains ...", "No cities appear ...", "Some streams reach
    # ..."). The class is the first word; the loading does not depend on
    # where the class ends.
    PatternRule(
        r"^(?:every|each|all)\s+(\w+)\s+(.+)$",
        StatementType.UNIVERSAL_AFFIRMATIVE,
        "extract_quantified_generic",
        priority=79
    ),
    PatternRule(
        r"^no\s+(\w+)\s+(.+)$",
        StatementType.UNIVERSAL_NEGATIVE,
        "extract_quantified_generic",
        priority=79
    ),
    PatternRule(
        r"^some\s+(\w+)\s+(.+)$",
        StatementType.PARTICULAR_AFFIRMATIVE,
        "extract_quantified_generic",
        priority=79
    ),
    # "Most/Many/Several S ..." (ruling L-20, V-064, V-122): loaded like "Some
    # S ...", and read through the same rule. "Many of the S ..." is left
    # alone (the class is not the word after the quantifier). Q-001, V-094.
    PatternRule(
        # "Almost all / Nearly all S" (ruling L-38, V-106): loaded, like "Most".
        r"^(?:most|many|several|almost\s+all|nearly\s+all)\s+(?!of\b)(\w+)\s+(.+)$",
        StatementType.PARTICULAR_AFFIRMATIVE,
        "extract_quantified_generic",
        priority=79
    ),
    # "Few S are P" (ruling L-20 as revised, V-122): NOT loaded, with "At
    # most" and "Fewer than". "A few S" does not start with "few" and is not
    # this form. "Few of the S" reaches this rule through L-44.
    PatternRule(
        r"^few\s+(?!of\b)(\w+)\s+(.+)$",
        StatementType.UNIVERSAL_NEGATIVE,
        "extract_few",
        priority=79
    ),
    # "Although A, B": both clauses are asserted.
    PatternRule(
        r"^(?:although|though|while|whereas)\s+(.+?),\s+(.+)$",
        StatementType.CONJUNCTION,
        "extract_conjunction",
        priority=71
    ),

    # Particular statements - NEGATIVE must be checked BEFORE AFFIRMATIVE
    PatternRule(
        r"^some\s+(\w+(?:\s+\w+)*)\s+(?:are|is)\s+not\s+(\w+(?:\s+\w+)*)$",
        StatementType.PARTICULAR_NEGATIVE,
        "extract_particular_negative",
        priority=85  # Higher priority than affirmative
    ),
    PatternRule(
        r"^some\s+(\w+(?:\s+\w+)*)\s+(?:are|have|is)\s+(\w+(?:\s+\w+)*)$",
        StatementType.PARTICULAR_AFFIRMATIVE,
        "extract_particular_affirmative",
        priority=80
    ),
    PatternRule(
        r"^(?:there\s+(?:are|is)\s+)?some\s+(\w+(?:\s+\w+)*)\s+(?:that|which|who)\s+(?:are|is|have)\s+(\w+(?:\s+\w+)*)$",
        StatementType.PARTICULAR_AFFIRMATIVE,
        "extract_particular_affirmative",
        priority=80
    ),
    
    # Conditional statements
    PatternRule(
        r"^if\s+(.+?)\s*,?\s+then\s+(.+)$",
        StatementType.CONDITIONAL,
        "extract_conditional",
        priority=70
    ),
    # "If A, B" and "Provided (that) A, B" without "then" (Q-001 item 1, R6):
    # the comma after the antecedent marks where the consequent begins.
    PatternRule(
        r"^(?:if|provided(?:\s+that)?|providing(?:\s+that)?)\s+(.+?),\s+(.+)$",
        StatementType.CONDITIONAL,
        "extract_fronted_conditional",
        priority=75
    ),
    # "B if A", "B provided (that) A" (Q-001 item 1, R6). Only a sentence
    # with no clause punctuation; the guards are in the extractor.
    PatternRule(
        r"^([^,;:]+?)\s+(if|provided(?:\s+that)?|providing(?:\s+that)?)\s+([^,;:]+)$",
        StatementType.CONDITIONAL,
        "extract_reversed_conditional",
        priority=74
    ),
    # "P unless Q", "Unless Q, P" (ruling L-23, V-073): ~Q > P, loading by
    # R6, one shape for every "unless". A bare-plural consequent is
    # quantified (ruling L-33, V-092). Q-001 item 4.
    PatternRule(
        r"^unless\s+(.+?),\s+(.+)$",
        StatementType.CONDITIONAL,
        "extract_fronted_unless",
        priority=75
    ),
    PatternRule(
        r"^([^,;:]+?)\s+unless\s+([^,;:]+)$",
        StatementType.CONDITIONAL,
        "extract_reversed_unless",
        priority=74
    ),
    PatternRule(
        r"^(.+?)\s+implies\s+(?:that\s+)?(.+)$",
        StatementType.CONDITIONAL,
        "extract_conditional",
        priority=70
    ),
    PatternRule(
        r"^whenever\s+(.+?)\s*,?\s+(.+)$",
        StatementType.CONDITIONAL,
        "extract_conditional",
        priority=70
    ),
    
    # Denial of existence: "X does not exist" → ~E!(x)
    PatternRule(
        r"^(?:the\s+)?(" + _TOK + r"(?:\s+" + _TOK + r")*?)\s+(?:does|do|did)\s+not\s+(exist)$",
        StatementType.SINGULAR_NEGATIVE,
        "extract_singular_negative",
        priority=101
    ),
    # "X does not exist in/on/outside/anywhere ...", "X, Y and Z do not exist
    # (...)" (ruling L-10; V-088, C008 P007, P212; also C003 P210, P230, C004
    # P279): ~E!(x) for each name, n. The trailing locative is not parsed;
    # names in it are entity candidates. Present tense only, and nothing
    # that ties the denial to a time ("did not yet exist" is L-41).
    # "X does not exist as a N, a M or a K (...)" (L-10; V-088, C009 P164,
    # P240): the "as" phrase is a list of noun phrases, so commas inside it
    # are allowed when the next piece starts with an article or "as".
    PatternRule(
        r"^(?:the\s+)?([^;:]+?)\s+(?:does|do)\s+not\s+exist(?:\s+((?:in|on|outside|anywhere|beyond|within|at|among|except|apart)\b[^,;:]*"
        r"|as\s+[^,;:]+(?:,\s+(?:(?:or|nor)\s+)?(?:a|an|as)\s+[^,;:]+)*))?$",
        StatementType.SINGULAR_NEGATIVE,
        "extract_denial_locative",
        priority=102
    ),
    # "Z did not yet exist" (ruling L-41, V-109): a temporal predicate, inner
    # negation, loaded, Z checked; not an L-10 denial.
    PatternRule(
        r"^(?:the\s+)?(" + _TOK + r"(?:\s+" + _TOK + r")*?)\s+(?:did|does|do|had)\s+not\s+yet\s+exist(?:ed)?(?:\s+[^,;:]*)?$",
        StatementType.SINGULAR_NEGATIVE,
        "extract_not_yet",
        priority=101
    ),
    # Sentence-level (outer) negation: "it is not the case that P" (defect CL).
    PatternRule(
        r"^it\s+is\s+(?:not\s+the\s+case|not\s+true|false)\s+that\s+(.+)$",
        StatementType.SINGULAR_NEGATIVE,
        "extract_outer_negation",
        priority=102
    ),
    # Biconditional (defect CL)
    PatternRule(
        r"^(.+?)\s+if\s+and\s+only\s+if\s+(.+)$",
        StatementType.CONDITIONAL,
        "extract_biconditional",
        priority=73
    ),
    # "Either P or Q" names its connective; it must win over the singular
    # patterns, which would otherwise swallow both clauses (defect CL).
    PatternRule(
        r"^either\s+(.+?)\s+or\s+(.+)$",
        StatementType.DISJUNCTION,
        "extract_disjunction",
        priority=69
    ),
    # Reported speech: the source is the subject of the main predication
    # and the reported content is parsed as well (ruling L-5).
    PatternRule(
        r"^according\s+to\s+(.+?),\s+(.+)$",
        StatementType.CONJUNCTION,
        "extract_reported",
        priority=72
    ),
    PatternRule(
        r"^(.+?)\s+(?:states?|stated|says?|said|reports?|reported|claims?|claimed|notes?|noted|"
        r"argues?|argued|asserts?|asserted|writes?|wrote|confirms?|confirmed|announces?|announced)"
        r"\s+that\s+(.+)$",
        StatementType.CONJUNCTION,
        "extract_reported",
        priority=72
    ),
    # "X is not a real N (in/on ...)" (ruling L-42, V-111): existence denial
    # as L-10, ~E!(x), n, whatever the noun. X must be a name; the trailing
    # place phrase is not parsed.
    PatternRule(
        r"^([^,;:]+?)\s+is\s+not\s+(?:a|an)\s+real\s+(\w[\w-]*(?:\s+(?!(?:in|on|at|within|anywhere|among|outside)\b)\w[\w-]*){0,2})"
        r"(?:\s+((?:in|on|at|within|anywhere|among|outside)\b[^,;:]*))?$",
        StatementType.SINGULAR_NEGATIVE,
        "extract_not_a_real",
        priority=66
    ),
    # Singular negative (must come before singular affirmative)
    PatternRule(
        r"^(?:the\s+)?(" + _TOK + r"(?:\s+" + _TOK + r")*?)\s+(?:is|are|was|were|has|had|does|did)\s+not\s+(?:a\s+|an\s+)?(" + _TOK + r"(?:\s+" + _TOK + r")*)$",
        StatementType.SINGULAR_NEGATIVE,
        "extract_singular_negative",
        priority=65
    ),
    PatternRule(
        r"^(?:the\s+)?(\w+(?:\s+\w+)*)\s+(?:isn't|aren't|doesn't|don't|hasn't|haven't)\s+(?:a\s+|an\s+)?(\w+(?:\s+\w+)*)$",
        StatementType.SINGULAR_NEGATIVE,
        "extract_singular_negative",
        priority=65
    ),
    
    # Singular affirmative
    PatternRule(
        r"^(?:the\s+)?(" + _TOK + r"(?:\s+" + _TOK + r")*?)\s+(?:is|are|was|were|has|had)\s+(?:a\s+|an\s+)?(" + _TOK + r"(?:\s+" + _TOK + r")*)$",
        StatementType.SINGULAR_AFFIRMATIVE,
        "extract_singular_affirmative",
        priority=60
    ),
    
    # Conjunction
    PatternRule(
        r"^(.+?)\s+and\s+(.+)$",
        StatementType.CONJUNCTION,
        "extract_conjunction",
        priority=40
    ),
    PatternRule(
        r"^both\s+(.+?)\s+and\s+(.+)$",
        StatementType.CONJUNCTION,
        "extract_conjunction",
        priority=45
    ),
    
    # Disjunction
    PatternRule(
        r"^(?:either\s+)?(.+?)\s+or\s+(.+)$",
        StatementType.DISJUNCTION,
        "extract_disjunction",
        priority=40
    ),
    
    # Property query
    PatternRule(
        r"^what\s+is\s+the\s+(\w+(?:\s+\w+)*)\s+of\s+(?:the\s+)?(\w+(?:\s+\w+)*)(?:\?)?$",
        StatementType.PROPERTY_QUERY,
        "extract_property_query",
        priority=50
    ),
]


# =============================================================================
# Formula Parser
# =============================================================================

class FormulaParser:
    """
    Parses natural language statements into NTP Formula AST.
    
    This parser uses pattern matching and heuristics to convert
    English statements into formal logical representations compatible
    with the Krampitz Load Analyzer.
    """
    
    def __init__(self):
        # Sort patterns by priority (descending)
        self.patterns = sorted(PATTERN_RULES, key=lambda p: -p.priority)
        self._var_counter = 0
    
    def _fresh_var(self) -> str:
        """Generate a fresh variable name."""
        self._var_counter += 1
        return f"x{self._var_counter}"
    
    def _reset_vars(self):
        """Reset variable counter for new parse."""
        self._var_counter = 0
    
    def _normalize(self, text: str) -> str:
        """Normalize input text for parsing."""
        # Lowercase
        text = text.lower().strip()
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove trailing punctuation (except ?)
        text = re.sub(r'[.!]+$', '', text)
        return text
    
    def _to_predicate_name(self, phrase: str) -> str:
        """Convert a phrase to a predicate name (PascalCase)."""
        words = phrase.strip().split()
        return ''.join(word.capitalize() for word in words)
    
    # Punctuation stripped from the ends of extracted subject tokens.
    # Internal hyphens and apostrophes are preserved (anti-inflammatory,
    # O'Brien).
    _TOKEN_EDGE_PUNCT = ".,;:!?\"'()[]{}"

    # Words that begin a capitalised run for orthographic reasons only
    # (sentence-initial position, quantifiers, articles). Used by the
    # entity candidate detector.
    _CANDIDATE_STOPWORDS = {
        "the", "a", "an", "if", "all", "no", "some", "every", "there",
        "what", "does", "do", "is", "are", "both", "either", "whenever",
        "it", "this", "that", "these", "those", "i", "not", "then",
        # Openers of the forms added in Q-001 items 1, 2 and 4.
        "neither", "nor", "nobody", "unless", "provided", "providing",
        # Quantifiers of L-20 and L-34 (sentence-initial capital only).
        "most", "many", "few", "several", "two", "three", "four", "five", "six", "seven",
        "eight", "nine", "ten", "eleven", "twelve", "twenty", "hundred",
        # Openers of L-36 to L-38 (sentence-initial capital only).
        "exactly", "fewer", "almost", "nearly",
    }

    def _clean_subject_token(self, token: str) -> str:
        """
        Normalise an extracted subject token (defect P1-A).

        Strips leading and trailing punctuation and collapses internal
        whitespace. Without this, fallback extraction captured tokens
        such as 'aspirin,' (with the comma), which then missed real
        E! Corpus entries and produced false refusals of verified
        entities.
        """
        token = token.strip().strip(self._TOKEN_EDGE_PUNCT)
        token = re.sub(r'\s+', ' ', token)
        return token.strip()

    def _to_subject_name(self, phrase: str) -> str:
        """Convert a phrase to a subject/constant name."""
        # Strip articles, then normalise the token edges (P1-A).
        phrase = re.sub(r'^(a|an|the)\s+', '', phrase.strip())
        return self._clean_subject_token(phrase)
    
    def parse(self, text: str) -> ParseResult:
        """
        Parse a natural language statement into an NTP formula.
        
        Args:
            text: Natural language statement
            
        Returns:
            ParseResult with formula (if successful) and metadata
        """
        self._reset_vars()
        original = text
        normalized = self._normalize(text)

        # A bracketed aside breaks every pattern (defect SX). Parse the
        # sentence without it and report the aside as unverified.
        asides = re.findall(r"\(([^()]*)\)", normalized)
        if asides:
            without = re.sub(r"\s*\([^()]*\)", "", normalized).strip()
            if without:
                result = self.parse(without if without.endswith("?") else without)
                result.original_text = original
                result.warnings.append(
                    f"Bracketed text {asides} removed to parse the sentence; "
                    f"its content was NOT parsed or verified."
                )
                result.entity_candidates = self._detect_entity_candidates(original, result.subjects)
                result.descriptive_subjects = self._flag_descriptive_subjects(original, result.subjects)
                self._note_removed_names(result, original, re.sub(r"\s*\([^()]*\)", "", original))
                return result

        cased_text = re.sub(r'[.!]+$', '', re.sub(r'\s+', ' ', original.strip()))

        # "A; B": two clauses joined by a semicolon are a conjunction (R5),
        # loaded when either part is. Before this the semicolon stayed inside
        # whatever pattern took A, so "If Hogwarts exists, it is a school;
        # Zarkon Industries is a company" read B as part of the conditional's
        # consequent, n-type, and Zarkon Industries went unchecked in default
        # mode (a false allow found by the queue run of 24 Dec, V-088). The
        # semicolon now ends A, whatever A is. Under a sentence-wide opener
        # ("It is not the case that A; B") the opener keeps scope over the
        # whole text and the conjunction is read inside it.
        semi = re.match(r"^([^;]*[^;\s])\s*;\s*(\S.*)$", cased_text)
        if semi and not self._OUTER_NEGATION_OPENER.match(cased_text):
            left = self.parse(semi.group(1))
            right = self.parse(semi.group(2))
            warnings = []
            parts = []
            for text_part, res, side in ((semi.group(1), left, "left"), (semi.group(2), right, "right")):
                if res.status == ParseStatus.FAILED or res.formula is None:
                    parts.append(Predicate(self._to_predicate_name(text_part), [self._fresh_var()]))
                    warnings.append(f"Could not parse {side} clause '{text_part}' of the semicolon")
                else:
                    parts.append(res.formula)
                    warnings.extend(res.warnings)
            subjects = list(dict.fromkeys(left.subjects + right.subjects))
            result = ParseResult(
                status=ParseStatus.SUCCESS if not warnings else ParseStatus.PARTIAL,
                formula=Conjunction(parts[0], parts[1]),
                statement_type=StatementType.CONJUNCTION,
                original_text=original,
                subjects=subjects,
                predicates=list(dict.fromkeys(left.predicates + right.predicates)),
                confidence=min(left.confidence, right.confidence) * 0.85,
                warnings=warnings,
                subject_guessed=left.subject_guessed or right.subject_guessed,
            )
            result.entity_candidates = self._detect_entity_candidates(original, result.subjects)
            result.descriptive_subjects = self._flag_descriptive_subjects(original, result.subjects)
            return result

        # "X does not exist, but / although / though B" where B speaks of X
        # again by a pronoun or an understood subject (ruling L-48, V-171,
        # V-196): ~E!(x) & B(x), e by R5, x checked.
        back = self._parse_denial_then_back_reference(cased_text, original)
        if back is not None:
            return back

        # "Only X is P", "Only X V-s ..." (ruling L-16 as revised, V-121):
        # P(x) & Ay(P(y) > y = x), loaded by R5, X checked. "Only" was read as
        # part of the name ("only socrates") and refused. The rest is parsed
        # without "Only"; the rule applies only when that gives exactly the
        # name X as its subject, so subject extraction is not changed.
        only = re.match(r"^Only\s+(?:the\s+)?([A-Z0-9].*)$", cased_text)
        if only and not self._OUTER_NEGATION_OPENER.match(cased_text):
            first = only.group(1).split()[0].strip(",.;:").lower()
            inner = self.parse(only.group(1)) if first not in self._CANDIDATE_STOPWORDS else None
            runs = self._name_runs(only.group(1)) if inner is not None else []
            if (inner is not None and inner.status != ParseStatus.FAILED and inner.formula is not None
                    and "E!" not in inner.predicates and len(inner.subjects) == 1 and runs
                    and inner.subjects[0] == self._to_subject_name(runs[0].lower())
                    and only.group(1).startswith(runs[0])):
                x = inner.subjects[0]
                f = inner.formula
                pname = (f.name if isinstance(f, Predicate) and len(f.subjects) == 1
                         else "OnlyClause")
                y = self._fresh_var()
                uniq = Universal(y, Implication(Predicate(pname, [y]), Predicate("Identical", [y, x])))
                result = ParseResult(
                    status=inner.status, formula=Conjunction(f, uniq), statement_type=StatementType.CONJUNCTION,
                    original_text=original, subjects=[x], predicates=list(dict.fromkeys(inner.predicates + ["Identical"])),
                    confidence=inner.confidence * 0.9,
                    warnings=list(inner.warnings) + ["'Only X' read as P(x) & Ay(P(y) > y = x) (L-16)."],
                    subject_guessed=inner.subject_guessed,
                )
                result.entity_candidates = self._detect_entity_candidates(original, result.subjects)
                result.descriptive_subjects = self._flag_descriptive_subjects(original, result.subjects)
                return result

        # "X is not real either", "Y did not visit Z either": the additive
        # "either" after a negation adds nothing to what is said, but it ended
        # up inside the predicate ("RealEither"), so "not real" was no longer
        # seen as a denial of existence (C007 P289). Removed, and said so.
        either = self._TRAILING_EITHER.match(cased_text)
        if (either and self._NEGATION_WORD.search(either.group(1))
                # "..., and Y did not either" is an ellipsis; the conjunction
                # rule rebuilds it, so "either" stays there.
                and not self._ELLIPTICAL_END.search(either.group(1))):
            result = self.parse(either.group(1))
            if result.status != ParseStatus.FAILED:
                result.original_text = original
                result.warnings.append("Additive 'either' after the negation removed to parse the sentence.")
                result.entity_candidates = self._detect_entity_candidates(original, result.subjects)
                result.descriptive_subjects = self._flag_descriptive_subjects(original, result.subjects)
                return result

        # "P, according to Y" and "X, according to Y, V ..." (rulings L-5,
        # L-25, L-26; V-088). Before this, the comma clause was cut off as an
        # aside, so the source was never checked and "X is not real,
        # according to Y" came out as a bare ~E!(x), n, and was allowed. Both
        # are rewritten to the leading form "According to Y, P", which the
        # reported-speech rule reads as Reports(Y) & P, loaded through the
        # source, with the subjects of P kept.
        fronted = self._front_according_to(cased_text)
        if fronted is not None:
            result = self.parse(fronted)
            if result.status != ParseStatus.FAILED:
                result.original_text = original
                result.warnings.append(
                    f"'according to' clause moved to the front to parse the sentence "
                    f"as reported speech: '{fronted}'."
                )
                result.entity_candidates = self._detect_entity_candidates(original, result.subjects)
                result.descriptive_subjects = self._flag_descriptive_subjects(original, result.subjects)
                return result

        # "A, as X and Y confirm", "A, as most handbooks confirm" (rulings
        # L-45 and L-49): reported speech with a plural reporting verb.
        plural = self._front_as_reported_plural(cased_text)
        if plural is not None:
            fronted_plural, class_sources = plural
            result = self.parse(fronted_plural)
            if result.status != ParseStatus.FAILED:
                result.original_text = original
                result.warnings.append(
                    f"Reported speech rewritten as '{fronted_plural}' to parse the sentence (L-45, L-49).")
                # A source that is not a name ("most handbooks", "scholars at
                # CERN") is a class term, not an entity. It stays in the
                # formula, which it loads, and is not looked up. Names inside
                # it are entity candidates.
                result.subjects = [s for s in result.subjects if s not in class_sources]
                result.entity_candidates = self._detect_entity_candidates(original, result.subjects)
                result.descriptive_subjects = self._flag_descriptive_subjects(original, result.subjects)
                return result

        # "As X notes, A" (ruling L-39, V-107) and "A is said
        # by X to P" (ruling L-40, V-108): reported speech as L-5, so they are
        # rewritten to "According to X, A" and both X and A are checked.
        reported = self._front_as_reported(cased_text)
        if reported is not None:
            result = self.parse(reported)
            if result.status != ParseStatus.FAILED:
                result.original_text = original
                result.warnings.append(
                    f"Reported speech rewritten as '{reported}' to parse the sentence (L-39, L-40).")
                result.entity_candidates = self._detect_entity_candidates(original, result.subjects)
                result.descriptive_subjects = self._flag_descriptive_subjects(original, result.subjects)
                return result

        reduction = self._reduce_uncommaed(cased_text)
        if reduction:
            main_clause, kind = reduction
            result = self.parse(main_clause)
            if result.status != ParseStatus.FAILED:
                result.original_text = original
                result.confidence = round(result.confidence * 0.9, 4)
                result.warnings.append(
                    f"{kind.capitalize()} removed to parse the main clause "
                    f"'{main_clause}'; its content was NOT parsed or verified."
                )
                result.entity_candidates = self._detect_entity_candidates(original, result.subjects)
                result.descriptive_subjects = self._flag_descriptive_subjects(original, result.subjects)
                self._note_removed_names(result, original, main_clause)
                return result

        # Try each pattern
        result = self._match_patterns(normalized, original)
        
        # No pattern matched: try reducing one inserted subordinate
        # clause to expose the main clause (defect P1-B). Applied only
        # when the full sentence matched no pattern, so constructions
        # that already parse are never touched.
        if result is None:
            reduction = self._reduce_parenthetical(normalized)
            if reduction:
                reduced_text, removed_clause = reduction
                # The main clause keeps its capitals (V-088, C008 P101). With
                # the full original passed here, the rules that need capitals
                # could not see the name: "Gandalf, who visits Rivendell,
                # never enters Hogwarts" fell to the universal "never" rule
                # and was read as n, so nothing was checked.
                reduced_cased = self._reduce_parenthetical_cased(original)
                reduced_result = self._match_patterns(
                    reduced_text,
                    reduced_cased if reduced_cased is not None and reduced_cased.lower() == reduced_text
                    else original)
                if reduced_result is not None:
                    reduced_result.original_text = original
                if reduced_result is None:
                    # Main clause has no copula pattern: take its subject
                    # from the main clause alone, never from the removed
                    # clause (defect SX).
                    reduced_result = self._fallback_parse(
                        reduced_text, original.split(",", 1)[0].strip(), allow_guess=False)
                    if reduced_result is not None:
                        reduced_result.original_text = original
                if reduced_result is not None:
                    reduced_result.confidence = round(reduced_result.confidence * 0.9, 4)
                    reduced_result.warnings.append(
                        f"Subordinate clause '{removed_clause}' removed to parse the "
                        f"main clause; the clause content was NOT parsed or verified "
                        f"(multi-clause claim extraction is a v0.2 research problem)."
                    )
                    result = reduced_result
                    self._note_removed_names(
                        result, original,
                        reduced_cased if reduced_cased is not None else original.split(",", 1)[0])
        
        # Still nothing: a short leading adverbial ("certainly, ...",
        # "in 1897, ...") or a trailing comma clause ("..., as sources
        # note") hid the main clause from the patterns (defect SX). Remove
        # it, parse the main clause, and say what was not parsed.
        if result is None:
            for reduced_text, removed, what in self._reduce_edges(normalized, original):
                piece = original.split(",", 1)
                main_original = (piece[1] if what == "leading adverbial" else piece[0]).strip()
                # The main clause keeps its capitals, so rules that need them
                # (a named subject before "never", L-13, V-088: C004 P074,
                # P243) can still see the name.
                reduced_result = self._match_patterns(reduced_text, main_original)
                if reduced_result is None:
                    reduced_result = self._fallback_parse(reduced_text, main_original, allow_guess=False)
                if reduced_result is not None:
                    reduced_result.original_text = original
                if reduced_result is not None:
                    if what != "leading adverbial":
                        reduced_result.confidence = round(reduced_result.confidence * 0.9, 4)
                    reduced_result.warnings.append(
                        f"{what.capitalize()} '{removed}' removed to parse the main clause; "
                        f"its content was NOT parsed or verified."
                    )
                    result = reduced_result
                    if what != "leading adverbial":
                        self._note_removed_names(result, original, main_original)
                    break

        # Still nothing: fall back to token guessing
        if result is None:
            result = self._fallback_parse(normalized, original)

        # Possessive and conjoined subjects (defect SX).
        self._refine_subjects(result)
        
        # Annotation choke point (defects P1-C and P1-D): every result,
        # whichever path produced it, is annotated with embedded entity
        # candidates and descriptive-subject flags before it leaves the
        # parser.
        result.entity_candidates = self._detect_entity_candidates(original, result.subjects)
        result.descriptive_subjects = self._flag_descriptive_subjects(original, result.subjects)
        return result
    
    _TRAILING_EITHER = re.compile(r"^(?!either\b)(.*\S)\s+either$", re.IGNORECASE)
    _NEGATION_WORD = re.compile(r"\b(?:not|never|no)\b|n't\b", re.IGNORECASE)
    _ELLIPTICAL_END = re.compile(
        r"(?:\b(?:not|is|are|was|were|does|do|did|has|have|had|can|could|will|would)|n't)$", re.IGNORECASE)
    _NONEXISTENCE_PREDICATES = {"real", "existent", "actual", "exist", "in existence"}
    # Words that show a captured "subject" is really a clause.
    _CLAUSE_WORDS = re.compile(r"\b(?:if|then|that|exists?|either|whenever|not)\b")

    def _no_match(self, original: str) -> 'ParseResult':
        """A result that tells _match_patterns to try the next rule."""
        return ParseResult(status=ParseStatus.FAILED, formula=None,
                           statement_type=StatementType.UNKNOWN, original_text=original,
                           subjects=[], predicates=[], confidence=0.0)

    def extract_quantified_generic(self, match: re.Match, original: str,
                                   stmt_type: StatementType) -> 'ParseResult':
        """'Every S verbs ...', 'No S verb ...', 'Some S verb ...'."""
        if self._g(match, 1)[:1].isupper():
            # "All Blacks ...": a name, not a quantifier.
            return self._no_match(original)
        subject_class = self._to_predicate_name(match.group(1))
        predicate = self._to_predicate_name(match.group(2))
        var = self._fresh_var()
        if stmt_type == StatementType.PARTICULAR_AFFIRMATIVE:
            formula: Formula = Existential(var, Conjunction(
                Predicate(subject_class, [var]), Predicate(predicate, [var])))
        elif stmt_type == StatementType.UNIVERSAL_NEGATIVE:
            formula = Universal(var, Implication(
                Predicate(subject_class, [var]), Negation(Predicate(predicate, [var]))))
        else:
            formula = Universal(var, Implication(
                Predicate(subject_class, [var]), Predicate(predicate, [var])))
        return ParseResult(status=ParseStatus.SUCCESS, formula=formula, statement_type=stmt_type,
                           original_text=original, subjects=[subject_class],
                           predicates=[subject_class, predicate], confidence=0.8)

    # --- Clauses and openers written without commas (Block 3c) -----------
    _NAME = r"((?:The\s+)?[A-Z0-9]\S*(?:\s+(?:of|the|for|de|van|von|zu|o|and)\b|\s+[A-Z0-9]\S*)*)"
    _AUX = r"(?:is|was|are|were|has|had)"
    _UNCOMMAED = [
        (re.compile(r"^Having\s+been\s+\w+\s+(.+)$"), "{0}", "leading participle"),
        (re.compile(r"^(?:" + "|".join(_ADVERB_OPENERS) + r")\s+([A-Z].+)$", re.IGNORECASE), "{0}", "leading adverb"),
        (re.compile(r"^(?:In|By|During|After|Before|Since)\s+\d{4}\s+(.+)$"), "{0}", "leading date"),
        (re.compile(r"^Although\s+(.+?)\s+" + _AUX + r"\s+\S+(?:\s+\S+)?\s+(?:it|he|she|they)\s+(.+)$"),
         "{0} {1}", "concessive clause"),
        (re.compile(r"^" + _NAME + r"\s+(?:which|who|whom|whose|that|although|though|while|being|an?)\s+.+\s+(" + _AUX + r"\b.*)$"),
         "{0} {1}", "interpolated clause"),
    ]

    _TRAILING_ACCORDING = re.compile(r"^(?!according\b)(.+?),\s+according\s+to\s+([^,]+)$", re.IGNORECASE)
    _OUTER_NEGATION_OPENER = re.compile(r"^it\s+is\s+(?:not\s+the\s+case|not\s+true|false)\s+that\b", re.IGNORECASE)
    _MID_ACCORDING = re.compile(r"^(?!according\b)([^,]+?),\s+according\s+to\s+([^,]+?),\s+(.+)$", re.IGNORECASE)

    def _front_according_to(self, cased: str) -> Optional[str]:
        """
        'P, according to Y' -> 'According to Y, P' and 'X, according to Y,
        V ...' -> 'According to Y, X V ...' (L-5, L-25). Only the comma forms:
        without a comma ('Ethanol exists according to the terminology used
        here') the end of the source is not marked and the sentence is left
        as it was. Returns None when neither form applies.

        A sentence that opens with sentential negation ("It is not the case
        that P, according to Y") is not fronted here; the outer-negation rule
        takes it first and its content "P, according to Y" is fronted on the
        recursive parse, so the negation takes wide scope: ~(Reports(Y) & P),
        n. Which scope is right is a convention no L-ruling settles
        (RULINGS_QUEUE.md, V088-Q1); this keeps the reading the engine had
        before for these sentences (n) until it is ruled.
        """
        if self._OUTER_NEGATION_OPENER.match(cased):
            return None
        m = self._MID_ACCORDING.match(cased)
        if m:
            return f"According to {m.group(2).strip()}, {m.group(1).strip()} {m.group(3).strip()}"
        m = self._TRAILING_ACCORDING.match(cased)
        if m:
            return f"According to {m.group(2).strip()}, {m.group(1).strip()}"
        return None

    # Reporting verbs of "As X notes, A" (L-39). A closed list: anything else
    # ("As Wellington grew, ...") is not reported speech and is left alone.
    _AS_REPORT_VERBS = (
        r"(?:notes|noted|says|said|states|stated|reports|reported|confirms|confirmed|records|"
        r"recorded|observes|observed|explains|explained|argues|argued|writes|wrote|claims|claimed|"
        r"mentions|mentioned|remarks|remarked|acknowledges|acknowledged|points\s+out|pointed\s+out)")
    # A perfect auxiliary may stand before the reporting verb ("As X has
    # noted", "A, as X has made clear"): the same reported speech in another
    # tense. Without it C011 P157 "Quellium is not real, as the Westmere Audit
    # Office has made clear." stayed a bare ~E!(x), n, with the source never
    # checked (a false allow under NTP, V-088).
    _AS_PERFECT = r"(?:(?:has|have|had)\s+)?"
    _AS_FRONTED = re.compile(r"^as\s+([^,]+?)\s+" + _AS_PERFECT + _AS_REPORT_VERBS + r",\s+(.+)$",
                             re.IGNORECASE)
    # L-45: "A, as X confirms", "A, as X makes clear", "A, as X reports". The
    # main clause A holds no comma, so the trailing clause is the whole rest.
    _AS_TRAILING = re.compile(
        r"^(?!as\b)([^,]+),\s+as\s+([^,]+?)\s+" + _AS_PERFECT + r"(?:" + _AS_REPORT_VERBS[3:-1]
        + r"|makes\s+clear|made\s+clear|makes\s+plain|made\s+plain)$", re.IGNORECASE)
    _SAID_BY = re.compile(
        r"^(.+?)\s+(is|are|was|were)\s+said\s+by\s+([^,]+?)\s+to\s+(have|be|\w+)\b\s*([^,]*)$",
        re.IGNORECASE)

    def _as_source_ok(self, source: str) -> bool:
        """A source of 'As X notes' is a noun phrase: at most eight words,
        no clause word, no auxiliary."""
        words = source.split()
        return (0 < len(words) <= 8 and not self._CLAUSE_WORDS.search(source.lower())
                and not any(w.lower() in _AUXILIARIES for w in words))

    def _front_as_reported(self, cased: str) -> Optional[str]:
        """
        'As X notes, A' -> 'According to X, A' (L-39);
        'Y is said by X to have V-ed Z' -> 'According to X, Y has V-ed Z'
        (L-40). None when none of the forms applies. A sentence that opens
        with sentential negation is left to the outer-negation rule, as for
        'according to' (L-35).
        """
        if self._OUTER_NEGATION_OPENER.match(cased):
            return None
        m = self._AS_FRONTED.match(cased)
        if m and self._as_source_ok(m.group(1)):
            return f"According to {m.group(1).strip()}, {m.group(2).strip()}"
        # The trailing form "A, as X confirms / makes clear / reports" (ruling
        # L-45, V-116): reported speech as L-39 and L-26, so it is rewritten
        # the same way and both X and A are checked.
        m = self._AS_TRAILING.match(cased)
        if m and self._as_source_ok(m.group(2)):
            return f"According to {m.group(2).strip()}, {m.group(1).strip()}"
        m = self._SAID_BY.match(cased)
        if m and self._as_source_ok(m.group(3)):
            subject, aux, source, verb, rest = (g.strip() for g in m.groups())
            past = aux.lower() in ("was", "were")
            plural = aux.lower() in ("are", "were")
            if verb.lower() == "have":
                finite = "had" if past else ("have" if plural else "has")
            elif verb.lower() == "be":
                finite = aux
            else:
                finite = f"{'did' if past else ('do' if plural else 'does')} {verb}"
            return f"According to {source}, {subject} {finite} {rest}".strip()
        return None

    # True while a part of a conditional, "unless", "either ... or" or "if and
    # only if" is parsed. The two rules below were made for asserted clauses;
    # no ruling takes up a reported or repeated denial inside one of these, so
    # there the earlier reading is kept. Sentential negation is not in this
    # list: it has wide scope, ~(A & B), as for "A; B" and L-35, so a sentence
    # and its negation always differ in loading (R2).
    _unasserted: bool = False

    def _parse_unasserted(self, text: str) -> 'ParseResult':
        """parse() for a part of a conditional, disjunction or biconditional."""
        before, self._unasserted = self._unasserted, True
        try:
            return self.parse(text)
        finally:
            self._unasserted = before

    # --- Plural reporting verbs in "A, as X ..." (L-45, L-49; V-195) -------
    # The verb list of _AS_TRAILING holds only singular and past forms, so "as
    # Socrates and Aristotle confirm" was split at "and" into two conjuncts
    # and "as most handbooks confirm" was cut off as a trailing clause; in
    # both the denial "Zarkonite does not exist" stayed unloaded and
    # Zarkonite was never looked up (false allows in 0.2.0).
    # The first group are verbs only; the second are also nouns ("as in the
    # annual report"), so they need a source that can be their subject.
    _AS_PLURAL_VERBS = (r"confirm|say|observe|explain|argue|write|acknowledge|point\s+out|"
                        r"make\s+clear|make\s+plain")
    _AS_PLURAL_NOUN_VERBS = r"note|state|report|record|claim|mention|remark"
    _AS_TRAILING_PLURAL = re.compile(
        r"^(?!as\b)([^,]+),\s+as\s+(.+?)\s+(?:(?:" + _AS_PLURAL_VERBS + r")|(" + _AS_PLURAL_NOUN_VERBS + r"))$",
        re.IGNORECASE)
    # First words that show the "as" phrase is not "source + verb": a
    # preposition, a participle ("as stated in the report"), "as far as".
    _AS_NOT_A_SOURCE = {
        "in", "on", "at", "by", "per", "of", "with", "for", "from", "to", "under", "part", "far",
        "long", "soon", "much", "well", "often", "if", "though", "such", "is", "are", "was", "were",
        "shown", "given", "seen", "set", "found", "written", "known", "stated", "noted", "reported",
        "recorded", "claimed", "mentioned", "described", "listed", "explained", "confirmed",
    }
    # Last words of the source that make a following "report", "record" ... a noun.
    _BEFORE_A_NOUN = {
        "a", "an", "the", "this", "that", "its", "his", "her", "their", "our", "my", "your",
        "of", "in", "on", "at", "by", "per", "from", "for", "with", "to", "and", "or", "no", "any",
        "every", "each",
    }

    def _front_as_reported_plural(self, cased: str) -> Optional[Tuple[str, List[str]]]:
        """
        'A, as X and Y confirm' -> 'According to X, according to Y, A' and
        'A, as most handbooks confirm' -> 'According to most handbooks, A'
        (L-45, L-49). Returns (rewritten sentence, sources that are not
        names), or None when the form does not apply. Each source is a noun
        phrase under the same test as the singular form.
        """
        if self._unasserted or self._OUTER_NEGATION_OPENER.match(cased):
            return None
        m = self._AS_TRAILING_PLURAL.match(cased)
        if not m:
            return None
        main, source, noun_verb = m.group(1).strip(), m.group(2).strip(), m.group(3)
        # "both X and Y confirm", "X and Y both confirm"
        source = re.sub(r"^both\s+", "", source, flags=re.IGNORECASE)
        source = re.sub(r"\s+(?:both|all|also|now)$", "", source, flags=re.IGNORECASE)
        parts = [p for p in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", source) if p]
        if not parts or parts[0].split()[0].lower() in self._AS_NOT_A_SOURCE:
            return None
        if noun_verb:
            last = parts[-1].split()[-1].lower()
            if last in self._BEFORE_A_NOUN or re.search(r"['’]s$", last):
                return None
            # "as an official record": a singular indefinite does not take
            # the plural verb; "a few", "a number of" do.
            if any(re.match(r"^an?\s+(?!few\b|number\s+of\b|majority\s+of\b)", p, re.IGNORECASE) for p in parts):
                return None
        if not all(self._as_source_ok(p) for p in parts):
            return None
        # "All whales are mammals, as most handbooks confirm": a quantified
        # clause in a sentence that names nothing. There is no name to look
        # up, so the reading stays as it was.
        if not self._name_runs(cased) and self.parse(main).statement_type.name.startswith(
                ("UNIVERSAL", "PARTICULAR")):
            return None
        class_sources = [self._to_subject_name(p.lower()) for p in parts if not self._is_named_phrase(p.split())]
        openers = ", ".join([f"According to {parts[0]}"] + [f"according to {p}" for p in parts[1:]])
        return f"{openers}, {main}", class_sources

    # --- A denial followed by a clause about the denied name (L-48) --------
    _DENIAL_THEN = re.compile(r"^([^;:]+?),?\s+(but|(?:even\s+)?(?:although|though))\s+([^;:]+)$", re.IGNORECASE)
    _BACK_SUBJECT = re.compile(r"^(?:he|she|it|they)\b(?!['’])", re.IGNORECASE)
    _BACK_POSSESSIVE = re.compile(r"^(?:his|her|its|their)\b", re.IGNORECASE)
    _BACK_INSIDE = re.compile(r"\b(?:he|she|it|him|her|his|its)\b", re.IGNORECASE)
    _BACK_INSIDE_PLURAL = re.compile(r"\b(?:they|them|their)\b", re.IGNORECASE)
    # Words that take an embedded claim. A pronoun inside that claim does not
    # load the denied name (V-171: "makes no claim that it does").
    _CLAIM_WORD = (
        r"(?:claim|believe|think|say|state|report|suppose|insist|maintain|argue|suggest|imagine|hope|"
        r"pretend|assume|deny|doubt|feel|agree|swear|note|assert|confirm|announce|dream|fancy|fear|"
        r"suspect|know|hold|write|wish)(?:s|d|ed)?"
        r"|believes|denie[sd]|thought|said|held|knew|known|felt|wrote|written|swore|belief|idea|theory|"
        r"rumour|view|suggestion|evidence|assertion|sign|proof|sure|certain|clear|true|false|possible|"
        r"likely|obvious|convinced|aware")
    _FINITE_AUX = (r"(?:is|are|was|were|has|have|had|does|do|did|will|would|can|could|may|might|must|"
                   r"exists?|existed|lives?|lived)")
    _EMBEDDED_CLAIM = re.compile(
        r"\b(?:" + _CLAIM_WORD + r")\s+(?:(?:that|whether|if)\b"
        r"|(?:he|she|it|they)\s+(?:\w+ly\s+)?" + _FINITE_AUX + r"\b"
        r"|(?:his|her|its|their)\s+(?:[\w-]+\s+){1,3}?" + _FINITE_AUX + r"\b).*$", re.IGNORECASE)
    # "it is widely believed that ...", "it is raining": "it" stands for nothing.
    _EXPLETIVE_IT = re.compile(
        r"^it\s+(?:(?:is|was|has\s+been|may\s+be|might\s+be|could\s+be|seems|appears|remains|happens)\b"
        r"(?:\s+[\w-]+){0,4}?\s+(?:that|whether)\b|(?:is|was)\s+(?:raining|snowing)\b)", re.IGNORECASE)
    # Words that open a noun phrase, so a clause that starts with any other
    # lower-case word and a plural noun has a bare-plural subject (L-21).
    _NP_OPENERS = {
        "the", "a", "an", "this", "that", "these", "those", "his", "her", "its", "their", "our", "my",
        "your", "most", "many", "several", "some", "two", "three", "four", "five", "six", "seven",
        "eight", "nine", "ten", "eleven", "twelve", "both", "each", "one", "there", "almost", "nearly",
        "exactly", "at",
    }
    _BACK_ADVERBS = {"also", "still", "often", "now", "once", "long", "later", "sometimes", "always"}
    _UNDERSTOOD_FINITE = {"is", "was", "has", "had", "appears", "appeared", "remains", "remained",
                          "features", "featured", "are", "were", "have", "does", "did"}

    @staticmethod
    def _is_pure_denial(formula: Optional[Formula]) -> bool:
        """~E!(x), or a conjunction of nothing but such denials."""
        if isinstance(formula, Conjunction):
            return FormulaParser._is_pure_denial(formula.left) and FormulaParser._is_pure_denial(formula.right)
        return (isinstance(formula, Negation) and isinstance(formula.operand, Predicate)
                and formula.operand.name == "E!")

    def _understood_subject(self, clause: str) -> bool:
        """
        Whether the clause after 'although' / 'though' / 'but' has no subject
        of its own: 'is often mentioned in novels', 'widely cited', 'famous',
        'popular with readers'. Anything less clear is not taken.
        """
        words = clause.split()
        while len(words) > 1 and (words[0].lower() in self._BACK_ADVERBS
                                  or (words[0].islower() and words[0].endswith("ly"))):
            words = words[1:]
        first = words[0]
        if not first.islower():
            return False
        if first in self._UNDERSTOOD_FINITE:
            return len(words) > 1
        if any(w.lower() in _AUXILIARIES or w.lower() in self._IRREGULAR_PAST for w in words[1:]):
            return False
        nexts = {"in", "on", "at", "by", "with", "among", "to", "from", "for", "as", "and", "throughout"}
        if len(words) > 1 and words[1].lower() not in nexts:
            return False
        if re.fullmatch(self._PARTICIPLE, first):
            return True
        return (first not in self._NP_OPENERS | self._CANDIDATE_STOPWORDS | nexts
                and first not in {"only", "not", "never"} and (not first.endswith("s") or first.endswith("ous")))

    def _parse_denial_then_back_reference(self, cased: str, original: str) -> Optional['ParseResult']:
        """
        'X does not exist, but / although / though B' with B about X again
        (ruling L-48; V-171, V-196): ~E!(x) & B(x), loaded by R5, x checked.

        Before this, B was cut off as a trailing clause whenever it opened
        with a pronoun or stood after 'although' or 'though', and the
        sentence stayed a bare ~E!(x), n, with x never looked up (false
        allows in 0.2.0). Applied only when A is nothing but a denial of
        existence and B refers back to the denied name: by a personal or
        possessive pronoun, or by having no subject of its own. None, and the
        sentence is read as before, when
          - B has no such reference ("though Wellington has a school");
          - the pronoun stands inside an embedded claim ("claims that it
            does"), or B is a generic or otherwise not loaded (V-171);
          - the pronoun is 'it' without reference ("it is believed that").
        """
        if (self._unasserted or self._OUTER_NEGATION_OPENER.match(cased)
                or self._CONDITIONAL_OPENER.match(cased)):
            return None
        m = self._DENIAL_THEN.match(cased)
        if not m:
            return None
        main, clause = m.group(1).strip(), m.group(3).strip()
        if self._CONDITIONAL_OPENER.match(clause):
            return None      # "but if it existed, ...", "but no map ...": n (R6, L-8)
        left = self.parse(main)
        if left.status == ParseStatus.FAILED or not left.subjects or not self._is_pure_denial(left.formula):
            return None
        denied = list(left.subjects)

        asserted = self._EMBEDDED_CLAIM.sub("", clause)
        if self._EXPLETIVE_IT.match(clause):
            return None
        own_subject = False      # B has a subject other than the denied name
        rest = None              # B after a pronoun that is its subject
        pronoun = self._BACK_SUBJECT.match(clause) or self._BACK_POSSESSIVE.match(clause)
        if pronoun:
            rest = clause[pronoun.end():].strip()
            possessive = self._BACK_POSSESSIVE.match(clause) is not None
        elif self._understood_subject(clause):
            rest, possessive = clause, False
        elif self._BACK_INSIDE.search(asserted):
            own_subject = True
        else:
            inside = self._BACK_INSIDE_PLURAL.search(asserted)
            # "chemists kept their notes": a plural inside B is the nearer
            # antecedent of "they" when only one name is denied.
            if not inside or (len(denied) == 1 and re.search(
                    r"\b\w{2,}(?<!s)s\b", asserted[:inside.start()])):
                return None
            own_subject = True
        if rest is not None and not rest:
            return None

        # Read B with the denied name in place of the pronoun, to see
        # whether it is loaded.
        if own_subject:
            words = clause.split()
            if words[0].islower() and words[0] not in self._NP_OPENERS and any(
                    re.search(r"[^s]s$", w) for w in words[:3]):
                return None      # bare-plural subject: a generic, n (L-21, L-8)
            right = self.parse(clause)
        else:
            names = []
            for name in denied:
                found = re.search(re.escape(name), main, re.IGNORECASE)
                names.append(found.group(0) if found else name)
            subject = " and ".join(names) + ("'s" if possessive else "")
            right = self.parse(f"{subject} {rest}")
        if (right.formula is not None
                and KrampitzAnalyzer().analyze(right.formula).characteristic == Characteristic.N):
            return None

        # B(x): the clause as one predicate of the denied name, together with
        # its own subjects where it has any (class terms are not subjects).
        subjects = list(denied)
        if own_subject:
            subjects += [s for s in right.subjects if s not in right.predicates
                         and s not in denied and not self._BACK_INSIDE.fullmatch(s)]
        predicate = self._to_predicate_name(re.sub(r"[,.]", "", clause))
        result = ParseResult(
            status=ParseStatus.PARTIAL,
            formula=Conjunction(left.formula, Predicate(predicate, subjects)),
            statement_type=StatementType.CONJUNCTION,
            original_text=original,
            subjects=subjects,
            predicates=["E!", predicate],
            confidence=round(left.confidence * 0.85, 4),
            warnings=list(left.warnings) + [
                f"'{clause}' read as a predication on the denied name {denied} (L-48); "
                f"only its names are verified, not what it says."],
            subject_guessed=left.subject_guessed or (own_subject and right.subject_guessed),
            removed_clause_names=list(left.removed_clause_names),
        )
        result.entity_candidates = self._detect_entity_candidates(original, result.subjects)
        result.descriptive_subjects = self._flag_descriptive_subjects(original, result.subjects)
        return result

    def _reduce_uncommaed(self, cased: str) -> Optional[Tuple[str, str]]:
        """
        Reduce a sentence whose subordinate clause or opener carries no
        comma ("Aspirin which is listed in the index is also discussed").
        Works on the text with its capitals, because the leading name is
        recognised by them. Returns (main clause, kind) or None.
        """
        if "," in cased:
            return None
        for rx, template, kind in self._UNCOMMAED:
            m = rx.match(cased)
            if m:
                return template.format(*m.groups()), kind
        return None

    def uncommaed_reported_splits(self, text: str) -> Optional[List[Tuple[str, str, str]]]:
        """
        'According to X Y is P' with no comma (ruling L-14, V-058).

        Returns None when the construction does not apply. Otherwise every
        way of cutting the name run after 'According to' into a source X and
        a content name Y, as (source, content name, sentence rewritten with
        the comma). The parser cannot tell which cut is right; the caller
        keeps only cuts where both parts are corpus names and refuses unless
        exactly one remains.
        """
        cased = re.sub(r'\s+', ' ', text.strip())
        if "," in cased:
            return None
        m = re.match(r"^according\s+to\s+(.+)$", cased, re.IGNORECASE)
        if not m:
            return None
        tokens = m.group(1).split(" ")
        article = ""
        if tokens and tokens[0].lower() in ("the", "a", "an"):
            article, tokens = tokens[0] + " ", tokens[1:]
        run: List[str] = []
        for tok in tokens:
            word = tok.strip("\"'“”‘’.!?")
            if word[:1].isupper() or (run and (word[:1].isdigit() or word.lower() in self._NAME_PARTICLES)):
                run.append(tok)
                if word != tok:
                    break
            else:
                break
        while run and run[-1].lower() in self._NAME_PARTICLES:
            run.pop()
        rest = tokens[len(run):]
        splits: List[Tuple[str, str, str]] = []
        for i in range(1, len(run)):
            if not run[i][:1].isupper() or run[i - 1].lower() in self._NAME_PARTICLES:
                continue
            source = " ".join(run[:i])
            content_name = " ".join(run[i:]).strip("\"'“”‘’.!?")
            rewritten = f"According to {article}{source}, " + " ".join(run[i:] + rest)
            splits.append((source, content_name, rewritten))
        return splits

    _cased_current: Optional[str] = None

    def _g(self, match: re.Match, index: int) -> str:
        """Group text with the original capitalisation where it is known."""
        cased = self._cased_current
        if cased is not None and match.start(index) >= 0:
            return cased[match.start(index):match.end(index)]
        return match.group(index)

    def _match_patterns(self, normalized: str, original: str) -> Optional[ParseResult]:
        """
        Run the pattern table against normalised text.
        Returns None when no pattern produces a usable result.
        """
        # Sub-clauses handed to a recursive parse keep the capitalisation of
        # the original text, so names inside them are still recognisable.
        cased = re.sub(r'[.!]+$', '', re.sub(r'\s+', ' ', original.strip()))
        self._cased_current = cased if cased.lower() == normalized else None
        for rule in self.patterns:
            match = re.match(rule.pattern, normalized, re.IGNORECASE)
            if match:
                extractor = getattr(self, rule.extractor, None)
                if extractor:
                    result = extractor(match, original, rule.statement_type)
                    if result.status in (ParseStatus.SUCCESS, ParseStatus.PARTIAL):
                        return result
        return None
    
    _LEADING_ADVERBIAL = re.compile(r"^([^,]+),\s+(.+)$")
    _TRAILING_CLAUSE = re.compile(r"^([^,]+),\s+([^,]+)$")

    def _reduce_edges(self, normalized: str, original: str):
        """
        Yield (reduced_text, removed_text, kind) candidates for a sentence
        whose main clause is hidden behind a leading adverbial or a
        trailing comma clause (defect SX).

        A leading segment counts as an adverbial only if it is short (at
        most three words) and names nothing: after the sentence-initial
        word, it contains no capitalised word in the original text. So
        'Certainly, ...' and 'In 1897, ...' are removed, while
        'Aspirin, ...' and 'According to the Royal Society, ...' are not.
        """
        m = self._LEADING_ADVERBIAL.match(normalized)
        if m:
            lead = m.group(1)
            lead_original = original.strip()[:len(lead)]
            words = lead_original.split()
            names_something = any(w[:1].isupper() for w in words[1:])
            first_is_name = len(words) == 1 and words[0].lower() not in self._ADVERBIAL_OPENERS \
                and not words[0].lower().endswith("ly")
            # A fronted concessive phrase ("Contrary to the plaque in the
            # corridor, ...", "Despite the stories told locally, ...") is an
            # adverbial of any length. It is removed only when it names
            # nothing, so no entity leaves the check (Block 3c, C001 P223).
            concessive = self._CONCESSIVE_OPENER.match(lead) is not None
            if (len(words) <= 3 or concessive) and not names_something and not first_is_name:
                yield m.group(2), lead, "leading adverbial"
        m = self._TRAILING_CLAUSE.match(normalized)
        if m:
            yield m.group(1), m.group(2), "trailing clause"

    # A sentence opened by a conditional or temporal-conditional connective:
    # the comma ends the antecedent, and what follows is the consequent of a
    # conditional, n by R6, not a removed aside. A sentence opened by a
    # universal or negative quantifier ("Nobody who works at X ...", L-22;
    # "All S who ...", L-8): the removed relative clause is the restrictor, the
    # antecedent of an n-type quantified conditional, likewise not an aside.
    _CONDITIONAL_OPENER = re.compile(
        r"^(?:whenever|if|when|unless|provided|providing|once|every\s+time|as\s+long\s+as"
        r"|nobody|no\s+one|no-one|none|no|every|everyone|everybody|all|any|anyone|anybody)\b", re.IGNORECASE)

    def _note_removed_names(self, result: 'ParseResult', original: str, kept: str) -> None:
        """
        Record on the result the names that stood only in text removed to
        reach the main clause (V-116, V-088). Before this, "Hogwarts does not
        exist, but Gandalf is a wizard" and "Ankh-Morpork is not real, as the
        Thornbury Site Register makes clear" (C010 P170) were read as a bare
        n-type denial and the removed names were never looked up. Names are
        the candidates of the whole sentence that do not occur in the kept
        main clause. Nothing is recorded for a conditional opener (R6).
        """
        if self._CONDITIONAL_OPENER.match(original.strip()):
            return
        kept_lc = {c.lower() for c in self._name_runs(kept)}
        for name in self._detect_entity_candidates(original, result.subjects):
            if name.lower() not in kept_lc and name not in result.removed_clause_names:
                result.removed_clause_names.append(name)

    # Single words that open a sentence as an adverbial without ending in -ly.
    _ADVERBIAL_OPENERS = {"indeed", "however", "moreover", "today", "now", "then", "thus", "hence", "still", "yet"}
    # Concessive openers that introduce an adverbial phrase, not a clause.
    _CONCESSIVE_OPENER = re.compile(r"^(?:contrary\s+to|despite|in\s+spite\s+of|notwithstanding)\s+\S")

    def _refine_subjects(self, result: 'ParseResult') -> None:
        """
        Two subject shapes the patterns pass through whole (defect SX):

        - possessive, "X's history ...": the possessor X is what must
          exist, so X becomes the subject and the result says so;
        - conjoined, "X and Y are ...": both X and Y are subjects.

        Only an elementary predication (one predicate over one subject) is
        refined; compound formulas are left as parsed.
        """
        formula = result.formula
        if (isinstance(formula, InnerNegation) and isinstance(formula.operand, Predicate)
                and len(result.subjects) == 1 and " and " in f" {result.subjects[0]} "):
            # "X and Y have never P" (C001 P259): the denial holds of each
            # conjunct, ~P(x) & ~P(y), each an inner negation (L-1, L-13).
            name = formula.operand.name
            parts = [self._to_subject_name(p) for p in re.split(r"\s+and\s+", result.subjects[0])]
            parts = [p for p in parts if p]
            if len(parts) >= 2:
                conj: Formula = InnerNegation(Predicate(name, [parts[0]]))
                for part in parts[1:]:
                    conj = Conjunction(conj, InnerNegation(Predicate(name, [part])))
                result.formula = conj
                result.subjects = parts
                result.statement_type = StatementType.CONJUNCTION
            return
        if not isinstance(formula, Predicate) or len(result.subjects) != 1:
            return
        subject = result.subjects[0]
        m = re.match(r"^(.+?)['’]s(?:\s+\S+(?:\s+\S+)?)?$", subject)
        if m:
            owner = self._to_subject_name(m.group(1))
            result.formula = Predicate(formula.name, [owner])
            result.subjects = [owner]
            result.warnings.append(
                f"Possessive subject '{subject}' reduced to its possessor '{owner}'; "
                f"only the possessor is verified."
            )
            return
        if " and " in f" {subject} ":
            parts = [self._to_subject_name(p) for p in re.split(r"\s+and\s+", subject)]
            parts = [p for p in parts if p]
            if len(parts) >= 2:
                conj: Formula = Predicate(formula.name, [parts[0]])
                for part in parts[1:]:
                    conj = Conjunction(conj, Predicate(formula.name, [part]))
                result.formula = conj
                result.subjects = parts
                result.statement_type = StatementType.CONJUNCTION

    _PARENTHETICAL = re.compile(r"^([^,]+?),\s+([^,]+?),\s+(.+)$")
    
    def _reduce_parenthetical(self, normalized: str) -> Optional[Tuple[str, str]]:
        """
        Remove one comma-delimited subordinate clause inserted between
        the subject and the main verb (defect P1-B).

        'aspirin, discovered in 1897, is an analgesic' matched no
        pattern and fell to token guessing. Reducing it to the main
        clause 'aspirin is an analgesic' lets the established patterns
        handle it. The removed clause is returned so the caller can
        surface it as unparsed and unverified; the clause content is
        never silently accepted.
        """
        m = self._PARENTHETICAL.match(normalized)
        if not m:
            return None
        reduced = re.sub(r'\s+', ' ', f"{m.group(1)} {m.group(3)}").strip()
        return reduced, m.group(2)

    def _reduce_parenthetical_cased(self, original: str) -> Optional[str]:
        """The same reduction as _reduce_parenthetical, on the text with its
        capitals (the pattern holds no letters, so it cuts at the same
        commas). None if it does not apply."""
        cased = re.sub(r'[.!]+$', '', re.sub(r'\s+', ' ', original.strip()))
        m = self._PARENTHETICAL.match(cased)
        if not m:
            return None
        return re.sub(r'\s+', ' ', f"{m.group(1)} {m.group(3)}").strip()

    # Lower-case words that may sit inside a proper name ("Treaty of
    # Waitangi", "Te Tiriti o Waitangi", "Humboldt-Universität zu Berlin").
    _NAME_PARTICLES = {"of", "the", "de", "del", "della", "van", "von", "zu", "o", "for", "du", "la", "le", "da"}

    # Capitalised only because they open a sentence or a clause.
    _OPENERS = {
        "according", "since", "although", "though", "however", "while", "during",
        "after", "before", "when", "where", "because", "indeed", "moreover",
        "today", "now", "thus", "hence", "still", "yet", "certainly", "clearly",
        "historically", "in", "on", "at", "by", "for", "from", "with", "as",
        "having", "being", "contrary", "despite", "notwithstanding",
        # L-24: "Unlike X, ..."; X still starts its own run and is checked.
        "unlike",
        # L-16: "Only X ..."; X still starts its own run and is checked.
        "only",
    } | set(_ADVERB_OPENERS)

    def _name_runs(self, original: str) -> List[str]:
        """
        Proper-name runs in the original text (fix for P1-C).

        A run is a sequence of capitalised words, optionally joined by name
        particles, and may continue with a number ("Apollo 11"). Clause
        punctuation ends a run. Capitalisation is tested with str.isupper(),
        so names beginning with a macronised or accented capital ("Ōtepoti")
        are found. A sentence-initial word that is capitalised only for its
        position (an article, an adverb, a preposition) does not start a run.
        """
        runs: List[str] = []
        current: List[str] = []
        pending: List[str] = []   # particles seen after a capitalised word

        def close():
            nonlocal current, pending
            if current:
                runs.append(' '.join(current))
            current, pending = [], []

        tokens = re.findall(r"[^\s]+", original)
        for index, raw in enumerate(tokens):
            ends_clause = raw[-1:] in ",;:)" or raw[-1:] in ".!?"
            word = raw.strip("\"'“”‘’()[]{}.,;:!?")
            word = re.sub(r"['’]s$", "", word)
            if not word:
                close()
                continue
            lower = word.lower()
            is_cap = word[:1].isupper()
            sentence_initial = index == 0
            if is_cap and sentence_initial and (
                    lower in self._CANDIDATE_STOPWORDS or lower in self._OPENERS
                    or (lower.endswith("ly") and raw.endswith(","))):
                close()
            elif is_cap and lower in self._CANDIDATE_STOPWORDS and not current:
                close()
            elif is_cap:
                current.extend(pending)
                pending = []
                current.append(word)
            elif current and word[:1].isdigit():
                current.extend(pending)
                pending = []
                current.append(word)
            elif current and lower in self._NAME_PARTICLES:
                pending.append(word)
            else:
                close()
            if ends_clause or raw.startswith("("):
                close()
        close()
        return runs

    def _detect_entity_candidates(self, original: str, subjects: List[str]) -> List[str]:
        """
        Detect capitalised entity candidates the parser did not extract
        (defect P1-C).

        Embedded entities in non-subject positions (for example
        'Sherlock Holmes' in 'Aspirin was not invented by Sherlock
        Holmes.') were never checked and the pipeline passed silently.
        This detector surfaces them so the pipeline can flag what was
        NOT verified. It does not attempt multi-entity claim extraction;
        that remains the CONTRIBUTING-flagged research problem.
        """
        subjects_lc = [s.lower() for s in subjects]
        candidates: List[str] = []
        for candidate in self._name_runs(original):
            candidate_lc = candidate.lower()
            if candidate_lc in self._CANDIDATE_STOPWORDS:
                continue
            # Already extracted as, or contained within, a subject.
            if any(candidate_lc == s or candidate_lc in s for s in subjects_lc):
                continue
            if candidate not in candidates:
                candidates.append(candidate)
        return candidates
    
    def _flag_descriptive_subjects(self, original: str, subjects: List[str]) -> List[str]:
        """
        Flag subjects that are descriptive noun phrases rather than
        entity constants (defect P1-D).

        'The capital of France is Paris.' extracts the descriptive
        phrase 'capital of france' as its subject. A corpus lookup on
        that phrase is meaningless, so the refusal must state the v0.1
        parser scope reason rather than read as a plain corpus miss.

        Heuristic: the phrase contains ' of ' and, in the original text,
        at least one non-particle word is lower case. This rules out
        proper compounds such as 'United States of America'. Definite
        description treatment in NTP is itself PRELIMINARY (not yet
        validated from source), so refusing here is the theoretically
        safe v0.1 behaviour.
        """
        particles = {"of", "the", "a", "an"}
        flagged: List[str] = []
        for subject in subjects:
            if " of " not in f" {subject} ":
                continue
            pattern = r"\b" + r"\s+".join(re.escape(w) for w in subject.split()) + r"\b"
            match = re.search(pattern, original, re.IGNORECASE)
            span_words = match.group(0).split() if match else subject.split()
            content_words = [w for w in span_words if w.lower() not in particles]
            if any(w[:1].islower() for w in content_words):
                flagged.append(subject)
        return flagged
    
    # =========================================================================
    # Extraction Methods
    # =========================================================================
    
    def extract_existence(self, match: re.Match, original: str, 
                         stmt_type: StatementType) -> ParseResult:
        """Extract existence claim: 'X exists', 'Does X exist?'"""
        raw = match.group(1)
        if self._CLAUSE_WORDS.search(raw):
            # "A exists if and only if B exists": the text before "exists"
            # is a clause, not a name. Leave it to the connective rules.
            return self._no_match(original)
        if re.match(r"^there\s", match.group(0)):
            # "There is a place called X in the catalogue": the name ends
            # where a lower-case locative phrase begins.
            cased = self._g(match, 1)
            cut = re.match(r"^(.*?[A-Z0-9]\S*)\s+(?:in|on|at|within|among|inside)\s+(?:the\s+)?[a-z].*$", cased)
            if cut:
                raw = cut.group(1)
            else:
                raw = re.sub(r"\s+(?:in|on|at|within|among|inside)\s+the\s+.*$", "", raw)
        subject = self._to_subject_name(raw.lower())
        
        # E!(subject) - existence predicate
        formula = Predicate("E!", [subject])
        
        return ParseResult(
            status=ParseStatus.SUCCESS,
            formula=formula,
            statement_type=stmt_type,
            original_text=original,
            subjects=[subject],
            predicates=["E!"],
            confidence=0.95
        )
    
    def extract_universal_affirmative(self, match: re.Match, original: str,
                                       stmt_type: StatementType) -> ParseResult:
        """Extract: 'All X are Y' → ∀x(X(x) ⊃ Y(x))"""
        subject_class = self._to_predicate_name(match.group(1))
        predicate = self._to_predicate_name(match.group(2))
        var = self._fresh_var()
        
        # ∀x(SubjectClass(x) ⊃ Predicate(x))
        formula = Universal(
            var,
            Implication(
                Predicate(subject_class, [var]),
                Predicate(predicate, [var])
            )
        )
        
        return ParseResult(
            status=ParseStatus.SUCCESS,
            formula=formula,
            statement_type=stmt_type,
            original_text=original,
            subjects=[subject_class],  # Class name, not individual
            predicates=[subject_class, predicate],
            confidence=0.9
        )
    
    def extract_universal_negative(self, match: re.Match, original: str,
                                   stmt_type: StatementType) -> ParseResult:
        """Extract: 'No X are Y' → ∀x(X(x) ⊃ ~Y(x))"""
        subject_class = self._to_predicate_name(match.group(1))
        predicate = self._to_predicate_name(match.group(2))
        var = self._fresh_var()
        
        # ∀x(SubjectClass(x) ⊃ ~Predicate(x))
        formula = Universal(
            var,
            Implication(
                Predicate(subject_class, [var]),
                Negation(Predicate(predicate, [var]))
            )
        )
        
        return ParseResult(
            status=ParseStatus.SUCCESS,
            formula=formula,
            statement_type=stmt_type,
            original_text=original,
            subjects=[subject_class],
            predicates=[subject_class, predicate],
            confidence=0.9
        )
    
    def extract_particular_affirmative(self, match: re.Match, original: str,
                                        stmt_type: StatementType) -> ParseResult:
        """Extract: 'Some X are Y' → ∃x(X(x) ∧ Y(x))"""
        subject_class = self._to_predicate_name(match.group(1))
        predicate = self._to_predicate_name(match.group(2))
        var = self._fresh_var()
        
        # ∃x(SubjectClass(x) ∧ Predicate(x))
        formula = Existential(
            var,
            Conjunction(
                Predicate(subject_class, [var]),
                Predicate(predicate, [var])
            )
        )
        
        return ParseResult(
            status=ParseStatus.SUCCESS,
            formula=formula,
            statement_type=stmt_type,
            original_text=original,
            subjects=[subject_class],
            predicates=[subject_class, predicate],
            confidence=0.9
        )
    
    def extract_particular_negative(self, match: re.Match, original: str,
                                    stmt_type: StatementType) -> ParseResult:
        """Extract: 'Some X are not Y' → ∃x(X(x) ∧ ~Y(x))"""
        subject_class = self._to_predicate_name(match.group(1))
        predicate = self._to_predicate_name(match.group(2))
        var = self._fresh_var()
        
        # ∃x(SubjectClass(x) ∧ ~Predicate(x))
        formula = Existential(
            var,
            Conjunction(
                Predicate(subject_class, [var]),
                Negation(Predicate(predicate, [var]))
            )
        )
        
        return ParseResult(
            status=ParseStatus.SUCCESS,
            formula=formula,
            statement_type=stmt_type,
            original_text=original,
            subjects=[subject_class],
            predicates=[subject_class, predicate],
            confidence=0.9
        )
    
    def extract_singular_affirmative(self, match: re.Match, original: str,
                                      stmt_type: StatementType) -> ParseResult:
        """Extract: 'X is Y' → Y(x) where x is the subject"""
        subject = self._to_subject_name(match.group(1))
        predicate = self._to_predicate_name(match.group(2))
        
        # Predicate(subject)
        formula = Predicate(predicate, [subject])
        
        return ParseResult(
            status=ParseStatus.SUCCESS,
            formula=formula,
            statement_type=stmt_type,
            original_text=original,
            subjects=[subject],
            predicates=[predicate],
            confidence=0.85
        )
    
    def extract_singular_negative(self, match: re.Match, original: str,
                                   stmt_type: StatementType) -> ParseResult:
        """
        Extract: 'X is not Y' → ¬Y(x), inner negation.

        Denying a property of a subject is inner negation (ruling L-1,
        after Wessel 1992): ¬P(s) presupposes that s exists, exactly as P(s)
        does. Sentence-level negation, 'it is not the case that P', is the
        outer negation and is handled by extract_outer_negation.
        """
        if self._CLAUSE_WORDS.search(match.group(1)):
            return self._no_match(original)
        subject = self._to_subject_name(match.group(1))
        predicate = self._to_predicate_name(match.group(2))

        # A denial of existence ("X is not real") is not the denial of a
        # property of an existing X. It is ~E!(x): outer negation of an
        # existence claim, and so n-type.
        if match.group(2).strip().lower() in self._NONEXISTENCE_PREDICATES:
            formula: Formula = Negation(Predicate("E!", [subject]))
            return ParseResult(
                status=ParseStatus.SUCCESS,
                formula=formula,
                statement_type=stmt_type,
                original_text=original,
                subjects=[subject],
                predicates=["E!"],
                confidence=0.85
            )

        # ¬Predicate(subject)
        formula = InnerNegation(Predicate(predicate, [subject]))
        
        return ParseResult(
            status=ParseStatus.SUCCESS,
            formula=formula,
            statement_type=stmt_type,
            original_text=original,
            subjects=[subject],
            predicates=[predicate],
            confidence=0.85
        )
    
    def extract_named_never(self, match: re.Match, original: str,
                            stmt_type: StatementType) -> ParseResult:
        """
        'X and Y have never P': inner negation over named subjects (L-13).
        Without the original capitals, or when the subject is not a name,
        the sentence is left to the universal rule.
        """
        if self._cased_current is None:
            return self._no_match(original)
        words = self._g(match, 1).split()
        quantifiers = {"each", "most", "few", "many", "several", "neither", "none", "only"}
        if words[0].lower() in self._CANDIDATE_STOPWORDS | self._OPENERS | quantifiers:
            return self._no_match(original)
        content = [w for w in words if w.lower() not in self._NAME_PARTICLES | {"and"}]
        if not content or not all(w[:1].isupper() for w in content):
            return self._no_match(original)
        # A capital at the start of the sentence proves nothing ("Swans have
        # never been blue"); a name needs a capital somewhere else as well.
        if match.start(1) == 0 and not any(w[:1].isupper() for w in words[1:]):
            return self._no_match(original)
        return self.extract_singular_negative(match, original, stmt_type)

    # --- "never" with a named subject (ruling L-13, V-069) -----------------
    _NEVER_QUANTIFIERS = {"each", "most", "few", "many", "several", "neither", "none", "only",
                          "all", "every", "no", "some", "any", "both", "either"}
    # Words that open a clause in which "Y never V ..." can stand.
    _NEVER_CONNECTIVES = {"that", "which", "who", "whom", "because", "but", "and", "though",
                          "although", "while", "whereas", "when", "where", "since", "as", "so"}
    # Reporting verbs: "X states that Y never V" is left to the reported-speech
    # rule (L-5), which checks the source and the embedded subject.
    _REPORT_VERBS = {
        "state", "states", "stated", "say", "says", "said", "report", "reports", "reported",
        "claim", "claims", "claimed", "note", "notes", "noted", "argue", "argues", "argued",
        "assert", "asserts", "asserted", "write", "writes", "wrote", "confirm", "confirms",
        "confirmed", "announce", "announces", "announced",
    }
    # Plural auxiliaries before "never" that a bare generic subject also takes
    # ("Swans are never blue", "Swans have never been blue"): with a single
    # sentence-initial word they stay with the existing rules.
    _GENERIC_AUX = {"are", "have", "do"}

    def _is_named_phrase(self, words: List[str]) -> bool:
        """
        Words (original capitals) that form a name, names joined by 'and',
        or 'the' followed by a name ('The Varkoss Consortium').
        """
        if not words:
            return False
        first = words[0].lower()
        body = words[1:] if first == "the" else words
        if not body:
            return False
        if body[0].lower() in self._CANDIDATE_STOPWORDS | self._OPENERS | self._NEVER_QUANTIFIERS:
            return False
        content = [w for w in body if w.lower() not in self._NAME_PARTICLES | {"and"}]
        return bool(content) and all(w[:1].isupper() for w in content)

    def _is_definite_description(self, words: List[str]) -> bool:
        """'the pharmacy', 'the leader of the committee': no clause inside."""
        return (len(words) >= 2 and words[0].lower() == "the"
                and not self._CLAUSE_WORDS.search(" ".join(words).lower())
                and not any(w.lower() in self._NEVER_CONNECTIVES | _AUXILIARIES for w in words[1:]))

    def _never_predicate(self, text: str) -> str:
        text = re.sub(r"^(?:been\s+)?(?:a\s+|an\s+)?", "", text.strip())
        return self._to_predicate_name(text)

    def extract_never(self, match: re.Match, original: str,
                      stmt_type: StatementType) -> ParseResult:
        """
        'X never V ...', 'X has never been ...', 'A ... that Y never V ...'
        (ruling L-13, V-069).

        The subject of the denial is the named phrase directly before
        'never' (with or without an auxiliary), and the sentence is the
        inner negation of a predication about it, so it is existentially
        loaded. Before V-069 the universal rule joined all words before
        'never' into one class name and typed the sentence n.

        - The whole stretch before 'never' is a name, names joined by
          'and', or a definite description: ~P(x).
        - Otherwise, a clause opener ('that', 'who', 'but', ...) followed by
          a name directly before 'never': the clause before the opener is
          parsed on its own and conjoined, Q & ~P(y).
        Everything else (generic subjects, reporting verbs) is left to the
        other rules. Needs the original capitals.
        """
        if self._cased_current is None:
            return self._no_match(original)
        words = self._g(match, 1).split()
        aux = (match.group(2) or "").lower()
        predicate = self._never_predicate(match.group(3))
        at_start = match.start(1) == 0

        whole_named = self._is_named_phrase(words)
        if whole_named and at_start and len(words) == 1 and aux in self._GENERIC_AUX:
            # "Swans are never blue", "Swans have never been blue": a single
            # sentence-initial word with a plural auxiliary stays generic.
            whole_named = False
        if whole_named or self._is_definite_description(words):
            subject = self._to_subject_name(" ".join(words).lower())
            if not subject:
                return self._no_match(original)
            return ParseResult(
                status=ParseStatus.SUCCESS,
                formula=InnerNegation(Predicate(predicate, [subject])),
                statement_type=stmt_type,
                original_text=original,
                subjects=[subject],
                predicates=[predicate],
                confidence=0.85,
            )

        # "A ... that Y never V": find the opener closest to "never" whose
        # following words are a name.
        for i in range(len(words) - 2, 0, -1):
            if words[i].lower() not in self._NEVER_CONNECTIVES:
                continue
            tail = words[i + 1:]
            if not self._is_named_phrase(tail):
                continue
            head = words[:i]
            if words[i].lower() == "that" and head[-1].lower() in self._REPORT_VERBS:
                return self._no_match(original)
            never_subject = self._to_subject_name(" ".join(tail).lower())
            if not never_subject:
                return self._no_match(original)
            denial = ParseResult(
                status=ParseStatus.SUCCESS,
                formula=InnerNegation(Predicate(predicate, [never_subject])),
                statement_type=stmt_type, original_text=original,
                subjects=[never_subject], predicates=[predicate], confidence=0.85)
            self._refine_subjects(denial)
            # Parsing the head resets the parser state, so everything taken
            # from the match is computed above this line.
            head_result = self.parse(" ".join(head))
            if head_result.formula is None or head_result.status == ParseStatus.FAILED:
                return self._no_match(original)
            subjects = list(head_result.subjects) + [s for s in denial.subjects
                                                     if s not in head_result.subjects]
            return ParseResult(
                status=head_result.status,
                formula=Conjunction(head_result.formula, denial.formula),
                statement_type=StatementType.CONJUNCTION,
                original_text=original,
                subjects=subjects,
                predicates=list(head_result.predicates) + [predicate],
                confidence=round(min(head_result.confidence, 0.85) * 0.9, 4),
                warnings=list(head_result.warnings),
            )
        return self._no_match(original)

    def extract_universal_never(self, match: re.Match, original: str,
                                stmt_type: StatementType) -> ParseResult:
        """
        'Swans are never blue', 'Swans never fly': universal negative.
        A stretch before 'never' with a capitalised word after its first
        word holds a name, so it is not a class (V-069): no match here.
        """
        if self._cased_current is not None:
            words = self._g(match, 1).split()
            if any(w[:1].isupper() for w in words[1:]):
                return self._no_match(original)
        return self.extract_universal_negative(match, original, stmt_type)

    def extract_conditional(self, match: re.Match, original: str,
                            stmt_type: StatementType) -> ParseResult:
        """Extract: 'If P then Q' → P ⊃ Q (recursively parsed)"""
        antecedent_text = self._g(match, 1).strip()
        consequent_text = self._g(match, 2).strip()
        
        # Recursively parse sub-statements
        ant_result = self._parse_unasserted(antecedent_text)
        cons_result = self._parse_unasserted(consequent_text)
        
        warnings = []
        
        if ant_result.status == ParseStatus.FAILED:
            # Fall back to simple predicate
            ant_formula = Predicate(self._to_predicate_name(antecedent_text), [self._fresh_var()])
            warnings.append(f"Could not parse antecedent '{antecedent_text}', using simple predicate")
        else:
            ant_formula = ant_result.formula
            warnings.extend(ant_result.warnings)
        
        if cons_result.status == ParseStatus.FAILED:
            cons_formula = Predicate(self._to_predicate_name(consequent_text), [self._fresh_var()])
            warnings.append(f"Could not parse consequent '{consequent_text}', using simple predicate")
        else:
            cons_formula = cons_result.formula
            warnings.extend(cons_result.warnings)
        
        formula = Implication(ant_formula, cons_formula)
        
        # Collect all subjects
        subjects = list(dict.fromkeys(ant_result.subjects + cons_result.subjects))
        predicates = list(dict.fromkeys(ant_result.predicates + cons_result.predicates))
        
        confidence = min(ant_result.confidence, cons_result.confidence) * 0.9
        
        return ParseResult(
            status=ParseStatus.SUCCESS if not warnings else ParseStatus.PARTIAL,
            formula=formula,
            statement_type=stmt_type,
            original_text=original,
            subjects=subjects,
            predicates=predicates,
            confidence=confidence,
            warnings=warnings,
            subject_guessed=ant_result.subject_guessed or cons_result.subject_guessed
        )
    
    def extract_nobody(self, match: re.Match, original: str,
                       stmt_type: StatementType) -> 'ParseResult':
        """
        'Nobody V-s', 'Nobody who ... V-s', 'No one at X has V-ed ...'
        (ruling L-22): Ax(Person(x) > ~P(x)), not loaded. Names in the rest
        of the sentence are entity candidates (strict mode checks them).
        """
        predicate = self._to_predicate_name(match.group(1))
        if not predicate:
            return self._no_match(original)
        var = self._fresh_var()
        formula = Universal(var, Implication(
            Predicate("Person", [var]), Negation(Predicate(predicate, [var]))))
        return ParseResult(status=ParseStatus.SUCCESS, formula=formula, statement_type=stmt_type,
                           # "Person" is a class, not an entity: nothing to look up.
                           original_text=original, subjects=[],
                           predicates=["Person", predicate], confidence=0.8)

    _LEADING_NAME = re.compile(
        r"^((?:The\s+)?[A-Z0-9][^\s,;:]*(?:\s+(?:of|the|de|van|von|zu|o|and)\s+[A-Z0-9][^\s,;:]*|\s+[A-Z0-9][^\s,;:]*)*)")

    def extract_existence_denial_called(self, match: re.Match, original: str,
                                        stmt_type: StatementType) -> 'ParseResult':
        """
        'There is no P called X ...', 'There is no such P as X ...' (L-19):
        ~E!(x), not loaded, as 'X does not exist' (L-10). X is the name run
        directly after 'called', 'named' or 'as' in the original text; what
        follows it ('in the Domesday Book') is not parsed and is said so.
        Without a capitalised name there the sentence is left alone.
        """
        if self._cased_current is None:
            return self._no_match(original)
        tail = self._g(match, 1).strip()
        # "no such P as the X Foundation": a name with "the" is a name (L-46),
        # so a lower-case "the" before a capitalised name is dropped (C011 P085).
        tail = re.sub(r"^the\s+(?=[A-Z0-9])", "", tail)
        m = self._LEADING_NAME.match(tail)
        if not m:
            return self._no_match(original)
        name = self._to_subject_name(m.group(1).strip().strip("\"'“”‘’.!?").lower())
        if not name or name in self._CANDIDATE_STOPWORDS:
            return self._no_match(original)
        rest = tail[m.end():].strip()
        warnings = [f"Words after the name ('{rest}') were not parsed; names in them are "
                    f"entity candidates."] if rest else []
        return ParseResult(status=ParseStatus.SUCCESS, formula=Negation(Predicate("E!", [name])),
                           statement_type=stmt_type, original_text=original, subjects=[name],
                           predicates=["E!"], confidence=0.85, warnings=warnings)

    # What may follow the name in "There is no X ..." (L-43): a place phrase.
    _NAMED_DENIAL_REST = re.compile(
        r"^(?:(?:in|on|at|within|inside|among|across|anywhere|beyond|outside)\b[^,;:]*)?$")

    def extract_existence_denial_named(self, match: re.Match, original: str,
                                       stmt_type: StatementType) -> 'ParseResult':
        """
        'There is no X in/on Y' with a named X (ruling L-43, V-112): ~E!(x),
        not loaded, as L-19. X is the capitalised name run directly after
        'no'. Left alone when X is not a name ('There is no bridge ...'), when
        a lower-case noun follows the name ('There is no Royal Society report
        ...'), when a clause or a time word follows, or when the place phrase
        holds a verb or clause word. The place phrase is not parsed; names in
        it are entity candidates.
        """
        if self._cased_current is None:
            return self._no_match(original)
        tail = self._g(match, 1).strip()
        m = self._LEADING_NAME.match(tail)
        if not m:
            return self._no_match(original)
        raw_name = m.group(1).strip()
        if raw_name.lower().startswith("the "):
            return self._no_match(original)
        name = self._to_subject_name(raw_name.strip("\"'“”‘’.!?").lower())
        if not name or name in self._CANDIDATE_STOPWORDS:
            return self._no_match(original)
        rest = tail[m.end():].strip()
        if (not self._NAMED_DENIAL_REST.match(rest.lower()) or self._TIME_WORDS.search(rest.lower())
                or self._AS_TAIL_CLAUSE.search(rest.lower())):
            return self._no_match(original)
        warnings = [f"Words after the name ('{rest}') were not parsed; names in them are "
                    f"entity candidates."] if rest else []
        return ParseResult(status=ParseStatus.SUCCESS, formula=Negation(Predicate("E!", [name])),
                           statement_type=stmt_type, original_text=original, subjects=[name],
                           predicates=["E!"], confidence=0.85, warnings=warnings)

    def extract_fiction_only(self, match: re.Match, original: str,
                             stmt_type: StatementType) -> 'ParseResult':
        """
        'X exists only in fiction' (ruling L-30): ~E!(x), not loaded, as 'X
        does not exist' (L-10). Under the strict reading it is unscored (L-11).
        """
        raw = match.group(1)
        if self._CLAUSE_WORDS.search(raw):
            return self._no_match(original)
        name = self._to_subject_name(raw)
        if not name or name in self._CANDIDATE_STOPWORDS:
            return self._no_match(original)
        return ParseResult(status=ParseStatus.SUCCESS, formula=Negation(Predicate("E!", [name])),
                           statement_type=stmt_type, original_text=original, subjects=[name],
                           predicates=["E!"], confidence=0.85)

    # Words in a trailing phrase that tie a denial to a time; such a sentence
    # is not taken as an L-10 denial (compare L-41).
    _TIME_WORDS = re.compile(
        r"\d|\b(?:yet|until|till|before|after|since|when|while|then|now|today|anymore|longer|"
        r"century|centuries|decade|decades|year|years|era|period|age|time|times|day|days)\b")

    # Words that show an "as" phrase after "does not exist" is more than a
    # list of noun phrases (a finite verb, a clause or contrast word).
    _AS_TAIL_CLAUSE = re.compile(
        r"\b(?:is|are|was|were|be|been|has|have|had|does|do|did|will|would|can|could|should|"
        r"may|might|must|shall|but|yet|though|although|while|whereas|which|who|whom|whose|that|"
        r"if|unless|because|since|so|according|says?|said|states?|stated|claims?|claimed)\b")

    def extract_denial_locative(self, match: re.Match, original: str,
                                stmt_type: StatementType) -> 'ParseResult':
        """
        'X does not exist in/outside/anywhere ...' and 'X, Y and Z do not
        exist (...)' (ruling L-10; V-088, C008 P007, P212): ~E!(x) for each
        named subject, not loaded.

        Every part of the subject must be a name (capitals in the original
        text, as _is_named_phrase checks). A single subject with no trailing
        phrase is left to the plain 'X does not exist' rule. A trailing
        phrase with a time word is left alone (L-41 reads 'did not yet exist'
        as a temporal predicate). 'X does not exist as a N, a M or a K'
        (C009 P164, P240) is the same denial; its 'as' phrase must be a list
        of noun phrases, with no verb or clause word. The trailing phrase is
        not parsed; names in it are entity candidates.
        """
        if self._cased_current is None:
            return self._no_match(original)
        raw = self._g(match, 1).strip()
        tail = (match.group(2) or "").strip()
        if self._CLAUSE_WORDS.search(raw.lower()) or self._TIME_WORDS.search(tail):
            return self._no_match(original)
        if tail.lower().startswith("as ") and self._AS_TAIL_CLAUSE.search(tail.lower()):
            # The "as" phrase must be a list of noun phrases; a verb or a
            # clause word there may hide a second, loaded clause.
            return self._no_match(original)
        parts = [p.strip() for p in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", raw) if p.strip()]
        if not tail and len(parts) < 2:
            return self._no_match(original)
        names: List[str] = []
        for part in parts:
            words = part.split()
            if not self._is_named_phrase(words):
                return self._no_match(original)
            name = self._to_subject_name(part.lower())
            if not name or name in self._CANDIDATE_STOPWORDS:
                return self._no_match(original)
            names.append(name)
        names = list(dict.fromkeys(names))
        formula: Formula = Negation(Predicate("E!", [names[0]]))
        for name in names[1:]:
            formula = Conjunction(formula, Negation(Predicate("E!", [name])))
        warnings = [f"Words after 'exist' ('{tail}') were not parsed; names in them are "
                    f"entity candidates."] if tail else []
        return ParseResult(status=ParseStatus.SUCCESS, formula=formula,
                           statement_type=stmt_type if len(names) == 1 else StatementType.CONJUNCTION,
                           original_text=original, subjects=names, predicates=["E!"],
                           confidence=0.85, warnings=warnings)

    def extract_not_a_real(self, match: re.Match, original: str,
                           stmt_type: StatementType) -> 'ParseResult':
        """
        'X is not a real N (in any country ...)' (ruling L-42, V-111): denial
        of the existence of X as L-10, ~E!(x), not loaded, whatever N is. X
        must be a name in the original capitals ('Hogwarts', 'The Halvenmoor
        Protocol'); otherwise the sentence is left to the other rules. A
        noun with capitals or a connective, or a trailing place phrase with a
        verb, clause word or time word, is left alone too. The trailing
        phrase is not parsed; names in it are entity candidates.
        """
        if self._cased_current is None:
            return self._no_match(original)
        words = self._g(match, 1).split()
        tail = (match.group(3) or "").strip()
        if not self._is_named_phrase(words) or "and" in (w.lower() for w in words):
            return self._no_match(original)
        if tail and (self._TIME_WORDS.search(tail) or self._AS_TAIL_CLAUSE.search(tail)):
            return self._no_match(original)
        noun = self._g(match, 2)
        if (any(w[:1].isupper() for w in noun.split()) or self._AS_TAIL_CLAUSE.search(noun.lower())
                or re.search(r"\b(?:and|or|nor|not|either|neither)\b", noun.lower())):
            return self._no_match(original)
        name = self._to_subject_name(" ".join(words).lower())
        if not name or name in self._CANDIDATE_STOPWORDS or self._CLAUSE_WORDS.search(name):
            return self._no_match(original)
        warnings = ["'Is not a real N' read as a denial of existence (L-42)."]
        if tail:
            warnings.append(f"Words after the noun ('{tail}') were not parsed; names in them are "
                            f"entity candidates.")
        return ParseResult(status=ParseStatus.SUCCESS, formula=Negation(Predicate("E!", [name])),
                           statement_type=stmt_type, original_text=original, subjects=[name],
                           predicates=["E!"], confidence=0.85, warnings=warnings)

    def extract_partitive(self, match: re.Match, original: str,
                          stmt_type: StatementType) -> 'ParseResult':
        """
        'Most of the S ...', 'Eight of the S ...', 'Almost all of the S ...'
        (ruling L-44, V-113): read as the plain quantifier, so 'of the' is
        dropped and the sentence parsed again ('None of the' becomes 'No').
        The class term is not an entity, and 'the' here does not make a
        description (L-31). Unless the plain form parses without a guessed
        subject, the sentence is left to the other rules.
        """
        if self._cased_current is None:
            return self._no_match(original)
        quantifier = self._g(match, 1).strip()
        rest = self._g(match, 2).strip()
        if quantifier.lower() == "none":
            quantifier = "No"
        plain = quantifier[:1].upper() + quantifier[1:] + " " + rest
        inner = self.parse(plain)
        if inner.status == ParseStatus.FAILED or inner.formula is None or inner.subject_guessed:
            return self._no_match(original)
        inner.original_text = original
        inner.warnings = list(inner.warnings) + [
            f"Partitive read as the plain quantifier '{plain}' (L-44)."]
        return inner

    def extract_not_all(self, match: re.Match, original: str,
                        stmt_type: StatementType) -> 'ParseResult':
        """
        'Not all S are P', 'Not every S V-s ...' (ruling L-17): ~Ax(S(x) >
        P(x)), the outer negation of the universal, loaded (R3). The universal
        is parsed on its own; unless it comes out as a universal formula the
        sentence is left to the other rules.
        """
        if self._cased_current is None:
            return self._no_match(original)
        tail = self._g(match, 1).strip()
        inner = self.parse(tail[:1].upper() + tail[1:])
        if not isinstance(inner.formula, Universal) or inner.status == ParseStatus.FAILED:
            return self._no_match(original)
        return ParseResult(status=inner.status, formula=Negation(inner.formula),
                           statement_type=stmt_type, original_text=original,
                           subjects=list(inner.subjects), predicates=list(inner.predicates),
                           confidence=round(inner.confidence * 0.95, 4),
                           warnings=list(inner.warnings) + ["'Not all/every' read as the outer "
                                                            "negation of the universal (L-17)."],
                           subject_guessed=inner.subject_guessed)

    def extract_not_yet(self, match: re.Match, original: str,
                        stmt_type: StatementType) -> 'ParseResult':
        """
        'Z did not yet exist (in 1850)' (ruling L-41, V-109): a temporal
        predicate under inner negation, loaded, so Z is checked; not an L-10
        denial of existence. Z must be a name or a definite description.
        """
        if self._cased_current is None:
            return self._no_match(original)
        words = self._g(match, 1).split()
        if match.start(1) > 0:
            # The pattern dropped a leading "the": put it back for the check.
            words = ["the"] + words
        if not (self._is_named_phrase(words) or self._is_definite_description(words)):
            return self._no_match(original)
        subject = self._to_subject_name(" ".join(words).lower())
        if not subject or self._CLAUSE_WORDS.search(subject):
            return self._no_match(original)
        predicate = "ExistYet"
        return ParseResult(status=ParseStatus.SUCCESS,
                           formula=InnerNegation(Predicate(predicate, [subject])),
                           statement_type=stmt_type, original_text=original,
                           subjects=[subject], predicates=[predicate], confidence=0.85,
                           warnings=["'did not yet exist' read as a temporal predicate under "
                                     "inner negation (L-41); the time is not represented."])

    def extract_neither_nor(self, match: re.Match, original: str,
                            stmt_type: StatementType) -> 'ParseResult':
        """
        'Neither X nor Y V ...' (Q-001 item 4).

        - X and Y names (capitalised in the original text, as checked by
          _is_named_phrase): ~P(x) & ~P(y), each an inner negation, loaded
          (L-15).
        - X and Y bare plurals (lower case, no article): Ax(X(x) > ~P(x)) &
          Ay(Y(y) > ~P(y)), not loaded (L-32). Y ends at the first auxiliary
          after 'nor'; with none, Y must be a single word.
        Anything else (descriptions, mixed subjects, a clause after 'nor')
        is left to the other rules.
        """
        if self._cased_current is None:
            return self._no_match(original)
        left = self._g(match, 1).split()
        rest = self._g(match, 2).strip()
        if not left or not rest:
            return self._no_match(original)

        if self._is_named_phrase(left) and left[0].lower() != "the":
            m = self._LEADING_NAME.match(rest)
            if not m or m.group(1).split()[0].lower() == "the":
                return self._no_match(original)
            right = m.group(1).split()
            pred_text = rest[m.end():].strip()
            if not pred_text or not pred_text[:1].islower() or not self._is_named_phrase(right):
                return self._no_match(original)
            predicate = self._never_predicate(re.sub(r"^(?:is|are|was|were)\s+(?:not\s+)?", "", pred_text))
            names = [self._to_subject_name(" ".join(left).lower()),
                     self._to_subject_name(" ".join(right).lower())]
            if not all(names):
                return self._no_match(original)
            formula: Formula = Conjunction(InnerNegation(Predicate(predicate, [names[0]])),
                                           InnerNegation(Predicate(predicate, [names[1]])))
            return ParseResult(status=ParseStatus.SUCCESS, formula=formula,
                               statement_type=StatementType.CONJUNCTION, original_text=original,
                               subjects=names, predicates=[predicate], confidence=0.8)

        articles = {"the", "a", "an", "this", "that", "these", "those"}
        rest_words = rest.split()

        def plural_np(words: List[str]) -> bool:
            return (0 < len(words) <= 3 and all(w.isalpha() and w.islower() for w in words)
                    and words[0] not in articles and words[-1].endswith("s")
                    and not any(w in _AUXILIARIES for w in words))

        aux_at = next((i for i, w in enumerate(rest_words) if w.lower() in _AUXILIARIES), None)
        cut = aux_at if aux_at is not None and aux_at >= 1 else 1
        right = rest_words[:cut]
        pred_words = rest_words[cut:]
        if not plural_np(left) or not plural_np(right) or not pred_words:
            return self._no_match(original)
        predicate = self._to_predicate_name(" ".join(pred_words))
        conjuncts = []
        for noun in (left, right):
            var = self._fresh_var()
            cls = self._to_predicate_name(" ".join(noun))
            conjuncts.append((cls, Universal(var, Implication(
                Predicate(cls, [var]), Negation(Predicate(predicate, [var]))))))
        return ParseResult(status=ParseStatus.SUCCESS,
                           formula=Conjunction(conjuncts[0][1], conjuncts[1][1]),
                           statement_type=StatementType.UNIVERSAL_NEGATIVE, original_text=original,
                           subjects=[c for c, _ in conjuncts],
                           predicates=[c for c, _ in conjuncts] + [predicate], confidence=0.8)

    # --- Numeral quantifiers (ruling L-34, Q-001 item 3) -------------------
    _NUMERAL_NOT_NOUN = {"of", "per", "percent", "or", "and", "to", "times"} | _AUXILIARIES

    def _numeral_noun_ok(self, match: re.Match, index: int) -> bool:
        """The word after the numeral is a lower-case noun in the original
        text ('Twelve specimens', not 'Three Musketeers' or 'Twelve is')."""
        if self._cased_current is None:
            return False
        word = self._g(match, index).split()[0]
        return word[:1].islower() and word.lower() not in self._NUMERAL_NOT_NOUN

    def extract_numeral_upper(self, match: re.Match, original: str,
                              stmt_type: StatementType) -> 'ParseResult':
        """
        'At most n S ...', 'No more than n S ...' (L-34): not loaded. Read
        as ~Ex(MoreThanN_S(x) & P(x)), the outer negation of 'more than n S
        are P'; the class term is not an entity.
        """
        if not self._numeral_noun_ok(match, 2):
            return self._no_match(original)
        bound = self._to_predicate_name(match.group(1))
        subject_class = self._to_predicate_name(match.group(2))
        predicate = self._to_predicate_name(match.group(3))
        var = self._fresh_var()
        bounded = f"MoreThan{bound}{subject_class}"
        formula = Negation(Existential(var, Conjunction(
            Predicate(bounded, [var]), Predicate(predicate, [var]))))
        return ParseResult(status=ParseStatus.SUCCESS, formula=formula, statement_type=stmt_type,
                           original_text=original, subjects=[subject_class],
                           predicates=[bounded, predicate], confidence=0.8)

    def extract_few(self, match: re.Match, original: str,
                    stmt_type: StatementType) -> 'ParseResult':
        """
        'Few S are P', 'Few S V ...' (ruling L-20 as revised, V-122): not
        loaded, with 'At most n S' and 'Fewer than n S'. Read the same way,
        ~Ex(MoreThanFew_S(x) & P(x)); the class term is not an entity. A
        capitalised word after 'Few' is a name, not a class, and is left to
        the other rules.
        """
        if self._g(match, 1)[:1].isupper():
            return self._no_match(original)
        subject_class = self._to_predicate_name(match.group(1))
        predicate = self._to_predicate_name(match.group(2))
        var = self._fresh_var()
        bounded = f"MoreThanFew{subject_class}"
        formula = Negation(Existential(var, Conjunction(
            Predicate(bounded, [var]), Predicate(predicate, [var]))))
        return ParseResult(status=ParseStatus.SUCCESS, formula=formula, statement_type=stmt_type,
                           original_text=original, subjects=[subject_class],
                           predicates=[bounded, predicate], confidence=0.8,
                           warnings=["'Few S' read as not loaded, like 'At most n S' (L-20 as revised, V-122)."])

    def extract_unlike(self, match: re.Match, original: str,
                       stmt_type: StatementType) -> 'ParseResult':
        """
        'Unlike X, Y is not P' (ruling L-24, V-074): P(x) & ¬P(y), loaded,
        both X and Y checked. X must be a capitalised name; the main clause is
        parsed on its own and must come out as the negation of one predicate
        of one subject. Otherwise the sentence is left to the other rules.
        """
        if self._cased_current is None:
            return self._no_match(original)
        cased = re.match(r"^\s*unlike\s+([^,]+),\s+(.+?)[.!]?\s*$", self._cased_current, re.IGNORECASE)
        if not cased:
            return self._no_match(original)
        raw_x = re.sub(r"^the\s+(?=[A-Z0-9])", "", cased.group(1).strip())
        m = self._LEADING_NAME.match(raw_x)
        if not m or m.group(1).strip() != raw_x or raw_x.lower().startswith("the "):
            return self._no_match(original)
        x = self._to_subject_name(raw_x.lower())
        saved = self._cased_current
        main = self.parse(cased.group(2))
        self._cased_current = saved      # the recursive parse overwrote it
        f = main.formula
        if (main.status == ParseStatus.FAILED or main.subject_guessed
                or not isinstance(f, (InnerNegation, Negation))
                or not isinstance(f.operand, Predicate) or len(f.operand.subjects) != 1
                or f.operand.name == "E!" or not x or x in self._CANDIDATE_STOPWORDS):
            return self._no_match(original)
        pred = f.operand.name
        formula = Conjunction(Predicate(pred, [x]), InnerNegation(Predicate(pred, list(f.operand.subjects))))
        return ParseResult(status=ParseStatus.SUCCESS, formula=formula, statement_type=stmt_type,
                           original_text=original, subjects=list(dict.fromkeys([x] + main.subjects)),
                           predicates=[pred], confidence=0.8, warnings=list(main.warnings))

    def extract_numeral_lower(self, match: re.Match, original: str,
                              stmt_type: StatementType) -> 'ParseResult':
        """
        'Twelve S ...', 'At least n S ...' (L-34): loaded like 'Some S ...',
        so the sentence is read by the 'Some' rules with the numeral replaced.
        """
        if not self._numeral_noun_ok(match, 2):
            return self._no_match(original)
        numeral = match.group(1)
        rest = self._g(match, 2).strip()
        result = self.parse("Some " + rest)
        if result.formula is None:
            return self._no_match(original)
        result.original_text = original
        result.warnings.append(
            f"Numeral quantifier '{numeral}' read as 'Some' (L-34); the count is not represented.")
        return result

    # --- Conditionals without "then" (Q-001 item 1, V-094, R6) -------------
    # Words that show "if" means "whether" ("The panel asked if ...") or that
    # the clause is reported speech; a left part holding one is not read as
    # the consequent of a conditional. A closed list: fail closed, the
    # sentence stays with the other rules.
    _IF_BLOCKERS = {
        "ask", "asks", "asked", "asking", "wonder", "wonders", "wondered", "know", "knows",
        "knew", "known", "see", "sees", "saw", "seen", "check", "checks", "checked", "test",
        "tests", "tested", "determine", "determines", "determined", "decide", "decides",
        "decided", "doubt", "doubts", "doubted", "tell", "tells", "told", "show", "shows",
        "showed", "shown", "find", "finds", "found", "learn", "learns", "learned", "learnt",
        "verify", "verifies", "verified", "investigate", "investigates", "investigated",
        "examine", "examines", "examined", "establish", "establishes", "established",
        "unclear", "unknown", "unsure", "uncertain", "sure", "clear", "matter", "matters",
        "mattered", "whether", "inquire", "inquires", "inquired", "enquire", "enquires",
        "enquired", "consider", "considers", "considered", "question", "questions",
        "questioned", "query", "queries", "queried", "even", "as", "only",
    }
    # First words of an elliptical "if" phrase ("if any", "if so").
    _IF_ELLIPTICAL = {"any", "so", "not", "necessary", "possible", "ever", "anything", "at",
                      "needed", "required", "applicable", "appropriate", "true", "and"}

    def _build_conditional(self, antecedent_text: str, consequent_text: str,
                           original: str, stmt_type: StatementType) -> 'ParseResult':
        """A > B from two clause texts, each parsed on its own (R6)."""
        ant = self._parse_unasserted(antecedent_text)
        cons = self._parse_unasserted(consequent_text)
        if ant.formula is None or cons.formula is None:
            return self._no_match(original)
        warnings = list(ant.warnings) + list(cons.warnings)
        partial = ParseStatus.PARTIAL in (ant.status, cons.status)
        return ParseResult(
            status=ParseStatus.PARTIAL if partial else ParseStatus.SUCCESS,
            formula=Implication(ant.formula, cons.formula),
            statement_type=stmt_type,
            original_text=original,
            subjects=list(dict.fromkeys(ant.subjects + cons.subjects)),
            predicates=list(dict.fromkeys(ant.predicates + cons.predicates)),
            confidence=round(min(ant.confidence, cons.confidence) * 0.9, 4),
            warnings=warnings,
            subject_guessed=ant.subject_guessed or cons.subject_guessed,
        )

    def extract_fronted_conditional(self, match: re.Match, original: str,
                                    stmt_type: StatementType) -> 'ParseResult':
        """
        'If A, B', 'Provided (that) A, B' (Q-001 item 1, R6): the comma ends
        the antecedent. 'If A, then B' gives the same formula as before.
        """
        antecedent = self._g(match, 1).strip()
        consequent = re.sub(r"^then\s+", "", self._g(match, 2).strip(), flags=re.IGNORECASE)
        if not antecedent or not consequent:
            return self._no_match(original)
        return self._build_conditional(antecedent, consequent, original, stmt_type)

    def extract_reversed_conditional(self, match: re.Match, original: str,
                                     stmt_type: StatementType) -> 'ParseResult':
        """
        'B if A', 'B provided (that) A' (Q-001 item 1, R6): A > B.

        Read as a conditional only when the left part is a clause with an
        auxiliary or modal verb ('Stock levels will fall if ...') and holds
        no word that makes 'if' mean 'whether' or the clause reported speech
        ('The panel asked if ...', 'X states that ... if ...'), and the
        right part is not an elliptical phrase ('if any', 'if so') or the
        tail of 'if and only if'. 'even if', 'as if', 'only if' are left
        alone. Anything else is left to the other rules (fail closed).
        """
        left = self._g(match, 1).strip()
        right = self._g(match, 3).strip()
        left_words = [w.lower() for w in left.split()]
        right_words = [w.lower() for w in right.split()]
        if len(left_words) < 2 or len(right_words) < 2:
            return self._no_match(original)
        if any(w in self._IF_BLOCKERS or w in self._REPORT_VERBS for w in left_words):
            return self._no_match(original)
        if not any(w in _AUXILIARIES for w in left_words[1:]):
            return self._no_match(original)
        if right_words[0] in self._IF_ELLIPTICAL:
            return self._no_match(original)
        return self._build_conditional(right, left, original, stmt_type)

    # --- "unless" (ruling L-23, L-33; Q-001 item 4) ------------------------
    _PLURAL_AUX = {"are", "were", "have", "do", "will", "would", "can", "could", "may",
                   "might", "must", "shall", "should"}

    def _bare_plural_clause(self, cased_clause: str, sentence_initial: bool):
        """
        (class, predicate text) when the clause has a bare-plural subject
        ('Pipelines are inspected annually'), else None (ruling L-33). The
        subject is one word ending in -s (not -ss), not an article, in lower
        case, followed by a plural auxiliary or a modal. At the start of the
        sentence the capital cannot tell a plural from a name ('Barclays are
        ...' takes a plural verb in British English), so a sentence-initial
        subject is never taken for a plural: fail closed, the clause is then
        parsed as usual (loaded).
        """
        words = cased_clause.split()
        if len(words) < 3:
            return None
        noun, aux = words[0], words[1].lower()
        if not noun.isalpha() or len(noun) < 4 or noun.lower().endswith("ss") or not noun.lower().endswith("s"):
            return None
        if noun.lower() in {"this", "these", "those", "its", "his", "hers", "ours", "yours", "theirs"}:
            return None
        if sentence_initial or not noun.islower():
            return None
        if aux not in self._PLURAL_AUX:
            return None
        if any(w[:1].isupper() for w in words[1:2]):
            return None
        return self._to_predicate_name(noun), " ".join(words[1:])

    def _build_unless(self, consequent: str, condition: str, original: str,
                      stmt_type: StatementType, consequent_initial: bool) -> 'ParseResult':
        """~Q > P (L-23); P quantified when its subject is a bare plural (L-33)."""
        plural = self._bare_plural_clause(consequent, consequent_initial)
        cond = self._parse_unasserted(condition)
        if cond.formula is None:
            return self._no_match(original)
        if plural is not None:
            cls, pred_text = plural
            var = self._fresh_var()
            predicate = self._to_predicate_name(pred_text)
            cons_formula: Formula = Universal(var, Implication(
                Predicate(cls, [var]), Predicate(predicate, [var])))
            cons_subjects: List[str] = []
            cons_predicates = [cls, predicate]
            cons_warnings: List[str] = []
            cons_status = ParseStatus.SUCCESS
            cons_conf, cons_guess = 0.8, False
        else:
            cons = self._parse_unasserted(consequent)
            if cons.formula is None:
                return self._no_match(original)
            cons_formula, cons_subjects = cons.formula, list(cons.subjects)
            cons_predicates, cons_warnings = list(cons.predicates), list(cons.warnings)
            cons_status, cons_conf, cons_guess = cons.status, cons.confidence, cons.subject_guessed
        partial = ParseStatus.PARTIAL in (cond.status, cons_status)
        return ParseResult(
            status=ParseStatus.PARTIAL if partial else ParseStatus.SUCCESS,
            formula=Implication(Negation(cond.formula), cons_formula),
            statement_type=stmt_type,
            original_text=original,
            # Only the consequent's subjects: ~Q presupposes nothing (R2, R3).
            # Capitalised names in Q stay entity candidates, which are looked
            # up whenever the sentence is loaded, so no name leaves the check.
            subjects=list(dict.fromkeys(cons_subjects)),
            predicates=list(dict.fromkeys(cond.predicates + cons_predicates)),
            confidence=round(min(cond.confidence, cons_conf) * 0.9, 4),
            warnings=list(cond.warnings) + cons_warnings,
            subject_guessed=cond.subject_guessed or cons_guess,
        )

    def extract_fronted_unless(self, match: re.Match, original: str,
                               stmt_type: StatementType) -> 'ParseResult':
        """'Unless Q, P' (L-23): ~Q > P."""
        if self._cased_current is None:
            return self._no_match(original)
        condition, consequent = self._g(match, 1).strip(), self._g(match, 2).strip()
        if not condition or not consequent:
            return self._no_match(original)
        return self._build_unless(consequent, condition, original, stmt_type, False)

    def extract_reversed_unless(self, match: re.Match, original: str,
                                stmt_type: StatementType) -> 'ParseResult':
        """
        'P unless Q' (L-23): ~Q > P. Not read this way when P is reported
        speech ('X states that P unless Q') or either side is a single word.
        """
        if self._cased_current is None:
            return self._no_match(original)
        consequent, condition = self._g(match, 1).strip(), self._g(match, 2).strip()
        left_words = [w.lower() for w in consequent.split()]
        if len(left_words) < 2 or len(condition.split()) < 2:
            return self._no_match(original)
        if any(w in self._REPORT_VERBS for w in left_words):
            return self._no_match(original)
        return self._build_unless(consequent, condition, original, stmt_type, match.start(1) == 0)

    # Past participles for the compound-predicate test below: regular -ed/-en
    # forms plus a closed list of common irregular ones.
    _PARTICIPLE = (r"(?:\w+(?:ed|en)|built|made|held|kept|sold|taught|brought|bought|put|set|"
                   r"read|led|won|shown|seen|known|found|given|taken|done|begun|drawn|grown|"
                   r"thrown|flown|sung|hung|laid|paid|said|told|left|lost|met|sent|spent|struck|"
                   r"stood|understood|upheld|withdrawn|worn|wound|written)")
    _PASSIVE_IN_LEFT = re.compile(
        r"\b(?:is|are|was|were|been|being|has|have|had)\s+(?:\w+ly\s+)?" + _PARTICIPLE + r"\b")
    _SUBJECTLESS_RIGHT = re.compile(
        r"^(?:(?:\w+ly|then|later|also|since|soon|again)\s+)?" + _PARTICIPLE + r"\b")

    def _is_compound_predicate(self, left_text: str, right_text: str) -> bool:
        """
        'X was drafted and subsequently archived' (Block 3c): the 'and'
        joins two participles of one passive or perfect clause, not two
        clauses. The right side has no subject of its own: it opens, after
        at most one adverb, with a lower-case participle. Splitting there
        made the adverb a subject ('subsequently').
        """
        # Without the original capitals a name ("Steven") cannot be told
        # from a participle, so the test is not applied.
        return bool(self._cased_current is not None
                    and right_text[:1].islower()
                    and self._SUBJECTLESS_RIGHT.match(right_text)
                    and self._PASSIVE_IN_LEFT.search(left_text))

    _ELLIPSIS_AUX = r"(?:is|are|was|were|does|do|did|has|have|had|can|could|will|would)"
    # "neither does Y", "nor is Y", "so does Y", "as does Y" ...
    _ELLIPSIS_FRONT = re.compile(
        r"^(?:neither|nor|so|as)\s+" + _ELLIPSIS_AUX + r"\s+(?:the\s+)?([^,]+?)(?:\s+(?:either|too))?(?:,\s+(.+))?$",
        re.IGNORECASE)
    # "Y did not either", "Y does too"
    _ELLIPSIS_BACK = re.compile(
        r"^(?:the\s+)?([^,]+?)\s+" + _ELLIPSIS_AUX + r"(?:\s+not|n't)?\s+(?:either|too)(?:,\s+(.+))?$",
        re.IGNORECASE)

    def _elliptical_clause(self, left_text: str, left_result: 'ParseResult',
                           right_text: str) -> Optional[Tuple[str, Optional[str]]]:
        """
        'A, and neither does Y', 'A, nor is Y', 'A, and so does Y', 'A, and Y
        did not either' (Q-001; rulings L-1, L-10 read the full clauses): the
        elided clause is A with Y in place of A's subject, so it is rebuilt
        as that text. Applied only when A has exactly one subject and A's text
        begins with it; otherwise None and the conjunct is parsed as written.
        Returns (rebuilt clause, trailing comma clause dropped or None).
        """
        m = self._ELLIPSIS_FRONT.match(right_text) or self._ELLIPSIS_BACK.match(right_text)
        if not m or left_result.formula is None or len(left_result.subjects) != 1:
            return None
        new_subject = m.group(1).strip()
        if not new_subject or new_subject.lower() in self._CANDIDATE_STOPWORDS:
            return None
        subject = left_result.subjects[0]
        head = re.match(r"^(?:the\s+)?" + re.escape(subject) + r"\b", left_text, re.IGNORECASE)
        if not head:
            return None
        rest = left_text[head.end():].strip()
        if not rest:
            return None
        return f"{new_subject} {rest}", m.group(2)

    # Simple past forms that do not end in -ed (closed list), for the
    # coordinated-predicate test below.
    _IRREGULAR_PAST = {
        "became", "began", "came", "went", "took", "gave", "grew", "wrote", "drew", "flew",
        "rose", "fell", "ran", "saw", "knew", "spoke", "stood", "found", "told", "left", "lost",
        "met", "sent", "spent", "brought", "bought", "taught", "thought", "caught", "fought",
        "sought", "won", "wore", "bore", "chose", "broke", "froze", "drove", "rode", "ate",
        "sat", "lay", "hid", "shook", "swam", "sang", "rang", "drank", "sank", "struck", "hung",
        "held", "kept", "slept", "felt", "meant", "built", "lent", "paid", "laid", "said", "led",
        "fed", "fled", "made", "shot", "lit", "got", "sold", "won", "understood", "withdrew",
        "overtook", "undertook", "forgot", "upheld",
    }
    # Words ending in -s that are not verbs and may follow "and".
    _NOT_VERB_S = {
        "its", "this", "his", "hers", "ours", "yours", "theirs", "thus", "perhaps", "always",
        "sometimes", "besides", "unless", "across", "towards", "afterwards", "us", "as", "less",
        "various", "news", "plus", "whereas", "series", "species", "means",
    }
    _VP_ADVERBS = {"also", "later", "then", "still", "often", "now", "again", "soon", "once", "never"}

    def _is_finite_verb(self, word: str) -> bool:
        w = word.lower()
        if w in _AUXILIARIES or w in self._IRREGULAR_PAST:
            return True
        if w in self._NOT_VERB_S or not re.fullmatch(r"[a-z][a-z-]*", w):
            return False
        return w.endswith("ed") or (w.endswith("s") and not w.endswith(("ss", "us")))

    def _shared_subject_clause(self, left_text: str, left_result: 'ParseResult',
                               right_text: str) -> Optional[str]:
        """
        'X V-ed A and W-s B' (coordinated predicates, Q-001, V-094; read as
        P(x) & Q(x) by R1 and R5): the right conjunct has no subject of its
        own. It opens, after at most one adverb, with a lower-case finite verb
        (an auxiliary, a simple past, or a form in -s or -ed), and the word
        after that verb is not an auxiliary or a past form ('prices rose' has
        its own subject 'prices'). The right conjunct is then rebuilt with the left
        conjunct's subject in front. Applied only when the left conjunct has
        exactly one subject and its text begins with it; otherwise None.
        Names in the right conjunct stay names and are checked as before.
        """
        if self._cased_current is None or left_result.formula is None or len(left_result.subjects) != 1:
            return None
        words = right_text.split()
        if words and words[0].lower() in self._VP_ADVERBS | set(_ADVERB_OPENERS):
            words = words[1:]
        if len(words) < 2 or not words[0][:1].islower() or not self._is_finite_verb(words[0]):
            return None
        second = words[1].lower()
        if (words[0].lower() not in _AUXILIARIES and words[1][:1].islower()
                and (second in _AUXILIARIES or second in self._IRREGULAR_PAST or second.endswith("ed"))):
            # "prices rose", "prices have risen": the first word is the
            # conjunct's own subject. (A form in -s after a verb is an object:
            # "sold copies abroad".)
            return None
        subject = left_result.subjects[0]
        head = re.match(r"^(?:the\s+)?" + re.escape(subject) + r"\b", left_text, re.IGNORECASE)
        if not head or not left_text[head.end():].strip():
            return None
        return f"{left_text[:head.end()]} {right_text}"

    def extract_conjunction(self, match: re.Match, original: str,
                            stmt_type: StatementType) -> ParseResult:
        """Extract: 'P and Q' → P ∧ Q"""
        # "A, and B": the comma belongs to the coordination, not to A. Left on
        # A it made every pattern miss A, so A fell to the subject guess
        # (C007 P289 "Hogwarts is not real, and ...").
        left_text = self._g(match, 1).strip().rstrip(",;").strip()
        right_text = self._g(match, 2).strip()
        if self._is_compound_predicate(left_text, right_text):
            # One clause with a coordinated predicate: let the singular
            # patterns or an edge reduction take the whole sentence.
            return self._no_match(original)

        left_result = self.parse(left_text)
        warnings = []
        elided = self._elliptical_clause(left_text, left_result, right_text)
        if elided is not None:
            right_text, dropped = elided
            if dropped:
                warnings.append(f"Trailing clause '{dropped}' removed from the elliptical "
                                f"conjunct; its content was NOT parsed or verified.")
        else:
            shared = self._shared_subject_clause(left_text, left_result, right_text)
            if shared is not None:
                right_text = shared
        right_result = self.parse(right_text)
        
        if left_result.status == ParseStatus.FAILED:
            left_formula = Predicate(self._to_predicate_name(left_text), [self._fresh_var()])
            warnings.append(f"Could not parse left conjunct '{left_text}'")
        else:
            left_formula = left_result.formula
            warnings.extend(left_result.warnings)
        
        if right_result.status == ParseStatus.FAILED:
            right_formula = Predicate(self._to_predicate_name(right_text), [self._fresh_var()])
            warnings.append(f"Could not parse right conjunct '{right_text}'")
        else:
            right_formula = right_result.formula
            warnings.extend(right_result.warnings)
        
        formula = Conjunction(left_formula, right_formula)
        
        subjects = list(dict.fromkeys(left_result.subjects + right_result.subjects))
        predicates = list(dict.fromkeys(left_result.predicates + right_result.predicates))
        
        return ParseResult(
            status=ParseStatus.SUCCESS if not warnings else ParseStatus.PARTIAL,
            formula=formula,
            statement_type=stmt_type,
            original_text=original,
            subjects=subjects,
            predicates=predicates,
            confidence=min(left_result.confidence, right_result.confidence) * 0.85,
            warnings=warnings,
            subject_guessed=left_result.subject_guessed or right_result.subject_guessed
        )

    _ANAPHORIC_OPENERS = {"he", "she", "it", "they", "him", "her", "them", "his", "its", "their",
                          "both", "this", "that", "these", "those", "one", "each", "either",
                          "neither", "there", "such", "another", "other", "others"}

    def extract_but_conjunction(self, match: re.Match, original: str,
                                stmt_type: StatementType) -> ParseResult:
        """
        'A, but B' -> A & B (R5). Gives up when the sentence opens with
        sentential negation (the opener keeps scope over the whole text, as
        for 'A; B') or when either conjunct does not parse; the sentence then
        goes the way it went before (trailing clause removed, its names still
        looked up).
        """
        if self._OUTER_NEGATION_OPENER.match(original.strip()):
            return self._no_match(original)
        # B whose subject points back into A ("..., but she is remembered in
        # Wellington", "..., but both are younger ...", "..., but its
        # translations ...", "..., but the citation is brief"): the engine
        # does not resolve anaphora, so B's subject could not be looked up and
        # the sentence would be refused (C001 P061, C007 P133, C009 P297,
        # C011 P164, C008 P287). Such a B is left to the old route. A listed
        # name with "the" ("the Royal Society", L-46) is not an anaphor.
        right = self._g(match, 2).strip()
        words = right.split()
        if words and (words[0].lower() in self._ANAPHORIC_OPENERS
                      or (words[0].lower() == "the" and len(words) > 1 and words[1][:1].islower())):
            return self._no_match(original)
        result = self.extract_conjunction(match, original, stmt_type)
        if result.status == ParseStatus.FAILED or any(
                w.startswith("Could not parse") for w in result.warnings):
            return self._no_match(original)
        # Both conjuncts quantified ("Every house has a garden, but no house
        # has a pond"): the subjects are class terms, not entities, so the
        # result keeps a quantified type and strict mode does not look the
        # classes up (C001 P300, C007 P239, C008 P041 refused in strict mode).
        left_type = self.parse(self._g(match, 1).strip()).statement_type
        right_type = self.parse(right).statement_type
        if all(t.name.startswith(("UNIVERSAL", "PARTICULAR")) for t in (left_type, right_type)):
            result.statement_type = left_type
        result.warnings.append("'A, but B' read as the conjunction A & B (R5).")
        return result

    def extract_disjunction(self, match: re.Match, original: str,
                            stmt_type: StatementType) -> ParseResult:
        """Extract: 'P or Q' → P ∨ Q"""
        left_text = self._g(match, 1).strip()
        right_text = self._g(match, 2).strip()
        
        left_result = self._parse_unasserted(left_text)
        right_result = self._parse_unasserted(right_text)

        warnings = []

        if left_result.status == ParseStatus.FAILED:
            left_formula = Predicate(self._to_predicate_name(left_text), [self._fresh_var()])
            warnings.append(f"Could not parse left disjunct '{left_text}'")
        else:
            left_formula = left_result.formula
        
        if right_result.status == ParseStatus.FAILED:
            right_formula = Predicate(self._to_predicate_name(right_text), [self._fresh_var()])
            warnings.append(f"Could not parse right disjunct '{right_text}'")
        else:
            right_formula = right_result.formula
        
        formula = Disjunction(left_formula, right_formula)
        
        subjects = list(dict.fromkeys(left_result.subjects + right_result.subjects))
        predicates = list(dict.fromkeys(left_result.predicates + right_result.predicates))
        
        return ParseResult(
            status=ParseStatus.SUCCESS if not warnings else ParseStatus.PARTIAL,
            formula=formula,
            statement_type=stmt_type,
            original_text=original,
            subjects=subjects,
            predicates=predicates,
            confidence=min(left_result.confidence, right_result.confidence) * 0.85,
            warnings=warnings,
            subject_guessed=left_result.subject_guessed or right_result.subject_guessed
        )

    def extract_outer_negation(self, match: re.Match, original: str,
                               stmt_type: StatementType) -> ParseResult:
        """Extract: 'It is not the case that P' → ~P (outer negation, R2 and R3)."""
        inner = self.parse(self._g(match, 1).strip())
        warnings = list(inner.warnings)
        if inner.formula is None:
            inner_formula: Formula = Predicate(self._to_predicate_name(match.group(1)), [self._fresh_var()])
            warnings.append("Could not parse the negated clause; using a simple predicate")
        else:
            inner_formula = inner.formula
        return ParseResult(
            status=ParseStatus.SUCCESS if inner.formula is not None else ParseStatus.PARTIAL,
            formula=Negation(inner_formula),
            statement_type=stmt_type,
            original_text=original,
            subjects=list(inner.subjects),
            predicates=list(inner.predicates),
            confidence=round(inner.confidence * 0.95, 4),
            warnings=warnings,
            subject_guessed=inner.subject_guessed,
        )

    def extract_biconditional(self, match: re.Match, original: str,
                              stmt_type: StatementType) -> ParseResult:
        """Extract: 'P if and only if Q' → P ≡ Q (R7)."""
        left_text, right_text = self._g(match, 1).strip(), self._g(match, 2).strip()
        left, right = self._parse_unasserted(left_text), self._parse_unasserted(right_text)
        warnings = list(left.warnings) + list(right.warnings)
        if left.formula is None or right.formula is None:
            warnings.append("Could not parse one side of the biconditional")
        left_formula = left.formula or Predicate(self._to_predicate_name(left_text), [self._fresh_var()])
        right_formula = right.formula or Predicate(self._to_predicate_name(right_text), [self._fresh_var()])
        subjects = list(dict.fromkeys(left.subjects + right.subjects))
        return ParseResult(
            status=ParseStatus.SUCCESS if left.formula is not None and right.formula is not None else ParseStatus.PARTIAL,
            formula=Biconditional(left_formula, right_formula),
            statement_type=stmt_type,
            original_text=original,
            subjects=subjects,
            predicates=list(dict.fromkeys(left.predicates + right.predicates)),
            confidence=round(min(left.confidence, right.confidence) * 0.9, 4),
            warnings=warnings,
            subject_guessed=left.subject_guessed or right.subject_guessed,
        )

    def extract_reported(self, match: re.Match, original: str,
                         stmt_type: StatementType) -> ParseResult:
        """
        Extract: 'X states that P', 'According to X, P'.

        Formalised as Reports(X) & P. The source X is the subject of the
        main predication, so the statement is existentially loaded whatever
        P is (R1, R5). The subjects of P are kept, so they are verified too.
        """
        source = self._to_subject_name(match.group(1))
        content = self.parse(self._g(match, 2).strip())
        source_formula = Predicate("Reports", [source])
        warnings = list(content.warnings)
        if content.formula is None:
            formula: Formula = source_formula
            warnings.append("Reported content could not be parsed; only the source is verified")
        else:
            formula = Conjunction(source_formula, content.formula)
        subjects = [source] + [s for s in content.subjects if s != source]
        return ParseResult(
            status=ParseStatus.SUCCESS if content.formula is not None else ParseStatus.PARTIAL,
            formula=formula,
            statement_type=stmt_type,
            original_text=original,
            subjects=subjects,
            predicates=["Reports"] + list(content.predicates),
            confidence=round(content.confidence * 0.9, 4),
            warnings=warnings,
            subject_guessed=content.subject_guessed,
        )

    def extract_property_query(self, match: re.Match, original: str,
                               stmt_type: StatementType) -> ParseResult:
        """Extract: 'What is the X of Y?' → Query for X(Y)"""
        property_name = self._to_predicate_name(match.group(1))
        subject = self._to_subject_name(match.group(2))
        
        # Represent as a predicate (the actual query handling is downstream)
        formula = Predicate(property_name, [subject])
        
        return ParseResult(
            status=ParseStatus.SUCCESS,
            formula=formula,
            statement_type=stmt_type,
            original_text=original,
            subjects=[subject],
            predicates=[property_name],
            confidence=0.8,
            warnings=["This is a query, not an assertion"]
        )
    
    def _fallback_subject(self, normalized: str, original: str) -> str:
        """
        Subject of a sentence no pattern matched (defect SX).

        Previously the first word, which made 'the', 'certainly' and
        'albert' subjects. Now, in order:
          1. the noun phrase before the first auxiliary verb;
          2. the leading capitalised name run in the original text;
          3. the first word after any article.
        """
        words = normalized.split()
        first_clause = normalized.split(",", 1)[0].split()
        for i, word in enumerate(first_clause):
            if word in _AUXILIARIES and i > 0:
                return self._to_subject_name(' '.join(first_clause[:i]))
        stripped = original.strip()
        m = re.match(r"^(?:(?:[Tt]he|[Aa]n?)\s+)?([A-Z][^\s,;:()]*(?:\s+(?:of|the|de|van|von|zu|o)\b|\s+[A-Z0-9][^\s,;:()]*)*)", stripped)
        if m and m.group(1).lower() not in self._CANDIDATE_STOPWORDS:
            return self._to_subject_name(m.group(1).lower())
        rest = [w for w in words if w not in ("the", "a", "an")]
        return self._clean_subject_token(rest[0]) if rest else ""

    def _fallback_parse(self, normalized: str, original: str, allow_guess: bool = True) -> Optional[ParseResult]:
        """Fallback parsing when no pattern matches."""
        words = normalized.split()
        if len(words) >= 2:
            subject = self._fallback_subject(normalized, original)
            if subject:
                subject_words = subject.split()
                predicate = '_'.join(words[len(subject_words):]) or '_'.join(words[1:])
                formula = Predicate(self._to_predicate_name(predicate.replace('_', ' ')), [subject])
                return ParseResult(
                    status=ParseStatus.PARTIAL,
                    formula=formula,
                    statement_type=StatementType.UNKNOWN,
                    original_text=original,
                    subjects=[subject],
                    predicates=[predicate],
                    confidence=0.3,
                    warnings=["No pattern matched; using fallback parsing"],
                    subject_guessed=True
                )
        if not allow_guess:
            return None

        return ParseResult(
            status=ParseStatus.FAILED,
            formula=None,
            statement_type=StatementType.UNKNOWN,
            original_text=original,
            subjects=[],
            predicates=[],
            confidence=0.0,
            warnings=["Could not parse statement"]
        )


# =============================================================================
# Integrated Pipeline: Parser + Analyzer
# =============================================================================

class NTPPipeline:
    """
    Integrated pipeline combining Formula Parser and Krampitz Analyzer.
    
    This represents the first two steps of the V.E.R.A. verification:
    1. Parse natural language → NTP Formula
    2. Analyze formula → Existential loading characteristic
    """
    
    def __init__(self):
        self.parser = FormulaParser()
        self.analyzer = KrampitzAnalyzer()
    
    def process(self, text: str) -> Dict[str, Any]:
        """
        Process a natural language statement through the NTP pipeline.
        
        Args:
            text: Natural language input
            
        Returns:
            Complete analysis including parse result and Krampitz analysis
        """
        # Step 1: Parse
        parse_result = self.parser.parse(text)
        
        result = {
            "input": text,
            "parse": parse_result.to_dict(),
        }
        
        # Step 2: Analyze (if parsing succeeded)
        if parse_result.formula:
            krampitz_result = self.analyzer.analyze(parse_result.formula)
            result["analysis"] = krampitz_result.to_dict()
            result["requires_existence_check"] = krampitz_result.requires_existence_check
            result["subjects_to_verify"] = parse_result.subjects if krampitz_result.requires_existence_check else []
        else:
            result["analysis"] = None
            result["requires_existence_check"] = False
            result["subjects_to_verify"] = []
        
        return result


# =============================================================================
# Test Suite
# =============================================================================

def run_parser_tests():
    """Run the embedded parser test suite."""
    parser = FormulaParser()
    analyzer = KrampitzAnalyzer()
    
    print("=" * 70)
    print("V.E.R.A. Formula Parser - Test Suite")
    print("=" * 70)
    print()
    
    test_cases = [
        # Universal statements
        ("All swans are white", StatementType.UNIVERSAL_AFFIRMATIVE, Characteristic.N),
        ("All men are mortal", StatementType.UNIVERSAL_AFFIRMATIVE, Characteristic.N),
        ("Every bird has feathers", StatementType.UNIVERSAL_AFFIRMATIVE, Characteristic.N),
        ("No fish are mammals", StatementType.UNIVERSAL_NEGATIVE, Characteristic.N),
        
        # Particular statements  
        ("Some birds are black", StatementType.PARTICULAR_AFFIRMATIVE, Characteristic.E),
        ("Some swans are not white", StatementType.PARTICULAR_NEGATIVE, Characteristic.E),
        
        # Singular statements
        ("Socrates is mortal", StatementType.SINGULAR_AFFIRMATIVE, Characteristic.E),
        ("The moon is round", StatementType.SINGULAR_AFFIRMATIVE, Characteristic.E),
        ("Pegasus is not real", StatementType.SINGULAR_NEGATIVE, Characteristic.N),
        
        # Existence claims
        ("Does the Higgs boson exist?", StatementType.EXISTENCE_CLAIM, Characteristic.E),
        ("Unicorns exist", StatementType.EXISTENCE_CLAIM, Characteristic.E),
        ("There is a planet beyond Neptune", StatementType.EXISTENCE_CLAIM, Characteristic.E),
        
        # Conditionals
        ("If it rains then the ground is wet", StatementType.CONDITIONAL, None),  # Complex
        ("If Socrates is a man then Socrates is mortal", StatementType.CONDITIONAL, None),
        
        # Property queries
        ("What is the mass of the Higgs boson?", StatementType.PROPERTY_QUERY, Characteristic.E),
    ]
    
    passed = 0
    failed = 0
    
    for text, expected_type, expected_char in test_cases:
        result = parser.parse(text)
        
        type_match = result.statement_type == expected_type
        
        char_match = True
        actual_char = None
        if result.formula and expected_char:
            analysis = analyzer.analyze(result.formula)
            actual_char = analysis.characteristic
            char_match = actual_char == expected_char
        
        success = type_match and char_match and result.status != ParseStatus.FAILED
        
        if success:
            passed += 1
            status = "✓ PASS"
        else:
            failed += 1
            status = "✗ FAIL"
        
        print(f"[{status}] \"{text}\"")
        print(f"  Type: {result.statement_type.name} (expected: {expected_type.name}) {'✓' if type_match else '✗'}")
        if result.formula:
            print(f"  Formula: {result.formula}")
            if actual_char:
                print(f"  Characteristic: {actual_char.value} (expected: {expected_char.value if expected_char else 'N/A'}) {'✓' if char_match else '✗'}")
        print(f"  Subjects: {result.subjects}")
        print(f"  Confidence: {result.confidence:.2f}")
        if result.warnings:
            print(f"  Warnings: {result.warnings}")
        print()
    
    print("=" * 70)
    print(f"Results: {passed} passed, {failed} failed out of {len(test_cases)} tests")
    print("=" * 70)
    
    return passed, failed


def run_pipeline_demo():
    """Demonstrate the full NTP pipeline."""
    print()
    print("=" * 70)
    print("V.E.R.A. NTP Pipeline - Integration Demo")
    print("=" * 70)
    print()
    
    pipeline = NTPPipeline()
    
    demo_statements = [
        "All swans are white",
        "Socrates is mortal",
        "Does the Higgs boson exist?",
        "Some unicorns have golden horns",
        "If it is a mammal then it is warm-blooded",
    ]
    
    for statement in demo_statements:
        print(f"Input: \"{statement}\"")
        print("-" * 50)
        
        result = pipeline.process(statement)
        
        if result["parse"]["formula"]:
            print(f"Formula: {result['parse']['formula']}")
            print(f"Type: {result['parse']['statement_type']}")
            print(f"Characteristic: {result['analysis']['characteristic']}")
            print(f"Rule Chain: {' → '.join(result['analysis']['rule_chain'])}")
            print(f"Requires E! Check: {result['requires_existence_check']}")
            if result['subjects_to_verify']:
                print(f"Subjects to Verify: {result['subjects_to_verify']}")
        else:
            print(f"Parse failed: {result['parse']['warnings']}")
        
        print()


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    print()
    print("╔══════════════════════════════════════════════════════════════════╗")
    print("║     V.E.R.A. - Verified Existence and Reason Architecture        ║")
    print("║                    Formula Parser v0.1.0                          ║")
    print("║                                                                    ║")
    print("║  Converting natural language to NTP formulas                      ║")
    print("╚══════════════════════════════════════════════════════════════════╝")
    print()
    
    # Run tests
    passed, failed = run_parser_tests()
    
    # Run demo
    run_pipeline_demo()
    
    # Interactive mode hint
    print("=" * 70)
    print("Interactive Usage:")
    print("  from formula_parser import NTPPipeline")
    print("  pipeline = NTPPipeline()")
    print("  result = pipeline.process('All swans are white')")
    print("=" * 70)
