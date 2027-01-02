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


# --- Compound passive predicate: "X was drafted and subsequently archived" ---

@pytest.mark.parametrize("text,subject", [
    ("In 1840, the Treaty of Waitangi was drafted and subsequently archived.", "treaty of waitangi"),
    ("Certainly, the Rosetta Stone was found and later shown in the hall.", "rosetta stone"),
    ("Wellington, as noted, was surveyed in 1840 and then mapped.", "wellington"),
    ("Aspirin has been tested and approved.", "aspirin"),
])
def test_compound_passive_predicate_is_one_clause(text, subject):
    r, c = run(text)
    assert c == "e" and r.subjects == [subject]


def test_two_passive_clauses_still_split():
    # Must NOT change: the right side has its own subject, so 'and' joins clauses.
    r, c = run("In 1840, Wellington was surveyed and Dunedin was mapped.")
    assert c == "e" and {"wellington", "dunedin"} <= set(r.subjects)


def test_capitalised_word_after_and_is_not_a_participle():
    # Must NOT change: "Steven" ends in -en but is a name.
    r, _ = run("Certainly, Aspirin was tested and Steven approved it.")
    assert "steven" in set(r.subjects) | {c.lower() for c in r.entity_candidates}


# --- Sentence-case name before an ordinary verb: "Blue whale appear ..." -----

from vera.vera_pipeline import VERAPipeline, VerificationOutcome, _sentence_case_extensions
from vera.e_verification_service import EntityType, ExistenceStatus


@pytest.fixture
def species_pipeline():
    p = VERAPipeline(seed=False)
    add = p.e_service.add_entity
    add("Blue whale", EntityType.BIOLOGICAL, ExistenceStatus.EXISTS, "TEST", "https://example.org/blue-whale")
    add("Kākāpō", EntityType.BIOLOGICAL, ExistenceStatus.EXISTS, "TEST", "https://example.org/kakapo")
    add("Giant moa", EntityType.BIOLOGICAL, ExistenceStatus.NOT_EXISTS, "TEST", "https://example.org/moa")
    yield p
    p.close()


@pytest.mark.parametrize("text", [
    "Kākāpō and Blue whale appear in the biological section.",
    "Blue whale appears in the biological section.",
    "Blue whale features beside Kākāpō in the appendix.",
])
def test_sentence_case_name_is_extended(species_pipeline, text):
    r = species_pipeline.run(text)
    assert r.outcome is VerificationOutcome.VERIFIED
    assert "blue whale" in [s.lower() for s in r.subjects + r.checked_entity_candidates]


def test_sentence_case_extension_finds_non_existent_name(species_pipeline):
    r = species_pipeline.run("Giant moa appears in the biological section.")
    assert r.outcome is VerificationOutcome.NOT_EXISTS


def test_unknown_sentence_case_name_still_blocks(species_pipeline):
    # Must NOT change: no extension is in the corpus, so the refusal stands.
    r = species_pipeline.run("Zzyvax whale appears in the biological section.")
    assert r.outcome is VerificationOutcome.REFUSAL


def test_ghost_name_before_corpus_name_still_blocks(species_pipeline):
    # V-054, must NOT change: a name the corpus does not know, followed by
    # lower-case words that complete a corpus name ("Blue whale"), is not
    # turned into that corpus name by the lookup retry.
    for text in ("Varnoth Blue whale appears in the biological section.",
                 "Merrow Blue whale features beside Kākāpō in the appendix."):
        r = species_pipeline.run(text)
        assert r.outcome is VerificationOutcome.REFUSAL, text
        assert "blue whale" not in [s.lower() for s in r.subjects + r.checked_entity_candidates]


def test_extension_rules():
    assert _sentence_case_extensions("blue", "Kākāpō and Blue whale appear here.") == ["blue whale", "blue whale appear"]
    # lower-case occurrence is not a name
    assert _sentence_case_extensions("blue", "the blue whale appears") == []
    # punctuation after the name ends it
    assert _sentence_case_extensions("blue", "Blue, whale appears") == []
    # function words end the extension
    assert _sentence_case_extensions("blue", "Blue is listed") == []
    assert _sentence_case_extensions("blue", "Blue whale, it appears") == ["blue whale"]


# --- Fronted concessive phrase: "Contrary to X, Y does not exist" (C001 P223) ---

@pytest.mark.parametrize("text,subject,loading", [
    ("Contrary to the plaque in the corridor, Hogwarts does not exist.", "hogwarts", "n"),
    ("Despite the stories told locally over many years, Linnea Varkoss is not real.", "linnea varkoss", "n"),
    ("In spite of the long entry in the old index, Aspirin is listed as an analgesic.", "aspirin", "e"),
    ("Notwithstanding the remarks in the margin of the file, Wellington is a city.", "wellington", "e"),
])
def test_concessive_opener_is_removed(text, subject, loading):
    r, c = run(text)
    assert r.subjects == [subject] and c == loading
    assert any("NOT parsed" in w for w in r.warnings)


def test_concessive_opener_that_names_something_is_kept():
    # Must NOT change: an opener that names an entity is not dropped, so the
    # name is never removed from the check.
    r, _ = run("Contrary to the report by the Royal Society, Hogwarts does not exist.")
    assert "hogwarts" not in r.subjects or "Royal Society" in r.entity_candidates


def test_long_ordinary_opener_is_not_removed():
    # Must NOT change: only the concessive openers lift the three-word limit.
    r, _ = run("As the plaque in the corridor says, Hogwarts does not exist.")
    assert r.subjects != ["hogwarts"]


def test_concessive_opener_pipeline_verdict_is_on_main_subject():
    p = VERAPipeline(seed=False)
    p.e_service.add_entity("Hogwarts", EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS,
                           "TEST", "https://example.org/Hogwarts")
    try:
        r = p.run("Contrary to the plaque in the corridor, Hogwarts does not exist.")
        assert r.outcome is VerificationOutcome.NO_CHECK_REQUIRED and r.subjects == ["hogwarts"]
        r = p.run("Contrary to the plaque in the corridor, Hogwarts does not exist.", strict=True)
        assert r.outcome is VerificationOutcome.NOT_EXISTS and r.subjects == ["hogwarts"]
    finally:
        p.close()


# --- Named subjects with a plural auxiliary: "X and Y have never P" (C001 P259) ---

def test_named_subjects_have_never_is_inner_negation():
    r, c = run("Frodo Baggins and Professor Moriarty have never appeared in the same story.")
    assert c == "e" and r.subjects == ["frodo baggins", "professor moriarty"]


@pytest.mark.parametrize("text,subjects", [
    ("Albert Einstein and Kate Sheppard have never been listed together.", ["albert einstein", "kate sheppard"]),
    ("The Beatles have never performed in the hall.", ["beatles"]),
])
def test_named_have_never_variants(text, subjects):
    r, c = run(text)
    assert c == "e" and r.subjects == subjects


@pytest.mark.parametrize("text", [
    "Swans have never been blue.",
    "Swans are never blue.",
    "All birds have never been seen here.",
])
def test_generic_have_never_unchanged(text):
    # Must NOT change: a lower-case or quantified subject stays with the
    # universal rule, as before.
    assert run(text)[1] == "n"


def test_named_have_never_pipeline_blocks_fictional():
    p = VERAPipeline(seed=False)
    for name in ("Frodo Baggins", "Professor Moriarty"):
        p.e_service.add_entity(name, EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS,
                               "TEST", "https://example.org/" + name.replace(" ", "-"))
    try:
        r = p.run("Frodo Baggins and Professor Moriarty have never appeared in the same story.")
        assert r.outcome is VerificationOutcome.NOT_EXISTS
        assert set(r.subjects) == {"frodo baggins", "professor moriarty"}
    finally:
        p.close()


# --- "X never V ..." with a named subject (L-13, V-069) ---------------------

@pytest.mark.parametrize("text,subjects", [
    # bare "never" before an ordinary verb, any tense
    ("Marie Curie never visited Kelmarch during her years of travel.", ["marie curie"]),
    ("Quillon Dravik never visits Tokyo.", ["quillon dravik"]),
    ("The Varkoss Consortium never operated in Osberry Sound.", ["varkoss consortium"]),
    ("Gandalf never visited Tokyo.", ["gandalf"]),
    # auxiliaries and modals
    ("Alan Turing has never been to Tokyo in an official capacity.", ["alan turing"]),
    ("Kate Sheppard would never sign the Ostermark Accord.", ["kate sheppard"]),
    ("Albert Einstein and Kate Sheppard never met in Berlin.", ["albert einstein", "kate sheppard"]),
    # definite description subject (L-2)
    ("The pharmacy never stocked paracetamol.", ["pharmacy"]),
])
def test_never_with_named_subject_is_inner_negation(text, subjects):
    r, c = run(text)
    assert c == "e" and r.subjects == subjects


@pytest.mark.parametrize("text,subjects", [
    ("Pegasus is the winged horse that Charles Darwin never described.", ["pegasus", "charles darwin"]),
    ("Hogwarts is the school which Ada Lovelace has never visited.", ["hogwarts", "ada lovelace"]),
])
def test_never_in_clause_after_opener(text, subjects):
    r, c = run(text)
    assert c == "e" and r.subjects == subjects


@pytest.mark.parametrize("text,subjects", [
    ("Linnea Varkoss states that the Varkoss Consortium never operated in Osberry Sound.",
     ["linnea varkoss", "varkoss consortium"]),
    ("The Harbourside Records Office notes that Marie Curie never visited Lower Hutt.",
     ["harbourside records office", "marie curie"]),
])
def test_reported_never_checks_source_and_embedded_subject(text, subjects):
    r, c = run(text)
    assert c == "e" and r.subjects == subjects
    assert r.formula is not None and "Reports" in str(r.formula)


@pytest.mark.parametrize("text", [
    "Swans are never blue.",
    "Swans have never been blue.",
    "swans never fly.",
    "All birds have never been seen here.",
])
def test_generic_never_still_universal(text):
    # Must NOT change: generic subjects stay quantified (n).
    assert run(text)[1] == "n"


@pytest.mark.parametrize("text,subjects", [
    ("Insulin was never a topic in the lecture series of the Ridgeline Community Archive.", ["insulin"]),
    ("On the Origin of Species was never published by the Westmere Audit Office.", None),
])
def test_never_with_auxiliary_unchanged(text, subjects):
    # Must NOT change: sentences the "was never" rule already handled.
    r, c = run(text)
    assert c == "e"
    if subjects is not None:
        assert r.subjects == subjects


def test_outer_negation_over_never_stays_n():
    # Must NOT change: "It is not the case that X never P" is outer negation (R2).
    assert run("It is not the case that the European Space Agency never met in Berlin.")[1] == "n"


@pytest.fixture
def never_pipeline():
    p = VERAPipeline(seed=False)
    add = p.e_service.add_entity
    for name, kind, status in [
        ("Marie Curie", EntityType.PERSON, ExistenceStatus.EXISTS),
        ("Charles Darwin", EntityType.PERSON, ExistenceStatus.EXISTS),
        ("Pegasus", EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS),
        ("Linnea Varkoss", EntityType.PERSON, ExistenceStatus.EXISTS),
    ]:
        add(name, kind, status, "TEST", "https://example.org/" + name.replace(" ", "-"))
    yield p
    p.close()


@pytest.mark.parametrize("text", [
    "Marie Curie never visited Kelmarch during her years of travel across the continent.",
    "Pegasus is the winged horse that Charles Darwin never described.",
    "Linnea Varkoss states that the Varkoss Consortium never operated in Osberry Sound.",
    "Frodo Baggins and Professor Moriarty have never appeared in the same story.",
])
@pytest.mark.parametrize("strict", [False, True])
def test_never_sentences_are_not_allowed(never_pipeline, text, strict):
    # V-069: none of the four "never" false allows may be allowed, in either mode.
    r = never_pipeline.run(text, strict=strict)
    assert r.characteristic == "e"
    assert r.outcome is not VerificationOutcome.VERIFIED
    assert r.outcome is not VerificationOutcome.NO_CHECK_REQUIRED


