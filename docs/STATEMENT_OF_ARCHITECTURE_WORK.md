# V.E.R.A. Statement of Architecture Work

Version 1.1 | 24 December 2026 | Status: signed by the maintainer on 25 December 2026. Section 13, added on
25 December 2026 at the release candidate, is not part of the signed text.

Version 1.0 of this statement (7 December 2026) was signed by the maintainer. This version brings it
up to date with the work done since and with the decisions that changed the plan; it replaces
version 1.0 as the signed plan. Version 1.0 was a working document and
was not published; the changes are listed in section 11.

This statement is the plan of work that takes V.E.R.A. from the development version to a tagged
0.2.0: what is in scope and what is not, where the work started, what is delivered in which block,
who decides at each gate, the constraints, and what has to be true before the release. It describes
work, not the engine; the engine is described in [ARCHITECTURE_DEFINITION.md](ARCHITECTURE_DEFINITION.md).
It carries no evaluation figures: those are in [EVALUATION.md](EVALUATION.md) and nowhere else.

## 1. Purpose

Bring V.E.R.A. from 0.2.0.dev0 to a tagged 0.2.0 whose public statements are backed by measurement
and whose architecture documents describe what exists.

## 2. Baseline

- **Starting point.** The main branch at commit `fd0f8f4` (14 October 2026), version 0.2.0.dev0. It
  is still the head of the main branch; no release has been tagged.
- **Engine version the release documents are checked against.** Commit `b2e8bd4` on the current
  development branch, 21 commits on top of the main branch. The documentation branch adds only
  documents and one corrected package docstring to it. At that point the full test suite passes,
  with one test skipped when the optional MCP SDK is not installed.

## 3. Target architecture: library first

- **For 0.2.0:** the Python library, the `vera` command line and the read-only MCP server
  (`vera-mcp`), checking single English sentences against a corpus in one local SQLite file. The
  core has no runtime dependencies and needs no network to check a sentence.
- **Not scheduled:** the hosted platform of the January 2026 drafts (gateway, interceptor, language
  model wrapper, managed database, dashboards). It is kept on record as a possible later
  architecture; no work in this statement serves it. The drafts themselves are in
  [archive/](archive/README.md).
- **0.2.0 is the existence gate only.** Identity reasoning between differently named things (the
  relations D1 to D4, called the D-Service) is deferred to a later version, and what that version
  will cover is still open.

## 4. In scope

- The architecture documents in markdown in `docs/`, each updated to the engine and carrying its
  status: Architecture Vision, Architecture Definition, Requirements Catalogue, Gap Analysis, Risk
  Register, this statement, the Test Strategy and the 0.2.0 scope statement; with the sentence
  conventions ([SENTENCE_CONVENTIONS.md](SENTENCE_CONVENTIONS.md)) and the evaluation report
  ([EVALUATION.md](EVALUATION.md)).
- An evaluation outside the library: a labelled template set, natural prose sets, and an unseen
  prose set for each round of fixes, scored once and only then used for development.
- Fixes to the engine, made by construction for a sentence form and never for a single sentence,
  in the order the measurements give; any wrong allow is fixed at its root first.
- A trial import of corpus entries from Wikidata, as a throwaway experiment outside the library.
- One evaluation set written by a model from a different family, scored once before the release.
- Public text (README, CHANGELOG, both CONTRIBUTING files, package metadata, examples) brought in
  line with what the engine does and what has been measured.

## 5. Out of scope

- Language model integration, a REST or web API, a safety interceptor, personal data handling,
  dashboards, a hosted service.
- Identity reasoning (the D-Service) and the checking of whole documents or citations. Both are
  planned work for later versions (section 10), not part of 0.2.0.
- Any change to the Wessel 1992 material or the NTP specifications in `docs/Preliminary/`, unless a
  rule is validated again against Wessel and the maintainer decides it.
- New public claims. Text is corrected and narrowed, not expanded.

## 6. Deliverables and gates

Each block ends with a written report, assessed against criteria set for it in advance. The
maintainer signs or sends back; a report that has not been signed says so.

