# The Krampitz analyser

Version 0.2.0 draft, 24 December 2026. Status: draft.

`vera.krampitz_analyzer` gives a formula its characteristic: **e** (existentially loaded: it
presupposes that its subjects exist) or **n** (not existentially loaded). The pipeline uses it after
the parser has turned a sentence into a formula; only an e-type sentence needs evidence from the
corpus. It does not read English and does not look anything up.

## The rules

| Rule | Statement |
|------|-----------|
| R1 | Every elementary predication is e |
| R2 | If A is e, then ~A is n |
| R3 | If A is n, then ~A is e |
| R4 | A ∨ B is e if and only if A is e and B is e |
| R5 | A ∧ B is e if and only if A is e or B is e |
| R6 | A ⊃ B is e if and only if A is n and B is e |
| R7 | A ≡ B is n if and only if A and B have the same characteristic |
| R8 | ∀x A and ∃x A are e if and only if A is e |
| R9 | A definition A =Def B must be built so that A ≡ B is n |

Source: Wessel, H. (1992). "Existenz, Ununterscheidbarkeit, Identität." *Wissenschaftliche
Zeitschrift der Humboldt-Universität zu Berlin*. The rules are due to Wessel and K.-H. Krampitz
(Dissertation B, 1990).

R2 and R3 are outer negation ("it is not the case that A"), the class `Negation`. Inner negation
("X is not a P"), the class `InnerNegation`, keeps the characteristic of what it negates, so a
negated elementary predication is e (shown as "R1-inner" in the rule chain).

## Usage

```python
from vera.krampitz_analyzer import KrampitzAnalyzer, Predicate, Implication, Universal

analyzer = KrampitzAnalyzer()

# "All swans are white": ∀x(Swan(x) ⊃ White(x))
formula = Universal("x", Implication(Predicate("Swan", ["x"]), Predicate("White", ["x"])))
result = analyzer.analyze(formula)

print(result.characteristic.value, result.requires_existence_check, result.rule_chain)
# n False ['R1', 'R1', 'R6', 'R8']
```

"All swans are white" is n: by R6 an implication with an e-type antecedent is n, and by R8 the
universal takes the characteristic of its body. The sentence does not presuppose that there are
swans, so V.E.R.A. allows it without a lookup in its default mode. That says nothing about whether
the sentence is true.

`KrampitzAPI().analyze(formula)` returns the same analysis as a dictionary. It is an in-process
Python call; there is no web service.

## Tests

The analyser's embedded suite (`python -m vera.krampitz_analyzer`) runs under pytest through
`tests/test_embedded_suites.py`; `tests/test_krampitz.py` tests the rules directly.

## Licence

GPL-3.0-or-later; see [LICENSE](../LICENSE).
