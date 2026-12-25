# V.E.R.A.: Verified Existence and Reason Architecture

V.E.R.A. is a Python library and command line tool that checks one thing about a sentence before
anyone relies on it: whether the sentence presupposes that something exists, and if so, whether a
corpus of evidence says that thing exists. It applies the existential-loading rules of Horst
Wessel's Non-Traditional Predication theory (Wessel 1992), which separate saying what a thing is
like (predication) from saying that it is (existence). It returns a verdict, allowed or blocked,
with the reason and the evidence behind it, never a score.

V.E.R.A. is not a language model and does not wrap one. It does not check whether a property is
true of a thing; it checks whether the thing the sentence talks about is evidenced. It reduces one
kind of error (talking about things that are not there as if they were); it does not eliminate
hallucinations.

## What it does today, and what it declines

0.2.0 is an existence gate for single English sentences. Its promise is: no wrong verdict on the
sentence forms below, and a refusal, never a guess, when it cannot decide.

- **Promised forms.** Quantified subjects ("All S", "Some S", "Most S", "Few S", "No S", "Nobody",
  numerals such as "Twelve S" or "At most n S"); "neither ... nor" and "only". Many bare plural
  generics ("Birds fly.") are still refused; that refusal is counted against this form.
- **Handled, with frequent refusals.** Existence claims, reported speech ("According to X, ..."),
  conditionals and "unless", negated predications ("X is not a P", "X was never P"), sentences
  that open with a fronted phrase, sentences whose subject is a definite description ("The N
  ...", looked up like a name and refused unless the corpus has an entry for it), coordination
  ("and", "or", "but", "unlike"), passive, perfect and modal forms, simple predications and
  comparisons. No wrong verdict was measured on these forms, but each was refused too often on at
  least one set to be promised.
- **Declined for now.** Denials of existence ("X does not exist", "There is no P called X"). The
  engine still fails closed on them, but it can block a sentence that should be allowed, and we
  do not promise this form.
- **Not in 0.2.0 at all.** Checking predicates, identity reasoning between differently named
  things (the D-Service), checking whole documents or a language model's output, any hosted
  service or web API.

These lists follow reading (iv), the most cautious reading of the measurements, as decided by the
maintainer on 25 December 2026. How forms are sorted, and what each list covers, is in
[docs/SCOPE_0.2.0.md](docs/SCOPE_0.2.0.md). How the engine is evaluated, and the figures we have,
are in [docs/EVALUATION.md](docs/EVALUATION.md). The figures for each form behind these lists are
not yet published.

## Five-minute start

V.E.R.A. needs Python 3.10 or later and has no runtime dependencies. From a copy of this
repository:

```
pip install -e ".[test]"
```

Without `--db`, V.E.R.A. uses a small built-in demonstration corpus and says so on the first line.

A sentence about something the corpus has evidence for is allowed (exit code 0):

```
$ vera check "Aspirin is an analgesic."
Using the built-in demonstration corpus (no --db or VERA_DB given).
ALLOWED  VERIFIED
  Statement:      Aspirin is an analgesic.
  Characteristic: e
  Evidence:       resolvable
  E!(aspirin) = EXISTS  [resolvable: https://list.essentialmedicines.who.int/]
  VERIFIED: All subjects ['Aspirin'] confirmed to exist in the E! Corpus. Formula characteristic: e. Predication is grounded in verified existence.
```

A sentence about something the corpus does not know is refused (exit code 1):

```
$ vera check "Zarkonite is a rare mineral."
Using the built-in demonstration corpus (no --db or VERA_DB given).
BLOCKED  REFUSAL
  Statement:      Zarkonite is a rare mineral.
  Characteristic: e
  E!(zarkonite) = UNKNOWN
  FAIL-SAFE REFUSAL (REF-001): The subject(s) ['zarkonite'] could not be verified in the E! Corpus. V.E.R.A. cannot assert properties about entities whose existence is unconfirmed. Integrity over answers.
```

A sentence about something the corpus records as not existing is blocked with its evidence:

```
$ vera check "Sherlock Holmes is a detective."
Using the built-in demonstration corpus (no --db or VERA_DB given).
BLOCKED  NOT_EXISTS
  Statement:      Sherlock Holmes is a detective.
  Characteristic: e
  Evidence:       resolvable
  E!(sherlock holmes) = NOT_EXISTS  [resolvable: https://en.wikipedia.org/wiki/Sherlock_Holmes]
  EXISTENCE FIREWALL: The subject(s) ['sherlock holmes'] are confirmed NOT to exist in the E! Corpus. Any predication about a non-existent entity is a hallucination under NTP. Query rejected.
```

A conditional presupposes no existence, so by default nothing is looked up. `--strict` checks
every named entity anyway:

```
$ vera check "If Sherlock Holmes were real, he would live in London."
Using the built-in demonstration corpus (no --db or VERA_DB given).
ALLOWED  NO_CHECK_REQUIRED
  Statement:      If Sherlock Holmes were real, he would live in London.
  Characteristic: n
  Not checked:    London
  Formula '(Real(sherlock holmes) ⊃ WouldLiveInLondon(he))' is n-type (no existence presupposition). No E! verification required. Statement is logically valid regardless of whether subjects exist. NOTE: embedded entity candidate(s) detected and NOT verified: ['London'].

$ vera check --strict "If Sherlock Holmes were real, he would live in London."
Using the built-in demonstration corpus (no --db or VERA_DB given).
BLOCKED  NOT_EXISTS
  Statement:      If Sherlock Holmes were real, he would live in London.
  Characteristic: n
  Evidence:       resolvable
  E!(sherlock holmes) = NOT_EXISTS  [resolvable: https://en.wikipedia.org/wiki/Sherlock_Holmes]
  E!(he) = UNKNOWN
  E!(London) = UNKNOWN
  STRICT MODE (statement is n-type; blocked because a named entity is not evidenced). EXISTENCE FIREWALL: The subject(s) ['sherlock holmes'] are confirmed NOT to exist in the E! Corpus. Any predication about a non-existent entity is a hallucination under NTP. Query rejected. Names outside the extracted subject(s) were also looked up: ['London'].
```

The default mode follows Wessel's rules: a sentence that presupposes nothing is allowed without a
lookup. Strict mode is for a gate that must not let any unevidenced name through, whatever the
sentence presupposes. (The engine's message "logically valid" above means only that the sentence
carries no existence presupposition; V.E.R.A. does not judge validity.)

## How it decides

Every sentence is parsed into a formula, and the formula is given a characteristic: **e**
(existentially loaded: it presupposes that its subjects exist) or **n** (not loaded). Only an
e-type sentence needs evidence. The characteristic follows Wessel's rules R1 to R9:

| Rule | Formula | Characteristic |
|---|---|---|
| R1 | elementary predication P(a) | e |
| R2, R3 | outer negation ~A ("it is not the case that A") | the opposite of A's |
| R4 | A ∨ B | e only if both A and B are e |
| R5 | A ∧ B | e if either A or B is e |
| R6 | A ⊃ B | e only if A is n and B is e |
| R7 | A ≡ B | n when both sides have the same characteristic |
| R8 | ∀x A, ∃x A | as A |
| R9 | a definition | its biconditional must be n |

Wessel also distinguishes outer negation from inner negation: "Sherlock Holmes is not a
detective" denies a property of Sherlock Holmes and is still loaded (blocked above for the same
reason as the affirmative), while "It is not the case that Aspirin is an analgesic" is not loaded
(R2) and is allowed without a lookup.

