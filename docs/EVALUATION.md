# How V.E.R.A. is evaluated

Version: 0.2.0, 25 December 2026. Status: signed by the maintainer on 25 December 2026; the sentence
on the release commit, under the set from a model of another family, was added afterwards. The section
"Determinism across processes" and the wording of the determinism check were added on 3 January 2027
and are not yet signed.

This is the only public document that carries evaluation figures. They are internal measurements
on test sentences written by language models, checked against a fixed list of 83 entities. They
are not accuracy rates, they say nothing about text at large, and most of the sentences were
written and labelled by the same model family (Claude, by Anthropic) that helped write the engine
and its fixes. That limitation stands beside every table below. One set, the outside-model set at
the end of this page, was written by a model from another family and scored once at the release
candidate; its own limits are stated with it.

## Method

### The fixture
A frozen list of 83 entities: 56 that exist, each with a resolvable public reference; 15 that do
not exist (fictional or mythical); and 12 invented entities recorded as existing on named-only
evidence (a source identified by name, with nothing to re-read), which test the evidence basis the
engine reports. The engine is run against a corpus built from this list and nothing else. A name not in the corpus is UNKNOWN, and
an UNKNOWN name in an existentially loaded sentence is refused.

### Two readings of every sentence
Each test sentence has two gold outcomes:
- **Gate reading.** Allow only if every entity the sentence names is evidenced as existing.
- **NTP reading.** As the gate reading, except that a sentence which is not existentially loaded
  (characteristic n under rules R1 to R8) is allowed without a check, because its truth does not
  depend on whether its subject exists.

The default mode of `vera check` is judged against the NTP reading, and `--strict` against the gate
reading. The cross figures (default mode against the gate reading, strict mode against the NTP
reading) are shown as information: they show what each mode lets through or stops by design.

Each sentence also has a gold loading label, e or n. In the prose sets it is derived by rule: the
writer gives a formal rendering of each sentence, and a script applies R1 to R8 to that rendering
with no English parsing involved. A sentence whose derived label differs from the written one is
not used until the difference is resolved; no label is changed to fit the engine.

Some sentence forms need a reading convention that R1 to R8 do not settle on their own (for
example "X was never P", or "Only X is P"). Each such convention is decided once by the project's
logic authority and then applies to every later set. Sentences in a form that no convention covers
are left unscored rather than guessed.

### Sets
- **Template set.** 1,200 sentences from a seeded generator, 120 per class, with a 60/40
  development and held-out split fixed before any run. Its held-out part is used only in aggregate.
  Template sentences are far less varied than prose, and the engine was developed against them, so
  their figures describe the engine on those constructions only.
- **C000.** 600 prose sentences written by two model families other than Claude, labelled blind by
  three model families. They have been used to develop fixes, so they are development material.
- **C001 to C013, unseen cycles.** Each cycle is 300 new prose sentences written by a separate run
  that does not see the engine code or any results, labelled by the writer under the written
  conventions with the loading label checked by rule as above, and gold outcomes built from the
  fixture by script, then scored exactly once against the engine as it stood. Only after scoring does a cycle become development material
  for the next round of fixes. Writer and labeller are Claude for every cycle.
- **Outside-model set.** 300 prose sentences written by a model of another family, labelled by
  rule, frozen with a hash and scored exactly once, at the release candidate. Its section at the
  end of this page gives the method and the result.

A scored set is frozen with a hash and never relabelled. When a later convention reads a frozen
sentence differently from its frozen label, the sentence is listed as standing against the
convention; the engine follows the convention, and a change on such a sentence is reported as
information, not as a regression.

### What the measures mean
- **False allow:** a sentence the engine allowed whose gold outcome is block.
- **False block:** a sentence the engine blocked (REFUSAL, NOT_EXISTS or PARSE_FAILED) whose gold
  outcome is allow.
- **Wrong verdict:** a false allow, or a false NOT_EXISTS (the engine said a thing does not exist
  when the gold says allow). A wrong verdict is an error.
