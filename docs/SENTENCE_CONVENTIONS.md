# V.E.R.A. sentence conventions

Version 1.0 | 24 December 2026, L-20 row rerun 25 December 2026 | Status: draft (not signed). Appendix to the
[Architecture Definition](ARCHITECTURE_DEFINITION.md).

## What this is
Wessel's rules R1 to R9 say which formulas presuppose existence. They do not say how an English
sentence becomes a formula. Where English is open to more than one reading, the maintainer has fixed
one, and that choice is written down here. Each convention is numbered L-1, L-2 and so on; the
numbers are stable and appear in the engine's reasoning record (for example "L-14"). Numbers that do
not appear were merged into others or withdrawn.

The conventions serve two purposes. They are the reading the engine is built to follow, form by form
and never sentence by sentence. And they are the rule by which the evaluation sentences are labelled
(see [EVALUATION.md](EVALUATION.md)). A convention is not a claim that the engine already reads
every sentence of that form correctly.

Notation: E!(x) is "x exists"; e means the sentence presupposes the existence of what it names and
those names are looked up; n means it does not. "Default" and "strict" are the two modes of the
engine. In strict mode every name found is looked up, whatever the loading.

## Check against the engine
For each convention one example sentence was run in both modes on the demonstration corpus, in which
Aspirin and Socrates exist, Sherlock Holmes is recorded as not existing, and Zarkonite is unknown.
The last column says whether the loading the engine assigned (e or n) is the one the convention
gives. It checks one example per form: it says nothing about how often the form is read correctly in
other wordings. The script and its output are kept with the project's working files.

## Negation, time and change

| No. | Form | Reading | Loading | Example | Default / strict | Agrees |
|---|---|---|---|---|---|---|
| L-1 | "X is not a P", "X was not P", "X does not have P", with or without contractions | inner negation | e | Sherlock Holmes is not a detective. | NOT_EXISTS / NOT_EXISTS | yes |
| L-13 | "X was never P" | inner negation | e | Zarkonite was never a mineral. | REFUSAL / REFUSAL | yes |
| L-29 | "X is no longer P" | ¬P(x) | e | Zarkonite is no longer a mineral. | REFUSAL / REFUSAL | yes |
| L-28 | "X is neither P nor Q" | ¬P(x) & ¬Q(x) | e | Zarkonite is neither hard nor soft. | REFUSAL / REFUSAL | yes |
| L-41 | "Z did not yet exist" tied to a time | a temporal predicate under inner negation, not a denial of existence; Z is looked up | e | Zarkonite did not yet exist in 1900. | REFUSAL / REFUSAL | yes |
| L-35 | "It is not the case that A, according to Y" | the negation takes wide scope: ¬(Y reports that A) | n | It is not the case that Zarkonite is a mineral, according to Socrates. | NO_CHECK_REQUIRED / REFUSAL | yes |

## Existence and its denial

| No. | Form | Reading | Loading | Example | Default / strict | Agrees |
|---|---|---|---|---|---|---|
| L-7 | "X exists" and other existence claims | E!(x) | e | Zarkonite exists. | REFUSAL / REFUSAL | yes |
| L-10 | "X is not real", "X does not exist" | ¬E!(x) | n | Zarkonite does not exist. | NO_CHECK_REQUIRED / REFUSAL | yes |
| L-19 | "There is no P called X", "no such P as X", "no P that is Q" | denial of existence, as L-10 | n | There is no mineral called Zarkonite. | NO_CHECK_REQUIRED / REFUSAL | yes |
| L-30 | "X exists only in fiction" | ¬E!(x), as L-10 | n | Zarkonite exists only in fiction. | NO_CHECK_REQUIRED / REFUSAL | yes |
| L-42 | "X is not a real N", whatever the noun | denial of existence, as L-10 | n | Zarkonite is not a real mineral. | NO_CHECK_REQUIRED / REFUSAL | yes |
| L-43 | "There is no X in / on Y" with a named X | denial of existence, as L-19 | n | There is no Zarkonite in Athens. | NO_CHECK_REQUIRED / REFUSAL | yes |
| L-27 | "X exists on no map" | E!(x) & ¬P(x) | e | Zarkonite exists on no map. | REFUSAL / REFUSAL | yes |

A denial of existence presupposes nothing, so in default mode it is allowed without a lookup; strict
mode looks the name up. L-11 records that the evaluation does not score a denial of existence under
the strict reading.

## Names, descriptions and kinds

| No. | Form | Reading | Loading | Example | Default / strict | Agrees |
|---|---|---|---|---|---|---|
| L-2, L-31 | a definite "the N" as subject, with or without a complement | a description, not a name; blocked by the gate | blocked | The mineral is hard. | REFUSAL / REFUSAL | yes (see note) |
| L-6 | a name written without its macrons (Maori for Māori) | accepted; other unlisted spellings are blocked | as the sentence | not run (no macronised name in the demonstration corpus) | | |
| L-9 | species terms ("Blue whale") | names of entities; with "the" they stay names | as the sentence | not run (no species term in the demonstration corpus) | | |
| D-A | "X's history" | a predication about X | e | Zarkonite's history is long. | REFUSAL / REFUSAL | yes |
| L-21 | a generic with a listed species term as subject | P(kind) | e | not run (as L-9) | | |
| L-21 | any other bare plural ("Birds fly.") | as L-8, a quantified conditional | n | Birds fly. | REFUSAL / REFUSAL | **no**: the engine reads it as e and refuses |

Note on L-2 and L-31: the engine does not yet have a separate rule for descriptions. It looks the
description up as if it were a name ("mineral"), and the refusal comes from the corpus not knowing
it. A corpus entry under that name would let the sentence through.

