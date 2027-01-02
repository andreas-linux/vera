# V.E.R.A. Requirements Catalogue

Version 2.2 | 31 December 2026 | Engine: the 0.2.0 release (commit 42cbde2) | Status: signed by the
maintainer on 2 January 2027. Section 17 and the evidence of NFR-009 were changed on 3 January 2027 and are
not yet signed.

This catalogue lists what V.E.R.A. was asked to do and where each request stands in 0.2.0. It
starts from the January 2026 business requirements catalogue (version 1.0, kept for the record in
[archive/](archive/README.md)), keeps its identifiers so that older documents can still be traced,
and adds the requirements the code meets that the January catalogue never wrote down. The January
texts are shortened here; the wording that matters for each status is kept.

Every status below was checked at the 0.2.0 release by running the engine, by a named test or, where
neither applies, by reading the code or the document named. "Built" means the behaviour is present and exercised; it does not mean
it has been measured correct on unseen text. Measured results are in [EVALUATION.md](EVALUATION.md)
and nowhere else. The architecture is described in [ARCHITECTURE_DEFINITION.md](ARCHITECTURE_DEFINITION.md),
the sentence conventions in [SENTENCE_CONVENTIONS.md](SENTENCE_CONVENTIONS.md).

## Status and scope key

| Status | Meaning |
|---|---|
| built | present and exercised by a named test or a run |
| partly | some of the requirement is present; the cell says which part |
| absent | not present |
| contradicted | the engine does something the requirement rules out |
| superseded | the requirement was replaced by a later decision; the cell says by what |
| not assessed | no test or run either way; the cell says why |

| Scope | Meaning |
|---|---|
| 0.2.0 | part of what 0.2.0 offers |
| later | intended after 0.2.0; not a promise |
| open | whether and how it will be built is not yet decided |
| not planned | no intention to build it at present |
| n/a | not a requirement on the software |

0.2.0 is an existence gate: it decides whether a sentence may be asserted given what an evidence
corpus says exists. Identity reasoning (the D-Service), consequence types, language model
integration and any hosted service are outside it.

Tests named below are in `tests/`; "run" means the behaviour was observed by running the command
line or the Python interface on the demonstration corpus.

## 1. Core logic (Wessel 1992)

| ID | Requirement (shortened) | Status | Scope | Evidence |
|---|---|---|---|---|
| NTP-001 | R1: elementary predications are existentially loaded (e) | built | 0.2.0 | `test_krampitz.py::TestR1ElementaryPredicates` |
| NTP-002, NTP-003 | R2, R3: outer negation turns e into n and n into e | built | 0.2.0 | `test_negation_of_e_is_n`, `test_double_negation` |
| NTP-004 | R4: a disjunction is e only if both parts are e | built | 0.2.0 | `test_both_e_gives_e`, `test_one_n_gives_n` |
| NTP-005 | R5: a conjunction is e if either part is e | built | 0.2.0 | `test_either_e_gives_e`, `test_both_n_gives_n` |
| NTP-006 | R6: a conditional is e only if the antecedent is n and the consequent e | built | 0.2.0 | `test_n_implies_e_gives_e`, `test_e_implies_e_gives_n` |
| NTP-007 | R7: a biconditional is n when both sides have the same characteristic | built | 0.2.0 | `test_same_char_gives_n`, `test_different_char_gives_e` |
| NTP-008 | R8: a quantified formula takes the characteristic of its body | built | 0.2.0 | `test_universal_preserves_char`, `test_existential_preserves_char` |
| NTP-009 | R9: a definition must be built so that its biconditional is n | built | 0.2.0 | `test_valid_definition`, `test_invalid_definition` |
| NTP-010 | MT1: every formula has exactly one characteristic | built | 0.2.0 | every analysis returns one of two values, e or n (run) |
| NTP-011 | MT2: tautologies are n | partly | 0.2.0 | holds on the four tautologies tried (run); not proven in general and no test asserts it |
| NTP-012 | MT3: contradictions are e | partly | 0.2.0 | holds on the two contradictions tried (run); no test asserts it |
| NTP-013 | outer negation (~) and inner negation (¬) are kept apart | built | 0.2.0 | inner negation is e, outer negation n (run); `test_negation_and_connectives.py::test_inner_negation_is_marked_in_the_rule_chain` |
| NTP-014 | the ?A notation (neither A nor ¬A) | absent | not planned | the engine decides loading, not truth values |
| NTP-015 | contraries A and ¬A cannot both be true but can both be false | absent | not planned | as NTP-014: no truth evaluation |

