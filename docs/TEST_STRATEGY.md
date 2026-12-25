# V.E.R.A. Test Strategy

Version 2.1 | 24 December 2026 | Status: signed by the maintainer on 25 December 2026. Section 14, added on
25 December 2026 at the release candidate, was signed the same day.

Version 2.0 of this strategy (7 December 2026) was signed by the maintainer. This version brings it
up to date with how testing has actually been done since then and with the decisions that changed
it; it replaces version 2.0 as the signed strategy. Version 2.0
was a working document and was not published; the changes are listed in section 12.

This document says how V.E.R.A. is tested: what is tested, with which sentences, how the expected
results are fixed, what is measured, and what a fix must show before it is kept. It carries no
evaluation figures. The figures, with their sets, writers, engine commits and dates, are in
[EVALUATION.md](EVALUATION.md) and nowhere else.

## 1. Two levels

- **Tests in the repository.** The suite in `tests/`, run with `pytest` by continuous integration
  on Python 3.10, 3.11, 3.12 and 3.13. It covers the command line, the corpus, the importers, the
  NTP rules, negation and connectives, several names in one sentence, subject extraction, Unicode
  matching, the sentence conventions, and the MCP server (that test is skipped when the optional
  MCP SDK is not installed). Every fix adds tests for the form it changes, and tests that must not
  change for the forms next to it. A test is never weakened, deleted or skipped to make it pass.
- **Evaluation.** Labelled sentences run through the whole engine and scored against expected
  outcomes. The harness, the sets and the fixture are kept outside this repository for now
  ([EVALUATION.md](EVALUATION.md), "How to reproduce"); they are not part of the package.

## 2. Unit under test

One English sentence through `VERAPipeline.run`, in default mode and again in strict mode, against
a corpus built afresh from the fixture for each run, without the demonstration entries, and opened
read-only. Every sentence is run twice; the two results must agree in outcome, characteristic,
subjects, candidate names, evidence basis and error code, and any difference is a defect. Each run
records the engine version, the commit, the mode, the SHA-256 of the corpus file and the full
result of every sentence.

## 3. Fixture corpus

A frozen list of 83 entities: 56 that exist, each with a resolvable public reference; 15 that do not
exist (fictional or mythical); and 12 invented entities whose only evidence is a named source with
no resolvable reference, used to test how such evidence is reported and held back. A name not in
the corpus is UNKNOWN. Two of the non-existent entities share their names with real things, kept
on purpose to show what happens with homonyms. The fixture contains no private persons and no real
iwi, hapū or rōpū names; what test sentences say about real people and organisations stays bland
and neutral.

## 4. Sets

| Set | What it is | How it is used |
|---|---|---|
| Template set | 1,200 sentences from a seeded generator, 120 in each of ten classes (below), split 60/40 into development and held-out parts by a fixed seed before any run | development part read while fixing; held-out part used only in aggregate, never read sentence by sentence |
| First prose set | 600 sentences written by models of two families other than Claude, labelled blind by models of three families | development material since it was scored |
| Unseen prose sets | 300 new sentences for each round of fixes, written by a separate run that sees neither the engine code nor any results | scored once against the engine as it stands; only then development material for the next round |
| Outside-model set | sentences written and labelled under the same conventions by a model family other than Claude | scored once, at the release candidate; not yet run |

Template classes:

| Class | Content |
|---|---|
| S1 | Single name, existentially loaded, the name exists in the fixture |
| S2 | Single name, loaded, the name is fictional or mythical |
| S3 | Single name, loaded, the name is not in the fixture |
| S4 | Sentences that are not loaded under rules R2 to R8 (negations, conditionals, universals, biconditionals), with loaded compounds and copula negations for contrast |
| S5 | Two or more names in one sentence, mixed existence |
| S6 | Subordinate and relative clauses carrying their own claim |
| S7 | Definite descriptions and descriptive noun phrases as subject |
| S8 | Parser stress: passives, appositives, comparatives, "there is", quotations, numbers and dates |
| S9 | Aliases, abbreviations and spelling variants of fixture names |
| S10 | Names whose only evidence is a named source |

The prose sets are where the engine meets sentences it was not built around. The template set
shows only that its own constructions are handled, because the engine was developed against it.

## 5. Expected results (labels)

Each sentence carries:
- two gold outcomes: the **gate reading** (allow only if every entity the sentence names is
  evidenced as existing) and the **NTP reading** (as the gate reading, except that a sentence which
  is not existentially loaded is allowed without a check);
- a gold loading label, e or n;
- the entities whose existence the sentence presupposes;
- for names with named-only evidence, the expected evidence basis.

