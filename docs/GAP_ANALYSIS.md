# V.E.R.A. Gap Analysis

Version 2.4 | 25 December 2026 | Status: signed by the maintainer on 25 December 2026. Row G-23 was
corrected on 3 January 2027 (section 9); the correction is not yet signed.

This document compares what V.E.R.A. does at the engine version this release is built from (the
baseline, here the release candidate of 25 December 2026) with what 0.2.0 sets out to be (the target), and lists every gap between the two with its
status and where it goes. It replaces the January 2026 gap analysis, which measured the distance to
a hosted verification platform that was not built; that document is kept for the record in
[archive/](archive/README.md).

Every status below was checked by running the engine on the demonstration corpus, by a named test,
or by reading a named line of code at the baseline. Measured results on evaluation sets are in
[EVALUATION.md](EVALUATION.md) and nowhere else; this document gives no figures. The architecture is
described in [ARCHITECTURE_DEFINITION.md](ARCHITECTURE_DEFINITION.md), the requirements in
[REQUIREMENTS_CATALOGUE.md](REQUIREMENTS_CATALOGUE.md), the sentence conventions in
[SENTENCE_CONVENTIONS.md](SENTENCE_CONVENTIONS.md).

## 1. Baseline and target

**Baseline.** A Python library, command line and read-only MCP server that reads one English
sentence, decides with the rules R1 to R9 of Wessel (1992) whether it presupposes the existence of
what it names, looks those names up in a local evidence corpus, and allows the sentence, blocks it,
or reports that it could not evaluate it. Two readings: the default mode follows the rules; strict
mode also looks up the names in sentences that presuppose nothing.

**Target.** 0.2.0 is the existence gate and nothing more. Its sentence forms fall into three groups:
forms it promises to handle (no wrong verdict and few refusals on every set it has been measured
on), forms it handles with more refusals, and forms it declines; the lists are in
[SCOPE_0.2.0.md](SCOPE_0.2.0.md). Identity reasoning (the
D-Service), consequence types, language model integration and any hosted service are outside 0.2.0.
The release is tagged only after the current block of extraction work is closed, a set of test
sentences written by a model from another family has been scored once, and the maintainer has signed.

A wrong verdict is an allowed sentence that should have been blocked, or a "does not exist" verdict
that the corpus and the conventions do not support. A refusal is a block on a sentence that should
have been allowed, because a name could not be verified or the sentence could not be read.

## 2. Status key

| Status | Meaning |
|---|---|
| closed | the gap no longer exists at the baseline; the evidence column shows it |
| partly | some of the gap is closed; the cell says what remains |
| open | the gap exists at the baseline |
| declined | the form is outside what 0.2.0 promises; the behaviour is stated, not fixed |
| accepted | a known limit that 0.2.0 keeps and states |
| deferred | belongs to a later version |

"Run" means the behaviour was observed by running the Python interface or the command line on the
demonstration corpus at the baseline. Tests named below are in `tests/`.

## 3. Gaps closed

| ID | Gap | Status | Evidence |
|---|---|---|---|
| G-01 | No evaluation of the engine on text it had not seen | closed | unseen sets written, scored once and frozen; method and figures in [EVALUATION.md](EVALUATION.md) |
| G-02 | Names outside the grammatical subject were not checked | closed | "Socrates admired Gandalf." is refused because Gandalf is not in the corpus (run); `test_multi_entity.py::test_second_entity_unknown_blocks` |
| G-09 | The architecture documents described another product | closed | this set replaces them; the January drafts are in [archive/](archive/README.md) |
| G-11 | The README claimed V.E.R.A. "simply cannot invent a person" | closed | the README was rewritten for 0.2.0; the phrase no longer appears (Grep) |
| G-17 | Inner negation ("X is not P", "X was never P") was read as outer negation | closed | inner negation is existentially loaded; `test_prose_constructions.py::test_never_is_inner_negation` |
| G-19 | "According to X Y is P" without a comma was misread | closed | split only where both parts are corpus names, refused otherwise; `test_according_to_without_comma_two_cuts_refuses`, `test_according_to_without_comma_no_cut_refuses` |
| G-28 | A trailing comma clause was dropped and its names went unchecked | closed | "Aspirin is not a planet, as Gandalf makes clear." is reported speech: both Gandalf and Aspirin are looked up and the sentence is refused (run); "Hogwarts does not exist, but Gandalf is a wizard." is refused because the removed clause's name is still looked up (run); `test_trailing_as_reported_l45`, `test_removed_clause_names_checked_default` |
| G-32 | "X is not a real N" was read as a predication about X | closed | read as a denial of existence: "Sherlock Holmes is not a real detective." is not existentially loaded in the default mode and NOT_EXISTS in strict mode (run); `test_not_a_real_n_is_denial` |

## 4. Open gaps for 0.2.0

These are to be closed, or stated as limits, before the release is tagged.

### 4.1 Verdicts