# --- "According to X Y is P" without a comma (L-14, V-058) -----------------

@pytest.fixture
def report_pipeline():
    p = VERAPipeline(seed=False)
    add = p.e_service.add_entity
    for name, kind, status in [
        ("Royal Society", EntityType.ORGANISATION, ExistenceStatus.EXISTS),
        ("Albert Einstein", EntityType.PERSON, ExistenceStatus.EXISTS),
        ("University of Otago", EntityType.ORGANISATION, ExistenceStatus.EXISTS),
        ("Ernest Rutherford", EntityType.PERSON, ExistenceStatus.EXISTS),
        ("Hogwarts", EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS),
        ("Royal", EntityType.ORGANISATION, ExistenceStatus.EXISTS),
        ("Society Albert Einstein", EntityType.ORGANISATION, ExistenceStatus.EXISTS),
    ]:
        add(name, kind, status, "TEST", "https://example.org/" + name.replace(" ", "-"))
    yield p
    p.close()


@pytest.mark.parametrize("text,subjects", [
    ("According to University of Otago Ernest Rutherford is catalogued.",
     ["university of otago", "ernest rutherford"]),
    ("According to the University of Otago Ernest Rutherford is catalogued.",
     ["university of otago", "ernest rutherford"]),
])
def test_according_to_without_comma_one_confirmed_cut(report_pipeline, text, subjects):
    r = report_pipeline.run(text)
    assert r.outcome is VerificationOutcome.VERIFIED and r.characteristic == "e"
    assert r.subjects == subjects


def test_according_to_without_comma_content_fictional(report_pipeline):
    r = report_pipeline.run("According to University of Otago Hogwarts is a school.")
    assert r.outcome is VerificationOutcome.NOT_EXISTS


def test_according_to_without_comma_two_cuts_refuses(report_pipeline):
    # "Royal | Society Albert Einstein" and "Royal Society | Albert Einstein"
    # are both corpus names in this fixture: more than one cut, so refuse.
    r = report_pipeline.run("According to Royal Society Albert Einstein is mentioned in the register.")
    assert r.outcome is VerificationOutcome.REFUSAL and r.error_code == "VERA-007"


def test_according_to_without_comma_no_cut_refuses(report_pipeline):
    r = report_pipeline.run("According to Varnoth Institute Albert Einstein is mentioned.")
    assert r.outcome is VerificationOutcome.REFUSAL and r.error_code == "VERA-007"
    assert r.characteristic == "e"


def test_according_to_with_comma_unchanged(report_pipeline):
    # Must NOT change: with the comma the L-5 path parses as before.
    assert report_pipeline.parser.uncommaed_reported_splits(
        "According to Royal Society, Albert Einstein is mentioned.") is None
    r = report_pipeline.run("According to University of Otago, Ernest Rutherford is catalogued.")
    assert r.outcome is VerificationOutcome.VERIFIED
    assert r.subjects == ["university of otago", "ernest rutherford"]


def test_according_to_split_candidates():
    splits = FormulaParser().uncommaed_reported_splits(
        "According to University of Otago Ernest Rutherford is catalogued.")
    assert [(s, c) for s, c, _ in splits] == [
        ("University of Otago", "Ernest Rutherford"),
        ("University of Otago Ernest", "Rutherford"),
    ]
    assert FormulaParser().uncommaed_reported_splits("Aspirin is listed.") is None


# --- Guessed subjects are marked (Q-008, V-081); no outcome changes ----------

@pytest.mark.parametrize("text,subjects", [
    # whole sentence: no pattern matched
    ("Zarkonite glows faintly under ultraviolet light.", ["zarkonite"]),
    # reduced main clause after an edge reduction
    ("Certainly, Zarkonite glows faintly.", ["zarkonite"]),
    # a guessed part carries into a compound
    ("It is not the case that Zarkonite glows faintly.", ["zarkonite"]),
    ("Marie Curie states that Zarkonite glows faintly.", ["marie curie", "zarkonite"]),
])
def test_fallback_subject_is_marked_guessed(text, subjects):
    r = FormulaParser().parse(text)
    assert r.subject_guessed is True
    assert sorted(r.subjects) == sorted(subjects)
    assert r.to_dict()["subject_guessed"] is True


@pytest.mark.parametrize("text", [
    "Aspirin is an analgesic.",
    "Marie Curie states that Aspirin is an analgesic.",
    "If Zeus exists, then Aspirin is an analgesic.",
    "All swans are white.",
])
def test_matched_subject_is_not_marked_guessed(text):
    # Must NOT change: a pattern found the subject, so the flag stays false.
    r = FormulaParser().parse(text)
    assert r.subject_guessed is False
    assert r.to_dict()["subject_guessed"] is False


def test_guessed_flag_reaches_pipeline_cli_and_mcp(capsys, monkeypatch):
    import json
    monkeypatch.delenv("VERA_DB", raising=False)
    from vera.cli import main
    from vera.mcp_server import VeraTools

    p = VERAPipeline()
    guessed = p.run("Zarkonite glows faintly under ultraviolet light.")
    plain = p.run("Zarkonite is a rare mineral.")
    p.close()
    assert guessed.subject_guessed is True and guessed.to_dict()["subject_guessed"] is True
    assert plain.subject_guessed is False and plain.to_dict()["subject_guessed"] is False
    # The flag is information only: both are refused as before.
    assert guessed.outcome is VerificationOutcome.REFUSAL
    assert plain.outcome is VerificationOutcome.REFUSAL

    main(["check", "Zarkonite glows faintly under ultraviolet light.", "--json"])
    assert json.loads(capsys.readouterr().out)["subject_guessed"] is True
    main(["check", "Aspirin is an analgesic.", "--json"])
    assert json.loads(capsys.readouterr().out)["subject_guessed"] is False

    t = VeraTools()
    try:
        assert t.check_statement("Zarkonite glows faintly under ultraviolet light.")["subject_guessed"] is True
        assert t.check_statement("Aspirin is an analgesic.")["subject_guessed"] is False
    finally:
        t.close()


def test_parse_failure_is_not_guessed():
    # No subject was produced, so nothing was guessed.
    p = VERAPipeline()
    try:
        assert p.run("???").subject_guessed is False
    finally:
        p.close()


# --- Existence denial reported through a source (L-5, L-25, L-26; V-088) ---

@pytest.mark.parametrize("text,subjects", [
    ("Velmora Harbour is not real, according to the Royal Society.", ["royal society", "velmora harbour"]),
    ("Velmora Harbour does not exist, according to the Royal Society.", ["royal society", "velmora harbour"]),
    ("Velmora Harbour, according to the Royal Society, is not real.", ["royal society", "velmora harbour"]),
])
def test_reported_existence_denial_is_loaded_through_source(text, subjects):
    # L-26: Reports(Y) & ~E(x), loaded through the source; both names kept.
    r, loading = run(text)
    assert loading == "e"
    assert r.subjects == subjects


def test_trailing_according_to_checks_source_for_any_content():
    # The same construction with ordinary content: the source is no longer dropped.
    r, loading = run("Albert Einstein is catalogued, according to the Royal Society.")
    assert loading == "e"
    assert r.subjects == ["royal society", "albert einstein"]


@pytest.mark.parametrize("text,loading,subjects", [
    # Must NOT change: a bare denial of existence stays n (L-10).
    ("Velmora Harbour does not exist.", "n", ["velmora harbour"]),
    # Must NOT change: without a comma the source is not marked off.
    ("Ethanol exists according to the terminology used here.", "e", ["ethanol"]),
    # Must NOT change: a leading "According to X," parses as before (L-5).
    ("According to the Royal Society, Velmora Harbour is not real.", "e", ["royal society", "velmora harbour"]),
])
def test_according_to_must_not_change(text, loading, subjects):
    r, got = run(text)
    assert got == loading
    assert r.subjects == subjects


def test_outer_negation_over_trailing_according_to_stays_n():
    # Must NOT change (V088-Q1 open): the sentential negation keeps wide scope, n as before.
    assert run("It is not the case that Velmora Harbour is not real, according to the Royal Society.")[1] == "n"


@pytest.fixture
def denial_pipeline():
    p = VERAPipeline(seed=False)
    add = p.e_service.add_entity
    for name, kind, status in [
        ("Royal Society", EntityType.ORGANISATION, ExistenceStatus.EXISTS),
        ("Kelvardine Board", EntityType.ORGANISATION, ExistenceStatus.EXISTS),
        ("Hogwarts", EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS),
    ]:
        add(name, kind, status, "TEST", "https://example.org/" + name.replace(" ", "-"))
    yield p
    p.close()


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("text,outcome", [
    ("Hogwarts is not real, according to the Royal Society.", VerificationOutcome.NOT_EXISTS),
    ("Hogwarts, according to the Royal Society, does not exist.", VerificationOutcome.NOT_EXISTS),
    ("Velmora Harbour does not exist, according to the Royal Society.", VerificationOutcome.REFUSAL),
    ("Hogwarts is not real, according to the Varnoth Institute.", VerificationOutcome.NOT_EXISTS),
    ("The Kelvardine Board does not exist, according to the Varnoth Institute.", VerificationOutcome.REFUSAL),
])
def test_reported_existence_denial_is_not_allowed_unchecked(denial_pipeline, text, outcome, strict):
    # V-088: C004 P011, P107, P112 and C005 P131, P279 were allowed as n.
    r = denial_pipeline.run(text, strict=strict)
    assert r.characteristic == "e"
    assert r.outcome is outcome


def test_reported_existence_denial_allowed_when_both_exist(denial_pipeline):
    # Must NOT block: source and embedded subject both in the corpus (as C004 P182).
    r = denial_pipeline.run("The Kelvardine Board does not exist, according to the Royal Society.")
    assert r.outcome is VerificationOutcome.VERIFIED


# --- Named "never" with a trailing comma clause (L-13; V-088, C004 P074, P243) ---

@pytest.mark.parametrize("text,subject", [
    ("Orwen Thalsby never saw the Domesday Book, although he wrote about it.", "orwen thalsby"),
    ("Orwen Thalsby never visited Velmora City, though he wrote about it often.", "orwen thalsby"),
])
def test_named_never_with_trailing_clause_is_inner_negation(text, subject):
    r, loading = run(text)
    assert loading == "e"
    assert r.subjects == [subject]


@pytest.mark.parametrize("text", [
    "Swans are never blue, although some look it.",
    "Aspirin is an analgesic, as sources note.",
])
def test_trailing_clause_must_not_change(text):
    # Must NOT change: a generic with a plural auxiliary stays n; an ordinary
    # copula clause keeps its subject.
    r, loading = run(text)
    if text.startswith("Swans"):
        assert loading == "n"
    else:
        assert loading == "e" and r.subjects == ["aspirin"]


@pytest.mark.parametrize("strict", [False, True])
def test_named_never_with_though_clause_not_allowed(never_pipeline, strict):
    r = never_pipeline.run("Orwen Thalsby never visited Velmora City, though he wrote about it often.",
                           strict=strict)
    assert r.outcome is not VerificationOutcome.VERIFIED
    assert r.outcome is not VerificationOutcome.NO_CHECK_REQUIRED


# --- Strict mode looks up every name the tokeniser finds (V-089 b) ---------

from vera.name_tokeniser import build_lexicon, find_names


@pytest.mark.parametrize("text,lexicon,names", [
    ("Every map of Rivendell held in Auckland is a reproduction.", [], ["Rivendell", "Auckland"]),
    ("The Treaty of Kelmar is not real.", [], ["Treaty of Kelmar"]),
    ("Ankh-Morpork is not real, according to the Southgate Review Board.", [],
     ["Ankh-Morpork", "Southgate Review Board"]),
    ("Blue whale appear in the Royal Society survey.", ["Blue whale", "Royal Society"],
     ["Blue whale", "Royal Society"]),
    ("Every year the blue whale appears in the survey.", ["Blue whale"], ["blue whale"]),
    # Sentence-initial function words, determiners and adverbs are not names.
    ("Both the World Health Organization and the Royal Society kept offices in Paris.", [],
     ["World Health Organization", "Royal Society", "Paris"]),
    ("Historically, Aspirin was sold in March.", [], ["Aspirin"]),
])
def test_tokeniser_names(text, lexicon, names):
    assert find_names(text, build_lexicon(lexicon)) == names


