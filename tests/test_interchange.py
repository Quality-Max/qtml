"""Version 1 interchange corpus: no silent loss at the language boundary."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from qtml import QTMLDocument
from qtml.interchange import (
    DIGEST_VERSION,
    PROFILE,
    SCHEMA,
    decode,
    encode,
    export_format,
    identities,
    matches_identity,
    semantic_digest,
)

FIXTURES = Path(__file__).parent / "fixtures/v1"


def envelope(document, **kwargs):
    return json.dumps({"schema": SCHEMA, "profile": PROFILE, "document": document, **kwargs})


@pytest.mark.parametrize("name", ["legacy.qtml", "multicontract.qtml", "extensions.qtml.json"])
def test_versioned_corpus_roundtrip(name):
    doc, transport = decode((FIXTURES / name).read_text())
    result, metadata = decode(encode(doc, transport))
    assert result.model_dump(mode="json") == doc.model_dump(mode="json")
    assert metadata == transport
    assert identities(result, metadata) == identities(doc, transport)


def test_formatting_and_empty_transport_have_one_identity():
    source = (FIXTURES / "legacy.qtml").read_text()
    doc, _ = decode(source)
    formatted, _ = decode("# comment\n" + source.replace("    ", "\t"))
    empty, transport = decode(envelope(doc.model_dump(mode="json"), extensions={}, required_features=[]))
    assert identities(doc) == identities(formatted) == identities(empty, transport)
    assert identities(doc)["semantic_digest"].startswith(DIGEST_VERSION + ":sha256:")


@pytest.mark.parametrize(
    "path,value",
    [
        (("contracts", 0, "app"), "https://changed.example"),
        (("contracts", 0, "context", "domain"), "changed"),
        (("contracts", 0, "context", "risk"), "low"),
        (("contracts", 0, "context", "feature_flags"), {"cart": False}),
        (("contracts", 0, "context", "network", "type"), "internal"),
        (("contracts", 0, "context", "extra"), {"custom_hint": "changed"}),
        (("contracts", 0, "tags"), ["changed"]),
        (("contracts", 0, "intents", 0, "then"), "total.equals(11)"),
        (("contracts", 0, "intents", 0, "given"), "cart.full()"),
        (("contracts", 0, "intents", 0, "when"), "cart.remove()"),
        (("contracts", 0, "intents", 0, "type"), "api"),
        (("contracts", 0, "intents", 0, "describe"), "Changed"),
        (("contracts", 0, "intents", 0, "requires"), ["verify_badge"]),
        (("contracts", 0, "intents", 0, "independent"), True),
        (("contracts", 0, "intents", 0, "constraints", 0, "mandatory"), False),
        (("contracts", 0, "intents", 0, "constraints", 0, "expression"), "total.currency(EUR)"),
        (("contracts", 0, "intents", 0, "variations", 0, "expression"), "total.equals(7)"),
        (("contracts", 0, "intents", 0, "variations", 1, "then"), "total.equals(1)"),
        (("contracts", 0, "intents", 0, "healing", "max_attempts"), 3),
        (("annotations", 0, "value"), "changed"),
        (("contracts", 1, "intents", 0, "then"), "page.status(201)"),
    ],
)
def test_every_semantic_mutation_changes_identity(path, value):
    original, _ = decode((FIXTURES / "multicontract.qtml").read_text())
    raw = original.model_dump(mode="json")
    target = raw
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    changed = QTMLDocument.model_validate(raw)
    assert semantic_digest(changed) != semantic_digest(original)


def test_legacy_identity_lookup_remains_compatible_but_is_not_authorization():
    doc, _ = decode((FIXTURES / "multicontract.qtml").read_text())
    assert matches_identity(doc, doc.contracts[0].contract_hash)
    assert matches_identity(doc, doc.contracts[0].intents[0].content_hash)
    changed = deepcopy(doc)
    changed.contracts[0].intents[0].constraints[0].expression = "changed"
    assert changed.contracts[0].intents[0].content_hash == doc.contracts[0].intents[0].content_hash
    assert semantic_digest(changed) != semantic_digest(doc)
    assert not matches_identity(doc, "unrecognized")


def test_json_preserves_fields_legacy_generator_cannot_render():
    doc, _ = decode((FIXTURES / "legacy.qtml").read_text())
    raw = doc.model_dump(mode="json")
    raw["contracts"][0]["fixtures"] = [{"name": "rows", "data": [{"id": 1, "nested": [True, None]}]}]
    raw["contracts"][0]["annotations"] = [{"name": "metadata", "value": {"nested": ["a", "b"]}}]
    restored, _ = decode(envelope(raw))
    source = encode(restored)
    assert export_format(source) == {
        "format": "qtml-json",
        "media_type": "application/json",
        "file_extension": ".qtml.json",
    }
    assert decode(source)[0] == restored


@pytest.mark.parametrize(
    "change",
    [
        {"schema": "future/9"},
        {"profile": "future/9"},
        {"required_features": ["unknown"]},
        {"required_features": "constraints"},
        {"extensions": []},
        {"unknown": True},
    ],
)
def test_negotiation_rejects_unknown_required_semantics(change):
    doc, _ = decode((FIXTURES / "legacy.qtml").read_text())
    raw = json.loads(envelope(doc.model_dump(mode="json")))
    raw.update(change)
    with pytest.raises(ValueError):
        decode(json.dumps(raw))


def test_extensions_roundtrip_and_affect_digest():
    doc, _ = decode((FIXTURES / "legacy.qtml").read_text())
    a = {"extensions": {"vendor.example": {"nested": [1, 2]}}}
    result, transport = decode(encode(doc, a))
    assert transport == a
    assert identities(result, transport) != identities(doc)
    assert identities(doc, {"required_features": ["context", "constraints"]}) == identities(
        doc, {"required_features": ["constraints", "context", "context"]}
    )


@pytest.mark.parametrize(
    "source",
    [
        "QTML/1.0\ncontract Lost {\n}\n",
        "QTML/1.0\nQTML/1.0\n",
        'QTML/1.0\ncontract A @app("https://example.com") {\n]\n',
        'QTML/1.0\ncontract A @app("https://example.com") {\n future {\n }\n}\n',
        "QTML/1.0\n/* never closed",
        '{"schema":"qtml-interchange/1","schema":"qtml-interchange/1"}',
        '{"value":NaN}',
        "QTML/1.0\nimport malformed",
    ],
)
def test_malformed_never_silently_disappears(source):
    with pytest.raises(ValueError):
        decode(source)


@pytest.mark.parametrize("line", ["independent: 1", "future: true", "type: future"])
def test_invalid_intent_field_is_actionable(line):
    source = (FIXTURES / "legacy.qtml").read_text().replace("        when:", f"        {line}\n        when:")
    with pytest.raises(ValueError, match="line"):
        decode(source)


def test_unknown_json_model_field_is_not_ignored():
    doc, _ = decode((FIXTURES / "legacy.qtml").read_text())
    raw = doc.model_dump(mode="json")
    raw["contracts"][0]["intents"][0]["future_assertion"] = "must hold"
    with pytest.raises(ValueError, match="Unsupported field"):
        decode(envelope(raw))


def test_literal_comment_and_delimiters_in_assertions():
    source = (FIXTURES / "legacy.qtml").read_text().replace("page.status(200)", 'text.equals("# { [ literal ] }")')
    doc, _ = decode(source)
    assert doc.contracts[0].intents[0].then == 'text.equals("# { [ literal ] }")'
    assert decode(encode(doc))[0] == doc


def test_mobile_profile_has_actionable_reader_limit():
    with pytest.raises(ValueError, match="mobile profile reader"):
        decode('{"version":"qtml-mobile/1"}')


@pytest.mark.parametrize(
    "block",
    [
        "triggers {\n on_push(broken\n }",
        "triggers {\n on_push(provider: ci, provider: other)\n }",
        "context {\n feature_flags: [valid: true, invalid]\n }",
        "context {\n feature_flags: [valid: true, valid: false]\n }",
    ],
)
def test_malformed_nested_values_are_rejected(block):
    with pytest.raises(ValueError, match="line"):
        decode('QTML/1.0\ncontract A @app("https://example.com") {\n' + block + "\n}\n")


@pytest.mark.parametrize(
    "body",
    [
        "AND must_hold()\nwhen: click()\nthen: ok()",
        'describe: "unterminated',
        "healing {\nstrategy: imaginary\n}",
        "healing {\nconfidence_threshold: nan\n}",
    ],
)
def test_review_invalid_intent_never_accepted(body):
    with pytest.raises(ValueError):
        decode('QTML/1.0\ncontract A @app("https://example.com") {\nintent I {\n' + body + "\n}\n}\n")


def test_review_quoted_commas_in_selectors_are_one_value():
    source = """QTML/1.0
