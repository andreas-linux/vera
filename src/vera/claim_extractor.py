"""
V.E.R.A. Claim Extraction Module
================================
Segments unstructured text or tool-call output into claims that the
Krampitz analyser can classify and the E! Verification Service can check.

Status: experimental in 0.2.0. This is a first version: it is covered by
unit tests, it has never been scored on an unseen evaluation set, and it
has no evaluation figures of its own.

History, stated plainly: Episode 21 of V.E.R.A. Saturday (June 2026)
described `claim_extractor.py` v0.1.0. That file was produced in a working
session and never reached this repository. This module is the first
committed version. It keeps the published interface (the class names and
fields recorded in the Episode 21 handover) and replaces the six regular
expression patterns of v0.1.0 with the engine's own formula parser, so a
claim is read here exactly as the verification pipeline reads it.

What it does: split text into sentences, parse each one, report its
subject(s), every proper name in it, its Krampitz characteristic (e or n)
and whether it needs an existence check. JSON from a tool call is
flattened to one claim per value.

What it does not do: it does not look anything up, it does not verify its
own output, and it does not resolve pronouns (Episode 21, FM-02).

Version: 0.2.0
Licence: GPL-3.0-or-later
"""
import json
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Iterable, List, Optional

from .formula_parser import FormulaParser, ParseStatus, StatementType
from .krampitz_analyzer import KrampitzAnalyzer

__all__ = ["ClaimConfidence", "ClaimCategory", "ExtractedClaim",
           "ExtractionResult", "ClaimExtractor", "FfactScore"]