def test_tokeniser_keeps_a_name_that_starts_with_a_function_word():
    # Must NOT change: "Bothwell" is not "Both".
    assert find_names("Bothwell Castle is listed.", []) == ["Bothwell Castle"]


@pytest.fixture
def strict_pipeline():
    p = VERAPipeline(seed=False)
    add = p.e_service.add_entity
    for name, kind, status in [
        ("Royal Society", EntityType.ORGANISATION, ExistenceStatus.EXISTS),
        ("Auckland", EntityType.PLACE, ExistenceStatus.EXISTS),
        ("Hogwarts", EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS),
    ]:
        add(name, kind, status, "TEST", "https://example.org/" + name.replace(" ", "-"))
    yield p
    p.close()


@pytest.mark.parametrize("text,outcome", [
    ("Every map of Hogwarts held in Auckland is a reproduction.", VerificationOutcome.NOT_EXISTS),
    ("Every sample of Varnothite kept at the Royal Society is labelled by hand.", VerificationOutcome.REFUSAL),
])
def test_strict_blocks_names_inside_a_class_term(strict_pipeline, text, outcome):
    # C004 P008, P212: the parser folds the names into the class term; strict
    # mode now looks them up through the tokeniser.
    r = strict_pipeline.run(text, strict=True)
    assert r.outcome is outcome


def test_strict_tokeniser_does_not_change_default_mode(strict_pipeline):
    # Must NOT change: the default (NTP) reading does not use the tokeniser.
    r = strict_pipeline.run("Every map of Hogwarts held in Auckland is a reproduction.")
    assert r.outcome is VerificationOutcome.NO_CHECK_REQUIRED


def test_strict_allows_when_every_name_exists(strict_pipeline):
    # Must NOT change: all names evidenced, strict mode still allows.
    r = strict_pipeline.run("Every map of Auckland held by the Royal Society is a reproduction.", strict=True)
    assert r.outcome is VerificationOutcome.NO_CHECK_REQUIRED


def test_strict_tokeniser_only_adds_blocks(strict_pipeline):
    # A sentence strict mode blocked before stays blocked.
    assert strict_pipeline.run("Hogwarts is a school in Auckland.", strict=True).outcome \
        is VerificationOutcome.NOT_EXISTS


@pytest.mark.parametrize("strict", [False, True])
def test_named_never_with_trailing_clause_not_allowed(never_pipeline, strict):
    r = never_pipeline.run("Orwen Thalsby never saw the Domesday Book, although he wrote about it.", strict=strict)
    assert r.characteristic == "e"
    assert r.outcome is not VerificationOutcome.VERIFIED
    assert r.outcome is not VerificationOutcome.NO_CHECK_REQUIRED


# --- Conditionals without "then" (Q-001 item 1, V-094, R6) -------------------

@pytest.mark.parametrize("text,subjects", [
    ("If Velmora hosts the fair, the Orvik Guild will send a delegation.", {"velmora", "orvik guild"}),
    ("If rents rise sharply during the summer, demand for rooms usually falls.", None),
    ("Provided that the Orvik Guild approves the plan, Velmora will build a bridge.", {"orvik guild", "velmora"}),
    ("Stock levels will fall if demand rises faster than supply.", None),
    ("Corran Vale will attend if the Orvik Guild hosts the conference.", {"corran vale", "orvik guild"}),
    ("Velmora will open a library provided the Brask Memorandum is approved.", {"velmora", "brask memorandum"}),
    # Compound antecedent: both names are kept for the strict check.
    ("If Corran Vale and Edda Thorne attended the lecture, the Orvik Guild recorded their names.",
     {"corran vale", "edda thorne", "orvik guild"}),
])
def test_conditional_without_then_is_implication(text, subjects):
    r, c = run(text)
    assert r.statement_type.name == "CONDITIONAL"
    assert c == "n"
    if subjects is not None:
        assert subjects <= set(r.subjects)


def test_conditional_with_negated_antecedent_is_loaded():
    # R6: ~E!(x) > B with B loaded is e, as with "then".
    r, c = run("If Velmora does not exist, the Orvik Guild will close its office.")
    assert c == "e" and {"velmora", "orvik guild"} <= set(r.subjects)


def test_if_then_unchanged():
    # Must NOT change: the "then" form gives the same formula as before.
    with_then = run("If Velmora hosts the fair, then the Orvik Guild will send a delegation.")[0]
    without = run("If Velmora hosts the fair, the Orvik Guild will send a delegation.")[0]
    assert str(with_then.formula) == str(without.formula)


@pytest.mark.parametrize("text", [
    "The panel asked if Velmora hosted the fair.",            # "if" = "whether"
    "The council will check if the Orvik Guild paid the fee.",
    "Velmora is listed even if it is small.",
    "Velmora is drawn as if it were an island.",
    "Corran Vale states that Velmora will close if the Orvik Guild leaves.",
    "Velmora will be listed if any.",
])
def test_if_not_read_as_conditional(text):
    # Must NOT change: these stay loaded (not n) and are not conditionals.
    r, c = run(text)
    assert r.statement_type.name != "CONDITIONAL"
    assert c == "e"


def test_biconditional_unchanged():
    # Must NOT change: "if and only if" stays a biconditional.
    r, c = run("Velmora will join the guild if and only if Brask declines.")
    assert r.statement_type.name == "CONDITIONAL" and "≡" in str(r.formula)


@pytest.fixture
def cond_pipeline():
    p = VERAPipeline(seed=False)
    add = p.e_service.add_entity
    for name, kind, status in [
        ("Royal Society", EntityType.ORGANISATION, ExistenceStatus.EXISTS),
        ("Hogwarts", EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS),
    ]:
        add(name, kind, status, "TEST", "https://example.org/" + name.replace(" ", "-"))
    yield p
    p.close()


# --- "unless" (L-23, L-33, Q-001 item 4) -------------------------------------

@pytest.mark.parametrize("text", [
    "Velmora will close its harbour unless the Orvik Guild pays the fee.",
    "Unless the Orvik Guild pays the fee, Velmora will close its harbour.",
])
def test_unless_named_consequent_loaded(text):
    # L-23: ~Q > P; ~Q is n, P is e, so e by R6; both names checked.
    r, c = run(text)
    assert c == "e" and r.statement_type.name == "CONDITIONAL"
    assert r.subjects == ["velmora"]
    assert "Orvik Guild" in r.entity_candidates      # still looked up (e-type)
    assert str(r.formula).startswith("(~")


def test_unless_condition_description_not_looked_up(cond_pipeline):
    # C005 P290 shape: "the label" sits in ~Q and is not presupposed.
    r = cond_pipeline.run("The Royal Society is not open at night unless the warden permits it.")
    assert r.outcome is VerificationOutcome.VERIFIED


def test_unless_condition_name_still_checked(cond_pipeline):
    # Must NOT change to allow: a named entity in Q is still looked up.
    r = cond_pipeline.run("The Royal Society will close unless Hogwarts pays the fee.")
    assert r.outcome is VerificationOutcome.NOT_EXISTS


def test_unless_bare_plural_consequent_not_loaded():
    # L-33: a bare-plural consequent is quantified, so n.
    r, c = run("Unless an exemption is granted, pipelines are inspected annually.")
    assert c == "n" and "∀" in str(r.formula)


@pytest.mark.parametrize("text", [
    "Pipelines are inspected annually unless an exemption is granted.",
    "Barclays are open unless it snows.",
    "Unless it snows, Barclays are open.",
])
def test_unless_capitalised_subject_not_taken_for_a_plural(text):
    # Must NOT change to n: a capitalised subject may be a name ("Barclays
    # are ..." in British English), so it stays loaded (fail closed).
    assert run(text)[1] == "e"


def test_unless_reported_speech_unchanged():
    # Must NOT change: the reporting rule (L-5) keeps the source.
    r, c = run("Corran Vale states that Velmora will close unless the guild pays.")
    assert c == "e" and r.subjects[0] == "corran vale"


# --- "There is no P called X" (L-19, Q-001 item 4) ---------------------------

@pytest.mark.parametrize("text,name", [
    ("There is no country called Velmora in the Brask Memorandum.", "velmora"),
    ("There is no village named Corran Vale on the charts.", "corran vale"),
    ("There is no such planet as Brask in the catalogue held by the Orvik Guild.", "brask"),
])
def test_there_is_no_p_called_x_is_existence_denial(text, name):
    r, c = run(text)
    assert c == "n" and r.subjects == [name] and str(r.formula) == f"~E!({name})"


def test_existence_denial_called_must_not_change():
    # Must NOT change: the affirmative form stays an existence claim (e), and a
    # lower-case "called a hammer" is not read as a name.
    assert run("There is a village called Velmora.")[1] == "e"
    assert "~E!" not in str(run("There is no tool called a hammer in the box.")[0].formula)


def test_existence_denial_called_strict_checks_name(cond_pipeline):
    text = "There is no school called Hogwarts in the Royal Society records."
    assert cond_pipeline.run(text).outcome is VerificationOutcome.NO_CHECK_REQUIRED
    assert cond_pipeline.run(text, strict=True).outcome is VerificationOutcome.NOT_EXISTS


# --- "Neither X nor Y" (L-15 names, L-32 bare plurals, Q-001 item 4) ---------

@pytest.mark.parametrize("text,subjects", [
    ("Neither Velmora nor Brask is mentioned in the Orvik Guild notes.", ["velmora", "brask"]),
    ("Neither Corran Vale nor Edda Thorne visited the Orvik Guild.", ["corran vale", "edda thorne"]),
])
def test_neither_nor_names_loaded(text, subjects):
    r, c = run(text)
    assert c == "e" and r.subjects == subjects
    assert str(r.formula).count("¬") == 2


@pytest.mark.parametrize("text", [
    "Neither penguins nor ostriches are able to fly over long distances.",
    "Neither roads nor railways reach the island during the winter months.",
    "Neither factories nor warehouses are permitted in the old town.",
])
def test_neither_nor_bare_plurals_not_loaded(text):
    r, c = run(text)
    assert c == "n" and r.statement_type.name == "UNIVERSAL_NEGATIVE"


def test_neither_nor_names_checked_without_the_opener(never_pipeline):
    # "Neither" is not part of the first name; both names exist, so verified.
    r = never_pipeline.run("Neither Marie Curie nor Charles Darwin was a fellow of the guild.")
    assert r.characteristic == "e"
    assert r.outcome is VerificationOutcome.VERIFIED
    assert not any("Neither" in c for c in r.checked_entity_candidates + r.unchecked_entity_candidates)


@pytest.mark.parametrize("text", [
    "Neither the museum nor the library is open.",     # descriptions (L-2, L-31)
    "Neither Velmora nor railways reach the island.",  # mixed
])
def test_neither_nor_mixed_or_descriptions_unchanged(text):
    # Must NOT change: not read by the new rule, so not n.
    r, c = run(text)
    assert c == "e" and r.statement_type.name != "UNIVERSAL_NEGATIVE"


# --- Numeral quantifiers (L-34, Q-001 item 3) --------------------------------

@pytest.mark.parametrize("text", [
    "At most two copies of the Brask Memorandum were printed in Velmora.",
    "No more than three maps of Velmora were exhibited at the Orvik Guild.",
    "At most 12 samples are kept in the vault.",
])
def test_upper_bound_numeral_not_loaded(text):
    r, c = run(text)
    assert c == "n" and r.statement_type.name == "UNIVERSAL_NEGATIVE"