The verdicts:

| Outcome | Meaning | `vera check` exit code |
|---|---|---|
| VERIFIED | e-type, every subject evidenced as existing | 0 (allowed) |
| NO_CHECK_REQUIRED | n-type, nothing presupposed (default mode) | 0 (allowed) |
| NOT_EXISTS | a subject is recorded as not existing | 1 (blocked) |
| REFUSAL | a subject is not evidenced either way, or cannot be looked up; or the input holds more than one sentence (error code VERA-008) | 1 (blocked) |
| ERROR | the sentence could not be read (error code VERA-005) | 2 (not evaluated; treat as blocked) |

V.E.R.A. fails closed: a check that cannot run blocks. Add `--require-resolvable` to block a
VERIFIED result whose evidence is a source identified only by name, with nothing to re-read.
`--audit` prints every step with the rule applied, and `--json` gives the result in machine-readable
form. The JSON and the audit trail also show the confidence and reliability values stored with
each corpus entry; no verdict depends on them.

## The corpus, and loading your own

The verdict is only as good as the corpus. The demonstration corpus holds a handful of entries for
trying the tool; it is not a knowledge base. Build your own, with a source for every entry:

```
$ vera --db corpus.db corpus init
created corpus corpus.db: schema v3, migrations applied [1, 2, 3]; 0 entities
$ vera --db corpus.db corpus add "Wainuiomata" --type PLACE --status EXISTS --url https://en.wikipedia.org/wiki/Wainuiomata
added Wainuiomata as ent-a15dcfb66933
$ vera --db corpus.db check "Wainuiomata is a valley."
ALLOWED  VERIFIED
  Statement:      Wainuiomata is a valley.
  Characteristic: e
  Evidence:       resolvable
  E!(wainuiomata) = EXISTS  [resolvable: https://en.wikipedia.org/wiki/Wainuiomata]
  VERIFIED: All subjects ['Wainuiomata'] confirmed to exist in the E! Corpus. Formula characteristic: e. Predication is grounded in verified existence.
```

(The entity id differs on every run.) `corpus add` takes `--named-source` instead of `--url` for a
source known only by name, and `--alias` for other names of the same entity. `vera import
citations` builds entries from numbered references in your own writing (`[N] Publisher. "Title."
Date. URL`), and `vera import table` takes a Markdown table column as candidates, which are never
treated as evidence. `vera corpus stats | lookup | search` inspect a corpus; set `VERA_DB` instead
of passing `--db` each time.