## 2. Indiscernibility relations (D1 to D4)

All of section 2 belongs to the D-Service. Identity is not part of the 0.2.0 decision; what the
D-Service should cover is still open.

| ID | Requirement (shortened) | Status | Scope | Evidence |
|---|---|---|---|---|
| IND-001, IND-002 | D1 weak distinguishability and its properties | absent | open | no relation is computed from properties |
| IND-003 | D2 weak indiscernibility | partly | open | only as a relation stored in the corpus; `test_corpus.py::test_stored_identity_relation_wins_over_inference` |
| IND-004 | D3 strong distinguishability | partly | open | "different" is inferred from two distinct existing records, not from a distinguishing property (run: Socrates and Aristotle) |
| IND-005 | D3 needs both things to exist | built | open | the inferred "different" requires both records to exist; a pair with one non-existent name gives "unknown" (run) |
| IND-006 | D3 properties (irreflexive, symmetric, not transitive) | absent | open | |
| IND-007 | D4 strong indiscernibility | partly | open | only as a stored relation |
| IND-008, IND-009 | identity relative to a context; no global Leibniz equality | absent | open | `resolve_identity` takes no context |
| IND-010 | T22: P(x) implies x = x | absent | open | |

## 3. Identity and existence

| ID | Requirement (shortened) | Status | Scope | Evidence |
|---|---|---|---|---|
| IDE-001 | A6: indiscernibility of identicals | absent | open | |
| IDE-002 | x = x is existentially loaded, not a logical truth | contradicted | open | `vera identity` gives "same" for a name with itself even when the corpus records it as not existing (run: Sherlock Holmes with Sherlock Holmes, "both exist: False") |
| IDE-003 | identity is never derived from Leibniz's definition | built | open | identity comes only from corpus records, never from shared properties (code of `resolve_identity`) |
| IDE-004 | identity statements are extra-logical | built | open | as IDE-003 |
| IDE-005 | E(x) if and only if x = x | contradicted | open | as IDE-002 |
| IDE-006 | the classical case | absent | open | |

The identity command and the identity tool of the MCP server are diagnostic: they do not affect
any verdict. IDE-002 and IDE-005 are recorded here so that the D-Service starts from them.

## 4. Evidence corpus (E! corpus)

| ID | Requirement (shortened) | Status | Scope | Evidence |
|---|---|---|---|---|
| EXS-001 | the corpus holds only claims with evidence | built | 0.2.0 | a source must have a URL or a title; `test_corpus.py::test_resolvable_source_needs_a_url`, `test_named_source_needs_a_title`, `test_database_refuses_resolvable_row_without_url` |
| EXS-002 | Wikipedia and Wikidata as the first source | superseded | later | the corpus is built by hand, by citation import and by table import as candidates; a measured trial of a larger import comes before anything is built in |
| EXS-003 | each entry has an identifier, status, provenance, date and confidence | built | 0.2.0 | fields of `check_existence` (run) |
| EXS-004 | a lookup answers EXISTS, NOT_EXISTS or UNKNOWN | built | 0.2.0 | `test_corpus.py::test_existence` |
| EXS-005 | nothing is granted existence without evidence in the corpus | built | 0.2.0 | an unknown name is UNKNOWN and blocks (run: Zarkonite) |
| EXS-006 | provenance with source URL, date, method and reliability | built | 0.2.0 | provenance fields of `check_existence` (run) |
| EXS-007 | properties for entities that exist, with attribution | built | 0.2.0 | `test_corpus.py::test_property_retrieval` |
| EXS-008 | separate calls for existence, properties and provenance | partly | 0.2.0 | one call, `check_existence`, returns all three (run) |
| EXS-009 | controlled updates with an audit trail | partly | 0.2.0 | every lookup is written to the audit log (run); additions to the corpus are not |
| EXS-010 | extensible to domain corpora | partly | 0.2.0 | any number of corpus files (`--db`); no domain packs are supplied |

