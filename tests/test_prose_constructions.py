"""Block 3c: constructions found in the natural-prose evaluation (Block 3b)."""
import pytest
from vera.formula_parser import FormulaParser
from vera.krampitz_analyzer import KrampitzAnalyzer


def run(text):
    r = FormulaParser().parse(text)
    return r, KrampitzAnalyzer().analyze(r.formula).characteristic.value


@pytest.mark.parametrize("text,subject", [
    ("Dravitol was never described as an organisation.", "dravitol"),
    ("Quillon Dravik was never a fellow of the Royal Society.", "quillon dravik"),
    ("Alan Turing has never been listed in the register.", "alan turing"),
])
def test_never_is_inner_negation(text, subject):
    r, c = run(text)
    assert c == "e" and r.subjects == [subject]


def test_generic_never_stays_universal():
    assert run("Swans are never blue.")[1] == "n"


@pytest.mark.parametrize("text,loading,subjects", [
    ("It is not the case that Zeus does not exist.", "e", {"zeus"}),
    ("It is not the case that the Ostermark Accord does not exist.", "e", {"ostermark accord"}),
    ("If it is not the case that Tarnwick exists, then Kelmarch is the northernmost town.", "e", {"tarnwick", "kelmarch"}),
    ("Hogwarts exists if and only if Narnia exists.", "n", {"hogwarts", "narnia"}),
    ("Rivendell does not exist if and only if Wellington exists.", "e", {"rivendell", "wellington"}),
])
def test_existence_inside_compounds(text, loading, subjects):
    r, c = run(text)
    assert c == loading and set(r.subjects) == subjects


@pytest.mark.parametrize("text,subject", [
    ("Aspirin which is listed in the index is also discussed in the text.", "aspirin"),
    ("Ada Lovelace who appears earlier is catalogued beside Emmy Noether.", "ada lovelace"),
    ("Thornbury Site Register although catalogued is not treated as a person.", "thornbury site register"),
    ("World Health Organization being separately indexed is nevertheless discussed.", "world health organization"),
    ("Rosetta Stone a listed thing is mentioned again in the appendix.", "rosetta stone"),
    ("Having been indexed Paracetamol is mentioned again near the end.", "paracetamol"),
    ("Historically Magna Carta has been discussed beside Domesday Book.", "magna carta"),
    ("In 1998 Wellington was compared with Dunedin.", "wellington"),
    ("Although Morphine is indexed it is not classified as a place.", "morphine"),
])
def test_clauses_without_commas(text, subject):
    r, c = run(text)
    assert c == "e" and r.subjects == [subject]
    assert any("NOT parsed" in w for w in r.warnings)


def test_ly_names_are_not_adverbs():
    r, _ = run("Italy France Institute is listed.")
    assert r.subjects == ["italy france institute"]
    assert "Kelly Smith" in FormulaParser()._name_runs("Kelly Smith is listed.")


@pytest.mark.parametrize("text,subject", [
    ("There is a place called Wellington in the catalogue.", "wellington"),
    ("There is a document called the Northfield Survey Report in the cabinet.", "northfield survey report"),
    ("There is a city called Wellington.", "wellington"),
])
def test_there_is_called_with_locative(text, subject):
    r, c = run(text)
    assert c == "e" and r.subjects == [subject]


@pytest.mark.parametrize("text,loading", [
    ("Every archive contains at least one catalogue.", "n"),
    ("No fictional cities appear on official survey maps.", "n"),
    ("Some streams reach the sea.", "e"),
    ("It is not the case that all birds can fly.", "e"),
    ("It is not the case that no planets orbit distant stars.", "e"),
    ("If all rivers flow downhill, then some streams reach the sea.", "e"),
])
def test_quantifiers_with_ordinary_verbs(text, loading):
    assert run(text)[1] == loading


def test_all_blacks_is_a_name():
    r, c = run("All Blacks won the match.")
    assert c == "e"


def test_although_with_comma_asserts_both():
    r, c = run("Although Albert Einstein is cited in the text, Kate Sheppard is omitted.")
    assert c == "e" and set(r.subjects) == {"albert einstein", "kate sheppard"}


def test_possessive_without_copula():
    r, _ = run("Isaac Newton's portrait hangs in the main hall.")
    assert r.subjects == ["isaac newton"]