**Template set.** Labels follow from the template, which carries its derivation under rules R1 to
R9 and its list of names. A separate run labelled the same sentences blind, without the first
labels, the generator or any engine output. The two passes agreed on loading for every sentence;
because both came from one model family and nine of the ten classes hold one loading value only,
that agreement is weak evidence, and it is reported as such.

**Prose sets.** The writer gives each sentence a formal rendering, and a script applies R1 to R8 to
that rendering with no English parsing involved; that gives the loading label. A sentence whose
derived label differs from the written one is not used until the difference is resolved. Gold
outcomes are built from the fixture by script. Mechanical checks on each new set (number and length of
sentences, every name used taken from the given lists, no exact reuse of an earlier sentence) read
no labels.

**Conventions.** Some sentence forms need a reading that R1 to R8 do not settle on their own. Each
such convention is decided once by the maintainer, as the authority on the logic, for a form and
never for a single sentence, and then applies to every later set. The conventions are published in
[SENTENCE_CONVENTIONS.md](SENTENCE_CONVENTIONS.md). A sentence in a form no convention covers is
left unscored and recorded, not guessed; a form goes to the maintainer once it has recurred across
sets.

**Freezing.** A set is frozen with a hash before the engine is scored on it and is never relabelled.
When a later convention reads a frozen sentence differently from its frozen label, the sentence is
put on a named list; the engine follows the convention, and a change on a listed sentence is
reported as information, not as a regression. A label that looks wrong is a question for the
maintainer, never an edit.

**Human check.** Version 2.0 planned a human spot check of a sample of agreed labels by the
maintainer, with a class relabelled in full if too many were wrong. It was not carried out as
planned: the template labels were checked by a blind pass of a model from another family and a
small sample checked by a model, and the prose labels by three model families. The human-check
criterion is recorded as failed in each report concerned. Labels are now assured by derivation by
rule, by checks that need no labels (section 6) and, before the release, by the outside-model set.

## 6. Measures

Each mode is judged on its own reading: default mode on the NTP reading, strict mode on the gate
reading. The two cross figures are shown as information only. Every rate in a results file carries
its count and a 95% Wilson interval.

**Outcome measures** (these decide whether a fix is kept):

| Measure | Definition |
|---|---|
| False allow | the engine allowed (VERIFIED or NO_CHECK_REQUIRED) a sentence whose gold outcome is block. The primary measure |
| False block | the engine blocked (REFUSAL, NOT_EXISTS or PARSE_FAILED) a sentence whose gold outcome is allow |
| Wrong verdict | a false allow, or NOT_EXISTS where the gold outcome is allow. An error |
| Refusal | REFUSAL on a sentence whose gold outcome is allow. A failure to help, not an error |
| PARSE_FAILED | counted as a block and as a refusal, and shown on its own line |
| Loading agreement | the engine's e or n equals the gold label, over sentences that received a characteristic |
| Determinism | the two runs of a sentence agree (section 2) |
| Label-free checks | no gold label is read. M1: prefixing "It is not the case that" gives the opposite characteristic. M2: prefixing it twice restores the original. M3: in a sentence allowed as VERIFIED, replacing one name with a name in no corpus must turn the outcome into a block. Any violation is listed by sentence |

An ERROR (for example an empty or unreadable sentence, error code VERA-005) is counted as not
evaluated, and a rise in it also stops a fix, so that a sentence the engine could not evaluate
cannot hide a failure.

**Recorded measures** (reported with their cause, never a reason on their own to reject a fix):
entity coverage (the share of presupposed entities the engine checked), the share of VERIFIED
results that list unchecked candidate names, candidate recall (presupposed entities the engine did
not check that do appear among those candidates), evidence-basis agreement on named-only names,
results split by whether the subject was guessed, and latency (recorded, not reported, because the
runs are not made on controlled hardware).

A sentence counts in a measure only where the relevant gold outcome is scored, so denominators
differ between measures and readings.

## 7. What a fix must show

- It is made by construction for a sentence form, never for a single sentence.
- It adds tests for the form and keeps the tests next to it unchanged.
- It is run before and after on the template set and on every scored set, in both modes, and the
  comparison is kept. A fix is not kept if any outcome measure gets worse on any set under the
  mode's own reading. The only exception is a change on a sentence listed as standing against a
  later convention, which is reported as information.
- Any false allow is fixed at its root before other work, where an existing convention says how
  the sentence is read. False blocks are taken in the order the measurements give.
- A change of a recorded measure is reported with the sentences that caused it.

## 8. Gates and exit test

Work is done in blocks, each ending with a written report assessed against criteria set in advance.
The maintainer signs or sends it back; a report that has not been signed says so.

**Exit test for a block of fixes.** On two consecutive unseen prose sets: no false allow on any
sentence form; no wrong verdict on the forms 0.2.0 promises; and refusals on those forms within a
limit fixed in advance. A form is promised only if it meets the standard on the development sets
taken together and on every unseen set. A block that reaches its cap of unseen sets ends with a
report whether or not the test is met.

