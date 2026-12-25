"""
V.E.R.A. demonstration: five sentences through the whole pipeline
==================================================================

Runs five sentences against the built-in demonstration corpus, one for each
path a sentence can take: allowed with evidence, blocked because the corpus
records the subject as not existing, allowed because nothing is presupposed,
refused because the subject is unknown, and allowed through an alias. Then it
prints the full audit trail of the first one.

Run with:

    python -m vera.demo_first_query

Each verdict is checked against the expected one and the summary says how many
matched. The demonstration corpus holds a handful of entries for trying the
tool; it is not a knowledge base, and a verdict here says nothing about your
own data. See the README for building a corpus of your own.

Licence: GPL-3.0-or-later
"""

import sys

from . import __version__
from .vera_pipeline import VERAPipeline, VerificationOutcome


def _tolerate_narrow_console():
    """Replace characters the console cannot show instead of crashing.

    Formulas contain logic symbols; a console that is not UTF-8 (cp1252 on
    many Windows set-ups) cannot print them. This affects only this script's
    output, never a verdict.
    """
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass


def print_banner():
    print()
    print("=" * 68)
    print("  V.E.R.A. (Verified Existence and Reason Architecture)")
    print(f"  Demonstration, version {__version__}, built-in demonstration corpus")
    print("=" * 68)
    print()


def run_demo():
    _tolerate_narrow_console()
    print_banner()
    pipeline = VERAPipeline()

    # -----------------------------------------------------------------------
    # Five sentences, one for each path through the pipeline.
    # -----------------------------------------------------------------------

    demos = [
        {
            "label": "DEMO 1: subject evidenced as existing",
            "query": "Aspirin is an analgesic.",
            "explanation": (
                "Singular predication Analgesic(aspirin): e-type by R1,\n"
                "  so the subject must be evidenced.\n"
                "  The corpus records Aspirin as EXISTS, with a resolvable source.\n"
                "  Expected: VERIFIED (allowed)."
            ),
            "expected": VerificationOutcome.VERIFIED,
        },
        {
            "label": "DEMO 2: subject recorded as not existing",
            "query": "Sherlock Holmes is a detective.",
            "explanation": (
                "e-type predication about a fictional character.\n"
                "  The corpus records Sherlock Holmes as NOT_EXISTS.\n"
                "  Expected: NOT_EXISTS (blocked). The sentence presupposes\n"
                "  something the evidence says is not there."
            ),
            "expected": VerificationOutcome.NOT_EXISTS,
        },
        {
            "label": "DEMO 3: universal statement, nothing presupposed",
            "query": "All swans are white.",
            "explanation": (
                "Universal: forall x (Swan(x) => White(x)).\n"
                "  By R6 an implication is e only if its antecedent is n and its\n"
                "  consequent e; here both are e, so the formula is n-type.\n"
                "  Expected: NO_CHECK_REQUIRED (allowed without a lookup). This\n"
                "  says nothing about whether the statement is true."
            ),
            "expected": VerificationOutcome.NO_CHECK_REQUIRED,
        },
        {
            "label": "DEMO 4: subject unknown to the corpus",
            "query": "Zarkonite is a rare mineral.",
            "explanation": (
                "e-type predication about a name the corpus does not hold.\n"
                "  The lookup returns UNKNOWN: neither evidenced nor recorded absent.\n"
                "  Expected: REFUSAL (blocked). V.E.R.A. fails closed rather\n"
                "  than guess."
            ),
            "expected": VerificationOutcome.REFUSAL,
        },
        {
            "label": "DEMO 5: subject found through an alias",
            "query": "Acetaminophen is used for pain relief.",
            "explanation": (
                "Acetaminophen is the US name; in New Zealand and the UK it is\n"
                "  Paracetamol. The corpus alias table maps one to the other.\n"
                "  Expected: VERIFIED (allowed), under the canonical name."
            ),
            "expected": VerificationOutcome.VERIFIED,
        },
    ]

    results_summary = []

    for demo in demos:
        print(f"\n{'-' * 68}")
        print(f"  {demo['label']}")
        print(f"{'-' * 68}")
        print(f"  Sentence: \"{demo['query']}\"")
        print()
        print("  Reading:")
        for line in demo["explanation"].split("\n"):
            print(f"    {line}")
        print()

        response = pipeline.run(demo["query"])

        mark = "as expected" if response.outcome == demo["expected"] else "NOT AS EXPECTED"
        print(f"  Outcome:   {response.outcome.value} ({mark})")
        print(f"  Formula:   {response.characteristic or 'n/a'}-type")
        print(f"  Subjects:  {response.subjects}")
        print(f"  Time:      {response.processing_time_ms}ms")
        print()

        if response.existence_results:
            print("  Existence lookups:")
            for er in response.existence_results:
                prov_source = er.provenance.source_type if er.provenance else "no provenance"
                canonical = (f" -> '{er.canonical_name}'"
                             if er.canonical_name and er.canonical_name != er.entity_name else "")
                print(f"    '{er.entity_name}'{canonical}: {er.existence_status.value} "
                      f"(source: {prov_source})")
        print()
        print(f"  Message:   {response.summary[:120]}")

        results_summary.append({
            "demo": demo["label"],
            "expected": demo["expected"].value,
            "actual": response.outcome.value,
            "pass": response.outcome == demo["expected"],
        })

    # -----------------------------------------------------------------------
    # Full audit trail for demo 1
    # -----------------------------------------------------------------------
    print(f"\n{'=' * 68}")
    print("  FULL AUDIT TRAIL: demo 1 (Aspirin)")
    print(f"{'=' * 68}")
    first_response = pipeline.run("Aspirin is an analgesic.")
    first_response.print_audit_trail()

    # -----------------------------------------------------------------------
    # Summary
    # -----------------------------------------------------------------------
    print(f"\n{'=' * 68}")
    print("  Summary")
    print(f"{'=' * 68}")
    passed = sum(1 for r in results_summary if r["pass"])
    print(f"\n  {passed}/{len(results_summary)} demos produced expected outcomes\n")
    for r in results_summary:
        mark = "ok  " if r["pass"] else "FAIL"
        print(f"  {mark}  {r['demo']}")
        if not r["pass"]:
            print(f"        Expected: {r['expected']}  Got: {r['actual']}")

    print()
    print(f"  V.E.R.A. {__version__}, against the built-in demonstration corpus.")
    print("  Source and issues: https://github.com/andreas-linux/vera/")
    print()

    pipeline.close()


if __name__ == "__main__":
    run_demo()