## 5. Verification layer

| ID | Requirement (shortened) | Status | Scope | Evidence |
|---|---|---|---|---|
| VER-001, VER-002 | load analysis by R1 to R9 before anything else | built | 0.2.0 | the rule chain is the second step of every audit trail (run) |
| VER-003 | existence check against the corpus | built | 0.2.0 | `test_multi_entity.py::test_all_entities_evidenced_is_verified` |
| VER-004 | extract the subjects and check them before allowing a predication | partly | 0.2.0 | every name the parser finds is looked up, including names in a removed comma clause (`test_second_entity_unknown_blocks`, `test_entity_in_a_subordinate_clause_is_checked`); a name the parser does not recognise is not looked up; three shapes that deny a name and then presuppose it are allowed in the default mode without looking it up ([Known wrong allows](SENTENCE_CONVENTIONS.md#known-wrong-allows)); a guessed subject is marked (`subject_guessed`, tested in `test_prose_constructions.py`) |
| VER-005, VER-006 | a third layer for identity (D1 to D4) | absent | open | the pipeline holds a placeholder D-Service that it never calls |
| VER-007 | input, load analysis, existence check, identity, output | partly | 0.2.0 | every step except identity |
| VER-008 | each step leaves an audit record citing its rule | built | 0.2.0 | audit steps cite the rule chain, the lookup and the decision rule (run, `--audit`) |
| VER-009 | flag n-type statements treated as facts | partly | 0.2.0 | every result states its characteristic; strict mode also looks up the names in n-type sentences (`test_strict_mode_checks_n_type`); there is no separate flag |
| VER-010 | failures name the rule, the expected behaviour, the input and a correction | partly | 0.2.0 | the input, the reason and the rule are given; no suggested correction |

## 6. Fail-safe refusal

| ID | Requirement (shortened) | Status | Scope | Evidence |
|---|---|---|---|---|
| REF-001 | refuse a conclusion that infers existence from predication alone | absent | later | "Since all unicorns have horns, unicorns must exist." is refused, but because its guessed subject is not in the corpus, not by this rule (run) |
| REF-002 | refuse claims about things not verified in the corpus | built | 0.2.0 | `test_cli.py::test_check_exit_codes` ("Zarkonite is a rare mineral.", blocked) |
| REF-003 | no properties for things that do not exist | partly | 0.2.0 | "What is the mass of the Tooth Fairy?" is refused (run); "Sherlock Holmes is a detective." gives NOT_EXISTS (`test_check_exit_codes`); but the default mode allows "Sherlock Holmes does not exist, but he is a famous detective." (run; strict mode gives NOT_EXISTS) |
| REF-004 | a refusal cites the rule that was violated | partly | 0.2.0 | the message gives a refusal code and names the unverified names; the rule chain is in the audit trail, not in the message (run) |
| REF-005 | no definite descriptions for things not verified | built | 0.2.0 | a sentence whose subject is a description is refused, either as a description (VERA-006) or because the description is not in the corpus (run: "The mass of the Tooth Fairy is small.", "The King of France is bald."); a corpus entry under the description's own words lets it through (run); V.E.R.A. generates no text |
| REF-006 | offer a compliant rewording when refusing | absent | not planned | |
| REF-007 | no strong identity without evidence for both names | contradicted | open | as IDE-002 |
| REF-008 | log every refusal with its context | partly | 0.2.0 | the lookups of a refused check are logged with status, time and run identifier (run); the sentence and the verdict are not stored |

## 7. Language model integration

| ID | Requirement (shortened) | Status | Scope | Evidence |
|---|---|---|---|---|
| LLM-001 to LLM-003, LLM-006 to LLM-008, LLM-010 | middleware that intercepts model output; Claude API as first target; model-agnostic; pause and verify; flag hallucinations; rules in the system prompt | absent | not planned | there is no model in or around the engine. The MCP server lets a model consult V.E.R.A. on its own initiative; that is not interception |
| LLM-004 | read natural language into formulas | built | 0.2.0 | a table of sentence patterns, no model; the patterns follow [SENTENCE_CONVENTIONS.md](SENTENCE_CONVENTIONS.md), with the exceptions marked there |
| LLM-005 | explain results in natural language | built | 0.2.0 | every result has a summary (run) |
| LLM-009 | keep model abilities for tasks that need no existence check | n/a | n/a | no model integration |

## 8. Reasoning transparency

| ID | Requirement (shortened) | Status | Scope | Evidence |
|---|---|---|---|---|
| TRA-001 | step-by-step reasoning | built | 0.2.0 | `--audit` (run); `test_cli.py::test_check_json_audit` |
| TRA-002 | each step cites the rule applied | built | 0.2.0 | for example "R1 -> R1 -> R6 -> R8" for "All swans are white." (run) |
| TRA-003 | the formula on request | built | 0.2.0 | the audit trail shows it, for example `Analgesic(aspirin)` (run) |
| TRA-004 | audit trail with time, input, formulas, rules, lookups and output | partly | 0.2.0 | all are in the result; only the lookups are stored in the corpus |
| TRA-005 | "explain this reasoning" for any output | partly | 0.2.0 | the explanation is available at check time with `--audit`; there is no later query by run identifier |
| TRA-006 | export in a structured format | partly | 0.2.0 | JSON (`--json`); no XML |
| TRA-007, TRA-008 | strict and lax consequence marked in the output | absent | open | depends on sources beyond Wessel 1992 |

## 9. Consequence types

| ID | Requirement (shortened) | Status | Scope | Evidence |
|---|---|---|---|---|
| CON-001 to CON-006 | strict, lax and material consequence; the hexadecagon | absent | open | waits for Wessel's 1989 and 1996 work; no code |

## 10. User interface

| ID | Requirement (shortened) | Status | Scope | Evidence |
|---|---|---|---|---|
| UI-001 | a command line for the first release | built | 0.2.0 | `vera`, `test_cli.py` |
| UI-002 | natural language input | built | 0.2.0 | `vera check "..."` |
| UI-003 | answer, reasoning, confidence and sources | partly | 0.2.0 | a verdict rather than an answer, with rule chain, evidence basis, sources and the confidence of each lookup (`--json`) |
| UI-004 | a verbose mode with the formula processing | built | 0.2.0 | `--audit` |
| UI-005 | clear error messages that name the failure | partly | 0.2.0 | refusals name the names that could not be verified; the message for n-type sentences calls them "logically valid", which says more than "not existentially loaded" |
| UI-006 | batch processing | absent | later | everything after `check` is read as one statement; if it holds more than one sentence it is refused with VERA-008 (run) |
| UI-007 | research team only, no public interface | superseded | n/a | the repository is public |

## 11. Non-functional

| ID | Requirement (shortened) | Status | Scope | Evidence |
|---|---|---|---|---|
| NFR-001, NFR-002 | response and lookup times | partly | 0.2.0 | met on the demonstration corpus (run); not measured on a large corpus |
| NFR-003 | a corpus of ten million entities | absent | later | |
| NFR-004 | local deployment on a given graphics card | superseded | n/a | no graphics card is needed |
| NFR-005 | Python | built | 0.2.0 | |
| NFR-006 | code fit for open-source publication | not assessed | 0.2.0 | no agreed standard to test against |
| NFR-007 | unit tests for every rule R1 to R9 | built | 0.2.0 | `test_krampitz.py` |
| NFR-008 | documentation in English; German sources accepted | built | 0.2.0 | `docs/Preliminary/` holds the German source |
| NFR-009 | architecture documents in TOGAF form | partly | 0.2.0 | the set in `docs/`; the maintainer has signed all of it, the sentence conventions in version 1.1; their version 1.2 and the corrections of 3 January 2027 are not yet signed (status line of each document) |
| NFR-010 | core reasoning without network access | built | 0.2.0 | no runtime dependencies; no network module is imported (only URL parsing in the importer) (run) |

## 12. Documentation and compliance

| ID | Requirement (shortened) | Status | Scope | Evidence |
|---|---|---|---|---|
| DOC-001 | traceability from requirement to code to test | partly | 0.2.0 | this catalogue |
| DOC-002 | every rule names its source | built | 0.2.0 | the load analyser cites Wessel (1992) for R1 to R9 |
| DOC-003 | a glossary | absent | later | terms are defined where they are used |
| DOC-004 | API documentation generated from the code | absent | later | |
| DOC-005, DOC-006 | audit and explanation formats for regulated settings | absent | not planned | |
| DOC-007 | a public article series | n/a | n/a | not a requirement on the software |

## 13. Requirements the code meets that the January catalogue did not state

| ID | Requirement | Scope | Evidence |
|---|---|---|---|
| EVB-001 | every result states its evidence basis: resolvable, named, mixed or none | 0.2.0 | `evidence_basis` in every result (run) |
| EVB-002 | a caller can require resolvable evidence | 0.2.0 | `test_cli.py::test_require_resolvable_blocks_named_only`, `test_mcp_server.py::test_require_resolvable_holds_named_evidence` |
| EVB-003 | a result on named evidence only is worded as attested, not confirmed | 0.2.0 | `test_cli.py::test_named_evidence_is_not_called_confirmed` |
| COR-001 | a corpus can be opened read-only; one that cannot be written is "not evaluated" | 0.2.0 | `test_cli.py::test_read_only_check_writes_nothing`, `test_unwritable_corpus_is_not_evaluated_not_a_traceback` |
| COR-002 | schema changes are numbered migrations; a newer file is refused | 0.2.0 | `test_corpus.py::test_newer_schema_is_refused`, `test_failed_migration_leaves_version_unchanged` |
| IMP-001 | citations import as publisher and document entities; self-citations and incomplete lines are refused with a reason | 0.2.0 | `test_importers.py::test_import_citations`, `test_refusals_are_named`, `test_self_citation_is_refused` |
| IMP-002 | a table import creates candidates only, never entities | 0.2.0 | `test_importers.py::test_table_candidates` |
| MCP-001 | the MCP server offers five tools and changes no corpus entry | 0.2.0 | `mcp_server.py`; `test_mcp_server.py` (the server round trip is skipped when the MCP package is not installed) |
| CLI-001 | exit 0 allowed, 1 blocked, 2 not evaluated | 0.2.0 | `test_cli.py::test_check_exit_codes` |
| CLI-002 | on a console that is not UTF-8, the verdict, the exit code and valid JSON still come out | 0.2.0 | `test_cli.py::test_check_on_cp1252_console`, `test_check_json_on_cp1252_console` |
| ERR-001 | a sentence that cannot be read is "not evaluated", never allowed | 0.2.0 | `test_check_exit_codes` ("???", exit 2) |
| ONE-001 | one sentence per check: input with more than one sentence is refused with VERA-008 | 0.2.0 | `test_prose_constructions.py::test_several_sentences_refused`, `test_count_sentences` |
| STR-001 | two readings: default mode follows the rules; strict mode also looks up the names in sentences that presuppose nothing | 0.2.0 | `test_multi_entity.py::test_n_type_is_not_checked_by_default`, `test_strict_mode_checks_n_type` |
| NAM-001 | in a sentence that presupposes existence, every name the parser finds is looked up, not only the subject; names in a removed comma clause are looked up in any sentence. Exception: the default mode does not look up a name that the sentence only denies | 0.2.0 | `test_multi_entity.py::test_second_entity_unknown_blocks`, `test_second_entity_not_existing_blocks`; `test_prose_constructions.py::test_removed_clause_names_checked_default`; "Zarkonite does not exist, but Aspirin is a drug." is allowed after looking up Aspirin only (run) |
| REP-001 | in reported speech, the source and the reported subject are both checked. Not met in the default mode for a denial of existence reported by two named sources or by a plural source ([Known wrong allows](SENTENCE_CONVENTIONS.md#known-wrong-allows)) | 0.2.0 | `test_multi_entity.py::test_reported_speech_checks_source_and_content`, `test_prose_constructions.py::test_trailing_as_any_source_l49`; the exception by a run |
| UNC-001 | names found but not checked are returned with the result, except the subject of a sentence that presupposes nothing: there the summary says that no verification was required | 0.2.0 | `unchecked_entity_candidates` (run: "Few minerals are found on Zarkonite." returns Zarkonite, "Sherlock Holmes does not exist." returns nothing) |
| UNC-002 | a guessed subject is marked as guessed | 0.2.0 | `subject_guessed`, `test_prose_constructions.py` |
| CNV-001 | the sentence forms the parser reads follow published conventions | 0.2.0 | [SENTENCE_CONVENTIONS.md](SENTENCE_CONVENTIONS.md), with the forms where the engine and the convention still differ marked there |
| CLM-001 | a claim extractor splits a text into claims and looks nothing up. Experimental: a first version, never scored on an unseen set, not joined to the check | 0.2.0 | `test_claim_extractor.py` |

## 14. Requirements for the 0.2.0 release itself

| ID | Requirement | Status | Evidence |
|---|---|---|---|
| EVA-001 | measured figures are published in one place, each with its set, writer, engine version, date and limits | built | [EVALUATION.md](EVALUATION.md) |
| EVA-002 | no public text states a guarantee the evaluation does not support | partly | a consistency pass over all public text was made for the release; it did not find that the CHANGELOG's statement that both source and subject are checked in "A, as X confirms" fails for the shapes named under REP-001 |
| REL-001 | result fields and exit codes stay stable between tagged releases; changes are listed as breaking in the CHANGELOG | not assessed | 0.2.0 is the first tagged release, so there is no later one to compare it with |
| REL-002 | codes in the engine mean what this catalogue says | partly | the engine labels the refusal of an unknown name "REF-001"; in this catalogue that case is REF-002, and REF-001 is the refusal of existence inferred from predication (run) |

## 15. Counts

The January catalogue states 98 requirements; its tables hold 100 rows. Sections 1 to 12 above
carry every January identifier. Of these, none is left without a status; one (NFR-006) is "not
assessed", with the reason given.

## 16. Changes from version 2.1

Version 2.1 (24 December 2026) was a draft, never signed, and described the engine before the last
changes made for the release. This version re-ran its evidence at the 0.2.0 release and:
- lowers REF-003 from built to partly, and states the exception under VER-004, NAM-001 and REP-001:
  three shapes that deny a name and then presuppose it are allowed in the default mode;
- corrects UNC-001: the subject of a sentence that presupposes nothing is not listed as unchecked;
- brings UI-006, NFR-009, EVA-002 and REL-001 up to the release;
- adds CLI-002 (consoles that are not UTF-8), ONE-001 (one sentence per check) and CLM-001 (the
  experimental claim extractor).
All other statuses are unchanged.

## 17. Notes after signature (3 January 2027, not yet signed)

Both notes are about the 0.2.0 release and were checked by a run. No status is changed.
- **VER-004, REF-003 and section 16.** They count three shapes that deny a name and then presuppose it.
  There is a fourth: "although" or "though" with a pronoun, as in "Sherlock Holmes does not exist,
  although he is a famous detective." The maintainer has since settled that it is read like "but".
- **VER-009 and STR-001.** Strict mode does not look up every name in one shape: a denial of existence,
  then "but" and a clause that presupposes nothing. "Sherlock Holmes does not exist, but no map shows
  him." is allowed in both modes.

Both are described in [SENTENCE_CONVENTIONS.md](SENTENCE_CONVENTIONS.md#known-wrong-allows).