class ClaimConfidence(Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class ClaimCategory(Enum):
    ENTITY_EXISTENCE = "ENTITY_EXISTENCE"
    PROPERTY_ATTRIBUTION = "PROPERTY_ATTRIBUTION"
    RELATIONAL = "RELATIONAL"
    NUMERICAL = "NUMERICAL"
    TOOL_CALL_RESULT = "TOOL_CALL_RESULT"


@dataclass
class ExtractedClaim:
    claim_id: str
    raw_text: str
    subject: Optional[str]
    predicate: Optional[str]
    object_: Optional[str]
    category: ClaimCategory
    confidence: ClaimConfidence
    requires_e_check: bool
    # Added in 0.2.0
    characteristic: str = "e"            # Krampitz characteristic, "e" or "n"
    subjects: List[str] = field(default_factory=list)
    names: List[str] = field(default_factory=list)   # every proper name in the claim
    hedged: bool = False              # information only (L-47); changes nothing
    subject_guessed: bool = False
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        d = dict(self.__dict__)
        d["category"] = self.category.value
        d["confidence"] = self.confidence.value
        return d


@dataclass
class ExtractionResult:
    source_text: str
    claims: List[ExtractedClaim]
    total_claims: int
    e_type_count: int
    n_type_count: int
    skipped_lines: List[str]

    def names(self) -> List[str]:
        """Every proper name surfaced, in order of first appearance."""
        seen: Dict[str, str] = {}
        for c in self.claims:
            for n in c.names:
                seen.setdefault(n.casefold(), n)
        return list(seen.values())

    def to_dict(self) -> Dict[str, Any]:
        return {"total_claims": self.total_claims, "e_type_count": self.e_type_count,
                "n_type_count": self.n_type_count, "skipped_lines": self.skipped_lines,
                "claims": [c.to_dict() for c in self.claims]}


# Hedges. Episode 21's v0.1.0 sent a hedged sentence ("might", "reportedly")
# down the n-type path, unchecked. Ruled otherwise on 24 Dec 2026 (L-47): a
# modal sentence is read and checked like any other, because "X might own Y"
# with a made-up X would otherwise pass. The hedge is recorded as information.
_HEDGE = re.compile(
    r"\b(?:might|could|may|possibly|perhaps|reportedly|allegedly|unclear|uncertain|"
    r"it\s+seems|appears?\s+to|is\s+said\s+to\s+be\s+possible)\b", re.IGNORECASE)
_ABBREVIATIONS = {"dr", "mr", "mrs", "ms", "prof", "inc", "ltd", "co", "st", "no",
                  "vs", "e.g", "i.e", "etc", "jr", "sr", "u.s", "u.k", "n.z"}
_SENTENCE_END = re.compile(r"(?<=[.!?])[\"'”’)]*\s+(?=[\"'“‘(]?[A-Z0-9])")
_NUMERIC = re.compile(r"\d")
_NO_CONTENT = re.compile(r"^[\W_]*$")


def split_sentences(text: str) -> List[str]:
    """Sentence split that does not break after a title, an initial or a known abbreviation."""
    out: List[str] = []
    for block in re.split(r"\n\s*\n|\n(?=\s*[-*•]\s)", text):
        block = re.sub(r"^\s*[-*•]\s+", "", re.sub(r"\s+", " ", block)).strip()
        if not block:
            continue
        pieces = _SENTENCE_END.split(block)
        buf = ""
        for piece in pieces:
            buf = f"{buf} {piece}".strip() if buf else piece
            last = buf.rstrip(".!?\"'”’)").rsplit(" ", 1)[-1].lower()
            if buf.endswith(".") and (last in _ABBREVIATIONS or (len(last) == 1 and last.isalpha())):
                continue          # "Dr." or "A." : the sentence goes on
            out.append(buf)
            buf = ""
        if buf:
            out.append(buf)
    return out


class ClaimExtractor:
    """`extract(text)` returns one claim per sentence or tool-call value."""

    def __init__(self) -> None:
        self._parser = FormulaParser()
        self._analyser = KrampitzAnalyzer()

    # -- public ---------------------------------------------------------
    def extract(self, text: str) -> ExtractionResult:
        claims: List[ExtractedClaim] = []
        skipped: List[str] = []
        payload = self._as_json(text)
        if payload is not None:
            for path, value in self._flatten(payload):
                self._json_claim(path, value, claims, skipped)
        else:
            for line in split_sentences(text):
                inner = self._as_json(line)
                if inner is not None:
                    for path, value in self._flatten(inner):
                        self._json_claim(path, value, claims, skipped)
                else:
                    self._sentence_claim(line, claims, skipped)
        for i, c in enumerate(claims, 1):
            c.claim_id = f"CLM-{i:04d}"
        e = sum(1 for c in claims if c.characteristic == "e")
        return ExtractionResult(text, claims, len(claims), e, len(claims) - e, skipped)

    # -- sentences ------------------------------------------------------
    def _sentence_claim(self, sentence: str, claims: List[ExtractedClaim], skipped: List[str]) -> None:
        if _NO_CONTENT.match(sentence) or sentence.rstrip().endswith("?"):
            skipped.append(sentence)          # a question asserts nothing
            return
        parsed = self._parser.parse(sentence)
        if parsed.status == ParseStatus.FAILED or parsed.formula is None:
            skipped.append(sentence)
            return
        characteristic = self._analyser.analyze(parsed.formula).characteristic.value
        names = self._names(sentence)
        hedged = bool(_HEDGE.search(sentence))
        guessed = bool(getattr(parsed, "subject_guessed", False))
        described = list(getattr(parsed, "descriptive_subjects", []) or [])
        if guessed or described:
            confidence = ClaimConfidence.LOW
        elif parsed.confidence >= 0.8:
            confidence = ClaimConfidence.HIGH
        else:
            confidence = ClaimConfidence.MEDIUM
        if parsed.statement_type == StatementType.EXISTENCE_CLAIM:
            category = ClaimCategory.ENTITY_EXISTENCE
        elif _NUMERIC.search(sentence):
            category = ClaimCategory.NUMERICAL
        elif len(names) >= 2:
            category = ClaimCategory.RELATIONAL
        else:
            category = ClaimCategory.PROPERTY_ATTRIBUTION
        subject = parsed.subjects[0] if parsed.subjects else None
        others = [n for n in names if subject is None or n.casefold() != subject.casefold()]
        claims.append(ExtractedClaim(
            claim_id="", raw_text=sentence, subject=subject,
            predicate=parsed.predicates[0] if parsed.predicates else None,
            object_=others[0] if category == ClaimCategory.RELATIONAL and others else None,
            category=category, confidence=confidence,
            requires_e_check=(characteristic == "e"),
            characteristic=characteristic,
            subjects=list(parsed.subjects), names=names, hedged=hedged,
            subject_guessed=guessed, warnings=list(parsed.warnings)))

    def _names(self, text: str) -> List[str]:
        seen: Dict[str, str] = {}
        for run in self._parser._name_runs(text):
            seen.setdefault(run.casefold(), run)
        return list(seen.values())

    # -- tool-call output -----------------------------------------------
    @staticmethod
    def _as_json(text: str) -> Optional[Any]:
        s = text.strip()
        if not s or s[0] not in "{[":
            return None
        try:
            return json.loads(s)
        except ValueError:
            return None

    def _flatten(self, node: Any, path: str = "") -> Iterable[tuple]:
        if isinstance(node, dict):
            for k, v in node.items():
                yield from self._flatten(v, f"{path}.{k}" if path else str(k))
        elif isinstance(node, list):
            for i, v in enumerate(node):
                yield from self._flatten(v, f"{path}[{i}]")
        else:
            yield path, node

    def _json_claim(self, path: str, value: Any, claims: List[ExtractedClaim], skipped: List[str]) -> None:
        if value is None or isinstance(value, bool) or (isinstance(value, str) and not value.strip()):
            skipped.append(f"{path}: {value!r}")
            return
        text = str(value)
        if isinstance(value, str):
            names = self._names(text) or ([text] if text[:1].isupper() else [])
        else:
            names = []
        numeric = not isinstance(value, str) or bool(_NUMERIC.search(text))
        claims.append(ExtractedClaim(
            claim_id="", raw_text=f"{path}: {text}", subject=names[0] if names else None,
            predicate=path, object_=None, category=ClaimCategory.TOOL_CALL_RESULT,
            confidence=ClaimConfidence.MEDIUM if names else ClaimConfidence.LOW,
            # A value returned by a tool asserts that something is so (R1):
            # loaded. It needs an existence check when it names something.
            requires_e_check=bool(names), characteristic="e",
            subjects=[n.lower() for n in names[:1]], names=names,
            warnings=[] if names or not numeric else
            ["Numeric value with no named entity: nothing to look up; the figure itself is not verified."]))


class FfactScore:
    """
    Simplified Ffact (after Min et al., 2023, as used in Episode 21): the
    share of ground-truth entities that the extractor surfaced as a name
    or a subject. It measures extraction recall. It is not a verification
    result and not an accuracy rate.
    """

    @staticmethod
    def score(result: ExtractionResult, ground_truth_entities: Iterable[str]) -> Dict[str, Any]:
        truth = [g for g in ground_truth_entities]
        surfaced = {n.casefold() for n in result.names()}
        surfaced |= {s.casefold() for c in result.claims for s in c.subjects}
        found = [g for g in truth if g.casefold() in surfaced]
        missed = [g for g in truth if g.casefold() not in surfaced]
        return {"ffact": round(len(found) / len(truth), 3) if truth else None,
                "found": found, "missed": missed, "ground_truth": len(truth)}
