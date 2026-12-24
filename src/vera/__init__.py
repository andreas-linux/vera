"""
V.E.R.A.: Verified Existence and Reason Architecture
====================================================

An open-source existence gate: it decides whether a sentence presupposes
that its subjects exist, and if so checks them against an E! Corpus with
provenance, keeping predication (ℳ) apart from existence (E!). It reduces
one kind of error; it does not eliminate hallucinations.

Grounded in Non-Traditional Predication Theory (NTP),
developed by Professor Horst Wessel, Humboldt University Berlin.

Source: Wessel, H. (1992). 'Existenz, Ununterscheidbarkeit, Identität.'
        Wissenschaftliche Zeitschrift der Humboldt-Universität zu Berlin.

Version: 0.2.0.dev0
Licence: GPL-3.0-or-later
"""

__version__ = "0.2.0.dev0"
__author__ = "V.E.R.A. Open Source Initiative"
__licence__ = "GPL-3.0-or-later"

from .krampitz_analyzer import (
    KrampitzAnalyzer,
    Characteristic,
    AnalysisResult,
    Formula,
    Predicate,
    Negation,
    InnerNegation,
    Conjunction,
    Disjunction,
    Implication,
    Biconditional,
    Universal,
    Existential,
)
from .e_verification_service import (
    EVerificationService,
    EntityType,
    ExistenceResult,
    ExistenceStatus,
    IdentityRelationType,
    IdentityResult,
    Provenance,
    ProvenanceKind,
)
from .corpus_schema import SCHEMA_VERSION
from .vera_pipeline import VERAPipeline, VerificationOutcome, VerifiedResponse
from .claim_extractor import (
    ClaimConfidence,
    ClaimCategory,
    ExtractedClaim,
    ExtractionResult,
    ClaimExtractor,
    FfactScore,
    split_sentences,
)

__all__ = [
    "KrampitzAnalyzer",
    "Characteristic",
    "AnalysisResult",
    "Formula",
    "Predicate",
    "Negation",
    "InnerNegation",
    "Conjunction",
    "Disjunction",
    "Implication",
    "Biconditional",
    "Universal",
    "Existential",
    "EVerificationService",
    "EntityType",
    "ExistenceStatus",
    "ExistenceResult",
    "IdentityRelationType",
    "IdentityResult",
    "Provenance",
    "ProvenanceKind",
    "SCHEMA_VERSION",
    "VERAPipeline",
    "VerificationOutcome",
    "VerifiedResponse",
    "ClaimConfidence",
    "ClaimCategory",
    "ExtractedClaim",
    "ExtractionResult",
    "ClaimExtractor",
    "FfactScore",
    "split_sentences",
]
