"""
V.E.R.A. Pipeline
==================
The existence gate for one English sentence.

Joins the parts into a single call, ``VERAPipeline.run(sentence)``:
    FormulaParser         -- reads the sentence into an NTP formula and finds
                             its subjects and other named entities
    KrampitzAnalyzer      -- gives the formula its characteristic, e or n
                             (rules R1 to R9)
    EVerificationService  -- looks each subject up in the E! Corpus:
                             EXISTS / NOT_EXISTS / UNKNOWN, with provenance
    VerifiedResponse      -- the verdict, with every step in an audit trail

Verdicts: VERIFIED and NO_CHECK_REQUIRED are allowed; NOT_EXISTS and REFUSAL
are blocked. A subject that cannot be evidenced is refused (fail closed), never
assumed to exist. ``run(sentence, strict=True)`` also looks up every named
entity in a sentence that presupposes nothing.

Identity reasoning between differently named entities (Wessel's D1 to D4,
the "D-Service") is not implemented; the ``DServiceStub`` class below is a
placeholder that the pipeline never calls, so it changes no verdict.

Licence: GPL-3.0-or-later
"""

import re
import uuid
import json
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone

from .krampitz_analyzer import KrampitzAnalyzer, Characteristic
from .formula_parser import FormulaParser, ParseStatus
from .e_verification_service import EVerificationService, ExistenceStatus, ExistenceResult
from .name_tokeniser import build_lexicon, find_names


# =============================================================================
# One sentence per call
# =============================================================================
# The gate reads its input as one formula. Text with more than one sentence
# would get one verdict for all of it, and a conditional first sentence made
# the whole text n-type, leaving the next sentence's names unchecked in default
# mode (a false allow under NTP found by the queue run of 24 Dec, V-088;
# design note Q-013 section 5.7). Such text is refused, never read as one.
# A boundary is ".", "!" or "?" followed by space and a capital letter, a
# digit or an opening quote, except after a title, an initial or a listed
# abbreviation ("Dr. Who", "A. Einstein", "U.S. law").
_ABBREVIATIONS = {"dr", "mr", "mrs", "ms", "prof", "inc", "ltd", "co", "st", "no",
                  "vs", "e.g", "i.e", "etc", "jr", "sr", "u.s", "u.k", "n.z", "mt", "ft"}
_SENTENCE_END = re.compile(r"(?<=[.!?])[\"'”’)]*\s+(?=[\"'“‘(]?[A-Z0-9])")


def count_sentences(text: str) -> int:
    """Number of sentences in `text` by the boundary rule above (0 for blank text)."""
    pieces = _SENTENCE_END.split(re.sub(r"\s+", " ", text).strip())
    count, buf = 0, ""
    for piece in pieces:
        if not piece:
            continue
        buf = f"{buf} {piece}" if buf else piece
        last = buf.rstrip(".!?\"'”’)").rsplit(" ", 1)[-1].lower()
        if buf.endswith(".") and (last in _ABBREVIATIONS or (len(last) == 1 and last.isalpha())):
            continue
        count += 1
        buf = ""
    return count + (1 if buf else 0)


# =============================================================================
# Response Types
# =============================================================================

class VerificationOutcome(Enum):
    """Final verdict of the pipeline."""
    VERIFIED = "VERIFIED"             # All e-type subjects confirmed EXISTS
    REFUSAL = "REFUSAL"               # Fail-safe: one or more subjects UNKNOWN
    NOT_EXISTS = "NOT_EXISTS"         # Subject confirmed NOT_EXISTS (fictional etc.)
    NO_CHECK_REQUIRED = "NO_CHECK_REQUIRED"  # Formula is n-type; no E! check needed
    PARSE_FAILED = "PARSE_FAILED"     # Could not parse input
    ERROR = "ERROR"