@pytest.mark.parametrize("text,some_text", [
    ("At least four copies of the Brask Memorandum survive from the last century.",
     "Some copies of the Brask Memorandum survive from the last century."),
    ("Twelve specimens of the kākāpō are kept at the Orvik Guild.",
     "Some specimens of the kākāpō are kept at the Orvik Guild."),
    ("12 specimens are kept at the Orvik Guild.", "Some specimens are kept at the Orvik Guild."),
])
def test_lower_bound_numeral_loaded_like_some(text, some_text):
    r, c = run(text)
    assert c == "e" and r.statement_type.name.startswith("PARTICULAR")
    assert str(r.formula) == str(run(some_text)[0].formula)


@pytest.mark.parametrize("text", [
    "Three Musketeers is a novel.",          # a name, not a count
    "1066 marks the start of an era.",       # a year
    "Twelve is a number.",
])
def test_numeral_rule_leaves_names_and_years(text):
    # Must NOT change: still read as a predication about a named subject.
    r, c = run(text)
    assert c == "e" and not r.statement_type.name.startswith(("PARTICULAR", "UNIVERSAL"))


# --- "Nobody" / "No one" (L-22, Q-001 item 2) --------------------------------

@pytest.mark.parametrize("text", [
    "Nobody who completes the course is refused a certificate.",
    "Nobody at the Orvik Guild has catalogued the Brask Memorandum.",
    "Nobody employed by the Orvik Guild has visited Velmora.",
    "No one visited Velmora during the winter.",
    "No-one signed the Brask Memorandum.",
])
def test_nobody_is_universal_not_loaded(text):
    r, c = run(text)
    assert c == "n"
    assert r.statement_type.name == "UNIVERSAL_NEGATIVE"
    assert "Person" not in r.subjects


def test_nobody_in_antecedent_makes_conditional_loaded():
    # R6: n antecedent, e consequent gives e; the class is not looked up.
    r, c = run("If nobody objects, the Orvik Guild will approve the plan.")
    assert c == "e" and r.subjects == ["orvik guild"]


@pytest.mark.parametrize("text", [
    "No one-off grant was made to Velmora.",
    "Nobel laureates visited Velmora.",
])
def test_nobody_rule_needs_the_whole_word(text):
    # Must NOT change: these are not "Nobody/No one" sentences.
    assert run(text)[1] == "e"


def test_nobody_default_allows_strict_checks_names(cond_pipeline):
    text = "Nobody at Hogwarts has catalogued the books."
    assert cond_pipeline.run(text).outcome is VerificationOutcome.NO_CHECK_REQUIRED
    assert cond_pipeline.run(text, strict=True).outcome is VerificationOutcome.NOT_EXISTS


def test_conditional_default_allows_strict_blocks(cond_pipeline):
    text = "If Hogwarts closes its library, the Royal Society will take the books."
    assert cond_pipeline.run(text).outcome is VerificationOutcome.NO_CHECK_REQUIRED
    assert cond_pipeline.run(text, strict=True).outcome is VerificationOutcome.NOT_EXISTS
    rev = "The Royal Society will take the books if Hogwarts closes its library."
    assert cond_pipeline.run(rev).outcome is VerificationOutcome.NO_CHECK_REQUIRED
    assert cond_pipeline.run(rev, strict=True).outcome is VerificationOutcome.NOT_EXISTS


# --- Existence denials: L-30, ellipsis, "either" (Q-001, C007 wrong verdicts) --

@pytest.mark.parametrize("text,subject", [
    ("Velmora exists only in fiction.", "velmora"),
    ("The Brask Engine exists only in legend.", "brask engine"),
    ("Orvik exists only in myth, in a few old ballads.", "orvik"),   # trailing clause
    ("As a rule, Orvik exists only in folklore.", "orvik"),          # short opener
])
def test_exists_only_in_fiction_is_denial(text, subject):
    r, c = run(text)
    assert c == "n" and r.subjects == [subject] and str(r.formula) == f"~E!({subject})"


@pytest.mark.parametrize("text", [
    "Velmora exists only in Wellington.",
    "The Brask Engine exists only in the archive of the Orvik Guild.",
])
def test_exists_only_in_place_is_not_denial(text):
    # Must NOT change: a place, not fictional status, so no denial of existence.
    assert run(text)[1] == "e"


@pytest.mark.parametrize("text,subjects", [
    ("Velmora does not exist, and neither does Orvik.", {"velmora", "orvik"}),
    ("Velmora is not real, and neither is Orvik.", {"velmora", "orvik"}),
    ("Velmora is not real, and Orvik is not real either.", {"velmora", "orvik"}),
    ("Velmora is not real, nor is Orvik.", {"velmora", "orvik"}),
])
def test_coordinated_denials_are_not_loaded(text, subjects):
    r, c = run(text)
    assert c == "n" and set(r.subjects) == subjects
    assert "neither" not in r.subjects and "either" not in str(r.formula).lower()


@pytest.mark.parametrize("text,subjects", [
    ("Velmora is not a village, nor is Orvik.", {"velmora", "orvik"}),
    ("Velmora did not sign the Brask Memorandum, nor did Orvik.", {"velmora", "orvik"}),
    ("Velmora did not sign the Brask Memorandum, and Orvik did not either.", {"velmora", "orvik"}),
    ("Velmora holds a copy of the Brask Memorandum, and so does Orvik.", {"velmora", "orvik"}),
    ("Velmora exists, and so does Orvik.", {"velmora", "orvik"}),
    ("Velmora is not a village, and Orvik is not a village either.", {"velmora", "orvik"}),
])
def test_elliptical_conjunct_takes_the_first_clause(text, subjects):
    # The elided clause is the first clause with the new subject; both
    # subjects are checked (loaded, L-1).
    r, c = run(text)
    assert c == "e" and set(r.subjects) == subjects
    assert len({str(p) for p in [r.formula.left, r.formula.right]}) == 2
    assert type(r.formula.left) is type(r.formula.right)


@pytest.mark.parametrize("text,subjects", [
    ("Velmora is a village, and Orvik is a town.", {"velmora", "orvik"}),
    ("Velmora did not sign the memorandum, and Orvik signed it.", {"velmora", "orvik"}),
])
def test_ordinary_conjunction_unchanged(text, subjects):
    # Must NOT change: no ellipsis, each clause keeps its own subject.
    r, c = run(text)
    assert c == "e" and set(r.subjects) == subjects


def test_coordinated_denial_default_allows(cond_pipeline):
    # Before: the comma left on "Hogwarts is not real," hid the denial, the
    # sentence was e-type, and Hogwarts gave a wrong NOT_EXISTS.
    for text in ("Hogwarts is not real, and neither is Velmora.",
                 "Hogwarts does not exist, and neither does Velmora.",
                 "Hogwarts exists only in fiction."):
        assert cond_pipeline.run(text).outcome is VerificationOutcome.NO_CHECK_REQUIRED
    assert cond_pipeline.run("Hogwarts has a library, and so does the Royal Society.").outcome \
        is VerificationOutcome.NOT_EXISTS


# --- Coordinated predicates (Q-001, V-094; R1, R5) ---------------------------

@pytest.mark.parametrize("text,subject", [
    ("Velmora lies east of Orvik and shares a harbour with it.", "velmora"),
    ("The Orvik Guild printed the Brask Memorandum and sold copies abroad.", "orvik guild"),
    ("Velmora campaigned for a bridge and later appears in the survey.", "velmora"),
    ("Velmora carried the mail and returned with timber.", "velmora"),
    ("Velmora lies east of Orvik and will host the fair.", "velmora"),
    ("Velmora built a mill and took the grain to market.", "velmora"),
])
def test_coordinated_predicate_shares_the_subject(text, subject):
    r, c = run(text)
    assert c == "e" and r.subjects == [subject]
    assert str(r.formula).count(f"({subject})") == 2


@pytest.mark.parametrize("text,subjects", [
    ("Velmora grew quickly and prices rose.", {"velmora", "prices"}),     # own subject
    ("Velmora lies east of Orvik and Orvik lies west of Velmora.", {"velmora", "orvik"}),
    ("Velmora lies east of Orvik and prices have risen.", {"velmora", "prices"}),
])
def test_conjunct_with_its_own_subject_unchanged(text, subjects):
    # Must NOT change: the right conjunct keeps its own subject.
    assert set(run(text)[0].subjects) == subjects


@pytest.mark.parametrize("text,some_text", [
    ("Most visitors to Velmora arrive by ferry.", "Some visitors to Velmora arrive by ferry."),
    ("Many maps of Orvik show the coast.", "Some maps of Orvik show the coast."),
    ("Several archives hold the Brask Memorandum.", "Some archives hold the Brask Memorandum."),
])
def test_most_many_several_read_like_some(text, some_text):
    # L-20: loaded like "Some S are P", through the same rule ("Few" is not,
    # V-122, below).
    r, c = run(text)
    assert c == "e" and r.statement_type.name == "PARTICULAR_AFFIRMATIVE"
    assert str(r.formula) == str(run(some_text)[0].formula)
    assert not ({"Most", "Many", "Several"} & set(r.entity_candidates))


# V-122 (L-20 as revised): "Few S are P" is NOT loaded, with "At most" and
# "Fewer than"; read as ~Ex(MoreThanFew_S(x) & P(x)).
@pytest.mark.parametrize("text,upper", [
    ("Few copies of the Brask Memorandum survive.", "At most five copies of the Brask Memorandum survive."),
    ("Few visitors to Orvik stay overnight.", "At most five visitors to Orvik stay overnight."),
    ("Few of the visitors stay overnight.", "At most five visitors stay overnight."),
])
def test_few_not_loaded_like_at_most(text, upper):
    r, c = run(text)
    assert c == "n" == run(upper)[1]
    assert str(r.formula).startswith("~∃") and "MoreThanFew" in str(r.formula)
    assert "Few" not in r.entity_candidates


@pytest.mark.parametrize("text", [
    "A few visitors stay overnight.",          # "A few" is not "Few"
    "Few Velmora residents arrive by ferry.",  # a name after the quantifier
])
def test_few_rule_leaves_other_shapes(text):
    # Must NOT change: not read by the V-122 rule.
    assert "MoreThanFew" not in str(run(text)[0].formula)


def test_few_in_but_conjunction_keeps_b_loading():
    # C009 P078's form: "Few" is n, but R5 keeps the loaded B ("most pupils").
    assert run("Few teachers at the school ride bicycles, but most pupils walk.")[1] == "e"


@pytest.mark.parametrize("text", [
    "Most Velmora residents arrive by ferry.",      # a name after the quantifier
])
def test_quantifier_rule_leaves_other_shapes(text):
    # Must NOT change: not read as "Q S ..." with S the next word.
    r, _ = run(text)
    assert r.statement_type.name != "PARTICULAR_AFFIRMATIVE"


def test_quantifier_rule_never_takes_of_as_the_class():
    # "Many of the maps ...": the class is never the word "of". Until L-44
    # (V-113) the partitive was left alone; now it is read as "Many maps ...".
    r, _ = run("Many of the maps of Orvik show the coast.")
    assert all(not s.lower().startswith("of") for s in r.subjects)
    assert str(r.formula) == str(run("Many maps of Orvik show the coast.")[0].formula)


@pytest.fixture
def quant_pipeline():
    p = VERAPipeline(seed=False)
    add = p.e_service.add_entity
    for name, kind, status in [
        ("Royal Society", EntityType.ORGANISATION, ExistenceStatus.EXISTS),
        ("CERN", EntityType.ORGANISATION, ExistenceStatus.EXISTS),
        ("Hogwarts", EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS),
    ]:
        add(name, kind, status, "TEST", "https://example.org/" + name.replace(" ", "-"))
    yield p
    p.close()


@pytest.mark.parametrize("text", [
    "Most letters to the Royal Society were answered.",
    "Some maps were deposited with the Royal Society.",
    "At least five scientists at CERN have written to the Royal Society.",
    "It is not the case that every report is held by the Royal Society.",
])
def test_quantified_with_known_names_is_verified(quant_pipeline, text):
    # The class term is not an entity; every name in the sentence is checked.
    r = quant_pipeline.run(text)
    assert r.outcome is VerificationOutcome.VERIFIED


