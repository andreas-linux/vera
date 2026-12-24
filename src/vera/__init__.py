"""
V.E.R.A. — Verified Existence and Reasoning Architecture
=========================================================

An open-source AI verification system that eliminates hallucinations
by formally separating predication (ℳ) from existence (E!).

Grounded in Non-Traditional Predication Theory (NTP),
developed by Professor Horst Wessel, Humboldt University Berlin.

Source: Wessel, H. (1992). 'Existenz, Ununterscheidbarkeit, Identität.'
        Wissenschaftliche Zeitschrift der Humboldt-Universität zu Berlin.

Version: 0.2.0.dev0
Licence: GPL-3.0
"""

__version__ = "0.2.0.dev0"
__author__ = "V.E.R.A. Open Source Initiative"
__licence__ = "GPL-3.0"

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
