"""Tests for the QTML generator."""

from qtml import (
    Constraint,
    Context,
    Contract,
    Discover,
    Fixture,
    Healing,
    Import,
    Intent,
    Persona,
    QTMLDocument,
    QTMLGenerator,
    RiskLevel,
    SecurityConfig,
    Trigger,
    Variation,
    generate,
    parse,
)
from qtml.models import (
    DiscoverDepth,
    HealingStrategy,
    IntentType,
    PersonaAttributes,
    PersonaState,
    TrustLevel,
)


class TestGeneratorBasic:
    def test_generate_minimal(self):
        contract = Contract(
            name="Minimal",
            app="https://example.com",
            intents=[
                Intent(
                    name="basic_test",
                    given="web.page(/)",
                    then="page.status(200)",
                )
            ],
        )
        output = generate(contract)
        assert "QTML/1.0" in output
        assert 'contract Minimal @app("https://example.com")' in output
        assert "intent basic_test" in output
        assert "given: web.page(/)" in output
        assert "then: page.status(200)" in output

    def test_generate_with_version(self):
        contract = Contract(
            name="Versioned",
            app="https://example.com",
            version="2.0.0",
            intents=[Intent(name="test", then="ok")],
        )
        output = generate(contract)
        assert '@version("2.0.0")' in output

    def test_generate_with_tags(self):
        contract = Contract(
            name="Tagged",
            app="https://example.com",
            tags=["smoke", "p1"],
            intents=[Intent(name="test", then="ok")],
        )
        output = generate(contract)
        assert "@tags([smoke, p1])" in output


class TestGeneratorContext:
    def test_generate_context(self):
        contract = Contract(
            name="WithContext",
            app="https://example.com",
            context=Context(
                domain="e-commerce",
                auth="oauth2",
                risk=RiskLevel.HIGH,
                locale=["en-US", "de-DE"],
                environment="staging",
            ),
            intents=[Intent(name="test", then="ok")],
        )
        output = generate(contract)
        assert "context {" in output
        assert "domain: e-commerce" in output
        assert "auth: oauth2" in output
        assert "risk: high" in output
        assert "locale: [en-US, de-DE]" in output


class TestGeneratorPersona:
    def test_generate_persona(self):
        contract = Contract(
            name="WithPersona",
            app="https://example.com",
            personas=[
                Persona(
                    name="shopper",
                    auth="email_password",
                    attributes=PersonaAttributes(
                        email="test@example.com",
                        password="env(TEST_PASSWORD)",
                        role="customer",
                    ),
                    state=PersonaState(extra={"has_profile": True, "cart": "empty"}),
                )
            ],
            intents=[Intent(name="test", then="ok")],
        )
        output = generate(contract)
        assert "persona shopper" in output
        assert "auth: email_password" in output
        assert 'email: "test@example.com"' in output
        assert "has_profile: true" in output


class TestGeneratorIntent:
    def test_generate_intent_full(self):
        contract = Contract(
            name="FullIntent",
            app="https://example.com",
            intents=[
                Intent(
                    name="checkout",
                    describe="Complete the checkout flow",
                    type=IntentType.E2E,
                    requires=["login", "add_to_cart"],
                    given="persona.shopper AND cart.has_items",
                    when="web.navigate(/checkout) THEN web.click(button.pay)",
                    then="order.confirmed",
                    tags=["p1", "regression"],
                    constraints=[
                        Constraint(expression="latency < 3s", mandatory=True),
                        Constraint(expression="accessibility: wcag-aa", mandatory=False),
                    ],
                    variations=[
                        Variation(name="payment_declined", expression='error.visible("Payment declined")'),
                        Variation(
                            name="concurrent",
                            given="two_sessions",
                            when="simultaneous_checkout",
                            then="one_succeeds",
                        ),
                    ],
                    healing=Healing(
                        strategy=["semantic_retry", "locator_repair"],
                        max_attempts=3,
                        confidence_threshold=0.85,
                        on_heal="log",
                        report_heals=True,
                    ),
                )
            ],
        )
        output = generate(contract)
        assert 'describe: "Complete the checkout flow"' in output
        assert "type: e2e" in output
        assert "requires: [login, add_to_cart]" in output
        assert "!latency < 3s" in output
        assert "accessibility: wcag-aa" in output
        assert 'payment_declined -> error.visible("Payment declined")' in output
        assert "concurrent {" in output
        assert "healing {" in output
        assert "strategy: semantic_retry -> locator_repair" in output


