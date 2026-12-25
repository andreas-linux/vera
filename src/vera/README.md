# The `vera` package

This folder is the source of the `vera` Python package. What V.E.R.A. does, how to install it,
and its limits are in the [README](../../README.md) at the top of the repository; this page only
says which module does what.

V.E.R.A. checks whether an English sentence presupposes that something exists and, if so, whether
a corpus of evidence says that thing exists. It reduces one kind of error (talking about things
that are not there as if they were); it does not eliminate hallucinations, does not wrap a
language model, and does not check whether a property is true.

## Modules

| Module | What it does |
|---|---|
| `vera_pipeline.py` | `VERAPipeline.run(sentence)`: parse, decide e or n, look subjects up, return a verdict with an audit trail |
| `formula_parser.py` | reads one English sentence into an NTP formula by patterns, following the written sentence conventions |
| `krampitz_analyzer.py` | gives a formula its characteristic, e (existentially loaded) or n, by the rules R1 to R9 |
| `e_verification_service.py` | the E! Corpus: entities, aliases, existence status and provenance in SQLite |
| `corpus_schema.py` | the corpus schema and its migrations |
| `name_tokeniser.py` | finds every name in a sentence for strict mode, without parsing it |
| `claim_extractor.py` | experimental: splits text or tool-call JSON into single claims with their names and characteristic; looks nothing up; unit-tested, never scored on an unseen set |
| `importers.py` | builds corpus entries from numbered citations, and candidates from Markdown tables |
| `cli.py` | the `vera` command line |
| `mcp_server.py` | the `vera-mcp` server for MCP clients (needs the `mcp` extra) |
| `demo_first_query.py` | five sentences through the pipeline, one per path, with an audit trail |

Identity reasoning between differently named entities (Wessel's D1 to D4) is not implemented.

## Try it

After `pip install -e ".[test]"` at the top of the repository:

```
python -m vera.demo_first_query
```

It runs five sentences against the built-in demonstration corpus, and its summary reports
`5/5 demos produced expected outcomes`. The demonstration corpus is a handful of entries for
trying the tool, not a knowledge base.

## The theory

> Wessel, H. (1992). *Existenz, Ununterscheidbarkeit, Identität.* Wissenschaftliche Zeitschrift der
> Humboldt-Universität zu Berlin, Reihe Geistes- und Sozialwiss. 41, pp. 30 to 39.

The loading rules R1 to R9 are due to Wessel and K.-H. Krampitz (Dissertation B, 1990). The design
history is in the V.E.R.A. Saturday series and in the documents under `docs/`; the January 2026
drafts in `docs/archive/` describe a hosted platform that was not built.

## Licence

GPL-3.0-or-later.
