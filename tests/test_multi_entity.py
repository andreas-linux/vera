"""Names outside the extracted subject are verified (defects P1-C, P1-B) and strict mode (V-015)."""
import pytest

from vera.formula_parser import FormulaParser
from vera.vera_pipeline import VERAPipeline, VerificationOutcome
from vera.e_verification_service import EntityType, ExistenceStatus


@pytest.fixture
def pipeline():
    p = VERAPipeline(seed=False)
    add = p.e_service.add_entity
    add("Wellington", EntityType.PLACE, ExistenceStatus.EXISTS, "TEST", "https://example.org/wellington")
    add("Edmund Hillary", EntityType.PERSON, ExistenceStatus.EXISTS, "TEST", "https://example.org/hillary")
    add("Treaty of Waitangi", EntityType.DOCUMENT, ExistenceStatus.EXISTS, "TEST", "https://example.org/treaty")
    add("Royal Society", EntityType.ORGANISATION, ExistenceStatus.EXISTS, "TEST", "https://example.org/rs")
    add("Sherlock Holmes", EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS, "TEST", "https://example.org/holmes")
    yield p
    p.close()


def test_second_entity_unknown_blocks(pipeline):
    r = pipeline.run("Edmund Hillary is compared with Zarkon Vell.")
    assert r.outcome is VerificationOutcome.REFUSAL
    assert "Zarkon Vell" in r.checked_entity_candidates
    assert r.unchecked_entity_candidates == []


def test_second_entity_not_existing_blocks(pipeline):
    r = pipeline.run("Wellington was described by Sherlock Holmes.")
    assert r.outcome is VerificationOutcome.NOT_EXISTS


def test_all_entities_evidenced_is_verified(pipeline):
    r = pipeline.run("Edmund Hillary is mentioned together with the Treaty of Waitangi in Wellington.")
    assert r.outcome is VerificationOutcome.VERIFIED


def test_entity_in_a_subordinate_clause_is_checked(pipeline):
    r = pipeline.run("Wellington, which was surveyed by Zarkon Vell, is a city.")
    assert r.outcome is VerificationOutcome.REFUSAL


def test_sentence_adverb_is_not_looked_up(pipeline):
    assert pipeline.run("Certainly, Wellington is a city.").outcome is VerificationOutcome.VERIFIED
    assert pipeline.run("Historically, Wellington is a city.").outcome is VerificationOutcome.VERIFIED


def test_name_with_particles_is_one_candidate():
    runs = FormulaParser()._name_runs("Wellington is listed alongside the Treaty of Waitangi.")
    assert runs == ["Wellington", "Treaty of Waitangi"]


def test_macronised_capital_starts_a_name():
    assert "Ōtepoti" in FormulaParser()._name_runs("Wellington is compared with Ōtepoti.")


def test_reported_speech_checks_source_and_content(pipeline):
    r = pipeline.run("The Royal Society states that Zarkon Vell is a chemist.")
    assert r.outcome is VerificationOutcome.REFUSAL
    assert r.characteristic == "e"
    r = pipeline.run("The Royal Society states that Wellington is a city.")
    assert r.outcome is VerificationOutcome.VERIFIED
    r = pipeline.run("According to the Zarkon Institute, Wellington is a city.")
    assert r.outcome is VerificationOutcome.REFUSAL


def test_n_type_is_not_checked_by_default(pipeline):
    r = pipeline.run("If Zarkon Vell is a chemist, then Wellington is a city.")
    assert r.outcome is VerificationOutcome.NO_CHECK_REQUIRED
    assert r.strict is False


def test_strict_mode_checks_n_type(pipeline):
    r = pipeline.run("If Zarkon Vell is a chemist, then Wellington is a city.", strict=True)
    assert r.outcome is VerificationOutcome.REFUSAL
    assert r.characteristic == "n"
    assert r.strict is True
    r = pipeline.run("If Edmund Hillary is a climber, then Wellington is a city.", strict=True)
    assert r.outcome is VerificationOutcome.NO_CHECK_REQUIRED


def test_strict_mode_does_not_look_up_class_terms(pipeline):
    assert pipeline.run("All mermaids are swimmers.", strict=True).outcome is VerificationOutcome.NO_CHECK_REQUIRED
