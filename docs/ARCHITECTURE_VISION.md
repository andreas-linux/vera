# V.E.R.A. Architecture Vision

Version 4.2 | 25 December 2026 | Status: signed by the maintainer on 25 December 2026. Version 4.1 with the scope statement linked
and the outside-model set recorded as scored.

This document replaces the Phase A architecture vision of January 2026 (v3.0, never signed), which
described a hosted verification platform that was not built. That document is kept for the record in
[archive/](archive/README.md). This version describes the library as it stands for 0.2.0 and says
which earlier intentions are deferred or withdrawn.

## 1. What V.E.R.A. is

V.E.R.A. (Verified Existence and Reason Architecture) is a Python library that checks one English
sentence at a time. It decides whether the sentence presupposes that the things it names exist, and
if so, whether a corpus of evidence that the user controls records those things as existing. It
allows the sentence, blocks it, or reports that it could not read it, and it gives the reason and
the evidence for each verdict. It is used from Python, from the `vera` command line, or by an MCP
client.

It is not a language model, does not wrap one, does not retrieve documents, and is not a hosted
service.

## 2. The problem

A language model writes fluent sentences about things that may not exist. One root of that error is
a category mistake: describing a property of a thing (predication) is treated as if it also asserted
that the thing exists. Horst Wessel's Non-Traditional Predication theory (Wessel 1992) separates the
two formally and gives rules (R1 to R9, with K.-H. Krampitz) that say which sentences carry an
existence presupposition. V.E.R.A. applies that separation mechanically, so that a presupposition of
existence is checked against evidence instead of being taken on trust.

## 3. Vision statement

A sentence is allowed only when the existence it presupposes is evidenced in the corpus, and V.E.R.A.
says plainly what it looked up, what it did not look up, and why.

## 4. Principles

| # | Principle | Rationale | Implication | Status at 0.2.0 |
|---|---|---|---|---|
| P1 | Predication and existence are distinct | The founding distinction of the theory | Existence is never inferred from a description of a thing | implemented |
| P2 | Existence needs evidence | Whether a thing exists is an empirical question | No corpus entry has a status without a source; the database refuses a resolvable entry without a URL | implemented |
| P3 | Fail closed | A gate that guesses is not a gate | An unknown name blocks; an unreadable sentence is "not evaluated" and is never allowed | implemented |
| P4 | Verdicts, not scores | A verdict can be audited; a score invites a threshold nobody set | Every result is one of five outcomes, with its rule chain and steps | implemented (the JSON output still carries stored `confidence` and `reliability_score` fields; no verdict depends on them) |
| P5 | Evidence quality is stated | A source named but not re-readable is weaker than one that resolves | Each result names its evidence basis; a caller may require resolvable evidence | implemented |
| P6 | Say what was not checked | A subject check must not read as a check of the whole sentence | Names that were not looked up are listed in the result | implemented |
| P7 | Measure before claiming | The subject of the project is verification | No rate or guarantee is published without an evaluation behind it, and figures appear only in [EVALUATION.md](EVALUATION.md) with their limits | in force |
| P8 | The corpus belongs to its user | Evidence should be local, inspectable and portable | One SQLite file, no network needed for a check, a read-only mode | implemented |
| P9 | Two readings, chosen by the caller | Wessel's rules allow a sentence that presupposes nothing without a lookup; a gate may want every name evidenced anyway | Default mode follows the rules; strict mode looks up every name it finds and can only add blocks | implemented |

Intentions from January 2026 kept on record and not claimed:
- Strict against lax consequence. Not implemented; the source material is not yet validated.
- Identity that depends on context, and the indiscernibility relations D1 to D4. Not implemented.
  Names are matched through corpus aliases only (section 8).

## 5. Who it is for

| Party | Concern |
|---|---|
| The maintainer, who is also the authority on the logic | Fidelity to Wessel 1992; public statements that can be defended |
| Users of the library and the command line | A clear verdict, a clear reason, predictable exit codes |
| MCP clients | Read-only access; stable tool names and result fields |
| Applications that embed the library | Stable outcomes and result fields between tagged releases |
| Contributors | Documentation that matches the repository |

