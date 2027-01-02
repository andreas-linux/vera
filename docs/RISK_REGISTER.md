# V.E.R.A. Risk Register

Version 2.3 | 24 December 2026 | Status: signed by the maintainer on 25 December 2026. Section 6, added on
25 December 2026 at the release candidate, was signed the same day. The evidence of R-16 was corrected
on 3 January 2027 (section 7); the correction is not yet signed.

This register lists the risks to the 0.2.0 release and to the claims made about it: what could go
wrong, how likely it is, how much it would matter, what we do about it and who owns it. It replaces
the January 2026 risk register, which was written for a hosted verification platform that was not
built; that document is kept for the record in [archive/](archive/README.md).

Every risk below was re-checked at the engine version this release is built from (the baseline), by
running the engine on the demonstration corpus, by a named test, by a search of the public files, or
by reading a named line of code. Measured results on evaluation sets are in
[EVALUATION.md](EVALUATION.md) and nowhere else; this register gives no evaluation figures. The gaps
named here (G-numbers) are described in [GAP_ANALYSIS.md](GAP_ANALYSIS.md).

## 1. Scales

Likelihood (L) and impact (I) run from 1 (low) to 5 (high); the score is their product, and 12 or
more counts as high. The scores were put to the maintainer risk by risk with the evidence shown
here and confirmed on 24 December 2026; they are the maintainer's own. The register as a whole is
still a draft until it is signed. The column "2.2" shows the score proposed in the previous internal
version, for comparison.

Owner "maintainer" is the project's maintainer, who also signs the release. "Assistant builds,
maintainer gates" means the fix is written by the AI coding assistant that does most of the
development work, and the maintainer decides whether it is accepted.

## 2. Risks for 0.2.0

### 2.1 Verdicts and what users make of them

| ID | Risk | L | I | Score | 2.2 | Evidence at the baseline | Response | Owner |
|---|---|---|---|---|---|---|---|---|
| R-19 | A sentence is allowed through a reading that no convention names, so a name goes unchecked | 4 | 5 | 20 | 15 | The route recorded in 2.2 (a trailing comma clause dropped with its names) is closed, with tests (G-28). Since then two more routes appeared: an unseen evaluation set again contained an allowed sentence that should have been blocked, a reported-speech clause with a perfect-tense verb ("..., as X has made clear"); and "There was no doubt as Hogwarts grew that the school was old." is allowed in the default mode without a lookup, read as a denial that Hogwarts exists (run; `formula_parser.py` line 172, G-34). Strict mode refuses it (run) | each such route is fixed at its root, by construction and with tests, before anything else in the queue; probe sentences become tests; the release waits for the unseen sets to show none | assistant builds, maintainer gates |
| R-06 | An allowance without a lookup (NO_CHECK_REQUIRED) is read as a verification | 3 | 4 | 12 | 12 | "It is not the case that Aspirin is an analgesic." is allowed without a lookup, and its summary says the statement "is logically valid regardless of whether subjects exist" (run; `vera_pipeline.py` line 513, G-21). The verdict follows the rules; the wording says more than they do. Strict mode looks the names up: "If Sherlock Holmes were real, he would live in London." is allowed by default and NOT_EXISTS in strict mode (run) | the README and [ARCHITECTURE_DEFINITION.md](ARCHITECTURE_DEFINITION.md) explain both modes; change the summary wording | maintainer |
| R-15 | The parser guesses a subject instead of failing | 4 | 3 | 12 | 12 | "Famous in London, Sherlock Holmes solved crimes." takes the guessed subject "famous" (run); every result carries `subject_guessed` (G-27). In an internal count over the earliest evaluation sets, every wrong outcome on a guessed subject was a refusal, not a wrong allow; this was not repeated at the baseline | a splitter with a lookup of every name is being built on its own branch and is merged only if no measured set gains a wrong verdict | maintainer |
| R-02 | Names the engine does not detect are never checked | 2 | 4 | 8 | 8 | "Socrates admired gandalf." is VERIFIED with only Socrates looked up, while "Socrates admired Gandalf." is refused (run, both modes; G-25). Checking claims across a whole document is not part of 0.2.0 | stated as a limit in the README and [GAP_ANALYSIS.md](GAP_ANALYSIS.md) | maintainer |
| R-20 | A change to subject extraction turns a refusal into a wrong "does not exist" | 2 | 4 | 8 | 8 | The combined extraction method has not been committed to the engine; its branch has no commits of its own (git) | merge condition: no new wrong verdict and no new wrong allow on any measured set, in either mode | assistant builds, maintainer gates |
| R-24 | The identity command gives answers the theory does not support, and users take them as part of the gate | 2 | 3 | 6 | new | `vera identity` reports SAME_AS for "Sherlock Holmes" with itself while both-exist is false (run, Python interface; G-39). In the theory, self-identity requires existence | identity does not enter the gate; settled with the identity scope, which is open | maintainer |

