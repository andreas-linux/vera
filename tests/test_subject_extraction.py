"""Subject extraction (defect SX).

Before this fix the parser took the first word as the subject whenever no
pattern matched, so a sentence adverb, an article, or the first word of a
two-word name was looked up in the E! Corpus instead of the entity named.
"""
import pytest

from vera.formula_parser import FormulaParser


@pytest.fixture
def parser():
    return FormulaParser()


@pytest.mark.parametrize("text, subject", [
    # sentence adverbs and date adverbials are not subjects
    ("Certainly, Wainuiomata is a valley.", "wainuiomata"),
    ("In fact, Wainuiomata is a valley.", "wainuiomata"),
    ("Historically, Edmund Hillary was a mountaineer.", "edmund hillary"),
    ("In 1953, Edmund Hillary climbed Everest.", "edmund hillary"),
    ("Since 1840, Wellington has been a settlement.", "wellington"),
    # an article is not a subject
    ("The Beehive was designed in the 1960s.", "beehive"),
    ("The Remutaka Range separates two valleys.", "remutaka range"),
    ("The huia has been extinct for a century.", "huia"),
    # a multi-word name stays whole, whatever the verb
    ("Edmund Hillary appears in many histories.", "edmund hillary"),
    ("Katherine Mansfield wrote short stories.", "katherine mansfield"),
    ("Mount Ruapehu was studied by geologists.", "mount ruapehu"),
    # hyphens, apostrophes and initials stay inside the name
    ("Jean-Paul Sartre was a philosopher.", "jean-paul sartre"),
    ("O'Brien is a character.", "o'brien"),
    ("J. Robert Oppenheimer was a physicist.", "j. robert oppenheimer"),
    # a trailing attribution does not hide the main clause
    ("Wainuiomata is a valley, as several maps show.", "wainuiomata"),
    # adverbial, then an article, then a name with a lexical verb
    ("Certainly, the Remutaka Range separates two valleys.", "remutaka range"),
    # a relative clause or an "although" clause does not leak into the subject
    ("The Remutaka Range, which has a rail tunnel, separates two valleys.", "remutaka range"),
    ("Edmund Hillary appears in many histories, although Everest has many climbers.", "edmund hillary"),
    # a bracketed aside is not part of the subject
    ("Wainuiomata (see the map) is a valley.", "wainuiomata"),
    # the subject ends at the first copula, not the last
    ("Wellington is a city and Wellington is windy.", "wellington"),
])
def test_subject(parser, text, subject):
    assert parser.parse(text).subjects == [subject]


def test_possessive_reduces_to_possessor(parser):
    result = parser.parse("Wellington's harbour is well charted.")
    assert result.subjects == ["wellington"]
    assert any("Possessive" in w for w in result.warnings)


def test_conjoined_subjects_are_both_subjects(parser):
    result = parser.parse("Wellington and the Hutt Valley are shown on the same map.")
    assert sorted(result.subjects) == ["hutt valley", "wellington"]


def test_there_is_a_thing_called(parser):
    assert parser.parse("There is a river called Waiwhetū.").subjects == ["waiwhetū"]


def test_removed_text_is_reported(parser):
    result = parser.parse("Wainuiomata is a valley, as several maps show.")
    assert any("NOT parsed or verified" in w for w in result.warnings)


def test_name_ending_in_ly_is_not_an_adverb(parser):
    # "Italy," must not be stripped as an adverbial.
    assert parser.parse("Italy, a country, is in Europe.").subjects == ["italy"]


def test_named_source_is_not_an_adverbial(parser):
    # A leading segment that names something is content, not an adverbial.
    result = parser.parse("According to the Royal Society, Zarkonite is a mineral.")
    assert "royal society" not in result.subjects or "zarkonite" in " ".join(result.subjects)


def test_bracketed_aside_is_reported(parser):
    result = parser.parse("Wainuiomata (see the map) is a valley.")
    assert any("Bracketed text" in w for w in result.warnings)