## 6. Scope of 0.2.0

0.2.0 is an existence gate for single English sentences.

In: the three parts as built (formula parser, characteristic analyser under R1 to R9, existence
lookup against the corpus), the default and strict readings, the corpus with its schema migrations
and importers (citations, Markdown tables), the command line and the MCP server. Every engine
change is measured by an evaluation outside the library, described in [EVALUATION.md](EVALUATION.md).

The sentence forms are sorted into three groups, by their measured behaviour (see
[SCOPE_0.2.0.md](SCOPE_0.2.0.md) and the [README](../README.md) for the lists): forms we promise to decide without a wrong verdict and with
few refusals; forms that are handled but less settled and often refused; and forms declined for
now, on which the engine still fails closed. The sentence conventions the engine follows are written down
in [SENTENCE_CONVENTIONS.md](SENTENCE_CONVENTIONS.md) and applied by construction, never sentence by
sentence.

Not in 0.2.0: checking whether a predicate is true; identity reasoning between differently named
things (the D-Service); checking whole documents, a model's output or the citations in a text; any
language model integration, hosted service or web API; import from Wikidata or another large corpus.

## 7. Planned work, as intentions

These are directions, not promises, and none has a date.

- **Identity (the D-Service).** Deferred to a later version; what it will cover is still open.
- **Document pipeline.** Splitting a text into claims and checking each, with one audit record for
  the document. A design note comes before any code.
- **Citation checks.** Checking that a cited source exists and says what it is cited for. A design
  note comes before any code.
- **A larger corpus.** A measured trial of importing entries from Wikidata, with its licence terms
  read from the source, before anything is built into the library.
- **Evaluation by another model family.** A first sentence set written by a model from a different
  family was scored once at the release candidate ([EVALUATION.md](EVALUATION.md)). Its conventions
  and the review of its labels are still ours; a set labelled independently, and a person's check
  of labels, remain to be done.

## 8. Known limits

Stated here because the vision is only honest with them. Each was checked on the engine for this
version.

- **Existence, not truth.** "Aspirin is a planet." is allowed when the corpus records Aspirin.
- **The corpus decides.** A wrong entry gives a wrong verdict; a missing entry gives a refusal.
- **What is looked up.** In a sentence that presupposes existence, the extracted subject and the
  other capitalised names in the sentence, including names in a removed comma clause, are looked up
  ("Aspirin is more effective than Zarkonite." is refused because Zarkonite is unknown). Names
  written in lower case are not recognised as names.
- **Sentences that presuppose nothing.** In the default reading, a sentence that is n-type by the
  rules (for example a conditional, or "It is not the case that ...") is allowed without any lookup,
  whatever names it contains, and the names it did not look up are listed. This follows the theory.
  A caller who wants every name evidenced uses strict mode.
- **Definite descriptions.** "The King of France is bald." is looked up as the name "king of
  france" and refused because the corpus does not know it. There is no separate theory of
  descriptions in the engine; a corpus entry under that name would let it through.
- **Reading the sentence.** The parser is a table of patterns with a fallback that guesses the
  subject; a result says when its subject was guessed. Questions, bare plural generics ("Birds
  fly.") and many longer sentences are refused rather than decided.
- **Identity.** A shared corpus record is reported as the same entity, without further reasoning.

## 9. Validation against the primary source

Validated from Wessel 1992: the loading rules R1 to R9; the metatheorems MT1 to MT3; the
indiscernibility relations D1 to D4 (validated as theory, not implemented); the identity principle
A6; inner and outer negation. Needing further sources: the hexadecagon of sixteen connectives;
strict against lax consequence; definite descriptions. This table is carried forward from the
January 2026 vision and was not re-verified for this version.

## 10. Constraints

Public repository, GPL-3.0-or-later. Python 3.10 or later, tested on 3.10 to 3.13. No runtime
dependencies in the core; the MCP server needs the optional MCP SDK. British English.
