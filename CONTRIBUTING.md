# Contributing to V.E.R.A.

Thank you for your interest. V.E.R.A. is an existence gate: it decides whether an English sentence
presupposes that something exists and, if so, checks that thing against a corpus of evidence. The
[README](README.md) says what it does today and what it declines. Please read it first: a change
that makes the engine answer more often but less carefully is not an improvement here.

## Setting up

V.E.R.A. needs Python 3.10 or later and has no runtime dependencies.

```
git clone https://github.com/andreas-linux/vera.git
cd vera
python -m venv .venv
```

Activate the environment (`.venv\Scripts\activate` on Windows, `source .venv/bin/activate`
elsewhere), then:

```
pip install -e ".[test]"
python -m pytest tests
```

The test run ends with one skipped test unless the MCP SDK is installed (`pip install -e
".[test,mcp]"`), which the MCP server test needs. CI runs the tests on Python 3.10 to 3.13 with
the `test` and `mcp` extras, checks that the `vera` command runs, and builds the package.

`pip install -e ".[dev]"` adds black, isort, ruff and mypy; their settings are in
`pyproject.toml`. CI does not run them.

## What a change must show

- **Tests with every change.** A fix comes with a test that fails before it and passes after.
  A new sentence form comes with tests for the form and for nearby sentences that must not change.
- **Never weaken a test to make it pass.** Do not delete, skip or loosen an existing test. If you
  believe a test expects the wrong verdict, open an issue and say why.
- **Fail closed.** When the engine cannot read a sentence or cannot look a name up, it must block
  or refuse, never allow. A check that cannot run is a failure, not a pass.
- **Say what a user sees.** If a change alters any verdict, list the sentences whose verdict
  changes, in both the default and the strict mode, in the pull request.

## Sentence forms and the logic

Each sentence form the parser reads follows a written convention in
[docs/SENTENCE_CONVENTIONS.md](docs/SENTENCE_CONVENTIONS.md): how the sentence is read, which
names are checked, and whether it is existentially loaded. Implement a form only as its
convention says. If a sentence needs a reading no convention covers, do not decide it in code:
open an issue with the sentence and the readings you see. Readings of sentence forms are decided
by the maintainer.

The loading rules R1 to R9 come from Wessel (1992) and K.-H. Krampitz. Keep their numbering as in
the README and the specification documents in `docs/Preliminary/`, cite the source for any rule
you touch, and keep validated rules apart from implementation choices in comments and docstrings.

## Corpus entries

The verdict is only as good as the corpus, so every entry needs a source: a URL that can be
re-read (`vera corpus add ... --url`) or, failing that, a source identified by name
(`--named-source`). `vera import citations` builds entries from numbered references; `vera import
table` records names as candidates only, which are never evidence. Corpus files are not part of
this repository; send a proposal for shared entries as an issue first.

## Test data

- Use invented names, or well-known public entities stated neutrally ("Aspirin is an analgesic").
- No real private persons.
- No names of real iwi, hapū or rōpū.
- What is said about real people and organisations stays bland and neutral.

## Writing

British English in code comments, docstrings and documents. No em dashes. Macrons on te reo Māori
words. Plain statements: say what the code does, and do not claim more than a test or a run shows.
No figure about how well the engine does belongs anywhere but
[docs/EVALUATION.md](docs/EVALUATION.md), with its set, date and limits.

## Pull requests

1. Fork the repository and create a branch (`fix/...`, `docs/...`, `feature/...`).
2. Make the change with its tests; run `python -m pytest tests`.
3. Write a commit message that says what changed and why.
4. Open a pull request against `main`, with the verdict changes listed if there are any.

## Questions

Open an issue at <https://github.com/andreas-linux/vera/issues> for bugs, sentence forms and
questions. Be respectful, give constructive feedback and assume good intentions.

## Licence

V.E.R.A. is licensed under GPL-3.0-or-later. By contributing you agree that your contribution is
licensed under the same terms.