@dataclass
class AuditStep:
    """One step in the pipeline audit trail."""
    step_number: int
    layer: str
    action: str
    input_value: str
    output_value: str
    rule_applied: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class VerifiedResponse:
    """
    The output of a full VERA pipeline run.

    Contains:
    - The final outcome (VERIFIED / REFUSAL / NOT_EXISTS / NO_CHECK_REQUIRED)
    - Subject existence results for every entity in the query
    - Complete audit trail (every reasoning step)
    - A human-readable summary
    """
    run_id: str
    query: str
    outcome: VerificationOutcome
    characteristic: Optional[str]          # 'e' or 'n'
    subjects: List[str]
    existence_results: List[ExistenceResult]
    audit_trail: List[AuditStep]
    summary: str
    error_code: Optional[str] = None
    processing_time_ms: Optional[float] = None
    # Capitalised entity candidates detected in the query but NOT
    # extracted as subjects, and therefore NOT verified (defect P1-C).
    # Surfaced so a caller can never mistake a subject-only check for
    # full-claim verification. Multi-entity claim extraction remains
    # the CONTRIBUTING-flagged research problem.
    unchecked_entity_candidates: List[str] = field(default_factory=list)
    # Entity candidates outside the extracted subjects that WERE looked up
    # in the E! Corpus (fix for P1-C). For an e-type statement every
    # surfaced candidate is checked, so unchecked_entity_candidates is then
    # empty. For an n-type statement nothing is checked unless strict mode
    # is on, and the candidates stay in unchecked_entity_candidates.
    checked_entity_candidates: List[str] = field(default_factory=list)
    # True when the run was made in strict mode (every named entity is
    # checked whatever the loading).
    strict: bool = False
    # What kind of evidence stands behind the existence results:
    #   "resolvable": every source carries a locator and can be re-read
    #   "named":      every source is identified by name only
    #   "mixed":      some of each
    #   "none":       a corpus entry has no provenance record at all
    #   None:         no existence check was made (n-type, parse failure)
    # A VERIFIED outcome on "named" evidence means the corpus records that a
    # source was cited, not that the claim can be checked against it.
    evidence_basis: Optional[str] = None
    named_only_subjects: List[str] = field(default_factory=list)
    # True when the parser took the subject from its fallback guess (no
    # pattern matched), on the whole sentence or a reduced main clause
    # (V-081). Information for the caller; the outcome does not depend on it.
    subject_guessed: bool = False

    def to_dict(self) -> dict:
        return {
            "run_id": self.run_id,
            "query": self.query,
            "outcome": self.outcome.value,
            "characteristic": self.characteristic,
            "subjects": self.subjects,
            "subject_guessed": self.subject_guessed,
            "unchecked_entity_candidates": self.unchecked_entity_candidates,
            "checked_entity_candidates": self.checked_entity_candidates,
            "strict": self.strict,
            "evidence_basis": self.evidence_basis,
            "named_only_subjects": self.named_only_subjects,
            "existence_results": [r.to_dict() for r in self.existence_results],
            "audit_trail": [
                {
                    "step": s.step_number,
                    "layer": s.layer,
                    "action": s.action,
                    "input": s.input_value,
                    "output": s.output_value,
                    "rule": s.rule_applied,
                    "timestamp": s.timestamp,
                }
                for s in self.audit_trail
            ],
            "summary": self.summary,
            "error_code": self.error_code,
            "processing_time_ms": self.processing_time_ms,
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    def print_audit_trail(self) -> None:
        """Print a human-readable audit trail."""
        print(f"\nAudit Trail -- Run ID: {self.run_id}")
        print("-" * 60)
        for step in self.audit_trail:
            print(f"  Step {step.step_number} [{step.layer}]  {step.action}")
            print(f"    In:  {step.input_value}")
            print(f"    Out: {step.output_value}")
            if step.rule_applied:
                print(f"    Rule: {step.rule_applied}")
        print("-" * 60)


# =============================================================================
# D-Service placeholder (identity reasoning; not implemented, scope open)
# =============================================================================

class DServiceStub:
    """
    Placeholder for the D-Service (identity reasoning between names).

    Not implemented in 0.2.0, and its scope is still open. The pipeline
    creates this object but never calls it, so it changes no verdict; if it
    were called it would answer UNKNOWN for every pair.

    NTP Basis:
        D1: Weak Distinguishability    (x#y)    -- at least one exists
        D2: Weak Indiscernibility      (~(x#y)) -- equivalence relation
        D3: Strong Distinguishability  (x != y) -- both must exist
        D4: Strong Indiscernibility    (~(x != y)) -- context-sensitive
    """

    def resolve(self, entity_a: str, entity_b: str) -> Dict[str, Any]:
        return {
            "relation_type": "UNKNOWN",
            "ntp_relation": "unresolved",
            "confidence": 0.0,
            "note": "D-Service identity resolution not implemented (deferred; scope open).",
            "entity_a": entity_a,
            "entity_b": entity_b,
        }


# =============================================================================
# VERA Pipeline
# =============================================================================

def _evidence_basis(results: List[ExistenceResult]) -> tuple:
    """
    Classify the evidence behind the corpus hits in ``results``.

    Returns (basis, named_only_subjects). UNKNOWN results carry no evidence
    and are ignored; if there are no hits at all the basis is None.
    """
    hits = [r for r in results if r.existence_status != ExistenceStatus.UNKNOWN]
    if not hits:
        return None, []
    if any(r.provenance is None for r in hits):
        named_only = [r.canonical_name or r.entity_name for r in hits
                      if r.provenance is None or r.provenance.provenance_kind == "named"]
        return "none", named_only
    named_only = [r.canonical_name or r.entity_name for r in hits
                  if r.provenance.provenance_kind == "named"]
    if not named_only:
        return "resolvable", []
    if len(named_only) == len(hits):
        return "named", named_only
    return "mixed", named_only


# Lower-case words that never continue a sentence-case name: function words,
# auxiliaries and negations.
_NOT_NAME_WORDS = {
    "a", "an", "the", "and", "or", "but", "nor", "of", "in", "on", "at", "by", "for",
    "from", "with", "as", "to", "into", "onto", "over", "under", "about", "than",
    "is", "are", "was", "were", "be", "been", "being", "has", "have", "had", "does",
    "do", "did", "will", "would", "can", "could", "may", "might", "must", "shall",
    "should", "not", "never", "no", "which", "who", "whom", "whose", "that", "this",
    "these", "those", "it", "its", "if", "then", "also", "both", "either", "neither",
}
_MAX_NAME_EXTENSION = 2


def _denied_only_constants(formula) -> set:
    """
    Constants of ``formula`` that occur only as the argument of a denial of
    existence, ~E!(x), inside a conjunction ("Hogwarts does not exist, but
    Isaac Newton is a physicist": ~E!(hogwarts) & Physicist(isaac newton)).
    By R1 the denial does not load x, so a loaded conjunct elsewhere is no
    reason to look x up: checking it turned a true sentence into NOT_EXISTS.
    A constant that also occurs in any other predicate ("X does not exist, and
    the Board lists him", L-48) is loaded there and is not returned. Only a
    tree of conjunctions is walked; any other connective returns nothing.
    """
    from .krampitz_analyzer import Conjunction, Negation, Predicate
    denied: set = set()
    used: set = set()

    def walk(f) -> bool:
        if isinstance(f, Conjunction):
            return walk(f.left) and walk(f.right)
        if isinstance(f, Negation) and isinstance(f.operand, Predicate) and f.operand.name == "E!":
            denied.update(s.lower() for s in f.operand.subjects)
            return True
        if hasattr(f, "get_subjects"):
            used.update(s.lower() for s in f.get_subjects())
            return True
        return False

    if not isinstance(formula, Conjunction) or not walk(formula):
        return set()
    return denied - used


def _sentence_case_extensions(name: str, text: str) -> List[str]:
    """
    Longer readings of ``name`` as a sentence-case name in ``text``.

    'Blue whale appear in the section' gives the subject 'blue' when no
    auxiliary shows where the subject ends. If the occurrence of the name in
    the text starts with a capital and is followed directly (no punctuation
    between) by lower-case words, return the name extended by one word, then
    by two. Function words, auxiliaries and negations end the extension.
    Shortest first, so the first corpus hit is the smallest name that fits.
    """
    words = name.split()
    if not words:
        return []
    tokens = text.split()
    lowered = [t.strip("\"'“”‘’()[]{}.,;:!?").casefold() for t in tokens]
    target = [w.casefold() for w in words]
    out: List[str] = []
    for i in range(len(tokens) - len(words) + 1):
        if lowered[i:i + len(words)] != target:
            continue
        first = tokens[i].lstrip("\"'“”‘’([{")
        if not first[:1].isupper():
            continue
        last = tokens[i + len(words) - 1]
        if last[-1:] in ",;:.!?)\"'”’":
            continue
        extra: List[str] = []
        for tok in tokens[i + len(words):i + len(words) + _MAX_NAME_EXTENSION]:
            word = tok.rstrip(",;:.!?)\"'”’")
            core = word.replace("-", "").replace("'", "").replace("’", "")
            if not core or not core.isalpha() or not word.islower() or word in _NOT_NAME_WORDS:
                break
            extra.append(word)
            candidate = " ".join(words + extra)
            if candidate not in out:
                out.append(candidate)
            if word != tok:      # punctuation after this word ends the name
                break
        if out:
            break
    return out


class VERAPipeline:
    """
    The V.E.R.A. existence gate: parse, decide e or n, look subjects up.

    Takes one English sentence and returns a VerifiedResponse with:
    - the existence lookup for every subject that needs evidence
    - the NTP rule applied at each step
    - an audit trail of every step
    - a refusal when a subject's existence cannot be evidenced

    Usage:
        pipeline = VERAPipeline()
        response = pipeline.run("Aspirin is an analgesic.")
        print(response.outcome)         # VerificationOutcome.VERIFIED
        print(response.summary)
        response.print_audit_trail()
    """

    def __init__(self, db_path: str = ":memory:", seed: bool = True, read_only: bool = False):
        self.parser = FormulaParser()
        self.krampitz = KrampitzAnalyzer()
        self.e_service = EVerificationService(db_path=db_path, seed=seed and not read_only,
                                              read_only=read_only)
        self.d_service = DServiceStub()

    def run(self, query: str, strict: bool = False) -> VerifiedResponse:
        """
        Execute the full verification pipeline for a natural language query.

        Pipeline steps:
            1. Parse NL to NTP formula
            2. Determine existential loading (Krampitz, Layer 1)
            3. If e-type: verify each subject entity (E! Service, Layer 2)
            4. Apply fail-safe refusal if any subject is UNKNOWN
            5. Return VerifiedResponse with full audit trail

        Args:
            query: Natural language statement to verify.
            strict: Check every named entity even when the statement is
                n-type. The default follows NTP: an n-type statement
                presupposes no existence and is not checked. Strict mode is
                for callers gating generated text, where a conditional or a
                negated sentence about an invented entity should not pass.

        Returns:
            VerifiedResponse with outcome and complete audit trail.
        """
        run_id = str(uuid.uuid4())[:8]
        start = datetime.now(timezone.utc)
        audit: List[AuditStep] = []
        step = 0

        # ----------------------------------------------------------------
        # Step 1: Parse natural language
        # ----------------------------------------------------------------
        step += 1
        n_sentences = count_sentences(query)
        if n_sentences > 1:
            audit.append(AuditStep(
                step_number=step,
                layer="FormulaParser",
                action="Count sentences (one sentence per call)",
                input_value=query,
                output_value=f"{n_sentences} sentences",
                rule_applied="One formula per call: text with more than one sentence is not read as one",
            ))
            elapsed = (datetime.now(timezone.utc) - start).total_seconds() * 1000
            return VerifiedResponse(
                run_id=run_id,
                query=query,
                outcome=VerificationOutcome.REFUSAL,
                characteristic=Characteristic.E.value,
                subjects=[],
                existence_results=[],
                audit_trail=audit,
                summary=(
                    f"REFUSAL (VERA-008): the input holds {n_sentences} sentences. The gate reads one "
                    f"sentence per call and gives one verdict for it; several sentences read as one "
                    f"formula could leave names unchecked. Check each sentence on its own."
                ),
                error_code="VERA-008",
                processing_time_ms=round(elapsed, 2),
                strict=strict,
            )
        parse_query = query
        splits = self.parser.uncommaed_reported_splits(query)
        if splits is not None:
            # "According to X Y is P" with no comma (ruling L-14, V-058):
            # split only where both parts are corpus names; refuse when no
            # cut or more than one cut is confirmed.
            confirmed = []
            for source, content_name, rewritten in splits:
                src = self.e_service.check_existence(
                    re.sub(r"^(?:the|a|an)\s+", "", source, flags=re.IGNORECASE), pipeline_run_id=run_id)
                if src.existence_status == ExistenceStatus.UNKNOWN:
                    continue
                con = self.e_service.check_existence(content_name, pipeline_run_id=run_id)
                if con.existence_status == ExistenceStatus.UNKNOWN:
                    continue
                confirmed.append((source, content_name, rewritten))
            tried = [f"{s} | {c}" for s, c, _ in splits]
            audit.append(AuditStep(
                step_number=step,
                layer="FormulaParser",
                action="Split 'According to X Y' written without a comma (L-14)",
                input_value=query,
                output_value=(f"Cuts tried: {tried}; confirmed by the corpus: "
                              f"{[f'{s} | {c}' for s, c, _ in confirmed]}"),
                rule_applied="L-14: split only where both parts are corpus names",
            ))
            if len(confirmed) != 1:
                elapsed = (datetime.now(timezone.utc) - start).total_seconds() * 1000
                reason = "no cut" if not confirmed else f"{len(confirmed)} cuts"
                return VerifiedResponse(
                    run_id=run_id,
                    query=query,
                    outcome=VerificationOutcome.REFUSAL,
                    characteristic=Characteristic.E.value,
                    subjects=[],
                    existence_results=[],
                    audit_trail=audit,
                    summary=(
                        f"REFUSAL (VERA-007): 'According to X Y' is written without a comma and "
                        f"{reason} of the names into a source and a reported subject is confirmed "
                        f"by the E! Corpus, so the source cannot be told from the subject (L-14). "
                        f"Reported speech is e-type (L-5); the fail-safe refusal stands."
                    ),
                    error_code="VERA-007",
                    processing_time_ms=round(elapsed, 2),
                    strict=strict,
                )
            parse_query = confirmed[0][2]
        parse_result = self.parser.parse(parse_query)
        audit.append(AuditStep(
            step_number=step,
            layer="FormulaParser",
            action="Parse natural language to NTP formula",
            input_value=parse_query,
            output_value=str(parse_result.formula) if parse_result.formula else f"FAILED ({parse_result.status.name})",
        ))

        if parse_result.status == ParseStatus.FAILED or parse_result.formula is None:
            return self._error_response(run_id, query, audit, start,
                                        "VERA-005", "Could not parse query into NTP formula.")

        subjects = parse_result.subjects
        audit.append(AuditStep(
            step_number=step,
            layer="FormulaParser",
            action="Extract subject terms",
            input_value=str(parse_result.formula),
            output_value=f"Subjects: {subjects}  |  Statement type: {parse_result.statement_type.name}",
        ))

        # Parser warnings are part of the reasoning record. In particular,
        # a removed subordinate clause (defect P1-B) is unparsed and
        # unverified content; the audit trail must say so.
        if parse_result.warnings:
            audit.append(AuditStep(
                step_number=step,
                layer="FormulaParser",
                action="Record parser warnings",
                input_value=query,
                output_value=" | ".join(parse_result.warnings),
            ))

        # Embedded entity candidates detected but NOT extracted as
        # subjects, and therefore NOT verified below (defect P1-C).
        # Surfacing them prevents a subject-only check being read as
        # full-claim verification.
        subjects_lc = {s.lower() for s in subjects}
        candidates = [
            c for c in getattr(parse_result, "entity_candidates", [])
            if c.lower() not in subjects_lc
        ]
        descriptive = set(getattr(parse_result, "descriptive_subjects", []))
        if candidates:
            audit.append(AuditStep(
                step_number=step,
                layer="FormulaParser",
                action="Surface embedded entity candidates",
                input_value=query,
                output_value=(
                    f"Names outside the extracted subject(s): {candidates}. They are "
                    f"looked up below if the statement is e-type or strict mode is on."
                ),
            ))

        # ----------------------------------------------------------------
        # Step 2: Krampitz analysis (Layer 1)
        # ----------------------------------------------------------------
        step += 1
        krampitz_result = self.krampitz.analyze(parse_result.formula)
        characteristic = krampitz_result.characteristic
        audit.append(AuditStep(
            step_number=step,
            layer="KrampitzAnalyzer (Layer 1)",
            action="Determine existential loading",
            input_value=str(parse_result.formula),
            output_value=f"Characteristic: {characteristic.value}  |  Requires E! check: {krampitz_result.requires_existence_check}",
            rule_applied=" -> ".join(krampitz_result.rule_chain),
        ))

        # ----------------------------------------------------------------
        # Step 3: If n-type, no existence check required
        # ----------------------------------------------------------------
        # Names in text the parser removed to reach the main clause (V-116,
        # V-088): their content is not parsed, so an n-type main clause must
        # not leave them unchecked. They are looked up here; the main
        # clause's own subjects are not (an existence denial stays n).
        removed_names = [n for n in getattr(parse_result, "removed_clause_names", [])
                         if n.lower() not in subjects_lc]
        if characteristic == Characteristic.N and not strict and removed_names:
            step += 1
            removed_results: List[ExistenceResult] = []
            for name in removed_names:
                removed_results.append(self.e_service.check_existence(name, pipeline_run_id=run_id))
            missing = [r.entity_name.strip() for r in removed_results
                       if r.existence_status == ExistenceStatus.UNKNOWN]
            denied = [r.entity_name.strip() for r in removed_results
                      if r.existence_status == ExistenceStatus.NOT_EXISTS]
            audit.append(AuditStep(
                step_number=step,
                layer="EVerificationService (Layer 2)",
                action="Check names of the removed clause (n-type main clause, V-116)",
                input_value=f"Names: {removed_names}",
                output_value=", ".join(f"{r.entity_name}: {r.existence_status.value}" for r in removed_results),
                rule_applied="IF-002 E! Corpus lookup; removed content is never silently accepted",
            ))
            if denied or missing:
                elapsed = (datetime.now(timezone.utc) - start).total_seconds() * 1000
                outcome = VerificationOutcome.NOT_EXISTS if denied else VerificationOutcome.REFUSAL
                summary = (
                    f"Formula '{parse_result.formula}' is n-type, but the clause removed to parse it "
                    f"names {removed_names}, which was not parsed. "
                    + (f"{denied} are confirmed NOT to exist in the E! Corpus." if denied else
                       f"FAIL-SAFE REFUSAL (REF-001): {missing} could not be verified in the E! Corpus.")
                )
                return VerifiedResponse(
                    run_id=run_id,
                    query=query,
                    outcome=outcome,
                    characteristic=characteristic.value,
                    subjects=subjects,
                    existence_results=removed_results,
                    audit_trail=audit,
                    summary=summary,
                    error_code=None,
                    processing_time_ms=round(elapsed, 2),
                    unchecked_entity_candidates=[c for c in candidates if c not in removed_names],
                    checked_entity_candidates=removed_names,
                    strict=strict,
                    subject_guessed=parse_result.subject_guessed,
                )
            candidates = [c for c in candidates if c not in removed_names]
        else:
            removed_names, removed_results = [], []

        if characteristic == Characteristic.N and not strict:
            summary = (
                f"Formula '{parse_result.formula}' is n-type (no existence presupposition). "
                f"No E! verification required. Statement is logically valid regardless of "
                f"whether subjects exist."
            )
            if removed_names:
                summary += (f" Names of the clause removed to parse it were looked up and are "
                            f"evidenced: {removed_names}.")
            if candidates:
                summary += (
                    f" NOTE: embedded entity candidate(s) detected and NOT verified: "
                    f"{candidates}."
                )
            elapsed = (datetime.now(timezone.utc) - start).total_seconds() * 1000
            return VerifiedResponse(
                run_id=run_id,
                query=query,
                outcome=VerificationOutcome.NO_CHECK_REQUIRED,
                characteristic=characteristic.value,
                subjects=subjects,
                existence_results=removed_results,
                audit_trail=audit,
                summary=summary,
                processing_time_ms=round(elapsed, 2),
                unchecked_entity_candidates=candidates,
                checked_entity_candidates=removed_names,
                subject_guessed=parse_result.subject_guessed,
            )

        # ----------------------------------------------------------------
        # Step 4: E! Verification (Layer 2) -- for each subject
        # ----------------------------------------------------------------
        existence_results: List[ExistenceResult] = []
        unverified: List[str] = []
        nonexistent: List[str] = []

        # Every name the statement carries is looked up, not only the
        # extracted subject (fix for P1-C and P1-B). A quantified statement
        # ("All S are P") has class terms as subjects, not entities; those
        # are never looked up.
        quantified = parse_result.statement_type.name.startswith(("UNIVERSAL", "PARTICULAR"))
        # Class terms of a loaded quantified clause ("Some S ...", "Most S
        # ...", L-20, L-34; also inside a compound such as "It is not the case
        # that every S ..."): the parser lists the class both as a subject and
        # as a predicate. A class is not an entity, so the corpus not knowing
        # it is no reason to refuse, provided the sentence names something
        # that is looked up (below). Names that the class term hid from the
        # candidate detector ("scientists at CERN") are detected again here.
        class_terms: List[str] = []
        if characteristic == Characteristic.E:
            preds = set(parse_result.predicates)
            class_terms = [s for s in subjects if s in preds]
            if class_terms:
                rest = [s for s in subjects if s not in class_terms]
                for c in self.parser._detect_entity_candidates(parse_query, rest):
                    if c.lower() not in subjects_lc and c not in candidates:
                        candidates.append(c)
        targets = ([] if (quantified and characteristic == Characteristic.N) else list(subjects)) + list(candidates)
        # Default mode (NTP reading): a name that the sentence only denies
        # (~E!(x) as a conjunct, R1) is not looked up because another conjunct
        # is loaded. Reported speech keeps its subject checked (L-5, L-26,
        # L-45), strict mode keeps every lookup (L-11), and at least one
        # lookup must remain (fail closed).
        # A pronoun outside an embedded "that" clause may stand for the denied
        # name ("X does not exist, and the Board lists him ...", L-48, V-171):
        # then x is loaded by R1 as written and stays checked.
        pronoun_back = re.search(
            r"\b(?:he|she|it|they|him|her|them|his|its|their|himself|herself|itself)\b",
            re.sub(r"\bthat\b.*$", "", query, flags=re.IGNORECASE), re.IGNORECASE)
        if (not strict and characteristic == Characteristic.E and "Reports" not in parse_result.predicates
                and not pronoun_back):
            denied_only = _denied_only_constants(parse_result.formula)
            kept = [t for t in targets if t.lower() not in denied_only]
            if denied_only and kept and len(kept) < len(targets):
                step += 1
                audit.append(AuditStep(
                    step_number=step,
                    layer="KrampitzAnalyzer (Layer 1)",
                    action="Names only denied are not looked up (R1)",
                    input_value=str(parse_result.formula),
                    output_value=f"Not looked up: {[t for t in targets if t not in kept]}",
                    rule_applied="R1: ~E!(x) does not load x; R5: the other conjunct is loaded",
                ))
                targets = kept
        checked_candidates = list(candidates)
        tokeniser_names: List[str] = []
        if strict:
            # V-089 (b): strict mode also looks up every name the tokeniser
            # finds in the sentence, whatever the parser made of it. These
            # lookups are added to the others, never in place of one, so they
            # can only turn an allow into a block.
            def _key(name: str) -> str:
                return re.sub(r"^the\s+", "", name.strip().casefold())
            seen = {_key(t) for t in targets} | {_key(s) for s in subjects}
            for name in find_names(query, build_lexicon(self.e_service.all_names())):
                if _key(name) not in seen:
                    seen.add(_key(name))
                    tokeniser_names.append(name)
            if tokeniser_names:
                audit.append(AuditStep(
                    step_number=step,
                    layer="NameTokeniser",
                    action="Strict mode: names found by the tokeniser (V-089)",
                    input_value=query,
                    output_value=f"Also looked up: {tokeniser_names}",
                ))
            targets += tokeniser_names
            checked_candidates += tokeniser_names

        subjects = list(subjects)
        for subject in targets:
            step += 1
            e_result = self.e_service.check_existence(subject, pipeline_run_id=run_id)
            if e_result.existence_status == ExistenceStatus.UNKNOWN:
                # A sentence-case name ("Blue whale appear ...") is cut at its
                # first lower-case word when no auxiliary marks where the
                # subject ends. Try the name with the lower-case words that
                # follow it in the text; take the first that the corpus knows.
                for longer in _sentence_case_extensions(subject, query):
                    alt = self.e_service.check_existence(longer, pipeline_run_id=run_id)
                    if alt.existence_status != ExistenceStatus.UNKNOWN:
                        audit.append(AuditStep(
                            step_number=step,
                            layer="EVerificationService (Layer 2)",
                            action=f"Extend '{subject}' to the sentence-case name '{longer}'",
                            input_value=subject,
                            output_value=f"'{subject}' is UNKNOWN; '{longer}' is {alt.existence_status.value}",
                            rule_applied="IF-002 E! Corpus lookup",
                        ))
                        subjects = [longer if s == subject else s for s in subjects]
                        checked_candidates = [longer if c == subject else c for c in checked_candidates]
                        subject, e_result = longer, alt
                        break
            existence_results.append(e_result)

            audit.append(AuditStep(
                step_number=step,
                layer="EVerificationService (Layer 2)",
                action=f"Check existence of '{subject}'",
                input_value=subject,
                output_value=(
                    f"{e_result.existence_status.value}  |  "
                    f"Canonical: '{e_result.canonical_name or 'n/a'}'  |  "
                    f"Confidence: {e_result.confidence:.2f}"
                ),
                rule_applied="IF-002 E! Corpus lookup",
            ))

            if e_result.existence_status == ExistenceStatus.UNKNOWN:
                unverified.append(subject)
            elif e_result.existence_status == ExistenceStatus.NOT_EXISTS:
                nonexistent.append(subject)

        named_targets = [t for t in targets if t not in class_terms]
        class_unknown = [u for u in unverified if u in class_terms]
        if class_unknown and named_targets:
            # Every name in the sentence was looked up; the class term alone
            # is unknown to the corpus. It is not an entity, so it does not
            # make the statement refused. With no name at all to check
            # (named_targets empty) the refusal stands (fail closed, L-12).
            unverified = [u for u in unverified if u not in class_terms]
            existence_results = [r for r in existence_results
                                 if not (r.entity_name.strip() in class_unknown
                                         and r.existence_status == ExistenceStatus.UNKNOWN)]
            audit.append(AuditStep(
                step_number=step,
                layer="VERAPipeline",
                action="Class terms of a quantified clause are not entities (L-20, L-34)",
                input_value=f"Class terms unknown to the corpus: {class_unknown}",
                output_value=f"Not counted as unverified; names looked up: {named_targets}",
                rule_applied="L-20 'Most/Many/Few S' loaded like 'Some S'; the class is not an entity",
            ))

        evidence_basis, named_only = _evidence_basis(existence_results)

        # ----------------------------------------------------------------
        # Step 5: Determine final outcome
        # ----------------------------------------------------------------
        step += 1
        elapsed = (datetime.now(timezone.utc) - start).total_seconds() * 1000
        error_code = None

        if nonexistent:
            outcome = VerificationOutcome.NOT_EXISTS
            summary = (
                f"EXISTENCE FIREWALL: The subject(s) {nonexistent} are confirmed NOT to exist "
                f"in the E! Corpus. Any predication about a non-existent entity is a hallucination "
                f"under NTP. Query rejected."
            )
            audit.append(AuditStep(
                step_number=step,
                layer="VERAPipeline",
                action="Apply existence-predication firewall",
                input_value=f"NOT_EXISTS subjects: {nonexistent}",
                output_value="REJECTED -- subject does not exist",
                rule_applied="NTP Architecture Principle 1: Wall of Separation",
            ))

        elif unverified:
            outcome = VerificationOutcome.REFUSAL
            descriptive_unverified = [s for s in unverified if s in descriptive]
            plain_unverified = [s for s in unverified if s not in descriptive]

            if descriptive_unverified:
                # Defect P1-D: a descriptive noun phrase (definite
                # description) is not an entity constant, so an E! Corpus
                # lookup on it is meaningless. The refusal states the real
                # reason instead of reading as a plain corpus miss. The
                # fail-safe stands either way.
                error_code = "VERA-006"
                summary = (
                    f"REFUSAL (VERA-006, v0.1 parser scope): the subject(s) "
                    f"{descriptive_unverified} are descriptive noun phrases (definite "
                    f"descriptions), not entity constants. Definite-description "
                    f"resolution is out of scope for the v0.1 parser, so no meaningful "
                    f"E! Corpus lookup is possible; this is not a corpus miss. "
                    f"The fail-safe refusal stands."
                )
                if plain_unverified:
                    summary += (
                        f" Additionally, the subject(s) {plain_unverified} could not "
                        f"be verified in the E! Corpus (REF-001)."
                    )
                audit.append(AuditStep(
                    step_number=step,
                    layer="VERAPipeline",
                    action="Apply parser-scope refusal (VERA-006)",
                    input_value=f"Descriptive subjects: {descriptive_unverified}",
                    output_value="REFUSAL -- descriptive noun phrase, not an entity constant (v0.1 parser scope, not a corpus miss)",
                    rule_applied="VERA-006: Parser scope refusal (definite description)",
                ))
            else:
                summary = (
                    f"FAIL-SAFE REFUSAL (REF-001): The subject(s) {unverified} could not be verified "
                    f"in the E! Corpus. V.E.R.A. cannot assert properties about entities whose "
                    f"existence is unconfirmed. Integrity over answers."
                )
                audit.append(AuditStep(
                    step_number=step,
                    layer="VERAPipeline",
                    action="Apply fail-safe refusal (REF-001)",
                    input_value=f"UNKNOWN subjects: {unverified}",
                    output_value="REFUSAL -- existence unverifiable",
                    rule_applied="REF-001: Fail-Safe Refusal",
                ))

        elif characteristic == Characteristic.N:
            # Strict mode on an n-type statement: every named entity is
            # evidenced. The statement still presupposes no existence.
            outcome = VerificationOutcome.NO_CHECK_REQUIRED
            summary = (
                f"Formula '{parse_result.formula}' is n-type (no existence presupposition). "
                f"Strict mode: every named entity was looked up and is evidenced."
            )
            audit.append(AuditStep(
                step_number=step,
                layer="VERAPipeline",
                action="Strict mode check on an n-type statement",
                input_value=f"Named entities: {targets}",
                output_value="All evidenced",
                rule_applied="Strict mode: check every named entity",
            ))
        else:
            outcome = VerificationOutcome.VERIFIED
            verified_names = [r.canonical_name for r in existence_results if r.canonical_name]
            if evidence_basis == "resolvable":
                summary = (
                    f"VERIFIED: All subjects {verified_names} confirmed to exist in the E! Corpus. "
                    f"Formula characteristic: {characteristic.value}. "
                    f"Predication is grounded in verified existence."
                )
                audit_out = "VERIFIED -- existence confirmed for all subjects (resolvable sources)"
            else:
                # Do not say "confirmed" when the evidence cannot be re-read.
                summary = (
                    f"VERIFIED ON NAMED EVIDENCE: All subjects {verified_names} are recorded as "
                    f"existing in the E! Corpus, but {named_only} rest on named sources only: "
                    f"the source is identified, not re-readable, so existence is attested "
                    f"rather than confirmed. Formula characteristic: {characteristic.value}."
                )
                audit_out = (
                    f"VERIFIED -- evidence basis '{evidence_basis}'; "
                    f"named-only subjects: {named_only}"
                )
            audit.append(AuditStep(
                step_number=step,
                layer="VERAPipeline",
                action="Confirm verification",
                input_value=f"All subjects: {subjects}",
                output_value=audit_out,
                rule_applied="NTP: E! precedes M (predication follows verified existence)",
            ))

        if characteristic == Characteristic.N and outcome is not VerificationOutcome.NO_CHECK_REQUIRED:
            summary = "STRICT MODE (statement is n-type; blocked because a named entity is not evidenced). " + summary
        if checked_candidates:
            summary += (
                f" Names outside the extracted subject(s) were also looked up: "
                f"{checked_candidates}."
            )

        return VerifiedResponse(
            run_id=run_id,
            query=query,
            outcome=outcome,
            characteristic=characteristic.value,
            subjects=subjects,
            existence_results=existence_results,
            audit_trail=audit,
            summary=summary,
            error_code=error_code,
            processing_time_ms=round(elapsed, 2),
            unchecked_entity_candidates=[],
            checked_entity_candidates=checked_candidates,
            strict=strict,
            evidence_basis=evidence_basis,
            named_only_subjects=named_only,
            subject_guessed=parse_result.subject_guessed,
        )

    def close(self) -> None:
        self.e_service.close()

    # ----------------------------------------------------------------
    # Private helpers
    # ----------------------------------------------------------------

    def _error_response(
        self,
        run_id: str,
        query: str,
        audit: List[AuditStep],
        start: datetime,
        error_code: str,
        message: str,
    ) -> VerifiedResponse:
        elapsed = (datetime.now(timezone.utc) - start).total_seconds() * 1000
        return VerifiedResponse(
            run_id=run_id,
            query=query,
            outcome=VerificationOutcome.ERROR,
            characteristic=None,
            subjects=[],
            existence_results=[],
            audit_trail=audit,
            summary=message,
            error_code=error_code,
            processing_time_ms=round(elapsed, 2),
        )


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    print()
    print("=" * 70)
    print("  V.E.R.A. -- Triple-Layer Verification Pipeline v0.1.0")
    print("  'Truth is a feature, not an option.'")
    print("=" * 70)

    pipeline = VERAPipeline()

    demo_queries = [
        "Aspirin is an analgesic.",
        "Sherlock Holmes is a detective.",
        "All swans are white.",
        "Zarkonite is a rare mineral.",
        "Socrates is mortal.",
    ]

    for query in demo_queries:
        print(f"\nQuery: '{query}'")
        response = pipeline.run(query)
        print(f"Outcome:    {response.outcome.value}")
        print(f"Char:       {response.characteristic or 'N/A'}")
        print(f"Subjects:   {response.subjects}")
        print(f"Summary:    {response.summary[:100]}...")
        print(f"Time:       {response.processing_time_ms}ms")

    pipeline.close()
