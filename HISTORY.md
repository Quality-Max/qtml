# From declaring a test to checking a repair

A passing assertion can answer the wrong question. QTML began with a way
to state the question. Work on interchange and runtime evidence followed.
These dates refer to source changes and local experiments. They do not
establish public release dates or research priority.

## 10 February 2026 · What may change?

The first Python implementation modeled `Intent`, constraints and healing
policy together. Section 3.12 of the [language draft](spec/QTML-v0.1.md#312-healing-directives)
already described locator repair, attempt limits and escalation. The CLI,
language server and editor grammars followed that day.

The distinction matters when a locator breaks. Permission to try a different
selector leaves the expected result in force. A policy alone cannot establish
which control a runner actually used.

## 12 February 2026 · Can another tool use the same test?

QualityMax integrated the language into its test management workflow.
A contract could travel through other tools before reaching a runner.
That raised a reproducible question. If one tool makes a mandatory constraint
optional during a round trip, will the next tool notice?

## 8–11 September 2026 · Which changes survive interchange?

The [interchange work](spec/interchange-v1.md) introduced versioned semantic
identity and a lossless export path for modeled fields. The legacy hashes
could stay unchanged after an edit to a constraint or repair policy.
The [interchange corpus](tests/test_interchange.py) exercises preservation,
mutation and compatibility. QualityMax subsequently adopted the interchange
path for storage and import/export.

## 28 October 2026 · What identifies a mobile control?

The [Android design notes](https://github.com/Quality-Max/9lives-runner/commit/5c95b3f91278735385783b5783bc91a0dd15504d)
recorded the influence of prior mobile flow work on stable identifiers,
app/build identity and keeping runtime data out of persisted flows.
The earlier mobile format and QTML interchange v1 have different readers.

## 3 December 2026 · Can a green test still be wrong?

A [controlled 9lives experiment](https://github.com/Quality-Max/9lives-runner/commit/efb36f0cb80f521a1336363f9a33c488f80275f9)
separated the appearance of an editor from the identity of the selected
record. A generic assertion can pass for either record. Even a perfectly
preserved contract needs an independent observation of the outcome.

## 18 December 2026 · Can the runner enforce a reviewed intent?

In local synthetic fixtures, an experimental 9lives integration rejected a
repair that selected B and another that selected A but opened B. A matching
A-to-A repair was accepted. Android API 35 emulator and iOS 18.6 Simulator
experiments also rejected a deliberately incorrect receipt expectation.
The native runs used different apps and UI predicates. No real money moved.

The [interchange examples](examples/9lives/README.md) reproduce the
identity checks. Running them here does not reproduce the device experiments.
Those results are scoped to the local fixtures. They leave open how to verify
business effects when the UI itself reports an incorrect result.

## Inspect the history

Run these commands from a full checkout to inspect the language work.

```sh
git log --reverse --date=short --format='%ad %s' -- src/qtml/models.py spec/
git log --reverse -S 'locator_repair' -- src/qtml/models.py
git log --reverse -S 'semantic_digest' -- src/qtml/interchange.py
```

The language commits and linked 9lives changes are primary sources.
The QualityMax deployment history and December integration notes are
maintainer accounts of work outside this repository.
