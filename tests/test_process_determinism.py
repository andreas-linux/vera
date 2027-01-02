"""The same input gives the same output in separate Python processes.

Python orders a set of strings by a hash that differs from one process to the
next, so a list built from a set can change its order between runs. One process
cannot show this; the tests below start several, each with its own hash seed.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import vera
from vera.formula_parser import FormulaParser

SRC = Path(vera.__file__).resolve().parent.parent

SENTENCES = [
    # conjunction
    "Wellington lies on the coast, and so does Dunedin.",
    "Wellington is a city and Dunedin is a port.",
    "Isaac Newton is a physicist, but Marie Curie is a chemist and Alan Turing is a mathematician.",
    # conditional
    "If Wellington is a city, then Dunedin is a port.",
    "If Isaac Newton is a physicist and Marie Curie is a chemist, then Alan Turing is a mathematician.",
    # disjunction
    "Either Wellington is a city or Dunedin is a port.",
    # reported speech with more than one source, and a denied name taken up again
    "Zarkonite does not exist, as Isaac Newton, Marie Curie and Alan Turing confirm.",
    "Hogwarts does not exist, although the Royal Society has a map of it.",
]

SEEDS = ["0", "1", "2", "3", "4", "5", "6", "7"]

SCRIPT = """
import json, sys
from vera.formula_parser import FormulaParser
from vera.vera_pipeline import VERAPipeline
pipeline = VERAPipeline()
out = []
for text in json.loads(sys.stdin.read()):
    r = FormulaParser().parse(text)
    row = [text, r.subjects, r.predicates, str(r.formula), r.warnings]
    for strict in (False, True):
        v = pipeline.run(text, strict=strict)
        row += [v.outcome.name, v.characteristic, v.subjects, v.summary,
                v.checked_entity_candidates, v.unchecked_entity_candidates,
                [[s.layer, s.action, s.input_value, s.output_value, s.rule_applied]
                 for s in v.audit_trail]]
    out.append(row)
pipeline.close()
print(json.dumps(out))
"""


def run_in_new_process(seed):
    env = dict(os.environ, PYTHONHASHSEED=seed, PYTHONIOENCODING="utf-8",
               PYTHONPATH=str(SRC))
    done = subprocess.run([sys.executable, "-c", SCRIPT], input=json.dumps(SENTENCES),
                          capture_output=True, text=True, encoding="utf-8", env=env)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_same_output_under_different_hash_seeds():
    first = run_in_new_process(SEEDS[0])
    assert len(first) == len(SENTENCES)
    for seed in SEEDS[1:]:
        for expected, got in zip(first, run_in_new_process(seed), strict=True):
            assert got == expected, f"seed {seed} differs from seed {SEEDS[0]}"


def test_the_seeds_do_change_the_order_of_a_set():
    """The control: without it the test above could pass because nothing varied."""
    orders = set()
    for seed in SEEDS:
        env = dict(os.environ, PYTHONHASHSEED=seed)
        done = subprocess.run(
            [sys.executable, "-c", "print(list({'wellington', 'dunedin', 'newton', 'curie'}))"],
            capture_output=True, text=True, env=env)
        assert done.returncode == 0, done.stderr
        orders.add(done.stdout)
    assert len(orders) > 1


@pytest.mark.parametrize("text, subjects", [
    ("Wellington lies on the coast, and so does Dunedin.", ["wellington", "dunedin"]),
    ("If Wellington is a city, then Dunedin is a port.", ["wellington", "dunedin"]),
    ("Either Wellington is a city or Dunedin is a port.", ["wellington", "dunedin"]),
    # a name in both parts is listed once
    ("Wellington is a city and Wellington is a port.", ["wellington"]),
])
def test_subjects_keep_the_order_of_the_sentence(text, subjects):
    assert [s.lower() for s in FormulaParser().parse(text).subjects] == subjects