| ID | Gap | Status | Evidence | Where it goes |
|---|---|---|---|---|
| G-34 | A clause of the form "no ... as NAME" was read as a denial of existence: "There was no doubt as Hogwarts grew that the school was old." was allowed in the default mode without a lookup | closed | the pattern now needs "such" before "as"; the sentence is no longer allowed (refused in both modes, run); `test_bare_as_is_not_an_existence_denial`. The refusal comes from the subject being misread, G-27 | closed before the release |
| G-21 | A sentence that presupposes nothing is allowed without a lookup (NO_CHECK_REQUIRED), and its summary says the statement "is logically valid regardless of whether subjects exist". The verdict follows the rules; the wording says more than "not existentially loaded" and can be read as a confirmation | open | "It is not the case that Aspirin is an analgesic." (run); `vera_pipeline.py` line 513 | change the wording; the README and [ARCHITECTURE_DEFINITION.md](ARCHITECTURE_DEFINITION.md) explain the reading, and strict mode looks the names up |
| G-30 | Denials of existence ("X does not exist", "There is no P called X") | declined | the examples run as the conventions say: not loaded in the default mode, NOT_EXISTS in strict mode for a name the corpus records as not existing (run); `test_there_is_no_p_called_x_is_existence_denial` | outside the promised forms for 0.2.0 |

### 4.2 Refusals on forms the conventions settle

Each of these blocks a sentence that the published conventions read in a way the engine does not
yet follow. A refusal blocks; it is not a wrong verdict.

| ID | Gap | Status | Evidence | Where it goes |
|---|---|---|---|---|
| G-35 | Generic sentences with a bare plural subject are refused: "Birds fly." and "Unicorns never fly." (run). In "Unicorns never fly." the capitalised plural is read as a name | open | run | conventions on generics; fix by construction |
| G-36 | "Few S are P" was read as existentially loaded; the convention reads it as not loaded, like "At most" | closed | "Few swans are black." is not loaded and allowed without a lookup (run); `test_few_not_loaded_like_at_most`. Names inside the clause are not looked up in the default mode and are in strict mode ([EVALUATION.md](EVALUATION.md)) | closed before the release |
| G-37 | A time phrase after "did not yet exist" is looked up as a name: "Socrates did not yet exist in April 500." is refused | open | still refused in both modes (run) | convention on "did not yet exist" tied to a time; fix by construction after 0.2.0 |
| G-27 | Subject extraction falls back to a guess when no rule reads the sentence; a misread subject is a common cause of refusals on otherwise readable sentences. A guessed subject is marked (`subject_guessed`) | partly | "Famous in London, Sherlock Holmes solved crimes." takes the guessed subject "famous" (run); `subject_guessed` in every result | a combined splitter and lookup method is being built on its own branch; it is merged only if no measured set gains a wrong verdict |
| G-29 | Sentences that open with a fronted phrase are often refused | declined | the simple case "In 1890, Sherlock Holmes was a detective." is read correctly (NOT_EXISTS, run); the form as a whole is not among the promised forms | outside the promised forms for 0.2.0 |
| G-03 | Inserted clauses: comma clauses are read; clauses without commas and fronted forms are not always | partly | G-28 above; G-27 and G-29 for the rest | as G-27 and G-29 |

### 4.3 Output and interface

| ID | Gap | Status | Evidence | Where it goes |
|---|---|---|---|---|
| G-33 | On a console that is not UTF-8 the command line printed the verdict line and then stopped with an encoding error when the output contained a logic symbol; the exit code was then 1 even for an allowed sentence, and with `--json` nothing was printed | closed | `test_cli.py::test_check_on_cp1252_console` and `test_check_json_on_cp1252_console` run the command line with a cp1252 output encoding and check the exit code; `--json` then prints valid JSON with non-ASCII characters escaped | closed before the release; no verdict changed |
| G-22 | Two outcome names exist for a sentence that cannot be read: PARSE_FAILED is defined and never returned; ERROR with VERA-005 is returned | open | `vera_pipeline.py` line 53 (the only occurrence); `test_cli.py::test_check_exit_codes` ("???", exit 2) | keep one of them |
| G-38 | The pronoun "he" is listed as a subject: "If Sherlock Holmes were real, he would live in London." gives the subjects "sherlock holmes" and "he" in both modes | open | run | pronouns should not be treated as names |
| G-10 | The engine labels the refusal of an unknown name "REF-001"; the requirements catalogue calls that case REF-002 | open | `vera_pipeline.py` (the refusal messages; line numbers as of 030d236 were 14, 488, 706, 718, 725, 728) | align the label; a visible change, listed in the CHANGELOG |
| G-06 | The lookup method takes a `fuzzy` parameter documented as "not yet implemented" | open | `e_verification_service.py` lines 525 and 536 | document it as unused or remove it |
| G-12 | Two contributor guides existed (`CONTRIBUTING.md` and `src/vera/CONTRIBUTING.md`), the first with an old project address in its clone command | closed | `src/vera/CONTRIBUTING.md` is now a pointer to the top-level guide, whose clone command gives the current address (`CONTRIBUTING.md` line 13) | closed by the release documentation work |

### 4.4 Evidence behind the measurements

