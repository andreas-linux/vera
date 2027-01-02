# V.E.R.A. sentence conventions

Version 1.2 | 3 January 2027 | Engine: the 0.2.0 release (commit 42cbde2) | Status: draft (not signed).
Version 1.1 was signed by the maintainer on 2 January 2027. Appendix to the [Architecture Definition](ARCHITECTURE_DEFINITION.md).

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
engine. In strict mode every name found is looked up, whatever the loading; the one exception we know of
is described under [Known wrong allows](#known-wrong-allows).

## Check against the engine
For each convention at least one example sentence was run in both modes at the 0.2.0 release, on the
demonstration corpus, in which Aspirin, Socrates and Aristotle exist, Sherlock Holmes is recorded as
not existing, and Zarkonite is unknown. Rows marked "scratch corpus" were run on a small corpus made
for this check, which holds Taupō, Blue whale, Eiffel Tower, United Nations and Aspirin, because the
demonstration corpus has no name of that kind. The last column says whether the loading the engine
assigned (e or n) is the one the convention gives; where it is not, the row says what the engine does
instead. This checks a few examples per form: it says nothing about how often the form is read
correctly in other wordings. The scripts and their output are kept with the project's working files.

The rows marked **no** are of two kinds. Most are refusals: the engine blocks a sentence it need not
block. Four rows (one each for L-45 and L-49, two for L-48) are wrong allows in the default mode; they are collected under
[Known wrong allows](#known-wrong-allows).

## Negation, time and change

| No. | Form | Reading | Loading | Example | Default / strict | Agrees |
|---|---|---|---|---|---|---|
| L-1 | "X is not a P", "X was not P", "X does not have P", with or without contractions | inner negation | e | Sherlock Holmes is not a detective. | NOT_EXISTS / NOT_EXISTS | yes |
| L-13 | "X was never P" | inner negation | e | Zarkonite was never a mineral. | REFUSAL / REFUSAL | yes |
| L-29 | "X is no longer P" | ¬P(x) | e | Zarkonite is no longer a mineral. | REFUSAL / REFUSAL | yes |
| L-28 | "X is neither P nor Q" | ¬P(x) & ¬Q(x) | e | Zarkonite is neither hard nor soft. | REFUSAL / REFUSAL | yes |
| L-41 | "Z did not yet exist" tied to a time | a temporal predicate under inner negation, not a denial of existence; Z is looked up | e | Zarkonite did not yet exist in 1900. | REFUSAL / REFUSAL | yes |
| L-35 | "It is not the case that A, according to Y" | the negation takes wide scope: ¬(Y reports that A) | n | It is not the case that Zarkonite is a mineral, according to Socrates. | NO_CHECK_REQUIRED / REFUSAL | yes |

Note on L-41: when the time is a month and a year, the engine also looks the time up as if it were a
name. "Socrates did not yet exist in April 500." is given the right loading and is then refused,
because "April 500" is not in the corpus.

## Existence and its denial

| No. | Form | Reading | Loading | Example | Default / strict | Agrees |
|---|---|---|---|---|---|---|
| L-7 | "X exists" and other existence claims | E!(x) | e | Zarkonite exists. | REFUSAL / REFUSAL | yes |
| L-10 | "X is not real", "X does not exist" | ¬E!(x) | n | Zarkonite does not exist. | NO_CHECK_REQUIRED / REFUSAL | yes |
| L-19 | "There is no P called X", "no such P as X" | denial of existence, as L-10 | n | There is no mineral called Zarkonite. | NO_CHECK_REQUIRED / REFUSAL | yes |
| L-19 | "There is no P that is Q" | denial of existence, as L-10 | n | There is no mineral that is hard. | REFUSAL / REFUSAL | **no**: the engine reads "there" as the subject, gives e and refuses |
| L-30 | "X exists only in fiction" | ¬E!(x), as L-10 | n | Zarkonite exists only in fiction. | NO_CHECK_REQUIRED / REFUSAL | yes |
| L-42 | "X is not a real N", whatever the noun | denial of existence, as L-10 | n | Zarkonite is not a real mineral. | NO_CHECK_REQUIRED / REFUSAL | yes |
| L-43 | "There is no X in / on Y" with a named X | denial of existence, as L-19 | n | There is no Zarkonite in Athens. | NO_CHECK_REQUIRED / REFUSAL | yes |
| L-27 | "X exists on no map" | E!(x) & ¬P(x) | e | Zarkonite exists on no map. | REFUSAL / REFUSAL | yes |
| L-48 | a denial followed by a predication on the denied name, by pronoun or understood subject ("X does not exist, and he ..."). "And", "but", "although" and "though" count alike, and so do possessive pronouns ("his address") | ¬E!(x) & P(x); X is looked up. A pronoun inside a reported claim or a generic stays n | e | Sherlock Holmes does not exist, and he is a detective. | NOT_EXISTS / NOT_EXISTS | yes with "and" |
| L-48 | the same with "but" and a pronoun as the subject | as above | e | Sherlock Holmes does not exist, but he is a famous detective. | NO_CHECK_REQUIRED / NOT_EXISTS | **no**: the clause after "but" is dropped and the default mode allows the sentence |
| L-48 | the same with "although" or "though", a possessive pronoun included | as above | e | Sherlock Holmes does not exist, although his address is well known. | NO_CHECK_REQUIRED / NOT_EXISTS | **no**: the clause after "although" is dropped and the default mode allows the sentence |

A denial of existence presupposes nothing, so in default mode it is allowed without a lookup; strict
mode looks the name up. L-11 records that the evaluation does not score a denial of existence under
the strict reading.

## Names, descriptions and kinds

| No. | Form | Reading | Loading | Example | Default / strict | Agrees |
|---|---|---|---|---|---|---|
| L-2, L-31 | a definite "the N" as subject, with or without a complement | a description, not a name; blocked by the gate | blocked | The mineral is hard. | REFUSAL / REFUSAL | yes (see note) |
| L-46 | a listed name used with "the" ("the Eiffel Tower", "the United Nations") | a name; L-31 applies to "the" with a common noun | as the sentence (here e) | The Eiffel Tower is tall. (scratch corpus) | VERIFIED / VERIFIED | yes |
| L-6 | a name written without its macrons (Maori for Māori) | accepted; other unlisted spellings are blocked | as the sentence (here e) | Taupo is a town. (scratch corpus, which lists Taupō) | VERIFIED / VERIFIED | yes; the unlisted spelling "Taupoo" is refused |
| L-9 | species terms ("Blue whale") | names of entities; with "the" they stay names | as the sentence (here e) | The blue whale is large. (scratch corpus) | VERIFIED / VERIFIED | yes |
| D-A | "X's history" | a predication about X | e | Zarkonite's history is long. | REFUSAL / REFUSAL | yes |
| L-21 | a generic with a listed species term as subject | P(kind) | e | Blue whale eats krill. (scratch corpus) | VERIFIED / VERIFIED | yes; see the note for plurals |
| L-21 | any other bare plural ("Birds fly.") | as L-8, a quantified conditional | n | Birds fly. | REFUSAL / REFUSAL | **no**: the engine reads it as e and refuses |

Note on L-2 and L-31: the engine looks the description up as if it were a name ("mineral"), and the
refusal comes from the corpus not knowing it. A corpus entry under that name lets the sentence
through: with an entry "mineral" added, "The mineral is hard." is VERIFIED. A refused description that
contains "of" and a lower-case noun ("The capital of France is large.") is reported as a description,
with the code VERA-006; any other ("The King of France is bald.") is reported as an unknown name.

Note on L-21: the plural of a listed species term is refused unless the corpus lists the plural.
"Blue whales eat krill." is refused, because the engine takes "blue" as the name.

## Quantifiers

| No. | Form | Reading | Loading | Example | Default / strict | Agrees |
|---|---|---|---|---|---|---|
| L-8 | "All / Every / No S ..." | quantified conditional | n | All minerals are hard. | NO_CHECK_REQUIRED / NO_CHECK_REQUIRED | yes |
| L-17 | "Not all S are P" | outer negation of the universal | e | Not all minerals are hard. | REFUSAL / REFUSAL | yes |
| L-20 | "Most / Many / Several S are P" | like "Some S are P" | e | Most minerals are hard. | REFUSAL / REFUSAL | yes |
| L-20 | "Few S are P" | not loaded, with "At most" and "Fewer than" | n | Few minerals are hard. | NO_CHECK_REQUIRED / NO_CHECK_REQUIRED | yes; a name inside the clause is looked up in strict mode only |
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
| L-33 | "Unless Q, P" with a bare-plural consequent | the consequent is quantified | by R6 | Unless Aspirin is a drug, minerals are hard. | NO_CHECK_REQUIRED / NO_CHECK_REQUIRED | yes (n) |
| L-33 | "P unless Q", the bare plural opening the sentence | as above | by R6 | Minerals are hard unless Aspirin is a drug. | REFUSAL / REFUSAL | **no**: read as e and refused, on purpose: a capitalised first word may be a name, so the engine fails closed |
| R5 | "A, but B" and "A; B" | A & B; e if either part is e. In the default mode a name that is only denied is not looked up | by R5 | Zarkonite does not exist, but Aspirin is a drug. | VERIFIED / REFUSAL | yes (e) |
| L-15 | "Neither X nor Y is P" | ¬P(x) & ¬P(y) | e | Neither Aspirin nor Zarkonite is a mineral. | REFUSAL / REFUSAL | yes |
| L-24 | "Unlike X, Y is not P" | P(x) & ¬P(y), both looked up | e | Unlike Aspirin, Zarkonite is not a mineral. | REFUSAL / REFUSAL | yes |

## Reported speech

In every form below the convention is that both the source and the reported subject are looked up.

| No. | Form | Reading | Loading | Example | Default / strict | Agrees |
|---|---|---|---|---|---|---|
| L-5 | "According to X, Y is P" | Y reports that P(y) | e | According to Socrates, Zarkonite is a mineral. | REFUSAL / REFUSAL | yes |
| L-14 | "According to X Y is P" with no comma | split only where both parts are corpus names; refused if no split or more than one split works | e | According to Socrates Aspirin is an analgesic. | VERIFIED / VERIFIED | yes |
| L-25 | "according to X" in mid-clause | as L-5 | e | Zarkonite is, according to Socrates, a mineral. | REFUSAL / REFUSAL | yes |
| L-26 | "X is not real, according to Y" | Y reports that ¬E!(x); loaded through the source | e | Zarkonite is not real, according to Socrates. | REFUSAL / REFUSAL | yes (loading) |
| L-39 | "As X notes, A" | as L-5 | e | As Socrates notes, Zarkonite is a mineral. | REFUSAL / REFUSAL | yes |
| L-40 | "A is said by X to P" | as L-5 | e | Zarkonite is said by Socrates to be a mineral. | REFUSAL / REFUSAL | yes |
| L-45 | trailing "A, as X confirms / makes clear / reports", also "has made clear" | as L-39 | e | Zarkonite is a mineral, as Socrates confirms. | REFUSAL / REFUSAL | yes |
| L-45 | the same with two named sources, where A is a denial of existence | as above; both sources and the subject are looked up | e | Zarkonite does not exist, as Socrates and Aristotle confirm. | VERIFIED / REFUSAL | **no**: the loading is right, but the default mode looks up only the sources and allows the sentence |
| L-49 | L-45 with any phrase as the source, an indefinite or quantified one included | as L-45; the subject is looked up | e | Zarkonite does not exist, as every handbook confirms. | REFUSAL / REFUSAL | yes; see the note |
| L-49 | the same with a plural source, where A is a denial of existence | as above | e | Zarkonite does not exist, as most handbooks confirm. | NO_CHECK_REQUIRED / REFUSAL | **no**: the trailing clause is dropped and the default mode allows the sentence |

Note on L-49: the engine looks the source phrase up as if it were a name. "Aspirin is an analgesic, as
every handbook confirms." is therefore refused, although Aspirin is in the corpus.

## Modal and hedged sentences

| No. | Form | Reading | Loading | Example | Default / strict | Agrees |
|---|---|---|---|---|---|---|
| L-47 | "might", "may", "reportedly" and similar | read and looked up like any other sentence; the hedge changes nothing | as the sentence without the hedge | Sherlock Holmes might be a detective. | NOT_EXISTS / NOT_EXISTS | yes (e) |

## Known wrong allows
At the 0.2.0 release the default mode allows these sentences although the conventions say that the
denied name must be looked up. Strict mode blocks every example in this table.

| No. | Shape | Example | Default |
|---|---|---|---|
| L-48 | a denial of existence, then "but" and a pronoun for the denied name | Sherlock Holmes does not exist, but he is a famous detective. | NO_CHECK_REQUIRED |
| L-48 | a denial of existence, then "although" and a pronoun for the denied name | Sherlock Holmes does not exist, although he is a famous detective. | NO_CHECK_REQUIRED |
| L-48 | the same with "though" | Sherlock Holmes does not exist, though he is a famous detective. | NO_CHECK_REQUIRED |
| L-45 | a denial of existence, then two named sources | Zarkonite does not exist, as Socrates and Aristotle confirm. | VERIFIED |
| L-49 | a denial of existence, then a plural source | Zarkonite does not exist, as most handbooks confirm. | NO_CHECK_REQUIRED |

In each, the first half denies that something exists and the second half presupposes it or reports the
denial. Without the denial the name is looked up: "Zarkonite is a mineral, as Socrates and Aristotle
confirm." is refused. A fix for these shapes is planned for 0.2.1. Until then, use `--strict` on text that
may hold such sentences.

**Exception in strict mode.** After a denial of existence, "but" followed by a clause that presupposes
nothing leaves the denied name without a lookup in strict mode as well: "Sherlock Holmes does not exist,
but no map shows him." is allowed in both modes. For the default mode that is the reading the conventions
give, since neither half presupposes anything. Strict mode should have looked the name up, as it does when
"and" or "although" stands in place of "but".

## Forms not yet settled
Sentence forms that no convention covers are not decided by the engine's builders. They are recorded
and left for the maintainer to rule on once enough examples have been seen. Until then the engine
fails closed on them where it can.

It does not fail closed on these, which are close to the known wrong allows. After a denial of existence,
a clause with "yet", "while" or "however" ("Sherlock Holmes does not exist, yet he is a famous
detective."), and a source with "show" in place of "confirm" ("Zarkonite does not exist, as most handbooks
show."), are allowed in the default mode without a lookup. Strict mode blocks both examples.

## Changes from version 1.1
- L-48 now names "although" and "though", possessive pronouns included, as the maintainer settled on
  2 January 2027; one row added there and two under Known wrong allows.
- The exception in strict mode and the unsettled wordings with "yet", "while", "however" and "show" are
  stated.
