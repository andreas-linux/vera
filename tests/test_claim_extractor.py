"""Claim extraction (Episode 21 interface, first committed version)."""
import json
from vera.claim_extractor import (ClaimExtractor, ClaimCategory, FfactScore, split_sentences)

# A reconstruction of the shape of SimpleToolHalluBench case STH-003 as Episode 21
# describes it (a fabricated flight number, two real cities, one real airline, an
# implicit-subject sentence). It is NOT the benchmark's own text.
STH003_LIKE = ("Air New Zealand operates flight NZ289 from Auckland to Sydney. "
               "The aircraft type is a Boeing 737 MAX 9.")


def test_sth003_like_surfaces_every_ground_truth_entity():
    r = ClaimExtractor().extract(STH003_LIKE)
    assert r.total_claims == 2 and r.e_type_count == 2
    s = FfactScore.score(r, ["Air New Zealand", "Auckland", "Sydney"])
    assert s["ffact"] == 1.0 and s["missed"] == []


def test_fm01_implicit_subject_is_low_confidence_and_names_the_entity():
    c = ClaimExtractor().extract(STH003_LIKE).claims[1]
    assert c.requires_e_check and "Boeing 737 MAX 9" in c.names


def test_fm03_coordinate_subjects_both_surfaced():
    r = ClaimExtractor().extract("Quillon Dravik and Maribeth Solvane founded the Brantholm Institute.")
    assert {"Quillon Dravik", "Maribeth Solvane", "Brantholm Institute"} <= set(r.names())


def test_fm04_multi_token_name_kept_whole():
    r = ClaimExtractor().extract("Humboldt University of Berlin is listed in the register.")
    assert "Humboldt University of Berlin" in r.names()


def test_hedged_sentence_is_checked_like_any_other():
    """L-47: a hedge is information only."""
    c = ClaimExtractor().extract("Zarkonite might be mined at Mount Drellick.").claims[0]
    assert c.hedged and c.requires_e_check and c.characteristic == "e"
    assert "Zarkonite" in c.names


def test_conditional_is_not_loaded():
    r = ClaimExtractor().extract("If Wellington is listed, then Auckland is listed.")
    assert r.claims[0].characteristic == "n" and r.n_type_count == 1


def test_question_and_empty_lines_are_skipped():
    r = ClaimExtractor().extract("Is Wellington listed?\n\nWellington is a city.")
    assert r.total_claims == 1 and len(r.skipped_lines) == 1


def test_tool_call_json_is_flattened():
    payload = {"airline": "Air New Zealand", "flight": "NZ289", "seats": 174,
               "route": {"from": "Auckland", "to": "Sydney"}, "note": None}
    r = ClaimExtractor().extract(json.dumps(payload))
    assert all(c.category == ClaimCategory.TOOL_CALL_RESULT for c in r.claims)
    assert {"Air New Zealand", "Auckland", "Sydney"} <= set(r.names())
    seats = [c for c in r.claims if c.predicate == "seats"][0]
    assert not seats.requires_e_check and seats.warnings
    assert len(r.skipped_lines) == 1


def test_sentence_split_keeps_titles_and_initials():
    s = split_sentences("Dr. Ada Lovelace met A. Turing in London. Wellington is a city.")
    assert len(s) == 2


def test_extractor_does_not_change_a_verdict():
    """Extraction reads a sentence exactly as the parser does."""
    from vera.formula_parser import FormulaParser
    text = "Aspirin is not a metal."
    c = ClaimExtractor().extract(text).claims[0]
    assert c.subjects == FormulaParser().parse(text).subjects


def test_hedge_in_a_second_clause_changes_nothing():
    text = "Brantholm Institute reported revenue of 4 million dollars, although the figure may be higher."
    c = ClaimExtractor().extract(text).claims[0]
    assert c.requires_e_check and "Brantholm Institute" in c.names
