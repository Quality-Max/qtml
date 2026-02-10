"""Tests for the QTML parser."""

import pytest

from qtml import QTMLParser, parse
from qtml.exceptions import QTMLParseError
from qtml.models import RiskLevel


MINIMAL_CONTRACT = """\
QTML/1.0

contract Minimal @app("https://example.com") {
    intent basic_test {
        given: web.page(/)
        then: page.status(200)
    }
}
"""

FULL_CONTRACT = """\
QTML/1.0

import "web.vocab" as web
import "auth.vocab" as auth

@author("test@example.com")
@created("2026-02-10")

contract CheckoutFlow @app("https://staging.shop.com") @version("1.0.0") {
    context {
        domain: e-commerce
        auth: oauth2
        risk: high
        locale: [en-US, de-DE]
        environment: staging
        compliance: [pci-dss, gdpr]
        patterns {
            naming: camelCase
            page_objects: true
            selectors: [data-testid, aria-label, text]
        }
    }

    persona shopper {
        auth: email_password
        attributes {
            email: "test+{unique}@example.com"
            password: env(TEST_PASSWORD)
            role: customer
        }
        state {
            has_profile: true
            cart: empty
        }
    }

    persona admin {
        auth: sso
        extends: shopper
        attributes {
            role: admin
            permissions: [manage_users, manage_products]
        }
    }

    fixture products {
        format: json
        source: inline
    }

    intent add_to_cart {
        describe: "User can add in-stock products to their cart"
        type: e2e
        given: persona.shopper AND web.page(/products)
        when: web.click(product) THEN web.click(button.add_to_cart)
        then: cart.count == 1 AND cart.total == 29.99
        tags: [smoke, regression]
        constraints {
            !latency < 2s
            !no_console_errors
            accessibility: wcag-aa
        }
        variations [
            guest_user -> cart.count == 1,
            multiple_items -> cart.count == 3,
        ]
    }

    intent complete_checkout {
        describe: "Complete purchase"
        type: e2e
        requires: add_to_cart
        given: persona.shopper AND cart.has_items(count >= 1)
        when: web.navigate(/checkout)
        then: order.confirmed
        healing {
            strategy: semantic_retry -> locator_repair -> ai_suggestion
            max_attempts: 3
            confidence_threshold: 0.85
            on_heal: log
            on_heal_failure: escalate(to: human)
            report_heals: true
        }
    }
}
"""

DISCOVER_DOC = """\
QTML/1.0

discover @app("https://my-app.com") {
    depth: full
    analyze: [functional, accessibility, security, performance]
    default_risk: high
    risk_overrides {
        auth_flows: critical
        static_pages: low
    }
    patterns {
        naming: camelCase
        selectors: [data-testid, aria-label]
    }
    output: contract
    output_path: "generated/my-app.qtml"
}
"""

WITH_TRIGGERS = """\
QTML/1.0

contract Triggered @app("https://app.com") {
    triggers {
        on_deploy(provider: vercel, branch: main)
        on_pr(provider: github, action: opened)
        on_codegen(provider: lovable, event: app_created)
    }

    intent smoke_test {
        when: web.navigate(/)
        then: page.status(200)
    }
}
"""

WITH_SECURITY = """\
QTML/1.0

contract Secure @app("https://internal.api.com") {
    security {
        trust_level: privileged
        allowed_agents: ["qualitymax@*", "ci-executor@>=1.0"]
        denied_agents: ["*-community@*"]
        network: internal_only
        evidence_retention: 30d
        evidence_encryption: aes-256
    }

    intent basic {
        when: api.get(/)
        then: api.status(200)
    }
}
"""

WITH_COMMENTS = """\
QTML/1.0

# This is a full-line comment

contract Commented @app("https://example.com") {
    # Context comment
    context {
        domain: saas # inline comment
        risk: medium
    }

    intent test_login {
        # intent comment
        given: web.page(/login)
        when: web.fill(username, "test") # fill username
        then: session.active
    }
}
"""