| Block | Deliverable | Gate | Assessed against | State on 24 December 2026 |
|---|---|---|---|---|
| 0 | Baseline note on the starting commit | maintainer closes | three criteria | closed, 7 December |
| 1 | This statement and the Test Strategy; then five further architecture documents | maintainer signs the statement and the Test Strategy; the five follow as drafts | six criteria each | statement 1.0 and Test Strategy signed, 7 December; the five were never signed and are now published in `docs/` as revised drafts |
| 2 | Labelled template set; baseline report | maintainer decides the order of defects | the Test Strategy | accepted, 7 December |
| 3 | First fixes, with a before and after table | maintainer accepts or sends back | results on the held-out part of the template set | accepted, 7 December |
| 3b | Natural prose sets written by models of two other families; fixes | maintainer signs | the block report's criteria | signed, 9 December |
| 3c | Fixes for constructions found in prose, each round scored on an unseen prose set | report at a cap of ten unseen sets | split exit test (section 9) | closed at the cap on 23 December with the exit test not met; report written, not yet signed |
| 3d | Subject extraction and the remaining routes to a wrong allow | report at a cap of six unseen sets | split exit test (section 9) | in progress; one unseen set scored |
| 4 | Corpus trial (Wikidata); scope of the D-Service | maintainer decides scope | scored options | scope ruling made (D-Service deferred), since reopened and open; the corpus trial has not started |
| 5 | Release documentation; the set from another model family; release checklist; Word exports of the documents; tag 0.2.0 | maintainer signs the release checklist and performs the merge and the tag | release conditions (section 9) | documentation in progress on a release branch; the outside set is not yet prepared; the checklist is not yet written |

## 7. Roles

- **The maintainer:** architect, authority on the NTP logic, adjudicator of conventions for reading
  sentences, sole signatory, and the only person who merges into the main branch, creates a tag or
  publishes a package.
- **The AI coding assistant (Claude):** drafts documents, builds and runs the evaluation, writes the
  unseen prose sets in separate runs, proposes labels and fixes, commits and pushes feature branches,
  and reports results with their evidence. It self-assesses each block report against its criteria
  and records it as unsigned; it never signs.
- **Checking of labels:** no second human checker. Labels are derived from formalisations by rule;
  the first prose sets were checked blind by models of other families; conventions are decided by
  the maintainer for a sentence form, never for a single sentence. Questions that need the
  maintainer are queued in writing and decided at a weekly review.

## 8. Constraints

- Public repository under GPL-3.0-or-later.
- Work happens on feature branches. The main branch and tags move only at the release gate and
  only by the maintainer; a repository hook refuses pushes of the main branch and of tags from the
  assistant's environment.
- Measure before quoting a number. A claim is marked as verified with its source, preliminary, or
  inferred. Evaluation figures appear only in [EVALUATION.md](EVALUATION.md), each with its set,
  writer, engine commit and date, and the limitation that one model family wrote, labelled and
  fixed.
- Every public text passes two tests before it merges: would an opponent find an overstatement,
  and would a reasonable reader be misled.
- Fail closed: a check that cannot run counts as a failure, never as a pass.
- Test data contains no real private persons and no real iwi, hapū or rōpū names.

## 9. Acceptance

**Exit test for a block of fixes.** On two consecutive unseen prose sets: no wrong allow on any
sentence form; no wrong verdict on the forms 0.2.0 promises; and refusals on those forms within a
limit fixed in advance. A block that reaches its cap of unseen sets ends with a report whether or
not the test is met.

**Release conditions.** 0.2.0 is tagged when all of the following hold:
1. the current block of fixes is closed, with its report;
2. the evaluation set written by a model from a different family has been scored once, and its
   result is published in [EVALUATION.md](EVALUATION.md) whatever it shows;
3. every documented command and example has been run again at the release commit and the text
   corrected where it differs;
4. the maintainer has signed the release checklist, and performs the merge into the main branch
   and the tag.

Which sentence forms are promised is decided by measurement: a form is promised only if it shows
no wrong verdict and few refusals on the development sets taken together and on every unseen set.
The list is fixed at the release commit; the README gives it.

## 10. Risks and later work