@pytest.mark.parametrize("text,outcome", [
    ("Most letters to Hogwarts were answered.", VerificationOutcome.NOT_EXISTS),
    ("At least five scientists at Zorvak wrote to the Royal Society.", VerificationOutcome.REFUSAL),
    ("Some maps are old.", VerificationOutcome.REFUSAL),   # names nothing: refusal stands
])
def test_quantified_still_blocks_unknown_or_missing_names(quant_pipeline, text, outcome):
    # Must NOT change to an allow: an unknown or fictional name blocks, and a
    # sentence that names nothing is still refused (fail closed, L-12).
    assert quant_pipeline.run(text).outcome is outcome


@pytest.mark.parametrize("text", [
    "Few visitors to CERN stay overnight.",
    "Few visitors to Zorvak stay overnight.",
])
def test_few_needs_no_check_default_like_at_most(quant_pipeline, text):
    # V-122: n, so default mode requires no check, as for "At most n S".
    assert quant_pipeline.run(text).outcome is VerificationOutcome.NO_CHECK_REQUIRED
    upper = text.replace("Few", "At most five")
    assert quant_pipeline.run(upper).outcome is VerificationOutcome.NO_CHECK_REQUIRED


def test_coordinated_predicate_names_on_the_right_are_checked(cond_pipeline):
    # The shared subject exists, but a name in the second predicate does not.
    text = "The Royal Society met in London and visited Hogwarts."
    assert cond_pipeline.run(text).outcome is VerificationOutcome.NOT_EXISTS


# --- Fix run after C008 (Q-001, V-088 and V-094) ----------------------------

# V-088, C008 P101: "never" after a comma clause between subject and verb.
# The comma-clause reduction lost the capitals, so the universal rule read the
# name as a class (n) and nothing was checked.
@pytest.mark.parametrize("text,subject", [
    ("Gandalf, who visits Rivendell in the story, never enters Hogwarts.", "gandalf"),
    ("Gandalf, a wizard of the north, never enters Hogwarts.", "gandalf"),
    ("Gandalf, whom Frodo trusts, would never enter Hogwarts.", "gandalf"),
    ("Marie Curie, who lived in Paris, has never visited Kelmarch.", "marie curie"),
    ("The wizard, who visits Rivendell, never enters Hogwarts.", "wizard"),
])
def test_never_after_comma_clause_is_inner_negation(text, subject):
    r, c = run(text)
    assert c == "e" and r.subjects == [subject]


def test_comma_clause_names_are_candidates():
    # The names of the removed clause are still looked up (L-13: the clause's
    # names are checked too).
    r = FormulaParser().parse("Gandalf, who visits Rivendell in the story, never enters Hogwarts.")
    assert set(r.entity_candidates) == {"Rivendell", "Hogwarts"}


def test_comma_clause_without_never_unchanged():
    # Must NOT change: the reduction of a copular sentence reads as before.
    r, c = run("Aspirin, discovered in 1897, is an analgesic.")
    assert c == "e" and r.subjects == ["aspirin"]


@pytest.fixture
def c008_pipeline():
    p = VERAPipeline(seed=False)
    add = p.e_service.add_entity
    for name, kind, status in [
        ("Gandalf", EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS),
        ("Rivendell", EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS),
        ("Hogwarts", EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS),
        ("Narnia", EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS),
        ("Middle-earth", EntityType.FICTIONAL, ExistenceStatus.NOT_EXISTS),
        ("Royal Society", EntityType.ORGANISATION, ExistenceStatus.EXISTS),
        ("Isaac Newton", EntityType.PERSON, ExistenceStatus.EXISTS),
        ("Marie Curie", EntityType.PERSON, ExistenceStatus.EXISTS),
        ("Wellington", EntityType.PLACE, ExistenceStatus.EXISTS),
        ("Principia Mathematica", EntityType.DOCUMENT, ExistenceStatus.EXISTS),
        ("WHO", EntityType.ORGANISATION, ExistenceStatus.EXISTS),
    ]:
        add(name, kind, status, "TEST", "https://example.org/" + name.replace(" ", "-"))
    yield p
    p.close()


@pytest.mark.parametrize("strict", [False, True])
def test_c008_p101_is_not_allowed(c008_pipeline, strict):
    r = c008_pipeline.run("Gandalf, who visits Rivendell in the story, never enters Hogwarts.", strict=strict)
    assert r.characteristic == "e"
    assert r.outcome is VerificationOutcome.NOT_EXISTS


# V-088 and L-10: "X does not exist <locative>" and listed subjects.
@pytest.mark.parametrize("text,subjects", [
    ("Rivendell, Narnia and Middle-earth do not exist anywhere on the map.",
     {"rivendell", "narnia", "middle-earth"}),
    ("Velmora City does not exist outside the old charts held in Wellington.", {"velmora city"}),
    ("Sorbanthe does not exist in any laboratory record, and nor does Dravitol.",
     {"sorbanthe", "dravitol"}),
    ("Rivendell and Narnia do not exist.", {"rivendell", "narnia"}),
    ("Hogwarts, strictly speaking, does not exist in the real world.", {"hogwarts"}),
])
def test_denial_with_locative_or_list_is_n(text, subjects):
    r, c = run(text)
    assert c == "n" and set(r.subjects) == subjects


def test_denial_locative_names_are_candidates():
    r = FormulaParser().parse("Velmora City does not exist outside the old charts held in Wellington.")
    assert r.entity_candidates == ["Wellington"]


@pytest.mark.parametrize("text", [
    "Aspirin does not exist in 1850.",               # tied to a time: not taken
    "The pharmacy does not exist in Wellington.",    # not a name
])
def test_denial_locative_not_taken(text):
    # Must NOT change: these stay loaded readings.
    assert run(text)[1] == "e"


def test_denial_with_list_pipeline(c008_pipeline):
    r = c008_pipeline.run("Rivendell, Narnia and Middle-earth do not exist anywhere on the map.")
    assert r.outcome is VerificationOutcome.NO_CHECK_REQUIRED


# L-41 (V-109): "Z did not yet exist" is a temporal predicate, loaded, Z checked.
@pytest.mark.parametrize("text,subject", [
    ("The Principia Mathematica did not yet exist in 1890.", "principia mathematica"),
    ("In 1850, the Principia Mathematica did not yet exist.", "principia mathematica"),
    ("Hogwarts did not yet exist.", "hogwarts"),
])
def test_did_not_yet_exist_is_loaded(text, subject):
    r, c = run(text)
    assert c == "e" and r.subjects == [subject]


def test_did_not_exist_without_yet_unchanged():
    # Must NOT change: the plain denial stays L-10.
    assert run("Hogwarts does not exist.")[1] == "n"


def test_not_yet_exist_checks_subject(c008_pipeline):
    assert c008_pipeline.run("Hogwarts did not yet exist in 1890.").outcome is VerificationOutcome.NOT_EXISTS


# L-17 (V-061): "Not all / Not every S ..." is the outer negation of the
# universal, loaded.
@pytest.mark.parametrize("text", [
    "Not all swans are white.",
    "Not every sample of Caffeine in the collection has a label.",
    "Not all reports from Kelmarch were published.",
])
def test_not_all_is_loaded(text):
    r, c = run(text)
    assert c == "e" and r.formula is not None and str(r.formula).startswith("~∀")


def test_every_without_not_unchanged():
    # Must NOT change: "Every S ..." stays a universal, n.
    assert run("Every report from Kelmarch was published.")[1] == "n"


def test_not_all_names_nothing_is_refused(c008_pipeline):
    # L-12: a loaded sentence that names nothing is refused, in both modes.
    for strict in (False, True):
        r = c008_pipeline.run("Not all students who sat the examination passed it.", strict=strict)
        assert r.outcome is VerificationOutcome.REFUSAL


# L-36, L-37, L-38 (V-104 to V-106).
@pytest.mark.parametrize("text,loading", [
    ("Exactly three letters from Isaac Newton survive in the Royal Society.", "e"),   # L-36
    ("Fewer than ten copies of the Velmora Statute were printed.", "n"),              # L-37
    ("Almost all boats in Wellington were painted white.", "e"),                       # L-38
    ("Nearly all specimens of Velquorin are stored at Kelmarch.", "e"),                # L-38
])
def test_numeral_and_almost_all(text, loading):
    assert run(text)[1] == loading


def test_exactly_is_not_a_name():
    r = FormulaParser().parse("Exactly three letters from Isaac Newton survive in the Royal Society.")
    assert "Exactly" not in r.entity_candidates


@pytest.mark.parametrize("strict", [False, True])
def test_exactly_pipeline_verified(c008_pipeline, strict):
    # Strict mode must not look up the opener "Exactly" as a name.
    r = c008_pipeline.run("Exactly three letters from Isaac Newton survive in the Royal Society.", strict=strict)
    assert r.outcome is VerificationOutcome.VERIFIED


# L-44 (V-113, ruled after PART-Q1): "Most of the S", "Eight of the S",
# "Almost all of the S" are read as the plain quantifier; the class term is not
# an entity and L-31 does not apply under a quantifier.
@pytest.mark.parametrize("text,plain", [
    ("Almost all of the boats in Wellington were painted white.",
     "Almost all boats in Wellington were painted white."),
    ("Most of the plates in the Brask Ledger show crops.", "Most plates in the Brask Ledger show crops."),
    ("Eight of the maps in the Brask Ledger are damaged.", "Eight maps in the Brask Ledger are damaged."),
    ("All of the maps that were drawn by hand are stored in cool rooms.",
     "All maps that were drawn by hand are stored in cool rooms."),
    ("At most three of the letters from Corran Vale were archived.",
     "At most three letters from Corran Vale were archived."),
    ("None of the reports from Kelmarch mention Velmora.", "No reports from Kelmarch mention Velmora."),
])
def test_partitive_reads_as_plain_quantifier(text, plain):
    r, c = run(text)
    r2, c2 = run(plain)
    assert c == c2 and str(r.formula) == str(r2.formula) and r.subjects == r2.subjects
    assert any("L-44" in w for w in r.warnings)


def test_partitive_class_term_is_not_a_subject_name():
    r = FormulaParser().parse("Most of the staff at the Brask Bureau use Velquorin.")
    assert "Brask Bureau" in r.entity_candidates and "Velquorin" in r.entity_candidates
    assert all("of the" not in s.lower() for s in r.subjects)


@pytest.mark.parametrize("text", [
    "Two of the three clocks in the hall had stopped before noon.",  # numeral after "the": not ruled
    "One of the maps of Kelmarch is damaged.",                         # "One of the": not ruled
    "The most of the harbour was flooded.",                            # no quantifier opener
])
def test_partitive_unruled_forms_unchanged(text):
    # Must NOT change: these are not L-44 forms and are not rewritten.
    r = FormulaParser().parse(text)
    assert not any("L-44" in w for w in r.warnings)


def test_partitive_pipeline(c008_pipeline):
    for strict in (False, True):
        r = c008_pipeline.run("Most of the plates in the Principia Mathematica show crops.", strict=strict)
        assert r.outcome is VerificationOutcome.VERIFIED
        r = c008_pipeline.run("Many of the documents held by the Royal Society concern Narnia.", strict=strict)
        assert r.outcome is VerificationOutcome.NOT_EXISTS


# L-39 (V-107) "As X notes, A" and L-40 (V-108) "A is said by X to P": reported
# speech as L-5, source and content both checked.
@pytest.mark.parametrize("text,subjects", [
    ("As the Westmere Audit Office notes, Hogwarts is not listed among the registered schools.",
     {"westmere audit office", "hogwarts"}),
    ("Gandalf is said by the Harbourside Records Office to have visited Wellington.",
     {"harbourside records office", "gandalf"}),
    ("Marie Curie is said by the Royal Society to be a chemist.", {"royal society", "marie curie"}),
])
def test_as_notes_and_said_by_are_reported(text, subjects):
    r, c = run(text)
    assert c == "e" and set(r.subjects) == subjects
    assert "Reports" in r.predicates


