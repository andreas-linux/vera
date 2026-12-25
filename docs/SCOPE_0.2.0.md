# V.E.R.A. 0.2.0: scope statement

Version 0.3 | 25 December 2026 | Status: signed. The tier lists below follow reading (iv), the most cautious
reading of the measurements, as decided by the maintainer on 25 December 2026; the README carries the same lists.

## 1. What 0.2.0 is

An existence gate for single English sentences. A sentence is read into a formula; the formula is given a
characteristic, e (it presupposes that its subjects exist) or n (it does not), by Wessel's rules R1 to R9; an e-type
sentence is allowed only when every subject is evidenced as existing in the corpus. The verdict is allowed or blocked,
with its reason, never a score. A check that cannot run blocks.

## 2. How sentence forms are sorted

Every sentence form is measured on sets of English sentences labelled by rule (method and figures in
[EVALUATION.md](EVALUATION.md)). A form is placed in a tier only if it meets that tier on the sets the engine was
developed on and on every set it had not seen, including the set written by a model of another family:

| Tier | Condition |
|---|---|
| Promised | no wrong verdict (no wrong allow, and no "does not exist" where the sentence should be allowed), and few refusals |
| Handled, with frequent refusals | no wrong verdict, but refused more often than the promised forms |
| Declined | at least one wrong verdict on some set; the engine still fails closed |

Where a measured set has no sentence of a form that should be allowed, the refusal condition cannot be checked on that
set, and the form is not promised. Sentences whose stored label a later convention reads differently are recorded as
such and do not count against a form.

## 3. The tiers for 0.2.0

**Promised.**
- Quantified subjects: "All S", "Every S", "No S", "Some S", "Most S", "Few S", "Not all S", "Nobody", "No one",
  numerals ("Twelve S", "At least n S", "At most n S", "Exactly n S", "Fewer than n S") and partitives ("Most of
  the S"). "Few S", "At most n S", "Fewer than n S", "No S" and "Nobody" presuppose nothing, so by default the names
  inside them are not looked up; strict mode looks them up. Many bare plural generics ("Birds fly.") are refused at
  present; they are counted among this form's refusals.
- "Neither X nor Y is P", "X is neither P nor Q", and "Only X is P".

**Handled, with frequent refusals.** Existence claims ("X exists"); reported speech ("According to X, ...", "..., as X
reports"); conditionals and "unless"; negated predications ("X is not a P", "X was never P", "X is no longer P");
sentences that open with a fronted phrase; sentences whose subject is a definite description ("The N ...", looked up
like a name and refused unless the corpus has it); coordination ("and", "or", "but", "unlike"); passive, perfect and
modal forms; simple predications and comparisons. On every set measured, none of these gave a wrong verdict; each was
refused too often on at least one set to be promised.

**Declined.** Denials of existence ("X does not exist", "X is not real", "There is no P called X", "X exists only in
fiction"). The engine can block such a sentence where it should be allowed; it does not allow wrongly. Also declined:
any sentence form no written convention covers.

## 4. Not in 0.2.0

Checking whether a predicate is true; identity reasoning between differently named things (Wessel's D1 to D4, the
"D-Service"; what it will cover is still open); checking whole documents, a model's output or the citations in a text
(the experimental claim extractor splits text into claims and looks nothing up); a hosted service or web API; import
from Wikidata or another large corpus.

## 5. Limits that hold across the tiers

- The corpus decides. A wrong entry gives a wrong verdict; a missing entry gives a refusal.
- One sentence at a time; input with more than one sentence is refused (VERA-008).
- The measurements are on model-written sentences against a small fixture, labelled under our own conventions; they
  are internal measurements, not accuracy rates. See [EVALUATION.md](EVALUATION.md) for their limits.
- The conventions are in [SENTENCE_CONVENTIONS.md](SENTENCE_CONVENTIONS.md).
