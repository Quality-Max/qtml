"""Shared identity vectors for the experimental 9lives consumer profile."""

import hashlib
from pathlib import Path

import pytest

from qtml.interchange import decode, encode, identities

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "9lives"
PINS = {
    "open": "df013d3818311272455c9c98582a1c2aea0c3ec8b01c2fd50b6cfb35832b0306",
    "tap": "9197c96782383e1869d7ec6a97aa4f34e183c84329de7a6843cda18adebd8ca4",
    "tap-text": "42a2e126ca51faf0473b2b79eaec9a7d31a8a1ec7dfa6364cf4cafd6812335bf",
}


@pytest.mark.parametrize("name", PINS)
def test_consumer_identity(name):
    document, transport = decode((EXAMPLES / f"{name}.qtml.json").read_text(encoding="utf-8"))
    digest = "qtml-semantic/1:sha256:" + PINS[name]
    assert identities(document, transport)["semantic_digest"] == digest
    restored = decode(encode(document, transport))
    assert identities(*restored)["semantic_digest"] == digest
    intent = document.contracts[0].intents[0]
    if name == "tap-text":
        expected = hashlib.sha256(b"Sent $5").hexdigest()
        assert intent.then == f"text id=receipt sha256={expected}"
    intent.healing.max_attempts = 2
    assert identities(document, transport)["semantic_digest"] != digest


def test_generic_editor_is_a_different_requirement():
    document, transport = decode((EXAMPLES / "open.qtml.json").read_text(encoding="utf-8"))
    original = identities(document, transport)["semantic_digest"]
    document.contracts[0].intents[0].then = "appears id=editor"
    assert identities(document, transport)["semantic_digest"] != original


def test_rejected_strategy_does_not_emit_input(capsys, recwarn):
    source = """QTML/1.0
contract Records @app("demo") {
    intent Open {
        when: click id=edit-a
        then: appears id=editor-a
        healing {
            strategy: unsupported_synthetic_strategy
        }
    }
}
"""
    with pytest.raises(ValueError) as error:
        decode(source)
    output = capsys.readouterr()
    assert "unsupported_synthetic_strategy" not in str(error.value) + output.out + output.err
    assert not recwarn