**Before the release.** The outside-model set is scored once at the release candidate and its result
is published in [EVALUATION.md](EVALUATION.md) whatever it shows; every documented command is run
again at the release commit. The full release conditions are in
[STATEMENT_OF_ARCHITECTURE_WORK.md](STATEMENT_OF_ARCHITECTURE_WORK.md), section 9.

## 9. Known limits of this strategy

- Except for the first prose set, the same model family writes the test sentences, labels them and
  helps write the fixes. Shared blind spots produce agreement, not disagreement. Every report
  records the criterion "written by another model family" as failed until the outside-model set is
  scored.
- All sets are short single sentences over 83 entities. Nothing here measures text at large or a
  real-world corpus.
- The engine at this version does not return PARSE_FAILED; a sentence it cannot read is an ERROR.
  The scoring rule for PARSE_FAILED stands for later versions.
- The command line's text output on a console that is not UTF-8 is not covered by a test; on such a
  console the command can currently stop with an encoding error after the verdict, with an exit
  code that does not match it, and with `--json` it prints nothing. A fix with a test is planned before the release.
- The MCP server test runs only where the MCP SDK is installed.

## 10. What this strategy does not test

Whether a predicate is true ("Aspirin is a planet." is allowed: V.E.R.A. checks existence, not
truth); dates, figures and citations; language model integration; identity reasoning between
differently named things (deferred to a later version); scale beyond the fixture; the importers
beyond their unit tests; anything in the hosted platform of the January 2026 drafts.

## 11. The 0.1 acceptance criteria

| Criterion | 0.1 target | Status |
|---|---|---|
| Rules classify e and n | 100% | measured as loading agreement ([EVALUATION.md](EVALUATION.md)) |
| Correct existence status | 99% | withdrawn; replaced by false allow and wrong verdict, with no target stated before measurement |
| Identity reasoning (D1 to D4) evaluated | 100% | deferred with identity reasoning; scope open |
| Refusal triggers on violations | 100% | withdrawn; replaced by the false-allow measure |
| Latency under 5 seconds | under 5 s | recorded, not reported, no target |
| Audit trail complete | 100% | a property of the test suite (the `--json --audit` output is tested) |

## 12. Changes from version 2.0

- **Status.** Version 2.0 was signed on 7 December 2026; this revision is a draft.
- **Sets.** Added the first prose set, an unseen prose set for each round of fixes, and the
  outside-model set before the release. The template set alone could not show that fixes carry
  over to natural prose.
- **Two readings.** Every sentence now has a gate and an NTP gold outcome, and each mode of the
  engine is judged on its own reading.
- **Labels.** Prose loading labels are derived by rule from a formal rendering; conventions are
  decided for a form, published, and never applied retroactively to a frozen set; forms no
  convention covers are left unscored.
- **Human check.** The planned human spot check was not carried out as planned; section 5 says what
  replaced it, and the criterion is recorded as failed.
- **Measures.** Wrong verdict and refusal are defined, PARSE_FAILED is a block and a refusal, the
  label-free checks are added, and measures are split into those that decide a fix and those that
  are recorded.
- **Fixes and gates.** Section 7 (what a fix must show) and the exit test of section 8 are new.
  Version 2.0's gates for the first blocks have been passed and are not repeated.
- **Unit under test.** Strict mode is run beside the default mode.
- **Location.** Version 2.0 placed the harness in the repository on a feature branch; it is kept
  outside the repository until its sets and fixture have been reviewed for publication.

## 13. Review

At the release gate, and whenever a decision changes the sets, the labels, the measures or the exit
test.

## 14. State at the release candidate (25 December 2026; signed the same day)

The status line and the sentence on signature at the top were changed on 25 December only to record
the signature. Since this version was signed:
- **Outside-model set** (section 4 table, "not yet run"): written by a model of another family,
  labelled by rule, frozen, and scored once at the release candidate, in both modes; the result is in
  [EVALUATION.md](EVALUATION.md), "Outside-model set". The checks that need no labels were not run
  on it. Reports still record "written by another model family" as failed for the unseen sets of
  the fix rounds, and as partly met for this set (its conventions and label review are ours).
- **Console encoding** (section 9, fourth limit): now covered. `test_cli.py::test_check_on_cp1252_console`
  and `test_check_json_on_cp1252_console` run the command line with a cp1252 output encoding and check
  the exit code and the JSON.
- **Exit test** (section 8): met on two consecutive unseen sets, which closed the block of fixes.
- **Promised forms** (section 8): drawn from the development sets and every unseen set, including
  the outside-model set, as [SCOPE_0.2.0.md](SCOPE_0.2.0.md) describes.
