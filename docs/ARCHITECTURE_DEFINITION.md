# V.E.R.A. Architecture Definition

Version 2.2 | 25 December 2026 | Status: signed by the maintainer on 25 December 2026. Version 2.1 of 24 December brought up to
the release candidate: one-sentence refusal (VERA-008), the claim extractor, the scope statement.

This document describes how V.E.R.A. is built for 0.2.0: what it does for its users, how it stores
evidence, which components it has and which interfaces a caller can rely on. It replaces the January
2026 business, data, application and technology documents, which described a hosted platform that
was not built; they are kept for the record in [archive/](archive/README.md). Every statement about
the engine below was checked by running it or by a named test at the engine version this release is
built from. The vision and principles are in [ARCHITECTURE_VISION.md](ARCHITECTURE_VISION.md); the
sentence conventions the engine follows are in [SENTENCE_CONVENTIONS.md](SENTENCE_CONVENTIONS.md);
the status of every requirement is in [REQUIREMENTS_CATALOGUE.md](REQUIREMENTS_CATALOGUE.md);
the gaps between this design and the engine are in [GAP_ANALYSIS.md](GAP_ANALYSIS.md); the risks
to the release are in [RISK_REGISTER.md](RISK_REGISTER.md); the plan of work towards the release
is in [STATEMENT_OF_ARCHITECTURE_WORK.md](STATEMENT_OF_ARCHITECTURE_WORK.md); how the engine is
tested is in [TEST_STRATEGY.md](TEST_STRATEGY.md); which sentence forms 0.2.0 promises is in
[SCOPE_0.2.0.md](SCOPE_0.2.0.md).

## 1. Business architecture

### 1.1 Capabilities

| Capability | At 0.2.0 | Later |
|---|---|---|
| Existential load analysis (rules R1 to R9) | built | unchanged |
| Reading a sentence into a formula | built: a table of sentence patterns, with a fallback that guesses the subject; the result says when the subject was guessed | wider coverage, measured before it is claimed |
| Existence lookup | built: in a sentence that presupposes existence, the subject and every other name the parser finds are looked up, including names in a removed comma clause | unchanged |
| Two readings | built: default mode follows the rules; strict mode also looks up the names in sentences that presuppose nothing | unchanged |
| Evidence grading | built: each result names its evidence basis (resolvable, named, mixed, none) | unchanged |
| Corpus curation | built: add an entry, import citations from Markdown, import a table of names as candidates, match and promote candidates | a measured trial of a larger import, before anything is built in |
| Identity | reduced form, outside the decision (section 3.5) | the D-Service; what it covers is still open |
| Reasoning record | built: every result carries its rule chain and the steps taken | unchanged |
| Fail closed | built: an unknown name blocks; an unreadable sentence is "not evaluated" | unchanged |
| Splitting text into claims | experimental: `claim_extractor.py` splits text or tool-call JSON into single claims and reads each with the parser; it looks nothing up and is not joined to the pipeline | measured before it is claimed |
| Checking whole documents and citations | not built | planned; a design note comes before any code |
| Language model integration, hosted service, web API | not built | not planned |

### 1.2 Actors

| Actor | What they do |
|---|---|
| Maintainer | Holds the logic, the corpus conventions and the release; there are no separate boards or administrator roles |
| Library user | Calls `VERAPipeline` from Python |
| Command-line user | Runs `vera check` and manages a corpus file |
| MCP client | Calls the read-only tools of `vera-mcp` |
| Contributor | Proposes changes through the public repository |

### 1.3 Process: one sentence

Taken from `vera_pipeline.py`; each branch was exercised.

0. **One sentence.** Input that holds more than one sentence is refused with code VERA-008, in both
   modes, before anything is read (`test_several_sentences_refused`); abbreviations, initials and
   decimals inside one sentence are not boundaries (`test_count_sentences`).
1. **"According to X Y is P" with no comma.** The sentence is cut at each place where a source could
   end. A cut is used only if both the source and the reported subject are corpus names. If no cut
   or more than one cut is confirmed, the result is REFUSAL with code VERA-007.
2. **Parse.** The parser turns the sentence into a formula and extracts its subjects. If it cannot,
   the result is ERROR with code VERA-005, shown on the command line as NOT EVALUATED (exit 2). To
   reach a main clause it may remove an inserted comma clause or an opener; what it removed is
   recorded as a warning, and the names in it are kept.
3. **Names outside the subject.** Capitalised names that the parser did not take as subjects are
   collected.
4. **Loading.** The characteristic analyser applies R1 to R9 and returns e (presupposes existence)
   or n (does not), with its rule chain.
5. **n-type, default mode.** The names of a removed clause are looked up. If one is recorded as not
   existing the result is NOT_EXISTS; if one is unknown, REFUSAL. Otherwise the result is
   NO_CHECK_REQUIRED, and every name that was not looked up is listed in
   `unchecked_entity_candidates`.