contract A @app("https://example.com") {
context {
patterns {
selectors: ["[data-label='a,b']"]
}
}
intent I {
when: click()
then: ok()
 AND must_hold()
}
}
"""
    doc, _ = decode(source)
    assert doc.contracts[0].context.patterns.selectors == ["[data-label='a,b']"]
    assert "must_hold()" in doc.contracts[0].intents[0].then
    assert decode(encode(doc))[0] == doc


def test_review_overflow_in_extensions_rejected():
    with pytest.raises(ValueError, match="Malformed QTML JSON"):
        decode(
            '{"schema":"qtml-interchange/1","profile":"qtml/1.0","extensions":{"overflow":1e999},"document":{"version":"1.0"}}'
        )


def test_review_targeted_discovery_requires_explicit_preservation():
    with pytest.raises(ValueError, match="Targeted discovery arguments"):
        decode('QTML/1.0\ndiscover @app("https://example.com") {\ndepth: targeted(["/checkout"])\n}\n')


def test_list_literal_quotes_and_empty_members_survive():
    source = """QTML/1.0
contract A @app("https://example.com") {
context {
patterns {
selectors: ["'quoted'", "", "a"]
}
}
}
"""
    doc, transport = decode(source)
    assert doc.contracts[0].context.patterns.selectors == ["'quoted'", "", "a"]
    assert decode(encode(doc, transport))[0] == doc


@pytest.mark.parametrize("prefix", ["patterns", "network", "codegen", "agents"])
def test_context_scalar_extensions_are_not_blocks(prefix):
    source = (
        'QTML/1.0\ncontract A @app("https://example.com") {\ncontext {\n'
        + prefix
        + '_hint: "{}"\ndomain: checkout\n}\n}\n'
    )
    doc, transport = decode(source)
    assert doc.contracts[0].context.extra == {prefix + "_hint": "{}"}
    assert doc.contracts[0].context.domain == "checkout"
    assert decode(encode(doc, transport))[0] == doc


EXAMPLES = Path(__file__).parent.parent / "examples"


@pytest.mark.parametrize("path", sorted(EXAMPLES.glob("*.qtml")), ids=lambda p: p.name)
def test_shipped_examples_decode_and_roundtrip_losslessly(path):
    """The spec's own examples must import through the strict path, not just the legacy one."""
    doc, transport = decode(path.read_text())
    restored, metadata = decode(encode(doc, transport))
    assert restored == doc
    assert metadata == transport