class TestParserBasic:
    def test_parse_minimal(self):
        doc = parse(MINIMAL_CONTRACT)
        assert doc.version == "1.0"
        assert len(doc.contracts) == 1
        c = doc.contracts[0]
        assert c.name == "Minimal"
        assert c.app == "https://example.com"
        assert len(c.intents) == 1
        assert c.intents[0].name == "basic_test"
        assert c.intents[0].given == "web.page(/)"
        assert c.intents[0].then == "page.status(200)"

    def test_parse_missing_version_raises(self):
        with pytest.raises(QTMLParseError, match="Missing QTML version"):
            parse("contract Foo @app(\"https://x.com\") { intent t { then: ok } }")

    def test_parse_comments(self):
        doc = parse(WITH_COMMENTS)
        assert len(doc.contracts) == 1
        c = doc.contracts[0]
        assert c.context.domain == "saas"
        assert c.intents[0].name == "test_login"
        assert c.intents[0].given == "web.page(/login)"


class TestParserFull:
    def test_parse_full_contract(self):
        doc = parse(FULL_CONTRACT)
        assert doc.version == "1.0"

        # Imports
        assert len(doc.imports) == 2
        assert doc.imports[0].path == "web.vocab"
        assert doc.imports[0].alias == "web"

        # Annotations
        assert len(doc.annotations) == 2
        assert doc.annotations[0].name == "author"

        # Contract
        c = doc.contracts[0]
        assert c.name == "CheckoutFlow"
        assert c.app == "https://staging.shop.com"
        assert c.version == "1.0.0"

    def test_context(self):
        doc = parse(FULL_CONTRACT)
        ctx = doc.contracts[0].context
        assert ctx.domain == "e-commerce"
        assert ctx.auth == "oauth2"
        assert ctx.risk == RiskLevel.HIGH
        assert ctx.locale == ["en-US", "de-DE"]
        assert ctx.environment == "staging"
        assert ctx.compliance == ["pci-dss", "gdpr"]

    def test_patterns(self):
        doc = parse(FULL_CONTRACT)
        p = doc.contracts[0].context.patterns
        assert p.naming == "camelCase"
        assert p.page_objects is True
        assert p.selectors == ["data-testid", "aria-label", "text"]

    def test_personas(self):
        doc = parse(FULL_CONTRACT)
        personas = doc.contracts[0].personas
        assert len(personas) == 2

        shopper = personas[0]
        assert shopper.name == "shopper"
        assert shopper.auth == "email_password"
        assert shopper.attributes.email == "test+{unique}@example.com"
        assert shopper.attributes.password == "env(TEST_PASSWORD)"
        assert shopper.attributes.role == "customer"
        assert shopper.state.extra["has_profile"] is True

        admin = personas[1]
        assert admin.name == "admin"
        assert admin.extends == "shopper"
        assert admin.attributes.role == "admin"
        assert admin.attributes.permissions == ["manage_users", "manage_products"]

    def test_intents(self):
        doc = parse(FULL_CONTRACT)
        intents = doc.contracts[0].intents
        assert len(intents) == 2

        add = intents[0]
        assert add.name == "add_to_cart"
        assert add.describe == "User can add in-stock products to their cart"
        assert add.type.value == "e2e"
        assert "persona.shopper" in add.given
        assert "web.click" in add.when
        assert add.tags == ["smoke", "regression"]

    def test_constraints(self):
        doc = parse(FULL_CONTRACT)
        constraints = doc.contracts[0].intents[0].constraints
        assert len(constraints) == 3
        assert constraints[0].mandatory is True
        assert constraints[0].expression == "latency < 2s"
        assert constraints[2].mandatory is False
        assert "wcag-aa" in constraints[2].expression

    def test_variations(self):
        doc = parse(FULL_CONTRACT)
        variations = doc.contracts[0].intents[0].variations
        assert len(variations) == 2
        assert variations[0].name == "guest_user"
        assert variations[0].expression == "cart.count == 1"

    def test_healing(self):
        doc = parse(FULL_CONTRACT)
        healing = doc.contracts[0].intents[1].healing
        assert healing is not None
        assert healing.max_attempts == 3
        assert healing.confidence_threshold == 0.85
        assert healing.on_heal == "log"
        assert healing.report_heals is True
        assert "semantic_retry" in healing.strategy

    def test_requires(self):
        doc = parse(FULL_CONTRACT)
        checkout = doc.contracts[0].intents[1]
        assert checkout.requires == ["add_to_cart"]


