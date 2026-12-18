# Contributing to QTML

For a parser or interchange bug, include a minimal synthetic input, what
you expected, what changed and the Python version. For security concerns
follow [SECURITY.md](SECURITY.md). Keep private test cases, access details
and screenshots out of public discussions.

## Check a change

From a virtual environment at the repository root, run

```sh
python -m pip install -e '.[dev,lsp]'
python -m pytest -q
black --check src tests
ruff check src tests
qtml validate examples/saucedemo.qtml
```

Include one positive example and one counterexample for changes to language
behavior. When adding a modeled field, check both text and JSON interchange,
including the effect on semantic identity. Preserve unknown optional
extensions. Reject unsupported required features explicitly.

## How changes are reviewed

QualityMax maintains the reference implementation and reviews proposed
changes through pull requests. A language proposal should explain the
problem, show a contract, identify affected consumers and describe migration.
Mark proposed behavior clearly in the draft until it has implementation
and test evidence. A breaking change to canonical identity needs a versioned
migration plan and a compatibility test for old documents.

Keep consumer-specific execution rules in the consumer documentation.
A parser test can show preservation of a constraint. A claim that a runner
enforces it needs a separate runtime test.