### 2.2 What is claimed about the engine

| ID | Risk | L | I | Score | 2.2 | Evidence at the baseline | Response | Owner |
|---|---|---|---|---|---|---|---|---|
| R-01 | Public text claims more than the code delivers and is quoted back | 3 | 4 | 12 | 16 | The README was rewritten for 0.2.0. The consistency pass of 24 December 2026 searched every tracked text file and ran every command shown in the README: the overclaims found earlier ("eliminates hallucinations", "Hallucination Prevention", a REST endpoint, a FastAPI wrapper, definite descriptions blocked "because a description is not a name") are corrected, and each README command gives the output shown. Engine messages still say "hallucination under NTP" and "logically valid", and module self-tests print "v0.1.0"; these are runtime text, left for an engine change ("logically valid" is explained in the README and listed among the CHANGELOG's known limits). The claim extractor described in published articles is not in the repository (git) | search the whole public tree and rerun every documented command again on the release commit, before the tag | maintainer |
| R-23 | The release documents are checked against one engine version, and the engine changes before the tag | 4 | 3 | 12 | new | The documents in `docs/` were checked at the baseline; open fixes (G-33 to G-37) will change outcomes for sentences the documents use as examples, such as "Birds fly." and "Few swans are black.", both refused today (run) | a final pass runs every documented command and example again at the release commit and corrects the text | maintainer |
| R-21 | The promised sentence forms are not stable from one measured set to the next | 3 | 4 | 12 | 12 | The list of promised forms has moved between sets without any wrong verdict (G-31); [EVALUATION.md](EVALUATION.md) publishes the measures per set, not per form | the promised list is fixed at the release commit and must hold on every unseen set | maintainer |
| R-08 | A program that uses V.E.R.A. breaks on a changed field, outcome or exit code | 3 | 3 | 9 | 9 | Since 0.1: new result fields `subject_guessed`, `checked_entity_candidates` and `strict`, a new error code VERA-007, and many outcomes changed by convention; the CHANGELOG names all four (search). No release has been tagged (git) | the CHANGELOG lists every visible change; 0.2.0 is the first tagged version with this interface | maintainer |
| R-22 | On a console that is not UTF-8 the command line prints a verdict and then exits with an error | 3 | 3 | 9 | new | With the output encoding set to cp1252, "All swans are white." prints ALLOWED and exits 1 with an encoding error; with `--json` nothing is printed; "Aspirin is an analgesic." (no logic symbol) exits 0 (run, G-33). No test sets a non-UTF-8 output encoding (search of `tests/`) | fix with a test before the release; no verdict changes. Until then `python -X utf8` or a UTF-8 console avoids it | assistant builds, maintainer gates |
| R-09 | Scope drifts back toward the hosted platform of January | 2 | 3 | 6 | 6 | 0.2.0 is the existence gate only; the pipeline still constructs an identity stub it never calls (`vera_pipeline.py` lines 171 and 303, G-07) | the scope is stated in [ARCHITECTURE_VISION.md](ARCHITECTURE_VISION.md); identity reasoning is later work | maintainer |

### 2.3 How the engine is measured

| ID | Risk | L | I | Score | 2.2 | Evidence at the baseline | Response | Owner |
|---|---|---|---|---|---|---|---|---|
| R-03 | The test sentences and their labels share the blind spots of the model family that wrote them | 4 | 4 | 16 | 16 | The test sentences, their labels and the fixes all come from models of one family ([EVALUATION.md](EVALUATION.md), limitations; G-26). Labels are derived from formalisations by rule, and checks that need no labels run on every set. The instructions for a set from a model of another family are drafted; the set itself has not yet been written | a set written by a model from another family is scored once before the release; until then "not yet run" | maintainer |
| R-04 | Fixes are tuned to the sets they were developed on | 4 | 4 | 16 | 16 | Each round of fixes is scored once on sentences written after it, and [EVALUATION.md](EVALUATION.md) publishes the measures for every set, so tuning shows as a difference between the sets a fix was developed on and the next unseen one; the promised list moves between sets (R-21) | unchanged: every round is scored on unseen text; fixes are made by construction for a form, never for a single sentence | assistant builds, maintainer gates |
| R-10 | The German logic is turned into code wrongly | 2 | 3 | 6 | 6 | Agreement with labels derived by rule checks the code against the rules, not the rules against the sources. Only the 1992 sources are in `docs/Preliminary/` (listing) | the sentence conventions are published in [SENTENCE_CONVENTIONS.md](SENTENCE_CONVENTIONS.md) so readers can check the reading | maintainer |
| R-16 | Results differ between processes because an unordered set is turned into a list | 2 | 2 | 4 | 4 | `formula_parser.py` lines 1739, 1740, 2485, 2486, 2525 and 2526; no test sets a hash seed (search of `tests/`). It does happen: a check in separate processes saw the order of the subjects change, and the summary and audit trail with it; the verdict and the loading were the same in every process (G-23) | a small fix with a test, planned for 0.2.1 | assistant builds, maintainer gates |

### 2.4 Project

| ID | Risk | L | I | Score | 2.2 | Evidence at the baseline | Response | Owner |
|---|---|---|---|---|---|---|---|---|
| R-05 | One maintainer holds every role | 3 | 4 | 12 | 12 | unchanged | the release waits for the maintainer's signature; nothing reaches the main branch or a tag without that signature | maintainer |
| R-07 | Source material is missing (Wessel 1989 and 1996) | 3 | 4 | 12 | 12 | `docs/Preliminary/` holds the 1992 transcription and specifications only (listing) | features that depend on the missing sources stay deferred | maintainer |
| R-13 | Changes written by the coding assistant are wrong or incomplete and nobody notices | 3 | 4 | 12 | 12 | Most changes are written by the assistant (see R-03). Each change is made on a separate branch with the full test suite run; the main branch and release tags are protected from it | unchanged: branches, tests, written reports for every block of work, and the maintainer's signature before release | maintainer |
| R-14 | Sentence forms with no settled convention pile up | 2 | 3 | 6 | 6 | The conventions in force are published ([SENTENCE_CONVENTIONS.md](SENTENCE_CONVENTIONS.md)); rare forms are recorded and left unscored until there are enough examples to settle them | unchanged | maintainer |
| R-17 | The Unicode-folded name lookup does not scale to a large corpus | 2 | 3 | 6 | 6 | the folded second lookup scans the table (`e_verification_service.py` lines 893 and 901; G-24); it runs only after the indexed lookups miss | measured when a large corpus is imported, which is later work | maintainer |

## 3. High risks

R-19 (20); R-03 and R-04 (16); R-01, R-05, R-06, R-07, R-13, R-15, R-21 and R-23 (12). These are
restated at the release gate.

## 4. Changes from version 2.2

Version 2.2 (23 December 2026) was an internal draft, never signed. This version:
- moves every risk to the current engine and re-checks its evidence by a run, a test, a search or a
  line of code; it carries no evaluation figures (they are in [EVALUATION.md](EVALUATION.md));
- raises R-19 from 15 to 20 (two new routes for a wrong allow after the old one was closed) and
  lowers R-01 from 16 to 12 (the README was rewritten; the remaining overstatements are listed
  above);
- adds R-22, R-23 and R-24, found while checking the engine for the release documents;
- carries scores confirmed by the maintainer on 24 December 2026 (earlier drafts of this version
  marked every score as a proposal);
- leaves out three risks about internal tooling, licensing of a related project and evaluation
  bookkeeping, which stay in the maintainer's working copy;
- describes each risk by what a user would see, with an example sentence where one exists.

## 5. Review

At each release gate, and whenever a measured result cited here changes.

## 6. State at the release candidate (25 December 2026; signed the same day)

The evidence of some risks above changed after this version was signed. The scores are not changed
here; a new score is the maintainer's. Each line was checked at the release candidate by a named
test or by the evaluation record.
- **R-19.** Both routes named above are closed by construction, with tests: "..., as X has made
  clear" (`test_perfect_reporting_verb_pipeline`) and "no ... as NAME"
  (`test_bare_as_is_not_an_existence_denial`). Two further routes found by probing were closed the
  same way: a semicolon now ends a conditional's consequent (`test_semicolon_ends_the_clause`), and
  input with more than one sentence is refused (`test_several_sentences_refused`). The results on
  the unseen sets since then are in [EVALUATION.md](EVALUATION.md).
- **R-03.** The set from a model of another family has been written, labelled by rule and scored
  once at the release candidate ([EVALUATION.md](EVALUATION.md), "Outside-model set"). Its
  conventions, the review of its labels and every fix still come from the one family.
- **R-22.** Closed: the command line on a cp1252 console prints the verdict and exits with the
  right code, and `--json` prints valid JSON (`test_check_on_cp1252_console`,
  `test_check_json_on_cp1252_console`).
- **R-08.** One more visible change since this version: error code VERA-008 for input with more
  than one sentence; the CHANGELOG names it.
- **R-21.** How the promised list is drawn, from every measured set including the one from another
  model family, is stated in [SCOPE_0.2.0.md](SCOPE_0.2.0.md); the list is fixed by the maintainer
  at the release.
- **R-23.** The release candidate is the commit the outside-model set was scored on. A change to the
  engine before the tag would move the release away from that commit.

## 7. Correction after signature (3 January 2027, not yet signed)

- **R-16.** The evidence said that no difference was seen between processes on three sentences. Two of
  those sentences have only one subject, so they could not show one. A larger check at the 0.2.0 release
  saw the order of the subjects change between processes, while the verdict and the loading did not
  ([EVALUATION.md](EVALUATION.md), "Determinism across processes"). The scores are not changed here; a
  new score is the maintainer's.