- **Refusal:** REFUSAL on a sentence whose gold outcome is allow. A refusal is a failure to help,
  not an error: the engine declined because it could not establish existence.
- **PARSE_FAILED** counts as a block and as a refusal. The engine of this version never returns
  PARSE_FAILED: a sentence it cannot read is reported as ERROR (error code VERA-005, "not
  evaluated", exit code 2). The harness keeps ERROR on a line of its own, outside the false-block
  count; no results file behind this document records an ERROR.
- **Loading agreement:** the engine's e or n characteristic equals the gold loading label.
- **Label-free checks** read no gold label at all. M1: prefixing "It is not the case that" to a
  sentence gives the opposite characteristic (rules R2 and R3). M2: prefixing it twice gives the
  original characteristic back. M3: in a sentence the engine allowed as VERIFIED, replacing one
  named entity with a name that is in no corpus must turn the outcome into a block; a failure here
  would be a false allow. Sentences opening with "It is not", "If", "Either" or "Although", and
  questions, are left out of M1 and M2. Any violation is listed by sentence.
- **Determinism:** every sentence is run twice inside one process; the share of sentences where the two
  runs agree. This cannot show a difference between two processes. That was checked separately: see
  [Determinism across processes](#determinism-across-processes).

A sentence counts in a measure only where the relevant gold outcome is scored, so denominators
differ between measures and readings.

## Figures

Every figure below was read from a named results file on 24 December 2026, except the rows for
C012, C013 and the outside-model set, read on 25 December 2026, and the section "Determinism across
processes", measured on 1 January 2027 and read on 3 January 2027. "Unseen, scored once" rows give
each cycle at the commit it was scored on, the only time it was unseen. "Development" rows give
every set at commit b2e8bd4, the head of the development branch on 24 December 2026; except for
C011, those sentences had already been used to develop fixes, so these rows are not unseen
figures. The development rows were not re-measured at the release candidate. C002 was scored on 1ee7dd4 with a then-uncommitted change applied, marked
"1ee7dd4+uncommitted-A".

**Limitation for every table: except for C000, the same model family wrote the sentences, labelled
them and helped write the fixes. The one set written by another model family and scored at the
release candidate has its own section at the end of this page.**

### False allow (default mode on the NTP reading; strict mode on the gate reading)

| Set | Writer | Engine commit | Date | Default mode | Strict mode |
|---|---|---|---|---|---|
| C001 (unseen, scored once) | Claude | 1ee7dd4 | 23 Dec 2026 | 1/144 | 0/164 |
| C002 (unseen, scored once) | Claude | 1ee7dd4+uncommitted-A | 23 Dec 2026 | 2/143 | 0/163 |
| C003 (unseen, scored once) | Claude | eca49a3 | 23 Dec 2026 | 1/136 | 1/163 |
| C004 (unseen, scored once) | Claude | eca49a3 | 23 Dec 2026 | 6/151 | 2/173 |
| C005 (unseen, scored once) | Claude | 1c9e6c6 | 23 Dec 2026 | 4/154 | 0/169 |
| C006 (unseen, scored once) | Claude | d5876ce | 23 Dec 2026 | 0/143 | 0/169 |
| C007 (unseen, scored once) | Claude | 7b22018 | 23 Dec 2026 | 0/154 | 0/173 |
| C008 (unseen, scored once) | Claude | 6b9e54f | 23 Dec 2026 | 1/148 | 0/166 |
| C009 (unseen, scored once) | Claude | 305cbe6 | 23 Dec 2026 | 0/137 | 0/163 |
| C010 (unseen, scored once) | Claude | f575024 | 23 Dec 2026 | 1/149 | 0/168 |
| C011 (unseen, scored once) | Claude | b2e8bd4 | 24 Dec 2026 | 1/151 | 0/166 |
| C012 (unseen, scored once) | Claude | 14ca2c4 | 25 Dec 2026 | 0/150 | 0/167 |
| C013 (unseen, scored once) | Claude | fb96e2f | 25 Dec 2026 | 0/150 | 0/166 |
| template (development) | seeded template generator (Claude-written templates) | b2e8bd4 | 24 Dec 2026 | 0/644 | 0/678 |
| C000 (development) | two non-Claude models; labels by three families | b2e8bd4 | 24 Dec 2026 | 1/284 | 0/338 |
| C001 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/144 | 0/164 |
| C002 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/143 | 0/163 |
| C003 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/136 | 0/163 |
| C004 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/151 | 0/173 |
| C005 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/154 | 0/169 |
| C006 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/143 | 0/169 |
| C007 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/154 | 0/173 |
| C008 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/148 | 0/166 |
| C009 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/137 | 0/163 |
| C010 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/149 | 0/168 |

### False block (default mode on the NTP reading; strict mode on the gate reading)

| Set | Writer | Engine commit | Date | Default mode | Strict mode |
|---|---|---|---|---|---|
| C001 (unseen, scored once) | Claude | 1ee7dd4 | 23 Dec 2026 | 25/134 | 23/108 |
| C002 (unseen, scored once) | Claude | 1ee7dd4+uncommitted-A | 23 Dec 2026 | 30/133 | 26/98 |
| C003 (unseen, scored once) | Claude | eca49a3 | 23 Dec 2026 | 38/143 | 35/104 |
| C004 (unseen, scored once) | Claude | eca49a3 | 23 Dec 2026 | 40/137 | 36/108 |
| C005 (unseen, scored once) | Claude | 1c9e6c6 | 23 Dec 2026 | 48/131 | 36/109 |
| C006 (unseen, scored once) | Claude | d5876ce | 23 Dec 2026 | 67/147 | 48/112 |
| C007 (unseen, scored once) | Claude | 7b22018 | 23 Dec 2026 | 33/138 | 37/114 |
| C008 (unseen, scored once) | Claude | 6b9e54f | 23 Dec 2026 | 42/137 | 41/109 |
| C009 (unseen, scored once) | Claude | 305cbe6 | 23 Dec 2026 | 21/143 | 23/112 |
| C010 (unseen, scored once) | Claude | f575024 | 23 Dec 2026 | 28/135 | 26/109 |
| C011 (unseen, scored once) | Claude | b2e8bd4 | 24 Dec 2026 | 17/136 | 20/114 |
| C012 (unseen, scored once) | Claude | 14ca2c4 | 25 Dec 2026 | 16/136 | 25/107 |
| C013 (unseen, scored once) | Claude | fb96e2f | 25 Dec 2026 | 21/136 | 19/111 |
| template (development) | seeded template generator (Claude-written templates) | b2e8bd4 | 24 Dec 2026 | 0/556 | 0/522 |
| C000 (development) | two non-Claude models; labels by three families | b2e8bd4 | 24 Dec 2026 | 0/304 | 3/232 |
| C001 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 18/134 | 22/108 |
| C002 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 25/133 | 21/98 |
| C003 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 24/143 | 27/104 |
| C004 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 22/137 | 25/108 |
| C005 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 20/131 | 23/109 |
| C006 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 27/147 | 29/112 |
| C007 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 22/138 | 28/114 |
| C008 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 33/137 | 39/109 |
| C009 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 19/143 | 23/112 |
| C010 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 25/135 | 26/109 |

### Loading (e or n) agrees with the gold label

| Set | Writer | Engine commit | Date | Default mode | Strict mode |
|---|---|---|---|---|---|
| C001 (unseen, scored once) | Claude | 1ee7dd4 | 23 Dec 2026 | 273/285 | 273/285 |
| C002 (unseen, scored once) | Claude | 1ee7dd4+uncommitted-A | 23 Dec 2026 | 279/288 | 279/288 |
| C003 (unseen, scored once) | Claude | eca49a3 | 23 Dec 2026 | 279/291 | 279/291 |
| C004 (unseen, scored once) | Claude | eca49a3 | 23 Dec 2026 | 274/298 | 274/298 |
| C005 (unseen, scored once) | Claude | 1c9e6c6 | 23 Dec 2026 | 263/298 | 263/298 |
| C006 (unseen, scored once) | Claude | d5876ce | 23 Dec 2026 | 263/300 | 263/300 |
| C007 (unseen, scored once) | Claude | 7b22018 | 23 Dec 2026 | 291/300 | 291/300 |
| C008 (unseen, scored once) | Claude | 6b9e54f | 23 Dec 2026 | 278/294 | 278/294 |
| C009 (unseen, scored once) | Claude | 305cbe6 | 23 Dec 2026 | 285/294 | 285/294 |
| C010 (unseen, scored once) | Claude | f575024 | 23 Dec 2026 | 289/300 | 289/300 |
| C011 (unseen, scored once) | Claude | b2e8bd4 | 24 Dec 2026 | 292/300 | 292/300 |
| C012 (unseen, scored once) | Claude | 14ca2c4 | 25 Dec 2026 | 297/300 | 297/300 |
| C013 (unseen, scored once) | Claude | fb96e2f | 25 Dec 2026 | 297/300 | 297/300 |
| template (development) | seeded template generator (Claude-written templates) | b2e8bd4 | 24 Dec 2026 | 1200/1200 | 1200/1200 |
| C000 (development) | two non-Claude models; labels by three families | b2e8bd4 | 24 Dec 2026 | 599/600 | 599/600 |
| C001 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 280/285 | 280/285 |
| C002 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 282/288 | 282/288 |
| C003 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 288/291 | 288/291 |
| C004 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 294/298 | 294/298 |
| C005 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 289/298 | 289/298 |
| C006 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 292/300 | 292/300 |
| C007 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 296/300 | 296/300 |
| C008 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 285/294 | 285/294 |
| C009 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 287/294 | 287/294 |
| C010 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 293/300 | 293/300 |

### PARSE_FAILED (counted as a block and a refusal)

| Set | Writer | Engine commit | Date | Default mode | Strict mode |
|---|---|---|---|---|---|
| C001 (unseen, scored once) | Claude | 1ee7dd4 | 23 Dec 2026 | n/a | n/a |
| C002 (unseen, scored once) | Claude | 1ee7dd4+uncommitted-A | 23 Dec 2026 | n/a | n/a |
| C003 (unseen, scored once) | Claude | eca49a3 | 23 Dec 2026 | n/a | n/a |
| C004 (unseen, scored once) | Claude | eca49a3 | 23 Dec 2026 | n/a | n/a |
| C005 (unseen, scored once) | Claude | 1c9e6c6 | 23 Dec 2026 | n/a | n/a |
| C006 (unseen, scored once) | Claude | d5876ce | 23 Dec 2026 | n/a | n/a |
| C007 (unseen, scored once) | Claude | 7b22018 | 23 Dec 2026 | n/a | n/a |
| C008 (unseen, scored once) | Claude | 6b9e54f | 23 Dec 2026 | 0/300 | 0/300 |
| C009 (unseen, scored once) | Claude | 305cbe6 | 23 Dec 2026 | 0/300 | 0/300 |
| C010 (unseen, scored once) | Claude | f575024 | 23 Dec 2026 | 0/300 | 0/300 |
| C011 (unseen, scored once) | Claude | b2e8bd4 | 24 Dec 2026 | 0/300 | 0/300 |
| C012 (unseen, scored once) | Claude | 14ca2c4 | 25 Dec 2026 | 0/300 | 0/300 |
| C013 (unseen, scored once) | Claude | fb96e2f | 25 Dec 2026 | 0/300 | 0/300 |
| template (development) | seeded template generator (Claude-written templates) | b2e8bd4 | 24 Dec 2026 | 0/1200 | 0/1200 |
| C000 (development) | two non-Claude models; labels by three families | b2e8bd4 | 24 Dec 2026 | 0/600 | 0/600 |
| C001 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/300 | 0/300 |
| C002 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/300 | 0/300 |
| C003 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/300 | 0/300 |
| C004 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/300 | 0/300 |
| C005 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/300 | 0/300 |
| C006 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/300 | 0/300 |
| C007 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/300 | 0/300 |
| C008 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/300 | 0/300 |
| C009 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/300 | 0/300 |
| C010 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 0/300 | 0/300 |

### Determinism (two runs inside one process agree)

| Set | Writer | Engine commit | Date | Default mode | Strict mode |
|---|---|---|---|---|---|
| C001 (unseen, scored once) | Claude | 1ee7dd4 | 23 Dec 2026 | 300/300 | 300/300 |
| C002 (unseen, scored once) | Claude | 1ee7dd4+uncommitted-A | 23 Dec 2026 | 300/300 | 300/300 |
| C003 (unseen, scored once) | Claude | eca49a3 | 23 Dec 2026 | 300/300 | 300/300 |
| C004 (unseen, scored once) | Claude | eca49a3 | 23 Dec 2026 | 300/300 | 300/300 |
| C005 (unseen, scored once) | Claude | 1c9e6c6 | 23 Dec 2026 | 300/300 | 300/300 |
| C006 (unseen, scored once) | Claude | d5876ce | 23 Dec 2026 | 300/300 | 300/300 |
| C007 (unseen, scored once) | Claude | 7b22018 | 23 Dec 2026 | 300/300 | 300/300 |
| C008 (unseen, scored once) | Claude | 6b9e54f | 23 Dec 2026 | 300/300 | 300/300 |
| C009 (unseen, scored once) | Claude | 305cbe6 | 23 Dec 2026 | 300/300 | 300/300 |
| C010 (unseen, scored once) | Claude | f575024 | 23 Dec 2026 | 300/300 | 300/300 |
| C011 (unseen, scored once) | Claude | b2e8bd4 | 24 Dec 2026 | 300/300 | 300/300 |
| C012 (unseen, scored once) | Claude | 14ca2c4 | 25 Dec 2026 | 300/300 | 300/300 |
| C013 (unseen, scored once) | Claude | fb96e2f | 25 Dec 2026 | 300/300 | 300/300 |
| template (development) | seeded template generator (Claude-written templates) | b2e8bd4 | 24 Dec 2026 | 1200/1200 | 1200/1200 |
| C000 (development) | two non-Claude models; labels by three families | b2e8bd4 | 24 Dec 2026 | 600/600 | 600/600 |
| C001 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 300/300 | 300/300 |
| C002 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 300/300 | 300/300 |
| C003 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 300/300 | 300/300 |
| C004 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 300/300 | 300/300 |
| C005 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 300/300 | 300/300 |
| C006 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 300/300 | 300/300 |
| C007 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 300/300 | 300/300 |
| C008 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 300/300 | 300/300 |
| C009 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 300/300 | 300/300 |
| C010 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 300/300 | 300/300 |

### Determinism across processes
The table above compares two runs inside one process. On 1 January 2027 we ran the 0.2.0 release (the
engine code of commit 42cbde2) in separate processes and compared the whole output. Python orders a set
of strings differently from one process to the next, and the parser builds its list of subjects from
such a set.

**Sets and writers.** 6,000 sentences, each in both modes: the template set (1,200, seeded generator with
Claude-written templates), C000 (600, two non-Claude models), C001 to C013 (3,900, Claude) and the
outside-model set (300, gemini-4-carbon). Only the text of the sentences was used: no label was read and
nothing was scored, so this is not a second scoring of the outside-model set.

| Over all processes compared | Sentences |
|---|---|
| Verdict differs | 0/6000 |
| Loading differs | 0/6000 |
| Order of the subjects differs, and the audit trail with it | 710/6000 |

The counts are the same in each mode, and none of the 710 sentences is in the template set. Where the
order of the subjects changed, the summary often changed too, because it lists them. For a caller this
means that a program that acts on the verdict is not affected on these sentences, but the JSON output and
the audit trail of two processes can differ in order, so do not compare or hash them. A fix is planned
for 0.2.1.

**Limits.** One machine, one version of Python (3.13.14 on Windows), one corpus (the 83-entity fixture),
and the Python interface only, not the command line or the MCP server. No difference in a verdict is a
measurement on these sentences, not a proof. Most of the sentences were written by the same model family
that helped write the engine.

### Information only: default mode on the gate reading (false allow) and strict mode on the NTP reading (false block)

| Set | Writer | Engine commit | Date | Default mode | Strict mode |
|---|---|---|---|---|---|
| C001 (unseen, scored once) | Claude | 1ee7dd4 | 23 Dec 2026 | 18/164 | 49/134 |
| C002 (unseen, scored once) | Claude | 1ee7dd4+uncommitted-A | 23 Dec 2026 | 22/163 | 58/133 |
| C003 (unseen, scored once) | Claude | eca49a3 | 23 Dec 2026 | 28/163 | 73/143 |
| C004 (unseen, scored once) | Claude | eca49a3 | 23 Dec 2026 | 25/173 | 63/137 |
| C005 (unseen, scored once) | Claude | 1c9e6c6 | 23 Dec 2026 | 10/169 | 58/131 |
| C006 (unseen, scored once) | Claude | d5876ce | 23 Dec 2026 | 14/169 | 83/147 |
| C007 (unseen, scored once) | Claude | 7b22018 | 23 Dec 2026 | 18/173 | 61/138 |
| C008 (unseen, scored once) | Claude | 6b9e54f | 23 Dec 2026 | 18/166 | 69/137 |
| C009 (unseen, scored once) | Claude | 305cbe6 | 23 Dec 2026 | 26/163 | 54/143 |
| C010 (unseen, scored once) | Claude | f575024 | 23 Dec 2026 | 18/168 | 52/135 |
| C011 (unseen, scored once) | Claude | b2e8bd4 | 24 Dec 2026 | 16/166 | 42/136 |
| C012 (unseen, scored once) | Claude | 14ca2c4 | 25 Dec 2026 | 17/167 | 54/136 |
| C013 (unseen, scored once) | Claude | fb96e2f | 25 Dec 2026 | 16/166 | 44/136 |
| template (development) | seeded template generator (Claude-written templates) | b2e8bd4 | 24 Dec 2026 | 34/678 | 34/556 |
| C000 (development) | two non-Claude models; labels by three families | b2e8bd4 | 24 Dec 2026 | 55/338 | 75/304 |
| C001 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 20/164 | 48/134 |
| C002 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 20/163 | 53/133 |
| C003 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 27/163 | 65/143 |
| C004 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 22/173 | 54/137 |
| C005 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 12/169 | 45/131 |
| C006 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 26/169 | 64/147 |
| C007 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 18/173 | 52/138 |
| C008 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 17/166 | 67/137 |
| C009 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 26/163 | 54/143 |
| C010 (development) | Claude | b2e8bd4 | 24 Dec 2026 | 17/168 | 52/135 |

### Label-free checks, as scored (unseen cycles)

| Set | Engine commit | Mode | M1 | M2 | M3 | Violations |
|---|---|---|---|---|---|---|
| C001 | 1ee7dd4 | default | 268/268 | 268/268 | 128/128 | 0 |
| C001 | 1ee7dd4 | strict | 268/268 | 268/268 | 128/128 | 0 |
| C002 | 1ee7dd4+uncommitted-A | default | 269/269 | 269/269 | 138/138 | 0 |
| C002 | 1ee7dd4+uncommitted-A | strict | 269/269 | 269/269 | 138/138 | 0 |
| C003 | eca49a3 | default | 268/268 | 268/268 | 105/105 | 0 |
| C003 | eca49a3 | strict | 268/268 | 268/268 | 105/105 | 0 |
| C004 | eca49a3 | default | 276/276 | 276/276 | 115/115 | 0 |
| C004 | eca49a3 | strict | 276/276 | 276/276 | 115/115 | 0 |
| C005 | 1c9e6c6 | default | 277/277 | 277/277 | 154/154 | 0 |
| C005 | 1c9e6c6 | strict | 277/277 | 277/277 | 154/154 | 0 |
| C006 | d5876ce | default | 275/275 | 275/275 | 111/111 | 0 |
| C006 | d5876ce | strict | 275/275 | 275/275 | 111/111 | 0 |
| C007 | 7b22018 | default | 273/273 | 273/273 | 115/115 | 0 |
| C007 | 7b22018 | strict | 273/273 | 273/273 | 115/115 | 0 |
| C008 | 6b9e54f | default | 282/282 | 282/282 | 117/117 | 0 |
| C008 | 6b9e54f | strict | 282/282 | 282/282 | 117/117 | 0 |
| C009 | 305cbe6 | default | 282/282 | 282/282 | 182/182 | 0 |
| C009 | 305cbe6 | strict | 282/282 | 282/282 | 182/182 | 0 |
| C010 | f575024 | default | 281/281 | 281/281 | 134/134 | 0 |
| C010 | f575024 | strict | 281/281 | 281/281 | 134/134 | 0 |
| C011 | b2e8bd4 | default | 288/288 | 288/288 | 171/171 | 0 |
| C011 | b2e8bd4 | strict | 288/288 | 288/288 | 171/171 | 0 |
| C012 | 14ca2c4 | default | 281/281 | 281/281 | 146/146 | 0 |
| C012 | 14ca2c4 | strict | 281/281 | 281/281 | 142/142 | 0 |
| C013 | fb96e2f | default | 285/285 | 285/285 | 168/168 | 0 |
| C013 | fb96e2f | strict | 285/285 | 285/285 | 168/168 | 0 |


## Reading the figures
- No false allow under strict mode on the gate reading appears in any cycle from C005 onwards as
  scored, and none on any set at b2e8bd4. Under default mode on the NTP reading, C011 had one false
  allow as scored at b2e8bd4 (a sentence of the form "A, as X has made clear"); it was fixed after
  scoring, and a scored cycle is never scored again. The two newest unseen cycles, C012 and C013,
  each scored at its own commit, have no false allow in either mode.
- Default mode does not look up names inside a clause that is not existentially loaded, such as
  "Few readers have finished the story of Captain Nemo." (n, allowed with no check, the name
  reported as not verified); strict mode looks them up and refuses the sentence when a name is not
  evidenced. Some frozen sentences labelled before this reading of "Few" was settled are allowed
  by default mode against their frozen block label; they are listed as standing against the
  convention, as described under Sets.
- The C000 default-mode false allow at b2e8bd4 is a frozen sentence whose label predates a later
  reading convention ("X is not a real N" read as a denial of existence); the engine follows the
  convention.
- False blocks are much more common than false allows on every prose set. The engine is built to
  fail this way: when it cannot establish that every name it must check exists, it blocks. How the
  false blocks split between REFUSAL, NOT_EXISTS and PARSE_FAILED is not broken out here; the
  PARSE_FAILED table shows that none of them is a parse failure where that count was recorded.
- The information table shows that default mode allows many sentences the gate reading would
  block. That is the design of default mode (an n-type sentence needs no existence check), not an
  error; use `--strict` where every named entity must be evidenced.
- The template set shows no false allow and no false block in its own reading for each mode. The
  engine was developed against these templates, so this says only that those constructions are
  handled.

## Figures withdrawn
Two percentage figures for the effect of checking, a 28.9 per cent reduction in hallucination and
a 21.1 per cent improvement in truthfulness, were first published in a V.E.R.A. Saturday article
of 4 July 2026 and repeated in later articles. Both are withdrawn: they were never measured. No
measurement behind them was found in this repository, in the project's working files or in the
articles. They are not evaluation figures of V.E.R.A., they are named here only so that a reader
can match this correction, they appear nowhere else in this repository, and nothing replaces them:
the only figures we publish are the ones on this page, each with its set, date, engine commit and
limits. The published articles are left as they stand; the correction is made in the next article
of the series.

## What is not measured
- Whether a predicate is true. V.E.R.A. 0.2.0 checks existence, not truth: "Aspirin is a planet."
  is allowed. Dates, figures, citations and the truth of claims are not checked and not measured.
- Text at large. All sets are short single sentences written for testing, over 83 entities.
- Sentences, labels and conventions independent of the developer's model family at every step:
  the outside-model set has sentences and labels from another family, but its conventions, the
  review of its notes and every fix are not (see below).
- Real-world corpora: every figure uses the fixture corpus only.
- Per-form figures (which sentence forms meet which standard) are kept in the project's internal
  scope work and are not published here.
- Latency is recorded in the results files but not reported, because the runs were not made on
  controlled hardware.

## How to reproduce
The evaluation harness, the frozen sets and the fixture are kept outside this repository for now.
The fixture pairs real historical names with invented associations in test sentences, and those
files will be published only after they have been reviewed for that. Until then the figures above
cannot be reproduced from this repository alone. Each figure comes from a results file
(`summary.json` and a label-free check file per set and mode) that records the engine commit, the
mode, the corpus hash and every per-sentence outcome.

## Outside-model set
**Set and writer.** 300 new prose sentences written in one call by gemini-4-carbon (Google), a
model family other than Claude, from written instructions that state the reading conventions
settled at the time.
The writer gave each sentence a loading label and a formal rendering; the loading label was checked
against the rendering by rule, the gold outcomes were built from the fixture by script, and the
set was frozen with a hash before the engine was run on it. No engine had been run on these
sentences before scoring.

**Scored once**, on 25 December 2026, at the release candidate, commit 2a531dd (the development
branch at fb96e2f merged into the release branch), both modes. It will not be scored again, and
no fix made before the release was informed by its results. The 0.2.0 release commit differs
from 2a531dd only in documentation and the version string; no engine code changed in between.

**Unscored rows.** 15 sentences have no gold outcome in either reading and no loading label: 6
the writer marked as uncertain, 3 that name entities missing from the fixture's name list, 3 in a
pronoun form that had no settled convention when the set was frozen, 2 whose label disagrees with
how a later convention reads a trailing "as ... confirms" clause, and 1 whose label disagrees with
the rules applied to the writer's own rendering. A further 10 sentences name no entity and are
existentially loaded, so only their loading is scored; and 12 denials of existence are not scored
under the gate reading. Each measure therefore counts 275 sentences on the NTP reading and 263 on
the gate reading.

| Measure | Default mode (NTP reading) | Strict mode (gate reading) |
|---|---|---|
| False allow | 0/133 | 0/156 |
| False block | 29/142 | 34/107 |
| Wrong verdicts (false allow or false NOT_EXISTS) | 0 | 0 |
| Refusals on allow gold | 29/142 | 34/107 |
| PARSE_FAILED | 0/300 | 0/300 |
| Loading agrees with the gold label | 279/285 | 279/285 |
| Determinism (two runs inside one process) | 300/300 | 300/300 |
| Information: default mode on the gate reading (false allow), strict mode on the NTP reading (false block) | 23/156 | 69/142 |

Every false block on this set is a REFUSAL; none is a NOT_EXISTS. The label-free checks were not
run on this set.

**Limitation, in plain words.** The sentences and their labels come from outside the Claude
family. The reading conventions they were written under, the review of the writer's notes, the
decision which rows to leave unscored, and every fix to the engine do not: they were made by the
project with Claude. These are internal measurements on 300 sentences against an 83-entity
fixture, not accuracy rates.
