"""Tests for the QTML validator."""

from qtml import (
    Context,
    Contract,
    Healing,
    Intent,
    QTMLDocument,
    RiskLevel,
    Variation,
    check_circular_dependencies,
    validate,
)


class TestValidatorBasic:
    def test_valid_document(self):
        doc = QTMLDocument(
            contracts=[
                Contract(
                    name="Valid",
                    app="https://example.com",
                    intents=[Intent(name="test", then="ok")],
                )
            ]
        )
        errors = validate(doc)
        assert errors == []

    def test_missing_version(self):
        doc = QTMLDocument(version="", contracts=[])
        errors = validate(doc)
        assert any("version" in e.lower() for e in errors)

    def test_unsupported_version(self):
        doc = QTMLDocument(version="99.0", contracts=[])
        errors = validate(doc)
        assert any("unsupported" in e.lower() for e in errors)

    def test_empty_document(self):
        doc = QTMLDocument(contracts=[])
        errors = validate(doc)
        assert any("at least one contract" in e.lower() for e in errors)


class TestValidatorContract:
    def test_contract_missing_name(self):
        doc = QTMLDocument(
            contracts=[Contract(name="", app="https://example.com", intents=[Intent(name="t", then="ok")])]
        )
        errors = validate(doc)
        assert any("missing name" in e.lower() for e in errors)

    def test_contract_not_pascal_case(self):
        doc = QTMLDocument(
            contracts=[
                Contract(
                    name="lowercase",
                    app="https://example.com",
                    intents=[Intent(name="test", then="ok")],
                )
            ]
        )
        errors = validate(doc)
        assert any("pascalcase" in e.lower() for e in errors)

    def test_contract_missing_app(self):
        doc = QTMLDocument(
            contracts=[Contract(name="Test", app="", intents=[Intent(name="test", then="ok")])]
        )
        errors = validate(doc)
        assert any("missing @app" in e.lower() for e in errors)

    def test_contract_no_intents(self):
        doc = QTMLDocument(
            contracts=[Contract(name="Empty", app="https://example.com", intents=[])]
        )
        errors = validate(doc)
        assert any("at least one intent" in e.lower() for e in errors)


class TestValidatorIntent:
    def test_duplicate_intent_names(self):
        doc = QTMLDocument(
            contracts=[
                Contract(
                    name="Dup",
                    app="https://example.com",
                    intents=[
                        Intent(name="test", then="ok"),
                        Intent(name="test", then="also ok"),
                    ],
                )
            ]
        )
        errors = validate(doc)
        assert any("duplicate" in e.lower() for e in errors)

    def test_intent_not_snake_case(self):
        doc = QTMLDocument(
            contracts=[
                Contract(
                    name="Test",
                    app="https://example.com",
                    intents=[Intent(name="notSnakeCase", then="ok")],
                )
            ]
        )
        errors = validate(doc)
        assert any("snake_case" in e.lower() for e in errors)

    def test_intent_no_given_when_then(self):
        doc = QTMLDocument(
            contracts=[
                Contract(
                    name="Test",
                    app="https://example.com",
                    intents=[Intent(name="empty_intent")],
                )
            ]
        )
        errors = validate(doc)
        assert any("given/when/then" in e.lower() for e in errors)

    def test_intent_self_reference(self):
        doc = QTMLDocument(
            contracts=[
                Contract(
                    name="Test",
                    app="https://example.com",
                    intents=[Intent(name="self_ref", requires=["self_ref"], then="ok")],
                )
            ]
        )
        errors = validate(doc)
        assert any("require itself" in e.lower() for e in errors)


class TestValidatorVariations:
    def test_duplicate_variation_names(self):
        doc = QTMLDocument(
            contracts=[
                Contract(
                    name="Test",
                    app="https://example.com",
                    intents=[
                        Intent(
                            name="test",
                            then="ok",
                            variations=[
                                Variation(name="dup", expression="a"),
                                Variation(name="dup", expression="b"),
                            ],
                        )
                    ],
                )
            ]
        )
        errors = validate(doc)
        assert any("duplicate variation" in e.lower() for e in errors)


class TestValidatorHealing:
    def test_invalid_confidence(self):
        doc = QTMLDocument(
            contracts=[
                Contract(
                    name="Test",
                    app="https://example.com",
                    intents=[
                        Intent(
                            name="test",
                            then="ok",
                            healing=Healing(confidence_threshold=1.5),
                        )
                    ],
                )
            ]
        )
        errors = validate(doc)
        assert any("confidence" in e.lower() for e in errors)

    def test_invalid_max_attempts(self):
        doc = QTMLDocument(
            contracts=[
                Contract(
                    name="Test",
                    app="https://example.com",
                    intents=[
                        Intent(
                            name="test",
                            then="ok",
                            healing=Healing(max_attempts=0),
                        )
                    ],
                )
            ]
        )
        errors = validate(doc)
        assert any("max_attempts" in e.lower() for e in errors)


class TestCircularDependencies:
    def test_no_circular(self):
        contract = Contract(
            name="Test",
            app="https://example.com",
            intents=[
                Intent(name="a", then="ok"),
                Intent(name="b", requires=["a"], then="ok"),
                Intent(name="c", requires=["b"], then="ok"),
            ],
        )
        errors = check_circular_dependencies(contract)
        assert errors == []

    def test_self_circular(self):
        contract = Contract(
            name="Test",
            app="https://example.com",
            intents=[
                Intent(name="a", requires=["a"], then="ok"),
            ],
        )
        errors = check_circular_dependencies(contract)
        assert len(errors) > 0

    def test_mutual_circular(self):
        contract = Contract(
            name="Test",
            app="https://example.com",
            intents=[
                Intent(name="a", requires=["b"], then="ok"),
                Intent(name="b", requires=["a"], then="ok"),
            ],
        )
        errors = check_circular_dependencies(contract)
        assert len(errors) > 0