def test_variation_argument_is_preserved_and_semantic():
    source = (
        (FIXTURES / "legacy.qtml")
        .read_text()
        .replace(
            "        then: page.status(200)\n",
            "        then: page.status(200)\n        variations [\n"
            '            sql_injection("\'; DROP TABLE users; --") -> page.status(422),\n'
            "            plain -> page.status(400),\n        ]\n",
        )
    )
    doc, _ = decode(source)
    first, second = doc.contracts[0].intents[0].variations
    assert first.argument == '"\'; DROP TABLE users; --"'
    assert second.argument is None
    assert export_format(encode(doc))["format"] == "qtml-text"
    assert decode(encode(doc))[0] == doc
    changed = deepcopy(doc)
    changed.contracts[0].intents[0].variations[0].argument = '"other"'
    assert semantic_digest(changed) != semantic_digest(doc)


def test_variation_block_continuation_lines_are_kept():
    source = (
        (FIXTURES / "legacy.qtml")
        .read_text()
        .replace(
            "        then: page.status(200)\n",
            "        then: page.status(200)\n        variations [\n            locked {\n"
            "                when: fill(user)\n                    THEN click(login)\n"
            '                then: error.visible\n                    AND error.text CONTAINS "locked"\n'
            "            },\n        ]\n",
        )
    )
    doc, _ = decode(source)
    variation = doc.contracts[0].intents[0].variations[0]
    assert variation.when == "fill(user) THEN click(login)"
    assert variation.then == 'error.visible AND error.text CONTAINS "locked"'
    assert decode(encode(doc))[0] == doc


def test_inline_fixture_rows_are_data_not_prose():
    source = (
        (FIXTURES / "legacy.qtml")
        .read_text()
        .replace(
            "    intent check_status {",
            "    fixture products {\n        format: json\n        source: inline\n        data: [\n"
            '            { sku: "W-1", name: "Blue, Widget", price: 29.99, stock: 0, active: true },\n'
            "        ]\n    }\n    intent check_status {",
        )
    )
    doc, _ = decode(source)
    assert doc.contracts[0].fixtures[0].data == [
        {"sku": "W-1", "name": "Blue, Widget", "price": 29.99, "stock": 0, "active": True}
    ]
    assert decode(encode(doc))[0] == doc
    with pytest.raises(ValueError):
        decode(source.replace("stock: 0", "stock: "))


def test_multiline_literal_expression_names_the_real_problem():
    source = (
        (FIXTURES / "legacy.qtml")
        .read_text()
        .replace(
            "        when: page.reload()\n",
            '        when: api.post(/users, {\n            name: "Test User"\n        })\n',
        )
    )
    with pytest.raises(ValueError, match="Unbalanced expression at line 6"):
        decode(source)


def test_legacy_parse_reports_parse_errors_through_its_own_exception():
    from qtml import QTMLParseError, parse

    source = (
        (FIXTURES / "legacy.qtml").read_text().replace("        when:", "        tags: [can't, other]\n        when:")
    )
    with pytest.raises(QTMLParseError):
        parse(source)