6. **e-type, or strict mode.** The subjects (but not the class term of a quantified sentence such as
   "All S are P") and the other names are looked up. Strict mode also looks up every name that the
   name tokeniser finds against the corpus vocabulary; these lookups are added, never substituted,
   so strict mode can only add blocks. A capitalised name cut short at its first lower-case word is
   tried again with the following words ("Blue whale ..."). In a quantified sentence that names
   something, a class term the corpus does not know does not count as an unknown name; with no name
   at all to look up, the refusal stands.
7. **Decision.** Any name recorded as not existing gives NOT_EXISTS. Otherwise any unknown name gives
   REFUSAL (code VERA-006 if the unknown subject is a descriptive noun phrase, otherwise the summary
   cites REF-001). Otherwise an n-type sentence in strict mode gives NO_CHECK_REQUIRED, and an e-type
   sentence gives VERIFIED with its evidence basis.

The identity stub is constructed by the pipeline and is never called in this process.

## 2. Data architecture

### 2.1 Store
One SQLite file per corpus, owned by the user. The schema version is held in `PRAGMA user_version`
and reached by three numbered, append-only migrations. A file from 0.1 is upgraded in place; a file
from a newer version is refused. Without a file, the library uses a small demonstration corpus in
memory, and the MCP server marks every result from it with `"corpus": "demo"`.

### 2.2 Tables
`entities`, `aliases`, `provenance`, `properties`, `identity_relations`, `candidates`, `audit_log`.

### 2.3 Rules the database enforces, and one it does not
- Provenance is of kind `resolvable` (it carries a URL that can be re-read) or `named` (the source is
  identified by name only). The database refuses a resolvable record without a URL
  (`test_corpus.py::test_database_refuses_resolvable_row_without_url`).
- `reliability_score` and identity `confidence` lie between 0 and 1; `verification_method` is
  AUTOMATED, MANUAL or HYBRID; a candidate is open, promoted or rejected.
- A back-reference records where a source was found. It is never evidence.
- Not enforced: the entity `status` column has no constraint. The command line accepts only EXISTS or
  NOT_EXISTS, and UNKNOWN is the answer for a name that is not found, but a direct write to the file
  can store any text.

### 2.4 Entity types
PERSON, PLACE, SUBSTANCE, ORGANISATION, CONCEPT, BIOLOGICAL, THING, EVENT, FICTIONAL, MYTHOLOGICAL,
DOCUMENT.

### 2.5 Matching
A name matches an entity by its canonical name or an alias, ignoring case. Nothing is fuzzy: the
`fuzzy` parameter of `check_existence` is documented in the code as not implemented. Names written
in lower case in a sentence are not recognised as names.

### 2.6 Candidates
Names with no evidence yet, produced by the table importer, with status open, promoted or rejected.
They are matched against the corpus by canonical name or alias, ignoring case.

### 2.7 Audit
Every existence lookup is written to `audit_log` with the run it belongs to, unless the corpus is
opened read-only, in which case nothing is written (`test_cli.py::test_read_only_check_writes_nothing`).
Identity lookups are not logged. The step-by-step reasoning lives in the returned result, not in the
database.

## 3. Application architecture

### 3.1 Components

| Component | Module | Role |
|---|---|---|
| Formula parser | `formula_parser.py` | sentence to formula; subjects; names outside the subject; removed clauses; warnings |
| Characteristic analyser | `krampitz_analyzer.py` | e or n under R1 to R9, with the rule chain |
| Name tokeniser | `name_tokeniser.py` | finds corpus names in a sentence for strict mode |
| Existence service | `e_verification_service.py` | existence lookup, identity, search, corpus writes, candidates |
| Corpus schema | `corpus_schema.py` | migrations |
| Pipeline | `vera_pipeline.py` | the process in section 1.3; the result object |
| Importers | `importers.py` | citations to entities; tables to candidates |
| Command line | `cli.py` | `vera` |
| MCP server | `mcp_server.py` | `vera-mcp`, read-only tools |
| Claim extractor (experimental) | `claim_extractor.py` | text to single claims, each with subjects, names, characteristic and a hedge flag; no lookup; not called by the pipeline |

### 3.2 Outcomes

| Outcome | Meaning | Command line | Exit |
|---|---|---|---|
| VERIFIED | presupposes existence; every name looked up is recorded as existing | ALLOWED | 0 |
| NO_CHECK_REQUIRED | presupposes nothing (default), or presupposes nothing and every name is evidenced (strict) | ALLOWED | 0 |
| REFUSAL | a name could not be found, so the sentence is blocked | BLOCKED | 1 |
| NOT_EXISTS | a name is recorded as not existing | BLOCKED | 1 |
| ERROR | the sentence could not be read (VERA-005) or the run failed | NOT EVALUATED | 2 |

