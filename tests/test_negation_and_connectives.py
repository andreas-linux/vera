"""Inner and outer negation (ruling L-1, defect P1-E) and compound loading (defect CL)."""
import pytest

from vera.formula_parser import FormulaParser
from vera.krampitz_analyzer import KrampitzAnalyzer, Characteristic


def loading(text):
    result = FormulaParser().parse(text)
    return KrampitzAnalyzer().analyze(result.formula).characteristic, result


@pytest.mark.parametrize("text, expected", [
    # denying a property of a subject is inner negation: loaded
    ("Wellington is not a document.", Characteristic.E),
    ("Edmund Hillary was not a chemist.", Characteristic.E),
    # sentence negation is outer negation: not loaded (R2)
    ("It is not the case that Wellington is a document.", Characteristic.N),
    # double outer negation is loaded again (R3)
    ("It is not the case that it is not the case that Wellington is a city.", Characteristic.E),
    # biconditional of two loaded statements is not loaded (R7)
    ("Wellington is a city if and only if Wellington is a capital.", Characteristic.N),
    # conditional with a loaded antecedent is not loaded (R6)
    ("If Wellington is a city, then Wellington is a capital.", Characteristic.N),
    # conditional with an outer-negated antecedent and a loaded consequent is loaded (R6)
    ("If it is not the case that Wellington is a city, then Wellington is a capital.", Characteristic.E),
    # e v n is not loaded (R4)
    ("Either Wellington is a city or it is not the case that Wellington is a city.", Characteristic.N),
    # e v e is loaded (R4); e & e is loaded (R5)
    ("Either Wellington is a city or Wellington is a town.", Characteristic.E),
    ("Wellington is a city and Wellington is a capital.", Characteristic.E),
    # a denial of existence is the outer negation of an existence claim
    ("Pegasus is not real.", Characteristic.N),
    ("Pegasus does not exist.", Characteristic.N),
])
def test_loading(text, expected):
    assert loading(text)[0] is expected


def test_outer_negation_keeps_the_subject():
    _, result = loading("It is not the case that Edmund Hillary was a chemist.")
    assert result.subjects == ["edmund hillary"]


def test_conditional_clauses_keep_multi_word_subjects():
    _, result = loading("If the Remutaka Range separates two valleys, then Edmund Hillary appears in histories.")
    assert sorted(result.subjects) == ["edmund hillary", "remutaka range"]


def test_inner_negation_is_marked_in_the_rule_chain():
    result = FormulaParser().parse("Wellington is not a document.")
    assert "R1-inner" in KrampitzAnalyzer().analyze(result.formula).rule_chain
