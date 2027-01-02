# Changelog

All notable changes to V.E.R.A. are recorded in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-25

0.2.0 is an existence gate for single English sentences: it decides whether a sentence presupposes
that something exists and, if so, whether the corpus has evidence that it does. It does not check
whether a predicate is true, and it does not reason about identity between differently named
things.

### Added
- **`vera` command line**: `check`, `identity`, `corpus init | stats | lookup | search | add`,
  `import citations | table` and `candidates list | match`. Exit code 0 means allowed, 1 blocked,
  2 not evaluated.
- **`vera check --strict`** and `VERAPipeline.run(sentence, strict=True)`: every named entity is
  looked up, even in a sentence that presupposes no existence (a conditional, "it is not the case
  that ...", a denial). The default mode follows Wessel's rules and looks nothing up for such a
  sentence. In strict mode the names found in the sentence are added to the lookups, never put in
  place of one, so strict mode can only turn an allow into a block. The MCP tool
  `check_statement` takes the same `strict` flag.
- **Every name in an existentially loaded sentence is looked up**, not only the grammatical
  subject: "According to X, Y is P" checks both X and Y, and a name in a second clause is checked
  too. The result lists these names in `checked_entity_candidates`; names that were seen but not
  checked (default mode, sentence not loaded) stay in `unchecked_entity_candidates`.
- **`subject_guessed`** on every result (Python, `--json`, MCP): true when no sentence pattern
  matched and the subject was taken from the fallback guess. Information for the caller; the
  verdict does not depend on it.
- **`strict`** on every result, saying which mode produced it.
- **`vera import citations`**: builds a corpus from numbered references (`[N] Publisher. "Title."
  Date. URL`). Publisher and document become entities with resolvable provenance; the citing file
  is recorded as the back-reference, never as the evidence. A link to a front page counts for the
  publisher, not the document. Self-citations (`--self`), links the author marked as unverified,
  and lines with no URL or no title are refused with the reason, the file and the line.
- **`vera import table`**: a Markdown table column becomes candidates only, never evidence;
  `vera candidates list | match` inspects them.
- **`vera-mcp`**: an MCP server over stdio with `check_statement`, `check_existence`,
  `resolve_identity`, `search_corpus` and `corpus_stats`. It writes nothing except the corpus's
  audit log. Works with the MCP SDK 1.x and 2.x; install with the `mcp` extra.
- **`--read-only`**: opens the corpus without writing (no audit log), for a file on a share that
  cannot take SQLite writes. A corpus that cannot be read or written gives "not evaluated"
  (exit code 2), never a verdict.
- **One sentence per check.** Input that holds more than one sentence is refused with error code
  VERA-008 (exit code 1), instead of being read as one formula that could leave the names of the
  later sentences unchecked. Check each sentence on its own.
- **`vera.claim_extractor`** (experimental: a first version, unit-tested, never scored on an
  unseen set, no evaluation figures of its own): `ClaimExtractor().extract(text)` splits text, or JSON returned by a
  tool call, into claims and reports for each its subjects, every proper name in it, its
  characteristic (e or n), whether it needs an existence check, and whether it is hedged
  (information only). It reads each sentence with the engine's own parser, skips questions, and
  looks nothing up: pass each claim to `vera check` or `VERAPipeline.run()` for a verdict.
- **`evidence_basis`** on every result (resolvable, named, mixed, none), and
  `vera check --require-resolvable`, which blocks a VERIFIED result whose only evidence is a source
  identified by name, with nothing to re-read.
- **Sentence forms read by written conventions**, each with tests. Among them:
  - "X is not a P", "X was never P", "X is no longer P", "X and Y have never P": a denial of a
    property, still existentially loaded, so X is checked.
  - Reported speech in its usual shapes ("According to X, A", "A, according to X", "As X notes, A",
    "A is said by X to P", "A, as X confirms / makes clear / reports", also with "has": "A, as X
    has made clear", "As X has noted, A"): the source and the reported subject are both checked.
    The source of "A, as X confirms" may be any phrase, a description or a quantified phrase
    included ("as every handbook confirms"), and it is looked up like a name. "According to X Y is P" without a comma is split only where
    exactly one split gives two corpus names; otherwise it is refused (error code VERA-007).
  - Conditionals with or without "then", and "P unless Q", loaded or not by Wessel's rule R6.
  - "Neither X nor Y is P" over names: both are checked.
  - "Only X is P": X is P and nothing else is; loaded, X is checked. "Unlike X, Y is not P": both
    X and Y are checked.
  - "A; B" is a conjunction of two clauses, so a semicolon ends a conditional's consequent: in
    "If X exists, it is a P; Y is a Q" the second clause is loaded and Y is checked.
  - "A, but B" is the conjunction of A and B, read like "A and B": "Aspirin is an analgesic, but
    Zarkonite is a mineral." checks both names.
  - Quantified subjects: "Some", "Most", "Many", "Several", numerals and "At least n" are loaded;
    "All", "No", "Few", "At most n", "Fewer than n" and "Nobody / No one" are not. In default mode
    a name inside such an unloaded clause is not looked up ("Few readers have finished the story of
    Captain Nemo." is allowed, the name reported as not verified); strict mode looks it up. "Most of the S"
    and similar read as the plain quantifier. A class term ("scientists") is not looked up as an
    entity; the names in the sentence still are.
  - Denials of existence ("X does not exist", "X is not real", "X is not a real N", "There is no P
    called X", "X exists only in fiction"): not loaded, and allowed in the default mode; strict
    mode checks the name. In default mode a name that is only denied, in one conjunct, is not
    looked up: "Hogwarts is not real, and Aspirin is an analgesic." is decided on Aspirin alone.
    A later predication on the denied name, by a pronoun or an understood subject, is loaded and
    the name is checked: "Sherlock Holmes does not exist, and the Board lists him as a detective."
    is NOT_EXISTS.
  - Concessive and fronted openers ("Although A, B", "Despite ...") are removed when they name
    nothing, with a warning that the removed part was not parsed.
- **Names in removed text are checked.** When the parser removes a clause to reach the main
  clause, the names that stood only in the removed text are looked up, even when the main clause
  presupposes nothing: "Hogwarts does not exist, but Gandalf is a wizard." is no longer allowed
  with Gandalf unchecked.
- **A sentence-case name is extended to a corpus name**: when "Blue whale" is cut to "blue", the
  lookup retries with the following lower-case words and takes the first corpus hit.
- **Macron-insensitive and full Unicode case matching** of names: "Otepoti" finds the entry
  "Ōtepoti", and a name that begins with a macronised capital is found. Other diacritics still
  distinguish names. An all-capitals corpus name ("WHO") matches only in capitals.
- `resolve_identity`, `search_entities`, `add_property` and `add_identity_relation` on the corpus
  service; `EVerificationService` and `VERAPipeline` take `seed=False` for a corpus of your own.
- CI on Python 3.10 to 3.13, including an install-and-import check from outside the source tree
  and a build check. The suites embedded in `krampitz_analyzer` and `e_verification_service`, and
  both demos, run under pytest.

### Changed
- **Outcomes.** `VERAPipeline.run()` returns one of VERIFIED, NO_CHECK_REQUIRED, NOT_EXISTS,
  REFUSAL, PARSE_FAILED or ERROR (`VerificationOutcome`). 0.1.0's `verify()` returned VERIFIED,
  REFUSED, UNCERTAIN, VACUOUS, SKIPPED or PARSE_ERROR. A subject the corpus does not know now
  blocks (REFUSAL) instead of passing as UNCERTAIN, and there is no VACUOUS pass for a universal
  about a non-existent subject: a universal is not loaded and needs no lookup (rule R8 with R6).
- **"X is not P" is existentially loaded** (Wessel's inner negation). "Sherlock Holmes is not a
  detective" is blocked like the affirmative; "It is not the case that ..." (outer negation) is not
  loaded and is allowed without a lookup.
- **One E! Corpus.** `e_corpus.py` and `e_verification_service.py` were two implementations with
  different schemas. They are merged into `e_verification_service.py` on one schema in
  `corpus_schema.py`, applied by numbered migrations (`PRAGMA user_version`). A v0.1 corpus file is
  upgraded in place; a file from a newer version is refused. `e_corpus.py`'s checks are ported to
  `tests/test_corpus.py`.
- Provenance records whether a source is **resolvable** (carries a URL) or **named** (identified
  by name only), and may carry a `back_reference` (where the source was found, never evidence).
  Both rules are enforced by the database as well as by `add_entity`.
- The summary for a sentence with names outside the subject now says which names were looked up,
  instead of calling multi-entity checking a research problem.
- The version is single-sourced from `vera.__version__` (now `0.2.0`). Author contact is
  andreas@thehambergerreport.com.
- The package docstring no longer says that V.E.R.A. eliminates hallucinations. It reduces one
  kind of error: talking about things that are not there as if they were.
- README rewritten for 0.2.0; CONTRIBUTING rewritten to match (setup, what a change must show,
  sentence conventions, test data, writing rules).
- Package metadata: the licence is given as the SPDX expression `GPL-3.0-or-later` (with
  `LICENSE` as the licence file) instead of the table form that setuptools is withdrawing, and the
  build needs setuptools 77 or later. The package description no longer says "AI Hallucination
  Prevention"; it calls V.E.R.A. an existence gate.
- `python -m vera.demo_first_query` describes each of its five sentences without claims the engine
  does not make, and no longer crashes on a console that cannot print UTF-8 (unprintable logic
  symbols are shown as `?`). Module docstrings describe the pipeline as it runs, without the
  "triple-layer" identity service, which is not implemented.
- `docs/README_krampitz.md` describes the analyser as it is (no "triple-layer" system, no REST
  endpoint, no test count), with an example that runs; `KrampitzAPI` is documented as an
  in-process dictionary call, not a web API.
- The README's lists of promised, handled and declined sentence forms are redrawn from every
  measured set, including the set written by a model of another family, and explained in the new
  `docs/SCOPE_0.2.0.md`. Quantified subjects and "neither ... nor" / "only" are now the promised
  forms; negated predications, definite-description subjects and passive, perfect and modal forms
  move to "handled, with frequent refusals"; denials of existence stay declined. The lists follow
  reading (iv), the most cautious reading of the measurements, as decided by the maintainer on
  25 December 2026.

### Fixed
- A statement resting only on a named source was reported as "confirmed to exist". It now reads
  "VERIFIED ON NAMED EVIDENCE" and says the existence is attested, not confirmed.
- `import vera` failed on any installed copy: three modules used bare imports that only resolved
  from inside `src/vera`. They are relative now.
- The shipped test file could not be collected (the package did not export `Predicate` and the
  other formula classes it imports).
- `pip install` put a `vera` command on the path pointing at a `vera.cli` module that did not exist.
- Logic symbols in the Krampitz analyser and the parser were double-encoded (`âˆ§` for `∧` and so
  on).
- `examples/demo_basic.py` imported names that never existed (`VerificationStatus`,
  `pipeline.verify`).
- The Zeus test entity carried the alias "Jupiter", which would have made the planet NOT_EXISTS.
- A citation with an italic title and no URL crashed the importer.
- The subject was the first word of the sentence when no pattern matched; it is now the noun phrase
  before the first auxiliary, "X's N" reduces to X, and "X and Y" checks both.
- "was founded in X and later renamed Y" was split into two clauses with no subject in the second.
- Several routes by which a sentence about an unknown or non-existent entity was allowed: a reported
  denial ("X is not real, according to Y"), a named "never" sentence after a comma clause, and a
  trailing "as X makes clear" or "as X has made clear" whose names went unchecked, a clause after
  a semicolon read as part of a conditional, and "no ... as X" read as a denial that X exists
  without the word "such" ("There was no doubt as Hogwarts grew that ..."). Each now blocks unless
  the corpus evidences the names. "There is no such P as X" is still a denial of existence.
- On a console that cannot print UTF-8, `vera check` stopped with an encoding error after the
  verdict line when the output held logic symbols, and exited 1 even for an allowed sentence;
  `--json` printed nothing. Text output now shows such symbols as `\u` escapes, and `--json`
  prints valid JSON with non-ASCII characters escaped; the exit code matches the verdict.

### Removed
- `e_corpus.py` (merged into `e_verification_service.py`, see Changed).
- `VERAPipeline.verify()` and `VerificationStatus` (replaced by `run()` and `VerificationOutcome`).
- From the planned list: the FastAPI REST server and the Claude API integration. Neither exists, and
  neither is planned for a version. See "What changed and why".
- The optional extras `api` (FastAPI, uvicorn, pydantic), `database` (PostgreSQL, SQLAlchemy),
  `wikidata` (requests, SPARQLWrapper) and `llm` (anthropic). No code in the package used them;
  installing them added nothing V.E.R.A. could do. `all` now means `dev` and `mcp`.

### Known limits in 0.2.0
- It checks existence, not truth: "Aspirin is a planet." is allowed when the corpus has Aspirin.
- **Wrong allows in the default mode** (found after the release, added here on 3 January 2027). Some
  sentences first deny that a thing exists and then presuppose it, or report the denial. The denied
  name should be looked up, as the entries above say, but in these shapes the default mode allows the
  sentence without doing so:
  - two named sources: "Zarkonite does not exist, as Socrates and Aristotle confirm."
  - a plural source: "Zarkonite does not exist, as most handbooks confirm."
  - "but" and a pronoun: "Sherlock Holmes does not exist, but he is a famous detective."
  - "although" or "though" and a pronoun, possessives included: "Sherlock Holmes does not exist,
    although he is a famous detective.", "Sherlock Holmes does not exist, although his address is
    well known."

  **Until 0.2.1, use `vera check --strict`** (`strict=True` in Python, `strict` in the MCP tool) on
  text that may hold such sentences: it blocks every example above. A fix for these four shapes is
  planned for 0.2.1. Similar sentences with "yet", "while" or "however", or with "show" in place of
  "confirm", are also allowed in the default mode and blocked in strict mode. How they should be read
  is not settled, so 0.2.1 may still allow them.
- **A gap in strict mode** (added on 3 January 2027). After a denial of existence, "but" followed by a
  clause that presupposes nothing leaves the denied name without a lookup in strict mode too:
  "Sherlock Holmes does not exist, but no map shows him." is allowed in both modes. With "and" or
  "although" in place of "but", strict mode blocks it.
- Many bare plural generics ("Birds fly.") are refused, although they presuppose no existence.
- A name written in lower case outside the subject is not looked up ("Aspirin is more effective
  than zarkonite." is allowed on Aspirin alone).
- Weak and strong indiscernibility (Wessel's D1 to D4) are not implemented; `vera identity` reports
  a shared corpus record as the same entity without further reasoning.
- The engine's message for a sentence that is not loaded says "logically valid"; it means only that
  the sentence presupposes no existence. V.E.R.A. does not judge validity.

### What changed and why

Built from our full review of the 2026 articles, architecture documents and session notes
(completed 24 December 2026).

Between January and June 2026 the TOGAF architecture documents, the 0.1 materials and the
V.E.R.A. Saturday articles described more than the code ever held. 0.2.0 states what the code
does, and every such statement is backed by a test or a command run on the release commit. What
was described and is not in 0.2.0:

- **A hosted platform.** The January documents describe six services in six Docker containers
  talking HTTP, a FastAPI server, PostgreSQL with pgvector, observability dashboards (among them a
  "Hallucination Index"), a circuit breaker, and anonymisation of personal data before a language
  model sees it. None of it was built. 0.2.0 is a library, a command line and a local MCP server on
  SQLite. Dropped for now; no version is promised. The January documents will be kept in
  `docs/archive/` for the record.
- **A language model in the pipeline.** The documents describe a model-based parser and a Claude
  API integration. The parser is deterministic pattern code, and V.E.R.A. wraps no model. Replaced.
- **Identity (the D-Service, D1 to D4).** The 0.1.0 entry below says `resolve_identity()`
  implemented D1 to D4. It matched names through aliases and reported the D-relation labels; the
  relations themselves were never computed, and the D-Service in the pipeline is a stub. Deferred
  to a later version; its scope is still open.
- **Other parts of the logic.** The hexadecagon of judgements, strict and lax consequence, definite
  descriptions as primitive terms, context-bound identity and the axiom of indiscernibility of
  identicals were described for later phases and are not implemented. A definite description is
  looked up as written, like a name. Deferred.
- **Wikidata.** A corpus loaded from Wikidata was described, in one article as already loaded. No
  Wikidata import exists. It remains an intention. The corpus is a small built-in demonstration
  corpus or a file you build; entries may carry Wikidata identifiers, but nothing is fetched.
- **Checking facts, reasoning and whole outputs.** Some articles said V.E.R.A. catches wrong
  predicates, dates and editions, checks a reasoning chain, or checks every claim in a model's
  output. It checks one sentence at a time, and only whether the things the sentence names are
  evidenced: "Aspirin is a planet." is allowed when the corpus has Aspirin. Checking predicates
  and whole documents is outside 0.2.0; document and citation checks are planned work.
- **No score.** Articles said a verdict carries no confidence score. The verdict depends on no
  score, but the JSON output and the audit trail show the corpus's confidence and reliability
  values for each entry. They are kept as information.
- **"n" glossed as "valid".** Articles and the engine's own message for a sentence that is not
  existentially loaded described it as logically valid, necessary or certain. Under Wessel's rules
  n means only that the sentence presupposes no existence. The documentation now says so; the
  engine message is listed under Known limits until it is reworded.
- **Claim extraction.** From April 2026 the articles promised a claim extractor, and Episode 21
  (June 2026) described `claim_extractor.py` version 0.1.0 as shipping in this repository. It was
  never committed before 0.2.0: the repository has no commit between 16 March and 7 July 2026, and
  no such file exists in any commit. 0.2.0 carries the first committed version,
  `vera.claim_extractor`. It keeps the class names and fields recorded for Episode 21, replaces
  its six regular expressions with the engine's own parser, checks hedged sentences like any
  other, and looks nothing up itself. It is marked experimental: unit-tested, never scored on an
  unseen set. Replaced by a new version.
- **The hedge filter.** Episode 21 (June 2026) described a filter that set aside modal and hedged
  sentences ("might", "may", "reportedly") instead of checking them. 0.2.0 has no such filter: a
  hedged sentence is read and checked like any other, and the hedge is information only. "Sherlock
  Holmes might be a detective." is blocked as NOT_EXISTS, and "Aspirin is reportedly an
  analgesic." is allowed as VERIFIED. Replaced.
- **The date of 0.1.0.** The 0.1.0 entry below is dated 30 January 2026 and is kept as written at
  the time. The articles announced the release of version 0.1 on 11 April 2026.
- **Figures.** Test counts, requirement counts, scores and percentages about V.E.R.A. were quoted
  in the articles and in earlier documents without a measurement we can find or repeat. They have
  been removed and are not repeated here. This includes two percentage figures for the effect of
  checking, first published in an article of 4 July 2026 and repeated in later articles: they were
  quoted without a measurement, none was found anywhere we searched, and they are withdrawn. The
  test counts in the 0.1.0 entry below are removed for
  the same reason: the shipped test file could not even be collected (see Fixed). Figures about
  0.2.0 appear only in [docs/EVALUATION.md](docs/EVALUATION.md), each with its set, date, engine
  commit and limits.
- **"Eliminates hallucinations."** The package docstring and the package README said so; the
  articles say it does not. Both are corrected, and no public file in this release makes the claim.

## [0.1.0] - 2026-01-30

Kept as written at the time, except that the test counts are removed (see "What changed and why"
under 0.2.0) and three corrections are marked.

### Added
- **Layer 1: Krampitz Load Analyzer**
  - Implemented R1-R9 existential loading rules from Wessel (1992)
  - Formula AST: Predicate, Negation, Conjunction, Disjunction, Implication, Biconditional, Universal, Existential
  - Inner negation support for precise NTP semantics
  - Test suite

- **Formula Parser**
  - Natural language to NTP formula conversion
  - Pattern-based parsing for common statement types
  - Support for: universal, particular, singular, conditional, existence claims
  - Recursive parsing for compound statements
  - Test suite

- **Layer 2: E! Verification Service**
  - SQLite-based E! Corpus schema (PostgreSQL compatible) (correction, 0.2.0: no PostgreSQL
    driver or test exists in the repository; the corpus is SQLite only)
  - Entity, Alias, Provenance, Property, IdentityRelation tables
  - exists() API with fuzzy matching and alias support
  - resolve_identity() implementing D1-D4 relations (correction, 0.2.0: alias matching with
    D-relation labels; the relations were not computed)
  - Test data seeding with philosophical examples
  - Test suite

- **Integrated Pipeline**
  - VERAPipeline combining all components
  - Complete verification flow: Parse → Analyze → Verify → Result
  - Human-readable reasoning chains
  - Verification statuses: VERIFIED, REFUSED, UNCERTAIN, VACUOUS, SKIPPED
  - Integration test suite

- **Documentation**
  - TOGAF ADM architecture documents (Phase A, B, C/D)
  - NTP formal specification with validated rules
  - Hexadecagon diagram documentation
  - README with usage examples

### Technical Notes
- Pure Python implementation (no external dependencies for core)
- In-memory SQLite for testing, file-based for persistence
- Designed for Claude API integration (planned) (correction, 0.2.0: no longer planned)

## [0.0.1] - 2026-01-28

### Added
- Initial project structure
- TOGAF Phase A Architecture Vision document
- NTP rule extraction from Wessel (1992)
- Project handover documentation

---

## Version history summary

| Version | Date | Highlights |
|---------|------|------------|
| 0.2.0 | unreleased | Existence gate: command line, MCP server, one versioned corpus, strict mode, sentence forms by written conventions |
| 0.1.0 | 2026-01-30 | Prototype: Krampitz analyser, E! Corpus, pipeline |
| 0.0.1 | 2026-01-28 | Project inception, architecture documents |

Repository: <https://github.com/andreas-linux/vera>
