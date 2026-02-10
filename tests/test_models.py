"""Tests for QTML data models."""

from qtml.models import (
    Context,
    Contract,
    Intent,
    Persona,
    PersonaAttributes,
    PersonaState,
    QTMLDocument,
    RiskLevel,
)


class TestIntentHash:
    def test_hash_deterministic(self):
        intent = Intent(name="test", given="a", when="b", then="c")
        assert intent.content_hash == intent.content_hash
        assert intent.content_hash.startswith("sha256:")

    def test_different_intents_different_hash(self):
        i1 = Intent(name="test1", given="a", when="b", then="c")
        i2 = Intent(name="test2", given="a", when="b", then="c")
        assert i1.content_hash != i2.content_hash

    def test_same_content_same_hash(self):
        i1 = Intent(name="test", given="a", when="b", then="c")
        i2 = Intent(name="test", given="a", when="b", then="c")
        assert i1.content_hash == i2.content_hash


class TestContractHash:
    def test_hash_deterministic(self):
        contract = Contract(
            name="Test",
            app="https://example.com",
            intents=[Intent(name="t", then="ok")],
        )
        assert contract.contract_hash == contract.contract_hash

    def test_different_contracts_different_hash(self):
        c1 = Contract(name="A", app="https://a.com", intents=[Intent(name="t", then="ok")])
        c2 = Contract(name="B", app="https://b.com", intents=[Intent(name="t", then="ok")])
        assert c1.contract_hash != c2.contract_hash


class TestRiskLevel:
    def test_risk_values(self):
        assert RiskLevel.CRITICAL.value == "critical"
        assert RiskLevel.HIGH.value == "high"
        assert RiskLevel.MEDIUM.value == "medium"
        assert RiskLevel.LOW.value == "low"


class TestContext:
    def test_defaults(self):
        ctx = Context()
        assert ctx.risk == RiskLevel.MEDIUM
        assert ctx.extra == {}

    def test_extra_fields(self):
        ctx = Context(extra={"custom_key": "custom_value"})
        assert ctx.extra["custom_key"] == "custom_value"


class TestPersona:
    def test_persona_with_attributes(self):
        p = Persona(
            name="user",
            auth="email_password",
            attributes=PersonaAttributes(email="test@example.com", role="admin"),
        )
        assert p.attributes.email == "test@example.com"
        assert p.attributes.role == "admin"

    def test_persona_extends(self):
        p = Persona(name="admin", extends="user")
        assert p.extends == "user"


class TestQTMLDocument:
    def test_defaults(self):
        doc = QTMLDocument()
        assert doc.version == "1.0"
        assert doc.contracts == []

    def test_with_contracts(self):
        doc = QTMLDocument(
            contracts=[
                Contract(name="A", app="https://a.com", intents=[Intent(name="t", then="ok")])
            ]
        )
        assert len(doc.contracts) == 1