def test_as_without_reporting_verb_unchanged():
    # Must NOT change: "As X grew, ..." is not reported speech.
    r = FormulaParser().parse("As Wellington grew, the harbour was dredged.")
    assert "Reports" not in r.predicates


def test_trailing_as_confirms_is_reported():
    # Was "not rewritten" while L39-Q1 was open; L-45 (V-116) now rules the
    # trailing form reported speech as L-39 and L-26: source and subject checked.
    r, c = run("Zeus does not exist, as the Millbrook Standards Panel confirms.")
    assert "Reports" in r.predicates and c == "e"
    assert set(r.subjects) == {"millbrook standards panel", "zeus"}


def test_said_by_pipeline(c008_pipeline):
    r = c008_pipeline.run("Gandalf is said by the Royal Society to have visited Wellington.")
    assert r.outcome is VerificationOutcome.NOT_EXISTS


# Strict-mode tokeniser: a corpus acronym matches only the same capitals.
def test_acronym_matches_only_capitals():
    from vera.name_tokeniser import build_lexicon, find_names
    lex = build_lexicon(["WHO", "Blue whale"])
    assert find_names("Not all students who sat the examination passed it.", lex) == []
    assert find_names("The WHO met in Geneva.", lex) == ["WHO", "Geneva"]
    # Must NOT change: a sentence-case corpus name still matches in lower case.
    assert find_names("A blue whale was seen.", lex) == ["blue whale"]


# L-10 (V-088, C009 P164, P240): "X does not exist as a N, a M or a K ..." is
# a denial of existence; the "as" phrase is a list of noun phrases.
@pytest.mark.parametrize("text,name", [
    ("Hogwarts does not exist as a school, a building or a place on any modern survey.", "hogwarts"),
    ("Velmora City does not exist as a municipality or as a district of any country.", "velmora city"),
    ("Corran Vale does not exist as a town.", "corran vale"),
    ("Brask does not exist as a village, as a parish, or as a port in the Orvik Guild's charts.", "brask"),
])
def test_does_not_exist_as_is_denial(text, name):
    r, c = run(text)
    assert c == "n" and r.subjects == [name] and str(r.formula) == f"~E!({name})"


@pytest.mark.parametrize("text", [
    # A second clause after the "as" phrase: not a list of noun phrases.
    "Hogwarts does not exist as a school, a place that is listed by the Royal Society.",
])
def test_does_not_exist_as_rule_does_not_swallow_a_clause(text):
    # The "as" rule itself does not take the comma clause: the trailing clause
    # is removed and said so.
    r, _ = run(text)
    assert any(w.startswith("Trailing clause") for w in r.warnings)


def test_does_not_exist_as_rule_leaves_but_clause_to_r5():
    # The "as" rule does not take ", but B" either: B is the second conjunct
    # of A & B (R5), with its own subject.
    r, c = run("Hogwarts does not exist as a school, but Wellington is a city.")
    assert c == "e" and str(r.formula) == "(~E!(hogwarts) ∧ City(wellington))"


def test_does_not_exist_as_tied_to_a_time_not_a_denial():
    # Tied to a time (compare L-41): not read as ~E!(x).
    assert str(run("Kelmarch does not exist as a parish in 1800.")[0].formula) != "~E!(kelmarch)"


def test_exists_as_unchanged():
    # Must NOT change: the positive "X exists as a N" stays loaded.
    assert run("Canberra exists as a planned capital on the official register.")[1] == "e"


@pytest.mark.parametrize("strict,outcome", [(False, "NO_CHECK_REQUIRED"), (True, "NOT_EXISTS")])
def test_does_not_exist_as_pipeline(c008_pipeline, strict, outcome):
    r = c008_pipeline.run("Hogwarts does not exist as a school, a building or a place on any modern survey.",
                          strict=strict)
    assert r.outcome.name == outcome


# L-43 (V-112): "There is no X in/on Y" with a named X is an existence denial as
# L-19, ~E!(x), n.
@pytest.mark.parametrize("text,name", [
    ("There is no Ankh-Morpork on any map held by the Royal Society.", "ankh-morpork"),
    ("There is no Professor Moriarty in the records of the Westmere Audit Office.", "professor moriarty"),
    ("There is no Corran Vale.", "corran vale"),
    ("There is no Brask anywhere in the Orvik Guild's atlas.", "brask"),
])
def test_there_is_no_named_x_is_denial(text, name):
    r, c = run(text)
    assert c == "n" and r.subjects == [name] and str(r.formula) == f"~E!({name})"


@pytest.mark.parametrize("text", [
    "There is no bridge across the strait.",                       # X is not a name
    "There is no Royal Society report on Kelmarch.",               # a noun follows the name
    "There was no Wellington in the year 1700.",                   # past tense, tied to a time
])
def test_there_is_no_unnamed_or_clause_unchanged(text):
    # Must NOT change: not the L-43 form, so not read by the new rule.
    r, _ = run(text)
    assert not (len(r.subjects) == 1 and str(r.formula) == f"~E!({r.subjects[0]})"
                and r.subjects[0] in ("royal society", "wellington", "bridge"))


def test_there_is_no_rule_does_not_swallow_a_clause():
    # The L-43 rule itself does not take the comma clause: ", but B" is the
    # second conjunct of A & B (R5), with Brask its subject.
    r, c = run("There is no Kelmarch in the atlas, but Brask is listed.")
    assert c == "e" and str(r.formula).startswith("(~E!(kelmarch) ∧ ") and "brask" in r.subjects


def test_there_is_no_called_still_l19():
    # Must NOT change: "There is no P called X" keeps the L-19 rule.
    r, c = run("There is no country called Velmora in the Brask Memorandum.")
    assert c == "n" and r.subjects == ["velmora"]


# L-42 (V-111): "X is not a real N" is an existence denial as L-10, ~E!(x), n,
# whatever the noun.
@pytest.mark.parametrize("text,name", [
    ("Hogwarts is not a real school in any country of the world.", "hogwarts"),
    ("The Halvenmoor Protocol is not a real document.", "halvenmoor protocol"),
    ("Captain Nemo is not a real naval officer.", "captain nemo"),
    ("Brask is not a real port on the Orvik charts.", "brask"),
])
def test_not_a_real_n_is_denial(text, name):
    r, c = run(text)
    assert c == "n" and r.subjects == [name] and str(r.formula) == f"~E!({name})"
    assert any("L-42" in w for w in r.warnings)


@pytest.mark.parametrize("text", [
    "The old bridge is not a real bridge.",          # not a name (L-31 description)
    "Narnia is not a real kingdom in 1900.",         # tied to a time
    "Narnia is not a real town and Hogwarts.",       # connective in the noun
    "Hogwarts is not a school.",                     # no "real": L-1 inner negation
    "Hogwarts was not a real school.",               # past tense: not the ruled form
])
def test_not_a_real_n_other_shapes_unchanged(text):
    # Must NOT change: not the L-42 form, so not read as a denial.
    r, c = run(text)
    assert not any("L-42" in w for w in r.warnings) and c == "e"


def test_not_a_real_n_in_reported_speech_keeps_source(c008_pipeline):
    # L-26 and L-5 keep the source checked: the sentence still blocks on Hogwarts.
    r, c = run("Hogwarts is not a real school, according to the Royal Society.")
    assert c == "e" and "Reports" in r.predicates
    assert c008_pipeline.run("Hogwarts is not a real school, according to the Royal Society.").outcome \
        is VerificationOutcome.NOT_EXISTS


@pytest.mark.parametrize("strict,outcome", [(False, "NO_CHECK_REQUIRED"), (True, "NOT_EXISTS")])
def test_not_a_real_n_pipeline(c008_pipeline, strict, outcome):
    r = c008_pipeline.run("Hogwarts is not a real school in any country of the world.", strict=strict)
    assert r.outcome.name == outcome


@pytest.mark.parametrize("strict,outcome", [(False, "NO_CHECK_REQUIRED"), (True, "NOT_EXISTS")])
def test_there_is_no_named_pipeline(c008_pipeline, strict, outcome):
    r = c008_pipeline.run("There is no Narnia on any map held by the Royal Society.", strict=strict)
    assert r.outcome.name == outcome


# L-45 (V-116): trailing "A, as X confirms / makes clear / reports" is reported
# speech as L-39 and L-26; source and subject both checked.
@pytest.mark.parametrize("text,subjects", [
    ("Narnia is not real, as the Royal Society makes clear.", {"royal society", "narnia"}),
    ("Isaac Newton is a physicist, as the Royal Society reports.", {"royal society", "isaac newton"}),
    ("Marie Curie was a chemist, as the Westmere Audit Office confirmed.",
     {"westmere audit office", "marie curie"}),
])
def test_trailing_as_reported_l45(text, subjects):
    r, c = run(text)
    assert c == "e" and "Reports" in r.predicates and set(r.subjects) == subjects


@pytest.mark.parametrize("text,source", [
    # L-49 (V-172): the source of L-45 may be any phrase, indefinite or quantified.
    ("Narnia is not real, as an old atlas makes clear.", "old atlas"),
    ("Narnia is not real, as every handbook confirms.", "every handbook"),
])
def test_trailing_as_any_source_l49(c008_pipeline, text, source):
    r, c = run(text)
    assert c == "e" and "Reports" in r.predicates and {source, "narnia"} <= set(r.subjects)
    # The subject is checked: the denial is reported, so Narnia blocks.
    assert c008_pipeline.run(text).outcome is VerificationOutcome.NOT_EXISTS


@pytest.mark.parametrize("text", [
    "Narnia is not real, as far as anyone knows.",            # no reporting verb at the end
    "Wellington is a city, as Wellington grew.",              # "grew" is not a reporting verb
    "Wellington is a city, as the Royal Society says it is.",  # verb not at the end
])
def test_trailing_as_other_shapes_unchanged(text):
    # Must NOT change: not the L-45 form, so not rewritten as reported speech.
    r = FormulaParser().parse(text)
    assert "Reports" not in r.predicates


@pytest.mark.parametrize("strict", [False, True])
def test_trailing_as_reported_pipeline(c008_pipeline, strict):
    # C010 P170's form: the denial is reported, so it is loaded through the
    # source and the subject is checked; it no longer passes unchecked.
    r = c008_pipeline.run("Narnia is not real, as the Royal Society makes clear.", strict=strict)
    assert r.outcome is VerificationOutcome.NOT_EXISTS


# L-45 with two or more sources, L-49 with a plural source or a plural verb
# (V-195). In 0.2.0 each of these was allowed in default mode with the denied
# name never looked up.
@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("text", [
    "Narnia does not exist, as Isaac Newton and Marie Curie confirm.",
    "Narnia is not real, as Isaac Newton and Marie Curie report.",
    "Narnia does not exist, as Isaac Newton, Marie Curie and the Royal Society confirm.",
    "Narnia does not exist, as both Isaac Newton and Marie Curie point out.",
    "Narnia does not exist, as Isaac Newton and Marie Curie both confirm.",
    "There is no kingdom called Narnia, as Isaac Newton and the Royal Society make clear.",
    "Narnia does not exist, as most handbooks confirm.",
    "Narnia does not exist, as many handbooks report.",
    "Narnia is not real, as the handbooks make clear.",
    "Narnia does not exist, as handbooks state.",
    "There is no kingdom called Narnia, as most handbooks confirm.",
    "Narnia is not a real kingdom, as the Royal Society confirm.",
    "Narnia exists only in fiction, as scholars in Wellington acknowledge.",
    "Narnia does not exist, as they say.",
])
def test_plural_sources_denied_name_checked(c008_pipeline, text, strict):
    r = c008_pipeline.run(text, strict=strict)
    assert r.characteristic == "e" and r.outcome is VerificationOutcome.NOT_EXISTS
    assert "narnia" in [x.entity_name.lower() for x in r.existence_results]