class TestGeneratorTriggers:
    def test_generate_triggers(self):
        contract = Contract(
            name="Triggered",
            app="https://app.com",
            triggers=[
                Trigger(type="on_deploy", provider="vercel", params={"branch": "main"}),
                Trigger(type="on_codegen", provider="lovable", params={"event": "app_created"}),
            ],
            intents=[Intent(name="test", then="ok")],
        )
        output = generate(contract)
        assert "triggers {" in output
        assert "on_deploy(" in output
        assert "provider: vercel" in output
        assert "on_codegen(" in output


class TestGeneratorSecurity:
    def test_generate_security(self):
        contract = Contract(
            name="Secure",
            app="https://internal.api.com",
            security=SecurityConfig(
                trust_level=TrustLevel.PRIVILEGED,
                allowed_agents=["qualitymax@*"],
                denied_agents=["*-community@*"],
                network="internal_only",
                evidence_retention="30d",
            ),
            intents=[Intent(name="test", then="ok")],
        )
        output = generate(contract)
        assert "security {" in output
        assert "trust_level: privileged" in output
        assert "internal_only" in output


class TestGeneratorDiscover:
    def test_generate_discover(self):
        discover = Discover(
            app="https://my-app.com",
            depth=DiscoverDepth.FULL,
            analyze=["functional", "security"],
            default_risk=RiskLevel.HIGH,
            risk_overrides={"auth_flows": RiskLevel.CRITICAL},
            output="contract",
            output_path="generated/output.qtml",
        )
        output = generate(discover)
        assert "QTML/1.0" in output
        assert 'discover @app("https://my-app.com")' in output
        assert "depth: full" in output
        assert "analyze: [functional, security]" in output
        assert "default_risk: high" in output
        assert "auth_flows: critical" in output
        assert 'output_path: "generated/output.qtml"' in output


class TestGeneratorDocument:
    def test_generate_document_with_imports(self):
        doc = QTMLDocument(
            imports=[
                Import(path="web.vocab", alias="web"),
                Import(path="auth.vocab", alias="auth"),
            ],
            contracts=[
                Contract(
                    name="Test",
                    app="https://example.com",
                    intents=[Intent(name="test", then="ok")],
                )
            ],
        )
        output = generate(doc)
        assert 'import "web.vocab" as web' in output
        assert 'import "auth.vocab" as auth' in output


class TestRoundTrip:
    """Test that parsing and then generating produces equivalent output."""

    def test_roundtrip_minimal(self):
        source = """\
QTML/1.0

contract Minimal @app("https://example.com") {
    intent basic_test {
        given: web.page(/)
        then: page.status(200)
    }
}
"""
        doc = parse(source)
        output = generate(doc)
        doc2 = parse(output)

        assert doc2.version == doc.version
        assert doc2.contracts[0].name == doc.contracts[0].name
        assert doc2.contracts[0].intents[0].name == doc.contracts[0].intents[0].name
        assert doc2.contracts[0].intents[0].given == doc.contracts[0].intents[0].given
        assert doc2.contracts[0].intents[0].then == doc.contracts[0].intents[0].then

    def test_roundtrip_preserves_hashes(self):
        source = """\
QTML/1.0

contract Test @app("https://example.com") {
    intent verify_login {
        given: persona.user
        when: authenticate(email, password)
        then: session.active
    }
}
"""
        doc1 = parse(source)
        output = generate(doc1)
        doc2 = parse(output)

        assert doc1.contracts[0].contract_hash == doc2.contracts[0].contract_hash
        assert doc1.contracts[0].intents[0].content_hash == doc2.contracts[0].intents[0].content_hash