| ID | Gap | Status | Evidence | Where it goes |
|---|---|---|---|---|
| G-26 | Most test sentences, their labels and the fixes come from models of one family; no label has been checked by a person | partly | a set of 300 sentences written and labelled by a model of another family was scored once at the release candidate ([EVALUATION.md](EVALUATION.md), "Outside-model set"); its conventions, the review of its labels and every fix still come from the one family | stated as a limit in [EVALUATION.md](EVALUATION.md); a person's label check is later work |
| G-31 | The list of promised forms is not stable from one measured set to the next | open | the lists depend on which sets they are tested on; [SCOPE_0.2.0.md](SCOPE_0.2.0.md) uses every set, including the one from another model family, and promises only the forms that hold on all of them | the list is fixed by the maintainer at the release |
| G-23 | The order of subjects is built from an unordered set in three places of the parser, so it can change from one process to another, and the summary and the audit trail with it; no test covers this | open | `formula_parser.py` lines 1739, 1740, 2485, 2486, 2525, 2526. A check in separate processes saw the order change; the verdict and the loading were the same in every process ([EVALUATION.md](EVALUATION.md), "Determinism across processes") | a small fix with a test, planned for 0.2.1; until then, do not compare or hash the full output of two processes |
| G-13 | No release has been tagged | open | | the release gate |

## 5. Gaps for later versions

| ID | Gap | Status | Evidence | Where it goes |
|---|---|---|---|---|
| G-07 | The pipeline constructs an identity stub and never calls it | deferred | `vera_pipeline.py` line 171 (defined), line 303 (constructed); no call through it anywhere in `src/vera` (Grep) | whether 0.2.0 drops the stub is open ([ARCHITECTURE_DEFINITION.md](ARCHITECTURE_DEFINITION.md), section 7); identity reasoning is later |
| G-39 | `vera identity` reports SAME_AS for a name with itself even when the corpus records it as not existing ("Sherlock Holmes" with itself: SAME_AS, both exist false). In the theory, self-identity requires existence | open | run (Python interface) | identity does not enter the gate; it is settled with the identity scope |
| G-15 | Identity rules and the metatheorems beyond MT1 that depend on them | deferred | [REQUIREMENTS_CATALOGUE.md](REQUIREMENTS_CATALOGUE.md), sections 1 to 3 | with identity reasoning |
| G-08 | The demonstration corpus holds 9 entities; no large corpus has been imported | deferred | count of the in-memory demonstration corpus (run) | a corpus import is planned as a separate experiment; no external lookup runs today |
| G-16 | Homonyms: a name can be entered once, so two things with the same name need distinct names | deferred | `e_verification_service.py` line 713 refuses a name already in the corpus; the demonstration corpus uses "Python" and "Python (snake)" | with the corpus work |
| G-24 | The Unicode-folded second lookup scans the whole table | accepted | `e_verification_service.py` lines 890 to 893 (the comment says so); it runs only after the indexed lookups miss | with the corpus work |
| G-14 | The `entities.status` column has no check constraint; the candidates table has one | deferred | `corpus_schema.py` line 52 against line 173 | a numbered schema migration |
| G-25 | A name written in lower case in mid-sentence is not found | accepted | "Socrates admired gandalf." is allowed with only Socrates looked up, while "Socrates admired Gandalf." is refused (run). A lower-case first word is retried in sentence case: "aspirin is an analgesic." is VERIFIED (run) | stated as a limit |

## 6. Outside 0.2.0, not gaps

Identity reasoning (the D-Service) and everything that depends on it; consequence types; language
model integration; document-level checking and citation checks (planned work, described in the
architecture documents as such); a hosted service or web API; lookups in external knowledge bases.

## 7. Changes from version 2.3

Version 2.3 (24 December 2026) was a draft, never signed. This version re-checks the gaps it named
at the release candidate (runs on the demonstration corpus and named tests):
- closes G-33 (console encoding), G-34 ("no ... as NAME") and G-36 ("Few S"), each with a run or a test,
  and G-12 (contributor guides), by reading both files;
- G-26 is partly closed: the set from another model family has been scored once;
- G-31 points to the scope statement, which fixes how the promised list is drawn;
- G-21, G-27, G-29, G-35, G-37 and G-38 re-run with the same result as in version 2.3.

## 8. Changes from version 2.2

Version 2.2 (23 December 2026) was an internal draft, never signed. This version:
- moves to the current engine and removes every figure (they are in [EVALUATION.md](EVALUATION.md));
- closes G-11, G-28 and G-32, each with a run and a test;
- adds G-33 to G-39, found by running the engine for the release documents;
- marks G-29 and G-30 as declined forms rather than open gaps;
- describes each gap by what a user sees, with an example sentence where one exists.

## 9. Correction after signature (3 January 2027, not yet signed)

Row G-23 said that no difference was seen between processes on three sentences. That was true of those
sentences, but two of them have only one subject, so there was no order to change. A larger check at the
0.2.0 release saw the order of the subjects change between processes, while the verdict and the loading
did not. The row now says so. Nothing else in this document was changed.