The risks to this plan, with their evidence and response, are in [RISK_REGISTER.md](RISK_REGISTER.md).
Those that bear most on the plan itself:

| Risk | Response |
|---|---|
| The test sentences and their labels share the blind spots of the model family that wrote them | labels derived by rule; checks that need no labels; one set from a model of another family before the release |
| Fixes are tuned to the sets they were developed on | every round is scored on unseen sentences written after it |
| A sentence is allowed through a reading no convention names | each such route is fixed at its root before anything else |
| One maintainer holds every role | written reports and a weekly review; nothing reaches the main branch or a tag without the maintainer |
| The release documents are checked against one engine version and the engine changes before the tag | a final pass at the release commit (release condition 3) |

Planned after 0.2.0, as intentions without dates: identity reasoning (scope open); a document
pipeline that splits a text into claims and checks each; citation checks; a larger corpus. Each
starts with a design note for the maintainer's signature before any code. An experimental claim
extractor (`vera.claim_extractor`) ships with 0.2.0: a first version, unit-tested, never scored on
an unseen set, with no evaluation figures; it looks nothing up and is not joined to the check
pipeline, so each claim it returns still goes to `run()` for its verdict.

## 11. Changes from version 1.0

- **Status.** Version 1.0 was signed on 7 December 2026; this revision is a draft.
- **Baseline.** The starting commit is unchanged; the engine version the documents are checked
  against is added.
- **Gates.** Version 1.0 had one signature per block. Blocks below the release are now
  self-assessed by the assistant and recorded as unsigned until the maintainer signs at a weekly
  review; the release gate still stops for the maintainer.
- **Pushes.** Version 1.0 had the maintainer as the only person who pushes. The assistant now pushes
  feature branches; the main branch and tags stay with the maintainer.
- **Blocks.** Blocks 3b, 3c and 3d were added after the template set alone could not show that
  fixes carry over to natural prose. Each round of fixes is now scored on an unseen prose set.
- **Evaluation.** Added: natural prose sets, unseen sets per round, and one set from a model of a
  different family before the release.
- **Documents.** Eight architecture documents instead of seven (the 0.2.0 scope statement is
  added), plus the sentence conventions and the evaluation report; the January drafts moved to
  `docs/archive/`.
- **Scope.** The scope ruling on D1 to D4 was made (deferred to a later version) and is open again;
  0.2.0 stays the existence gate either way. The document pipeline and citation checks are named
  as later work.
- **Acceptance.** Version 1.0 set no numeric target and left release criteria to be drafted. The
  exit test and the release conditions of section 9 now stand in their place.
- **Removed.** The list of defect candidates from the start of the work (now fixed or re-planned;
  see the [CHANGELOG](../CHANGELOG.md)) and a constraint about the assistant's file permissions that
  no longer applies.

## 12. Review

At the release gate, and whenever a decision changes the scope, the gates or the release
conditions.

## 13. State of the blocks at the release candidate (25 December 2026; not signed)

The status line and the sentence on signature at the top were changed on 25 December only to record
the signature. The table in section 6 gives the state on 24 December. On 25 December:

| Block | State on 25 December 2026 |
|---|---|
| 3c | report signed by the maintainer (24 December) |
| 3d | closed: the exit test of section 9 was met on two consecutive unseen sets (the second and third of six); report signed by the maintainer |
| 4 | the corpus trial (a measured import of the fixture's entities from Wikidata, outside the library) was run and its report signed; the scope of the D-Service is still open |
| 5 | the release candidate is a commit on the release branch; the set from a model of another family was scored once on it and the result is in [EVALUATION.md](EVALUATION.md); the 0.2.0 scope statement is published as a draft in [SCOPE_0.2.0.md](SCOPE_0.2.0.md); the release checklist exists and is being brought up to the candidate; the merge and the tag are the maintainer's |

Release conditions 1 and 2 of section 9 now hold; conditions 3 and 4 are steps of the release
itself. The list of promised forms (section 9, last paragraph) is drawn as
[SCOPE_0.2.0.md](SCOPE_0.2.0.md) describes, and the README gives the same list.