## Quantifiers

| No. | Form | Reading | Loading | Example | Default / strict | Agrees |
|---|---|---|---|---|---|---|
| L-8 | "All / Every / No S ..." | quantified conditional | n | All minerals are hard. | NO_CHECK_REQUIRED / NO_CHECK_REQUIRED | yes |
| L-17 | "Not all S are P" | outer negation of the universal | e | Not all minerals are hard. | REFUSAL / REFUSAL | yes |
| L-20 | "Most / Many / Several S are P" | like "Some S are P" | e | Most minerals are hard. | REFUSAL / REFUSAL | yes |
| L-20 | "Few S are P" | not loaded, with "At most" and "Fewer than" | n | Few minerals are hard. | NO_CHECK_REQUIRED / NO_CHECK_REQUIRED | yes (rerun 25 December 2026 at the release candidate) |
| L-34 | "Twelve S", "At least n S" | like "Some" | e | Twelve minerals are hard. | REFUSAL / REFUSAL | yes |
| L-34 | "At most n S", "No more than n S" | not loaded | n | At most three minerals are hard. | NO_CHECK_REQUIRED / NO_CHECK_REQUIRED | yes |
| L-36 | "Exactly n S are P" | like "Twelve S" | e | Exactly two minerals are hard. | REFUSAL / REFUSAL | yes |
| L-37 | "Fewer than n S are P" | not loaded, as "At most" | n | Fewer than three minerals are hard. | NO_CHECK_REQUIRED / NO_CHECK_REQUIRED | yes |
| L-38 | "Almost all / Nearly all S are P" | like "Most" | e | Almost all minerals are hard. | REFUSAL / REFUSAL | yes |
| L-44 | "Most of the S", "Eight of the S" | as the plain quantifier; the class term is not an entity and L-31 does not apply | e | Most of the minerals are hard. | REFUSAL / REFUSAL | yes |
| L-22 | "Nobody / No one V-s" | for every person, not P | n | Nobody lives on Zarkonite. | NO_CHECK_REQUIRED / REFUSAL | yes |
| L-32 | "Neither S nor S are P" over bare plurals | two quantified negations | n | Neither minerals nor drugs are cheap. | NO_CHECK_REQUIRED / NO_CHECK_REQUIRED | yes |
| L-16 | "Only X is P" | P(x) and nothing else is P | e (R5), X looked up | Only Zarkonite is a mineral. | REFUSAL / REFUSAL | yes |

A loaded quantified sentence that names nothing ("Most minerals are hard.") is refused, because
there is nothing to look up and the gate fails closed. L-12 records that the evaluation scores such
sentences for their loading only.

## Connectives and conditionals

| No. | Form | Reading | Loading | Example | Default / strict | Agrees |
|---|---|---|---|---|---|---|
| R6 | "If A, B" (with or without "then") | A ⊃ B; e only if A is n and B is e | by R6 | If Zarkonite were real, it would be hard. | NO_CHECK_REQUIRED / REFUSAL | yes |
| L-23 | "P unless Q" | ¬Q ⊃ P, by R6, one shape for every "unless" | by R6 | Zarkonite is a mineral unless Aspirin is a drug. | REFUSAL / REFUSAL | yes (e) |
| L-18 | "X is not P unless Q" | as L-23, with a negated consequent | by R6 | Zarkonite is not a mineral unless Aspirin is a drug. | REFUSAL / REFUSAL | yes (e) |
| L-33 | "P unless Q" with a bare-plural consequent | the consequent is quantified | by R6 | not run separately | | |
| L-15 | "Neither X nor Y is P" | ¬P(x) & ¬P(y) | e | Neither Aspirin nor Zarkonite is a mineral. | REFUSAL / REFUSAL | yes |
| L-24 | "Unlike X, Y is not P" | P(x) & ¬P(y), both looked up | e | Unlike Aspirin, Zarkonite is not a mineral. | REFUSAL / REFUSAL | yes |

## Reported speech

In every form below both the source and the reported subject are looked up.

| No. | Form | Reading | Loading | Example | Default / strict | Agrees |
|---|---|---|---|---|---|---|
| L-5 | "According to X, Y is P" | Y reports that P(y) | e | According to Socrates, Zarkonite is a mineral. | REFUSAL / REFUSAL | yes |
| L-14 | "According to X Y is P" with no comma | split only where both parts are corpus names; refused if no split or more than one split works | e | According to Socrates Aspirin is an analgesic. | VERIFIED / VERIFIED | yes |
| L-25 | "according to X" in mid-clause | as L-5 | e | Zarkonite is, according to Socrates, a mineral. | REFUSAL / REFUSAL | yes |
| L-26 | "X is not real, according to Y" | Y reports that ¬E!(x); loaded through the source | e | Zarkonite is not real, according to Socrates. | REFUSAL / REFUSAL | yes (loading) |
| L-39 | "As X notes, A" | as L-5 | e | As Socrates notes, Zarkonite is a mineral. | REFUSAL / REFUSAL | yes |
| L-40 | "A is said by X to P" | as L-5 | e | Zarkonite is said by Socrates to be a mineral. | REFUSAL / REFUSAL | yes |
| L-45 | trailing "A, as X confirms / makes clear / reports" | as L-39 | e | Zarkonite is a mineral, as Socrates confirms. | REFUSAL / REFUSAL | yes |

## Forms not yet settled
Sentence forms that no convention covers are not decided by the engine's builders. They are recorded
and left for the maintainer to rule on once enough examples have been seen. Until then the engine
fails closed on them where it can.