## Command line, Python and MCP

The command line has `check`, `identity`, `corpus`, `import` and `candidates`; `vera --help` and
`vera <command> --help` describe each.

From Python:

```
$ python -c "from vera import VERAPipeline; p = VERAPipeline(); r = p.run('Zarkonite is a rare mineral.'); print(r.outcome.value, r.characteristic, r.subjects); r2 = p.run('Aspirin is an analgesic.'); print(r2.outcome.value, r2.evidence_basis); p.close()"
REFUSAL e ['zarkonite']
VERIFIED resolvable
```

`VERAPipeline(db_path="corpus.db", seed=False)` uses your own corpus instead of the demonstration
one; `run(sentence, strict=True)` is strict mode.

`vera.claim_extractor` splits longer text, or JSON returned by a tool call, into single claims.
It is experimental in 0.2.0: a first version, covered by unit tests but never scored on an unseen
set, and it has no evaluation figures of its own. It reads each sentence with the same parser, reports its subjects, its names, its characteristic
and whether it needs an existence check, skips questions, and looks nothing up; each claim then
goes to `run()` for its verdict:

```
$ python -c "from vera import ClaimExtractor; r = ClaimExtractor().extract('Aspirin is an analgesic. Sherlock Holmes might live in London. It is not the case that Zarkonite is a mineral. Is Aspirin a planet?'); [print(c.claim_id, c.characteristic, c.requires_e_check, c.names, c.hedged) for c in r.claims]; print('skipped:', r.skipped_lines)"
CLM-0001 e True ['Aspirin'] False
CLM-0002 e True ['Sherlock Holmes', 'London'] True
CLM-0003 n False ['Zarkonite'] False
skipped: ['Is Aspirin a planet?']
```

A hedge ("might", "reportedly") is recorded but changes nothing: the hedged sentence is checked
like any other.

V.E.R.A. also runs as an MCP server over stdio, so an MCP client can check a statement or a name
before asserting it. It needs the MCP SDK, installed with the `mcp` extra; the server is
read-only apart from the corpus's audit log, and offers `check_statement`, `check_existence`,
`resolve_identity`, `search_corpus` and `corpus_stats`.

```
$ vera-mcp --version
vera-mcp 0.2.0
```

`vera-mcp` takes the same `--db` option as `vera`; without a corpus it serves the demonstration
corpus, and every result then carries `"corpus": "demo"`.

## How it is tested

`python -m pytest tests` runs the unit tests after `pip install -e ".[test]"`; CI runs them on
Python 3.10 to 3.13. Beyond the unit tests, every change to the engine is measured on sets
of English sentences labelled by rule, including sets written after the change and never seen by
it. The method, the figures, and their limits (the sentences and the labels are model-written,
against a small fixture) are in [docs/EVALUATION.md](docs/EVALUATION.md).

## Limits

- It checks existence, not truth. "Aspirin is a planet" is allowed when the corpus has Aspirin.
- The corpus decides. An entry with a wrong status gives a wrong verdict; a missing entry gives a
  refusal.
- One English sentence at a time, read by patterns, not by a full grammar; input with more than
  one sentence is refused. The subject can be misread, especially in questions; when that happens
  the sentence is usually refused.
- A name is recognised by its capital letter. A name written in lower case outside the subject is
  not looked up: "Aspirin is more effective than zarkonite." is allowed on Aspirin alone.
- Many bare plural generics ("Birds fly.") are refused at present, although they presuppose no
  existence.
- Identity: names are matched through aliases in the corpus. The relations of weak and strong
  indiscernibility (Wessel's D1 to D4) are not implemented, and `vera identity` reports a shared
  corpus record as the same entity without further reasoning.
- No language model integration, no hosted service, no web API, no Wikidata import.

## What changed since 0.1

- One corpus on one schema with migrations; every entry carries a resolvable or named source.
- A `vera` command line, corpus import from citations and tables, an MCP server, and a claim
  extractor.
- A strict mode, and many more sentence forms read according to written conventions.
- Fixes that make the package install and import, and tests that run in CI.
- Claims made around 0.1 that the code did not bear out have been withdrawn.

Details are in the [CHANGELOG](CHANGELOG.md).

## Roadmap

Intentions, not promises: identity relations between names (D1 to D4) in a later version;
checking whole documents and the citations in them; importing corpus entries from Wikidata;
evaluation on sentences written by a model from another family.

## Licence, citation, contact

GPL-3.0-or-later; see [LICENSE](LICENSE).

The logic comes from: Wessel, H. (1992). "Existenz, Ununterscheidbarkeit, Identität."
*Wissenschaftliche Zeitschrift der Humboldt-Universität zu Berlin*. The loading rules R1 to R9
are due to Wessel and K.-H. Krampitz.

Maintained by Andreas Hamberger, andreas@thehambergerreport.com. Issues and contributions:
<https://github.com/andreas-linux/vera/issues>; see [CONTRIBUTING](CONTRIBUTING.md).