The outcome type also defines PARSE_FAILED; the pipeline of this version reports an unreadable
sentence as ERROR with code VERA-005 instead.

### 3.3 Interfaces a caller can rely on

| Interface | Contract |
|---|---|
| Python | `VERAPipeline(db_path=":memory:", seed=True, read_only=False).run(query, strict=False)` returns a `VerifiedResponse` with `run_id`, `query`, `outcome`, `characteristic`, `subjects`, `subject_guessed`, `unchecked_entity_candidates`, `checked_entity_candidates`, `strict`, `evidence_basis`, `named_only_subjects`, `existence_results`, `audit_trail`, `summary`, `error_code`, `processing_time_ms`; `to_dict()` and `to_json()` give the same fields |
| Command line | `vera check`, `vera identity`, `vera corpus init / stats / lookup / search / add`, `vera import citations / table`, `vera candidates list / match`. Common options `--db`, `--with-demo`, `--json`, `--read-only`; `check` also takes `--audit`, `--strict`, `--require-resolvable`. Exit 0 allowed, 1 blocked, 2 not evaluated. `--json` adds `exit_code` and `held_on_named_evidence` to the result fields |
| MCP | `check_statement` (with `strict` and `require_resolvable`; adds `allowed` and `corpus`), `check_existence`, `resolve_identity`, `search_corpus` (at most 50 results), `corpus_stats` |

These three are the public surface. A change to an outcome, a result field or an exit code is a
breaking change and is called out in the [CHANGELOG](../CHANGELOG.md).

### 3.4 Codes cited in results

| Code | Where | Meaning |
|---|---|---|
| VERA-001 | existence result | name not found in the corpus |
| VERA-005 | pipeline | the sentence could not be read into a formula |
| VERA-006 | pipeline | refusal on a descriptive noun phrase as subject |
| VERA-007 | pipeline | "According to X Y" without a comma could not be split |
| VERA-008 | pipeline | the input holds more than one sentence |
| REF-001 | refusal summary | the fail-closed refusal on an unknown name |

### 3.5 Identity as built
Two names that resolve to the same corpus entity are reported as the same (SAME_AS). Otherwise a
stored relation between the two entities is returned. Otherwise, if both exist as separate records,
they are reported as different (DIFFERENT) at reduced confidence, inferred from the separate records
rather than from a distinguishing property. Otherwise the answer is UNKNOWN. There is no context
parameter, and the indiscernibility relations D1 to D4 are not evaluated. Identity is not part of the
decision on a sentence.

## 4. Technology architecture
Python 3.10 or later (`requires-python`), tested on 3.10 to 3.13 by GitHub Actions. Standard library
only in the core (`dependencies = []`); the optional extra `mcp` installs the MCP SDK for the server.
SQLite for the corpus. Tests with pytest. Distribution name `vera-ntp`, version taken from
`vera.__version__`. Two console scripts: `vera` and `vera-mcp`. A publishing workflow exists; a
release is published only when the maintainer tags it.

## 5. What 0.2.0 changes
The components and interfaces are those of 0.1 with additions: strict mode, the lookup of every name
in a sentence that presupposes existence, the names of removed clauses, more sentence forms read by
the conventions in [SENTENCE_CONVENTIONS.md](SENTENCE_CONVENTIONS.md), the `subject_guessed` and
`checked_entity_candidates` fields, the read-only mode, the one-sentence refusal (VERA-008) and the
experimental claim extractor. The [CHANGELOG](../CHANGELOG.md) lists
each change and what a user sees differently. Engine changes are measured by an evaluation outside
the library, described in [EVALUATION.md](EVALUATION.md).

## 6. Deferred and planned
- **Deferred, not scheduled:** the January 2026 hosted platform (gateway, safety interceptor, data
  anonymisation, language model wrapper, PostgreSQL with vector search, web endpoints, dashboards, a
  corpus at Wikidata scale). Its documents are in [archive/](archive/README.md).
- **Planned, as intentions:** the D-Service (scope open); a document pipeline that splits a text into
  claims and checks each, with one audit record per document; citation checks; a measured trial of a
  larger corpus import. Each starts with a design note, not code. (The evaluation set written by a
  model from another family, planned in version 2.1, has been scored once; see
  [EVALUATION.md](EVALUATION.md).)

## 7. Open design questions
- The pipeline constructs an identity stub that it never calls. Whether 0.2.0 should call identity
  resolution at all, or drop the stub, is open.
- Two outcome names exist for an unreadable sentence (PARSE_FAILED, defined but unused, and ERROR
  with VERA-005, used). One of them should go.
- The summary of an n-type result says the statement is "logically valid regardless of whether
  subjects exist". The intended meaning is that it presupposes no existence; the wording should say
  that.
- Result objects still carry stored `confidence` and `reliability_score` values. No verdict depends
  on them; whether they belong in the public result is open.
