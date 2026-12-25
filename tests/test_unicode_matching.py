"""Case-insensitive and macron-insensitive name matching (defect UNI, ruling L-6)."""
import pytest

from vera.e_verification_service import (EVerificationService, EntityType, ExistenceStatus,
                                         fold_name)
from vera.vera_pipeline import VERAPipeline, VerificationOutcome


@pytest.fixture
def svc():
    s = EVerificationService(seed=False)
    s.add_entity("Lake Taupō", EntityType.PLACE, ExistenceStatus.EXISTS, "TEST", "https://example.org/taupo")
    s.add_entity("Dunedin", EntityType.PLACE, ExistenceStatus.EXISTS, "TEST", "https://example.org/dunedin",
                 aliases=[("Ōtepoti", "ALIAS")])
    s.add_entity("Café Royal", EntityType.ORGANISATION, ExistenceStatus.EXISTS, "TEST", "https://example.org/cafe")
    yield s
    s.close()


@pytest.mark.parametrize("name", [
    "Lake Taupō", "lake taupō", "LAKE TAUPŌ",      # case, with the macron
    "Lake Taupo", "lake taupo",                    # macron-less spelling
    "Ōtepoti", "ōtepoti", "Otepoti", "ŌTEPOTI",    # an alias beginning with a macronised capital
])
def test_found(svc, name):
    assert svc.check_existence(name).existence_status is ExistenceStatus.EXISTS


@pytest.mark.parametrize("name", [
    "Lake Tapo",      # a misspelling is not a macron-less form
    "Cafe Royal",     # only macrons are folded; other accents still distinguish
])
def test_not_found(svc, name):
    assert svc.check_existence(name).existence_status is ExistenceStatus.UNKNOWN


def test_fold_name():
    assert fold_name("Ōtepoti") == fold_name("otepoti") == "otepoti"
    assert fold_name("Café") != fold_name("Cafe")


def test_pipeline_finds_a_name_beginning_with_a_macronised_capital():
    p = VERAPipeline(seed=False)
    p.e_service.add_entity("Ōtaki", EntityType.PLACE, ExistenceStatus.EXISTS, "TEST", "https://example.org/otaki")
    assert p.run("Ōtaki is a town.").outcome is VerificationOutcome.VERIFIED
    p.close()
