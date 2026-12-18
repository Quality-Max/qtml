# QTML · Quality Testing Meta Language

QTML describes what a test must establish and which repairs it may attempt.
This repository contains the language draft, a Python parser and generator,
a validator, editor support, and a versioned interchange format.

Consider two records with identical **Edit** buttons. A test opens record B
and checks that an editor appeared. It passes, even though the requirement
was to edit A. How can a repair tool tell the difference?

[Research history](HISTORY.md) · [Interchange v1](spec/interchange-v1.md) ·
[Language draft](spec/QTML-v0.1.md) · [Contributing](CONTRIBUTING.md)

## Try a contract

From a checkout, install the package in a virtual environment.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install .
qtml validate examples/saucedemo.qtml
```

The [record example](examples/9lives/open.qtml.json) declares the following
intent inside a QTML interchange document.

```json
{
  "name": "Open",
  "when": "click id=edit-a",
  "then": "appears id=editor-a",
  "healing": {"strategy": "locator_repair", "max_attempts": 1}
}
```

A reviewer can pin the identity of this document. Try weakening its outcome
and compare the identities.

```python
from pathlib import Path
from qtml.interchange import decode, identities

source = Path("examples/9lives/open.qtml.json").read_text(encoding="utf-8")
document, transport = decode(source)
before = identities(document, transport)["semantic_digest"]
print(before)

document.contracts[0].intents[0].then = "appears id=editor"
after = identities(document, transport)["semantic_digest"]
assert before != after
```

An unchanged digest still permits a broken implementation to open B.
A runner needs evidence of the actual target and outcome to reject that
repair. The [three experimental 9lives examples](examples/9lives/README.md)
show how one consumer interprets the strings in `when` and `then`.

## Choose an interface

| Task | Interface |
| --- | --- |
| Read or format a text file | `qtml validate`, `qtml parse`, `qtml format`, `qtml lint` |
| Exchange contracts without dropping modeled fields | `qtml.interchange.decode` and `encode`, retaining transport metadata |
| Compare a contract with a reviewed version | `identities(document, transport)["semantic_digest"]` |
| Check a product’s behavior | A runner with an explicit interpretation of the required predicates |

The [v0.1 draft](spec/QTML-v0.1.md) includes proposed features. The
`QTML/1.0` text header, `qtml-interchange/1` envelope and Python package
version have separate meanings. See the [compatibility matrix](spec/interchange-v1.md#compatibility-matrix)
before choosing a transport. Legacy hashes omit some fields.

## Editor support

Install the optional language server with `python -m pip install '.[lsp]'`.
See the [VS Code extension](editors/vscode/README.md) and
[Prism grammar](editors/prism/prism-qtml.js).

## License

Copyright 2026 QualityMax. [Apache License 2.0](LICENSE).