class TestParserDiscover:
    def test_parse_discover(self):
        doc = parse(DISCOVER_DOC)
        assert len(doc.discovers) == 1
        d = doc.discovers[0]
        assert d.app == "https://my-app.com"
        assert d.depth.value == "full"
        assert d.analyze == ["functional", "accessibility", "security", "performance"]
        assert d.default_risk == RiskLevel.HIGH
        assert d.output == "contract"
        assert d.output_path == "generated/my-app.qtml"

    def test_discover_risk_overrides(self):
        doc = parse(DISCOVER_DOC)
        d = doc.discovers[0]
        assert d.risk_overrides["auth_flows"] == RiskLevel.CRITICAL
        assert d.risk_overrides["static_pages"] == RiskLevel.LOW

    def test_discover_patterns(self):
        doc = parse(DISCOVER_DOC)
        p = doc.discovers[0].patterns
        assert p.naming == "camelCase"
        assert p.selectors == ["data-testid", "aria-label"]


class TestParserTriggers:
    def test_parse_triggers(self):
        doc = parse(WITH_TRIGGERS)
        triggers = doc.contracts[0].triggers
        assert len(triggers) == 3
        assert triggers[0].type == "on_deploy"
        assert triggers[0].provider == "vercel"
        assert triggers[1].type == "on_pr"
        assert triggers[1].provider == "github"
        assert triggers[2].type == "on_codegen"
        assert triggers[2].provider == "lovable"


class TestParserSecurity:
    def test_parse_security(self):
        doc = parse(WITH_SECURITY)
        sec = doc.contracts[0].security
        assert sec.trust_level.value == "privileged"
        assert "qualitymax@*" in sec.allowed_agents
        assert "*-community@*" in sec.denied_agents
        assert sec.network == "internal_only"
        assert sec.evidence_retention == "30d"
        assert sec.evidence_encryption == "aes-256"


class TestParserFile:
    def test_parse_example_file(self):
        doc = parse("examples/saucedemo.qtml")
        assert doc.version == "1.0"
        c = doc.contracts[0]
        assert c.name == "SaucedemoCheckout"
        assert len(c.intents) >= 3

    def test_parse_ecommerce_file(self):
        doc = parse("examples/e-commerce.qtml")
        c = doc.contracts[0]
        assert c.name == "CheckoutFlow"
        assert c.context.risk == RiskLevel.HIGH

    def test_parse_api_file(self):
        doc = parse("examples/api-testing.qtml")
        c = doc.contracts[0]
        assert c.name == "UserAPI"
        assert len(c.intents) >= 2


class TestContentHash:
    def test_intent_hash_deterministic(self):
        doc = parse(MINIMAL_CONTRACT)
        intent = doc.contracts[0].intents[0]
        hash1 = intent.content_hash
        hash2 = intent.content_hash
        assert hash1 == hash2
        assert hash1.startswith("sha256:")

    def test_contract_hash_deterministic(self):
        doc = parse(MINIMAL_CONTRACT)
        contract = doc.contracts[0]
        hash1 = contract.contract_hash
        hash2 = contract.contract_hash
        assert hash1 == hash2
        assert hash1.startswith("sha256:")
