# QTML interchange vectors for 9lives

These three documents use a small experimental consumer profile. QTML
preserves the expressions as strings. Their executable meaning belongs to
the runner. The examples require no account or external service to decode.

| Document | Addressed control | Required UI observation |
| --- | --- | --- |
| [Chromium](open.qtml.json) | Click `edit-a` | `editor-a` was absent and becomes visible |
| [Android example](tap.qtml.json) | Tap `send` | `confirmed` changes from unchecked to checked |
| [iOS example](tap-text.qtml.json) | Tap `send` | `receipt` changes to the exact synthetic text `Sent $5` |

The two mobile predicates describe different requirements. A checked box
alone cannot confirm an amount. Hashing a predictable value does not keep
it confidential. Use only public synthetic text in committed examples.

From the repository root, run `python -m pytest -q tests/test_9lives_vectors.py`
after installing the development dependencies. The [tests](../../tests/test_9lives_vectors.py)
pin the same semantic digests used by the local Go integration. A change to a
digest requires review of both the example and the consumer. Recomputing a
pin automatically would defeat the check.

In the experimental runner a candidate is eligible only after both the
reviewed input and the observed transition match. These fixtures illustrate
the contract side. They make no assumption about installed runner versions.