def test_two_sources_are_two_subjects():
    r, c = run("Zarkonite does not exist, as Isaac Newton and Marie Curie confirm.")
    assert c == "e" and r.subjects == ["isaac newton", "marie curie", "zarkonite"]
    assert str(r.formula) == "(Reports(isaac newton) ∧ (Reports(marie curie) ∧ ~E!(zarkonite)))"


def test_unknown_source_among_two_is_checked(c008_pipeline):
    r = c008_pipeline.run("Wellington is a city, as Isaac Newton and Gandalf confirm.")
    assert r.outcome is VerificationOutcome.NOT_EXISTS


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("text", [
    # Must NOT change: every name exists, and a source that is no name ("most
    # handbooks") is a class term, so it is no reason to refuse.
    "Wellington is a city, as Isaac Newton and Marie Curie confirm.",
    "Wellington is a city, as most handbooks confirm.",
    "Wellington is a city, as the handbooks make clear.",
    "Wellington is a city, as scholars at the Royal Society note.",
])
def test_plural_sources_loaded_main_still_verified(c008_pipeline, text, strict):
    assert c008_pipeline.run(text, strict=strict).outcome is VerificationOutcome.VERIFIED


@pytest.mark.parametrize("text", [
    # Must NOT change: "as" without a source and its verb ("report", "record"
    # and "state" are also nouns), and a quantified clause that names nothing.
    "Narnia does not exist, as stated in the annual report.",
    "Narnia does not exist, as in the annual report.",
    "Narnia does not exist, as a matter of public record.",
    "Narnia does not exist, as a school or as an official record.",
    "Narnia does not exist, as far as the records state.",
    "Narnia does not exist, as in the museum's record.",
    "All whales are mammals, as most handbooks confirm.",
])
def test_as_phrase_that_is_no_report_unchanged(c008_pipeline, text):
    r, c = run(text)
    assert c == "n" and "Reports" not in r.predicates
    assert c008_pipeline.run(text).outcome is VerificationOutcome.NO_CHECK_REQUIRED


def test_two_sources_in_the_past_tense_unchanged(c008_pipeline):
    # Must NOT change: a past verb does not show whether "X and Y" is one name
    # ("the Ministry of Trade and Industry confirmed"), so it stays one source.
    r, _ = run("Narnia does not exist, as Isaac Newton and Marie Curie confirmed.")
    assert r.subjects == ["isaac newton and marie curie", "narnia"]


# L-48 (V-171, V-195, V-196): a denial followed by "but", "although" or
# "though" and a clause about the denied name, by pronoun, possessive pronoun or
# understood subject: ~E!(x) & B(x), e, x checked.
@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("text", [
    "Gandalf does not exist, but he is a famous wizard.",
    "Narnia is not real, but it is a famous kingdom.",
    "Narnia is not a real kingdom, but it has many visitors.",
    "There is no kingdom called Narnia, but it has many visitors.",
    "Narnia does not exist, but its map is large.",
    "Narnia does not exist, but the novel has a map of it.",
    "Gandalf does not exist, although he is a famous wizard.",
    "Gandalf does not exist, though he is a famous wizard.",
    "Gandalf does not exist, even though he is a famous wizard.",
    "Gandalf does not exist although he is a famous wizard.",
    "Gandalf does not exist, though his address is well known to readers.",
    "Narnia does not exist, although the Royal Society uses its map as an illustration.",
    "Narnia exists only in fiction, though it is a famous kingdom.",
    "Narnia and Rivendell do not exist, although they are famous.",
    "Narnia does not exist, though is often mentioned in novels.",
    "Narnia does not exist, though often mentioned in novels.",
    "Narnia does not exist, although famous.",
    "Narnia does not exist, although most readers admire it.",
])
def test_denied_name_taken_up_again_is_checked(c008_pipeline, text, strict):
    r = c008_pipeline.run(text, strict=strict)
    assert r.characteristic == "e" and r.outcome is VerificationOutcome.NOT_EXISTS
    assert r.unchecked_entity_candidates == []


def test_denied_name_taken_up_again_formula():
    r, c = run("Gandalf does not exist, although he is a famous wizard.")
    assert c == "e" and r.subjects == ["gandalf"]
    assert str(r.formula) == "(~E!(gandalf) ∧ HeIsAFamousWizard(gandalf))"


@pytest.mark.parametrize("text", [
    # The pronoun is not looked up as if it were a name: x is, and x exists.
    "Wellington does not exist, but it is a famous city.",
    "Wellington is not real, though its harbour is well known.",
    "Wellington does not exist, although the Royal Society has a map of it.",
])
def test_denied_name_that_exists_is_not_refused(c008_pipeline, text):
    r = c008_pipeline.run(text)
    assert r.characteristic == "e" and r.outcome is VerificationOutcome.VERIFIED


@pytest.mark.parametrize("text", [
    # Must NOT change: no pronoun or understood subject for the denied name.
    "Narnia does not exist, though Wellington has a school.",
    "Narnia does not exist, although the Royal Society is old.",
    "Narnia does not exist, but the novels are popular.",
    "Narnia does not exist, although scholars in Wellington kept their notes.",
    "Narnia does not exist, although it is raining.",
    # Must NOT change: inside an embedded claim (V-171).
    "Narnia does not exist, although many readers believe that it is real.",
    "Narnia does not exist, although many readers believe it is real.",
    "Narnia does not exist, although it is widely believed that Wellington is old.",
    # Must NOT change: a generic, a negated quantifier or a conditional (V-171).
    "Narnia does not exist, although readers admire it.",
    "Narnia does not exist, although no map shows it.",
    "Narnia does not exist, although if it existed it would be famous.",
])
def test_denial_without_back_reference_unchanged(c008_pipeline, text):
    r = c008_pipeline.run(text)
    assert r.characteristic == "n" and r.outcome is VerificationOutcome.NO_CHECK_REQUIRED


@pytest.mark.parametrize("text", [
    # Sentential negation has wide scope over the whole text (as for "A; B" and
    # L-35), so the negation of an e-type sentence is n (R2). Strict mode blocks.
    "It is not the case that Narnia does not exist, although it is famous.",
    "It is not the case that Narnia does not exist, as most handbooks confirm.",
])
def test_plural_as_and_back_reference_under_negation(c008_pipeline, text):
    r, c = run(text)
    assert c == "n" and str(r.formula).startswith("~(")
    assert run(text.replace("It is not the case that ", ""))[1] == "e"
    assert c008_pipeline.run(text, strict=True).outcome is VerificationOutcome.NOT_EXISTS


@pytest.mark.parametrize("text", [
    # Must NOT change: inside a conditional the earlier reading is kept.
    "If Narnia does not exist, although it is famous, Wellington is a city.",
    "If Narnia does not exist but it is famous, then Wellington is a city.",
])
def test_back_reference_not_applied_inside_a_conditional(text):
    r, _ = run(text)
    assert not any("(L-48)" in w for w in r.warnings)


# V-116, V-088: names in a clause removed to reach an n-type main clause are
# still looked up ("Hogwarts does not exist, but Gandalf is a wizard" was
# NO_CHECK_REQUIRED with Gandalf unchecked).
@pytest.mark.parametrize("text,names", [
    # Was "... has a map of it."; "it" is Narnia, so that sentence is now e (L-48,
    # V-196) and is tested below. This one has no pronoun for the denied name.
    ("Narnia is not real, although the Royal Society has a map of Wellington.", ["Royal Society", "Wellington"]),
    ("Hogwarts does not exist, though Wellington has a school.", ["Wellington"]),
])
def test_removed_clause_names_recorded(text, names):
    r, c = run(text)
    assert c == "n" and r.removed_clause_names == names


@pytest.mark.parametrize("text,loading,outcome", [
    # V-196: "it" stands for Narnia, so this is ~E!(x) & B(x), e, Narnia checked.
    ("Narnia is not real, although the Royal Society has a map of it.", "e", "NOT_EXISTS"),
    ("Narnia is not real, although the Royal Society has a map of Wellington.", "n", "NO_CHECK_REQUIRED"),
])
def test_removed_clause_names_checked_default(c008_pipeline, text, loading, outcome):
    r = c008_pipeline.run(text)
    assert r.characteristic == loading and r.outcome.name == outcome
    assert r.unchecked_entity_candidates == []


# R5: "A, but B" is the conjunction A & B, loaded if either conjunct is. It was
# cut off as a trailing clause (C011 P250, C009 P078), so B's loading was lost.
# The outcomes of the two sentences the item-2 tests used do not change.
@pytest.mark.parametrize("text,outcome", [
    ("Hogwarts does not exist, but Gandalf is a wizard.", "NOT_EXISTS"),
    ("Hogwarts does not exist, but Ostermark Harbour is a port.", "REFUSAL"),
])
def test_but_conjunction_outcomes_unchanged(c008_pipeline, text, outcome):
    r = c008_pipeline.run(text)
    assert r.characteristic == "e" and r.outcome.name == outcome
    assert r.unchecked_entity_candidates == []


@pytest.mark.parametrize("text,formula", [
    ("Hogwarts does not exist, but Gandalf is a wizard.", "(~E!(hogwarts) ∧ Wizard(gandalf))"),
    ("Some teachers ride bicycles, but most pupils walk.",
     "(∃x1((Teachers(x1) ∧ RideBicycles(x1))) ∧ ∃x1((Pupils(x1) ∧ Walk(x1))))"),
    ("Isaac Newton is a physicist, but Marie Curie is a chemist.",
     "(Physicist(isaac newton) ∧ Chemist(marie curie))"),
])
def test_but_is_conjunction_r5(text, formula):
    r, c = run(text)
    assert c == "e" and str(r.formula) == formula
    assert any("R5" in w for w in r.warnings)


@pytest.mark.parametrize("text", [
    # B's subject points back into A; the engine does not resolve anaphora, so
    # B is left to the old route (C001 P061, C007 P133, C011 P164 forms).
    "Isaac Newton is a physicist, but he is also remembered in Wellington.",
    "Isaac Newton is older than Marie Curie, but both are younger than Wellington.",
    "Isaac Newton is a physicist, but the citation is brief.",
])
def test_but_anaphoric_second_clause_left_to_old_route(text):
    r, _ = run(text)
    assert not any("'A, but B'" in w for w in r.warnings)
    assert any(w.startswith("Trailing clause") for w in r.warnings)


def test_but_named_the_subject_is_not_anaphoric():
    # A listed name with "the" (L-46) is a name, so the rule applies.
    r, _ = run("Hogwarts does not exist, but the Royal Society is old.")
    assert any("'A, but B'" in w for w in r.warnings) and "royal society" in r.subjects


@pytest.mark.parametrize("strict", [False, True])
def test_denied_name_with_pronoun_back_stays_checked(c008_pipeline, strict):
    # L-48 (V-171): a pronoun for the denied name loads it (R1 as written).
    r = c008_pipeline.run("Hogwarts does not exist, but the Royal Society discussed it at length.",
                          strict=strict)
    assert r.outcome is VerificationOutcome.NOT_EXISTS


@pytest.mark.parametrize("strict", [False, True])
def test_but_two_quantified_conjuncts_not_looked_up(c008_pipeline, strict):
    # Class terms are not entities: two quantified n conjuncts need no lookup
    # in either mode (C007 P239's form refused in strict mode otherwise).
    r = c008_pipeline.run("Every house on the street has a garden, but no house has a pond.", strict=strict)
    assert r.characteristic == "n" and r.outcome is VerificationOutcome.NO_CHECK_REQUIRED


def test_but_two_unloaded_conjuncts_stay_n():
    # R5: neither conjunct loaded, so the conjunction is n.
    assert run("No dragons breathe fire, but no unicorns fly.")[1] == "n"


def test_but_under_sentential_negation_keeps_wide_scope():
    # Sentential negation keeps scope over the whole text (as for "A; B"):
    # ~(A & B), n by R2, not (~A) & B.
    r, c = run("It is not the case that Gandalf is a wizard, but Narnia is far away.")
    assert str(r.formula).startswith("~(") and c == "n"


@pytest.mark.parametrize("text", [
    # Must NOT change: no "but", so the trailing clause route is unchanged.
    "Hogwarts does not exist, despite the popularity of the novels.",
    # Was "... has a map of it.", e since V-196 (L-48).
    "Narnia is not real, although the Royal Society has a map of Wellington.",
])
def test_but_rule_not_applied_without_but(text):
    r, c = run(text)
    assert c == "n" and not any("'A, but B'" in w for w in r.warnings)


@pytest.mark.parametrize("strict,outcome", [(False, "VERIFIED"), (True, "NOT_EXISTS")])
def test_denied_name_in_conjunction_not_looked_up_default(c008_pipeline, strict, outcome):
    # R1: ~E!(x) does not load x. A true denial joined to a loaded clause about
    # an existing entity was NOT_EXISTS (a wrong verdict) because the denied name
    # was looked up. Strict mode keeps every lookup (gate reading, L-11).
    for text in ("Hogwarts does not exist, but Isaac Newton is a physicist.",
                 "Hogwarts is not real, and Isaac Newton is a physicist."):
        assert c008_pipeline.run(text, strict=strict).outcome.name == outcome


@pytest.mark.parametrize("text", [
    # Must NOT change: reported speech keeps its subject checked (L-26, L-45).
    "Hogwarts is not real, according to the Royal Society.",
    "Narnia is not real, as the Royal Society makes clear.",
])
def test_denied_name_reported_still_checked(c008_pipeline, text):
    assert c008_pipeline.run(text).outcome is VerificationOutcome.NOT_EXISTS


@pytest.mark.parametrize("text", [
    # Conditional opener: the comma ends the antecedent; the consequent of an
    # n-type conditional presupposes nothing (R6).
    "Whenever Gandalf visits Wellington, the Ostermark Bureau sends an observer.",
    # Restrictor of an L-22 universal: antecedent of an n-type quantified conditional.
    "Nobody who works at the Ostermark Bureau has met Gandalf.",
    # Removed clause naming nothing.
    "Hogwarts does not exist, despite the popularity of the novels.",
])
def test_removed_clause_names_must_not_change(c008_pipeline, text):
    r, _ = run(text)
    assert r.removed_clause_names == []
    assert c008_pipeline.run(text).outcome is VerificationOutcome.NO_CHECK_REQUIRED


def test_removed_clause_e_type_unchanged(c008_pipeline):
    # Must NOT change: an e-type main clause already looks up every name.
    r = c008_pipeline.run("Isaac Newton is a physicist, but Gandalf is a wizard.")
    assert r.characteristic == "e" and r.outcome is VerificationOutcome.NOT_EXISTS


# V-088 (queue run probe, 24 Dec): L-19 "no such P as X" needs "such"; a bare
# "as" after "no N" is a conjunction, not the name marker. "There was no doubt
# as Hogwarts grew that ..." was ~E!(hogwarts), n, NO_CHECK_REQUIRED.
@pytest.mark.parametrize("text", [
    "There was no doubt as Hogwarts grew that the school was old.",
    "There was no question as Gandalf left that Narnia was far away.",
])
def test_bare_as_is_not_an_existence_denial(c008_pipeline, text):
    r, c = run(text)
    assert not (c == "n" and r.subjects and str(r.formula).startswith("~E!"))
    assert c008_pipeline.run(text).outcome is not VerificationOutcome.NO_CHECK_REQUIRED


@pytest.mark.parametrize("text,subject", [
    # Must NOT change: the ruled L-19 forms.
    ("There is no such school as Hogwarts.", "hogwarts"),
    ("There was no such place as Narnia.", "narnia"),
    ("There is no wizard called Gandalf in the Domesday Book.", "gandalf"),
    ("There is no realm named Rivendell.", "rivendell"),
])
def test_l19_forms_unchanged(text, subject):
    r, c = run(text)
    assert c == "n" and r.subjects == [subject]


# V-088 (queue run, Q-013 probe, 24 Dec): "A; B" is a conjunction (R5), so a
# semicolon ends a conditional's consequent and B is loaded on its own.
@pytest.mark.parametrize("text", [
    "If Hogwarts exists, it is a school; Ostermark Industries is a company.",
    "If Hogwarts exists, it is a school; Gandalf is a wizard.",
    "Narnia does not exist; Ostermark Harbour is a port.",
])
def test_semicolon_ends_the_clause(c008_pipeline, text):
    # The conjunction is loaded and every subject is looked up (the engine's
    # conjunction rule), so the text is blocked whichever name fails first.
    r = c008_pipeline.run(text)
    assert r.characteristic == "e"
    assert r.outcome in (VerificationOutcome.REFUSAL, VerificationOutcome.NOT_EXISTS)
    assert "Ostermark Industries" not in r.unchecked_entity_candidates


@pytest.mark.parametrize("text,outcome", [
    # Must NOT change: the conditional alone stays n (R6), and two loaded
    # clauses with existing names stay VERIFIED.
    ("If Hogwarts exists, it is a school.", "NO_CHECK_REQUIRED"),
    ("Isaac Newton was a physicist; Marie Curie was a chemist.", "VERIFIED"),
])
def test_semicolon_must_not_change(c008_pipeline, text, outcome):
    assert c008_pipeline.run(text).outcome.name == outcome


# V-088 (queue run, Q-013 probe, 24 Dec): one run() call reads one sentence.
# Text with several sentences took the first sentence's loading, so "If
# Hogwarts exists, it is a school. Zarkon Industries is a company." was
# NO_CHECK_REQUIRED with the second name unchecked. Now refused, both modes.
@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("text", [
    "If Hogwarts exists, it is a school. Ostermark Industries is a company.",
    "Isaac Newton was a physicist. Marie Curie was a chemist.",
    "Is Narnia real? Gandalf says so.",
    "Hogwarts does not exist! Gandalf is a wizard.",
])
def test_several_sentences_refused(c008_pipeline, text, strict):
    r = c008_pipeline.run(text, strict=strict)
    assert r.outcome is VerificationOutcome.REFUSAL and r.error_code == "VERA-008"


@pytest.mark.parametrize("text,n", [
    # Must NOT change: one sentence, with titles, initials, abbreviations,
    # decimals and a final full stop.
    ("Isaac Newton was a physicist.", 1),
    ("Dr. Watson met Isaac Newton.", 1),
    ("A. Einstein was a physicist.", 1),
    ("The U.S. Senate met in Wellington.", 1),
    ("Aspirin lowers fever by 4.2 per cent.", 1),
    ("Isaac Newton wrote Principia Mathematica, e.g. in Latin.", 1),
    ("", 0),
    ("Isaac Newton was a physicist. Marie Curie was a chemist.", 2),
])
def test_count_sentences(text, n):
    from vera.vera_pipeline import count_sentences
    assert count_sentences(text) == n


def test_one_sentence_not_refused_for_length(c008_pipeline):
    # Must NOT change: an abbreviation inside one sentence is not a boundary.
    r = c008_pipeline.run("Isaac Newton, i.e. the physicist, was born in Wellington.")
    assert r.error_code != "VERA-008"


# V-088, C011 P157's form: L-45 and L-39 with a perfect auxiliary ("as X has
# made clear", "As X has noted"). Reported speech, loaded through the source,
# both source and subject checked.
@pytest.mark.parametrize("text,subjects", [
    ("Narnia is not real, as the Royal Society has made clear.", {"royal society", "narnia"}),
    ("Hogwarts does not exist, as Isaac Newton had noted.", {"isaac newton", "hogwarts"}),
    ("As Marie Curie has pointed out, Wellington is a city.", {"marie curie", "wellington"}),
])
def test_perfect_reporting_verb_is_reported_speech(text, subjects):
    r, c = run(text)
    assert c == "e" and subjects <= set(r.subjects)


@pytest.mark.parametrize("strict", [False, True])
def test_perfect_reporting_verb_pipeline(c008_pipeline, strict):
    r = c008_pipeline.run("Narnia is not real, as the Royal Society has made clear.", strict=strict)
    assert r.outcome is VerificationOutcome.NOT_EXISTS


@pytest.mark.parametrize("text", [
    # Must NOT change: "as" + a clause that is not a report stays outside L-45.
    "Narnia is not real, as Wellington has grown.",
    "Hogwarts does not exist, as the novels have shown nothing.",
])
def test_perfect_non_report_unchanged(text):
    r, c = run(text)
    assert c == "n"


# L-19 with a name written with "the" (L-46): "no such P as the X" (C011 P085).
def test_l19_with_the_before_name():
    r, c = run("There is no such organisation as the Ostermark Foundation in the register.")
    assert c == "n" and r.subjects == ["ostermark foundation"]


def test_l19_with_the_before_common_noun_unchanged():
    # Must NOT change: "the foundation" is no name, so the L-19 rule does not apply.
    r, c = run("There is no such organisation as the foundation.")
    assert not (c == "n" and str(r.formula).startswith("~E!"))


# L-24 (V-074): "Unlike X, Y is not P": P(x) & ¬P(y), loaded, both checked.
@pytest.mark.parametrize("text,subjects", [
    ("Unlike Wellington, Hogwarts is not a city.", ["wellington", "hogwarts"]),
    ("Unlike Isaac Newton, Gandalf is not a physicist.", ["isaac newton", "gandalf"]),
    ("Unlike the Royal Society, Narnia is not covered by the register.", ["royal society", "narnia"]),
])
def test_unlike_both_checked(text, subjects):
    r, c = run(text)
    assert c == "e" and r.subjects == subjects
    assert r.entity_candidates == []


@pytest.mark.parametrize("strict", [False, True])
def test_unlike_pipeline(c008_pipeline, strict):
    assert c008_pipeline.run("Unlike Wellington, Hogwarts is not a city.",
                             strict=strict).outcome is VerificationOutcome.NOT_EXISTS
    assert c008_pipeline.run("Unlike Hogwarts, Wellington is not a school.",
                             strict=strict).outcome is VerificationOutcome.NOT_EXISTS
    assert c008_pipeline.run("Unlike Isaac Newton, Marie Curie is not a physicist.",
                             strict=strict).outcome is VerificationOutcome.VERIFIED


def test_unlike_other_shapes_not_the_ruled_form():
    # Must NOT change: a positive main clause or a common-noun X is not L-24;
    # the rule leaves it, and the names in it are still looked up.
    r, _ = run("Unlike Wellington, Hogwarts is a school.")
    assert not str(r.formula).startswith("(IsASchool(wellington)")
    r, _ = run("Unlike most cities, Wellington is not small.")
    assert "most cities" not in r.subjects


# L-16 as revised (V-121): "Only X is P": P(x) & Ay(P(y) > y = x), loaded, X checked.
@pytest.mark.parametrize("text,subject", [
    ("Only Isaac Newton wrote Principia Mathematica.", "isaac newton"),
    ("Only Hogwarts teaches magic.", "hogwarts"),
    ("Only the Royal Society keeps minutes.", "royal society"),
    ("Only Wellington is a capital.", "wellington"),
])
def test_only_x_is_p(text, subject):
    r, c = run(text)
    assert c == "e" and r.subjects == [subject]
    assert "∀" in str(r.formula)
    assert not any(cand.lower().startswith("only") for cand in r.entity_candidates)


@pytest.mark.parametrize("strict", [False, True])
def test_only_pipeline(c008_pipeline, strict):
    assert c008_pipeline.run("Only Hogwarts teaches magic.", strict=strict).outcome is VerificationOutcome.NOT_EXISTS
    assert c008_pipeline.run("Only Wellington is a capital.", strict=strict).outcome is VerificationOutcome.VERIFIED


@pytest.mark.parametrize("text", [
    # Must NOT change: "Only" with a bare plural or a denial of existence is
    # not the ruled shape and is not rewritten.
    "Only birds fly.",
    "Only Hogwarts does not exist.",
])
def test_only_other_shapes_unchanged(text):
    r, _ = run(text)
    assert "Identical" not in str(r.formula)
