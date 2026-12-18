# QTML — Quality Testing Meta Language

**Specification v0.1 (Draft)**

| | |
|---|---|
| **Status** | RFC (Request for Comments) |
| **Created** | February 2026 |
| **Author** | Ruslan Strazhnyk / QualityMax |
| **License** | Apache 2.0 |

> This draft includes design proposals. See the [implementation matrix](interchange-v1.md#compatibility-matrix) for supported interchange behavior and the [research history](../HISTORY.md) for milestones.

## Abstract

QTML (Quality Testing Meta Language) is an open specification for describing, exchanging, and orchestrating software testing intents between AI agents, human engineers, and automated systems. Unlike existing formats that target either humans (Gherkin) or machines (framework-specific code), QTML is designed as a universal interchange format optimized for the emerging world of multi-agent AI testing.

QTML is not a test framework. It is a protocol layer — a way for any testing agent, tool, or human to declare *what* needs to be tested and *why*, without prescribing *how*. The receiving agent or tool decides the implementation.

## Table of Contents

1. [Motivation](#1-motivation)
2. [Design Principles](#2-design-principles)
3. [Language Specification](#3-language-specification)
   - 3.1 Document Structure
   - 3.2 Contracts
   - 3.3 Context Blocks
   - 3.4 Intents
   - 3.5 Constraints
   - 3.6 Variations
   - 3.7 Personas
   - 3.8 Data Fixtures
   - 3.9 Dependencies & Ordering
   - 3.10 Annotations & Metadata
   - 3.11 Triggers
   - 3.12 Healing Directives
   - 3.13 Zero-Day Discovery
4. [Agent Exchange Protocol (QTML-AXP)](#4-agent-exchange-protocol-qtml-axp)
5. [Type System](#5-type-system)
6. [Domain Vocabularies](#6-domain-vocabularies)
7. [Security Model](#7-security-model)
8. [Transport Bindings](#8-transport-bindings)
9. [Comparison with Existing Formats](#9-comparison-with-existing-formats)
10. [Reference Implementation](#10-reference-implementation)
11. [Extension Mechanism](#11-extension-mechanism)
12. [Governance & Roadmap](#12-governance--roadmap)
13. [Examples](#13-examples)
14. [Glossary](#14-glossary)

---

## 1. Motivation

The software testing landscape is undergoing two simultaneous shifts. First, AI agents are increasingly responsible for generating, executing, maintaining, and analyzing tests. Second — and more urgently — AI is now generating code at unprecedented scale with zero QA. Platforms like Lovable generate full-stack applications from prompts. OpenAI Codex writes pull requests autonomously. Vercel deploys in seconds. None of them produce tests. The code volume exploded, but testing stayed at zero.

These two shifts create a perfect storm: AI-generated code needs AI-powered testing, and those AI testing agents need a common language to communicate. QTML addresses both.

**Current state of fragmentation:**

- **Gherkin/BDD** — Human-readable but verbose, imprecise for machine consumption, no concept of risk or agent routing
- **Framework code** (Playwright, Cypress, Selenium) — Executable but framework-locked, team-style-dependent, impossible to exchange between different AI systems
- **OpenAPI/Swagger** — Structural API descriptions, not testing intent
- **Test management tools** (TestRail, Zephyr) — Proprietary formats, no agent interoperability
- **AI-generated tests** — Each AI tool produces its own format with no standard for expressing what was intended

**The problem this creates:**

1. AI Agent A generates a Playwright test. AI Agent B (running Cypress) cannot understand the intent behind it.
2. A performance testing agent cannot read what an E2E testing agent validated and vice versa.
3. There is no way to express testing contracts between teams, services, or agents.
4. Risk signals, business context, and quality requirements are lost in translation.
5. Test deduplication across agents is impossible without a common intent representation.
6. AI code generators (Lovable, Codex, Cursor) have no standardized way to request QA for their output.
7. CI/CD platforms (Vercel, Railway, Netlify) cannot trigger intelligent testing without framework-specific configuration.

**What QTML solves:**

QTML introduces a shared semantic layer where testing intent is separated from testing implementation. Any agent that speaks QTML can generate, consume, negotiate, and report on testing work — regardless of the underlying framework, language, or execution environment.

---

## 2. Design Principles

QTML is built on twelve core principles:

| # | Principle | Description |
|---|-----------|-------------|
| 1 | Agent-first, human-auditable | Optimized for parsing speed and semantic precision between AI agents, but readable by QA engineers |
| 2 | Intent over implementation | Describes what to test and why, never how |
| 3 | Context-rich | Carries domain, persona, risk, and business context that agents need for intelligent decisions |
| 4 | Transport-agnostic | Works over MCP, gRPC, REST, message queues, WebSocket, or file exchange |
| 5 | Minimal core, extensible by design | Core spec is small; domain vocabularies extend it |
| 6 | Content-addressable | Every intent has a deterministic hash for deduplication, versioning, and provenance |
| 7 | Bidirectional | Supports both request (generate/execute) and response (results/evidence) flows |
| 8 | Security-native | Scoping, redaction, and trust levels are first-class concepts |
| 9 | Framework-neutral | Never assumes Playwright, Cypress, Selenium, or any specific tool |
| 10 | Composable | Intents can reference, extend, and depend on other intents |
| 11 | Zero-day capable | Supports contract generation from a bare URL with no prior test history or user traffic |
| 12 | Platform-native | First-class integration with CI/CD pipelines, deploy hooks, and AI code generation platforms |

---

## 3. Language Specification

### 3.1 Document Structure

A QTML document begins with a version declaration followed by optional imports and one or more contracts.

```qtml
QTML/1.0

import "shared/personas.qtml" as personas
import "shared/e-commerce.vocab" as ecom

contract CheckoutFlow @app("https://staging.shop.com") {
    # contract body
}
```

- **File extension:** `.qtml`
- **Encoding:** UTF-8
- **Comments:** `#` for line comments, `/* */` for block comments

### 3.2 Contracts

A contract is the top-level unit of QTML. It represents a testing agreement — a declaration of what needs to be tested for a given application or service.

```qtml
contract <name> @app(<target>) {
    context { ... }
    intent <name> { ... }
    intent <name> { ... }
}
```

**Attributes:**

| Attribute | Required | Description |
|-----------|----------|-------------|
| `name` | Yes | Unique identifier (PascalCase) |
| `@app` | Yes | Target application URL, service name, or API endpoint |
| `@version` | No | Contract version (semver) |
| `@tags` | No | Searchable tags for contract discovery |

**Contract hash:** Every contract has a deterministic SHA-256 hash computed from its normalized content (whitespace-stripped, sorted keys). This hash is used for deduplication, caching, and provenance tracking.

```
contract_hash: sha256:<64-char-hex>
```

### 3.3 Context Blocks

Context provides the environmental and domain information that agents need to make intelligent testing decisions.

```qtml
context {
    domain: e-commerce
    auth: oauth2 | basic | api-key | none
    risk: critical | high | medium | low
    locale: [de-DE, en-US]
    environment: staging | production | local
    framework_hint: playwright | cypress | selenium | any

    # Pattern Learning: when transpiling to code, match team conventions
    patterns {
        source: repo("github.com/team/tests")   # learn from existing tests
        naming: camelCase | snake_case | auto    # auto = infer from source
        page_objects: true                       # use Page Object Model
        selectors: [data-testid, aria-label, text]  # preferred selector strategy
        assertions: expect                       # expect | assert | should
        utilities: auto                          # detect and reuse team utilities
    }

    # Custom context (agents may use or ignore)
    compliance: [gdpr, pci-dss]
    api_version: v2
    feature_flags: [new_checkout: true, dark_mode: false]
}
```

The `patterns` block is optional but powerful. When present, it instructs transpilers to generate code that matches the team's existing conventions — making AI-generated tests immediately mergeable rather than requiring 10-15 minutes of manual style adaptation per test. Agents that don't support Pattern Learning simply ignore this block.

**Network context** for applications behind firewalls or VPNs:

```qtml
context {
    # ... other fields
    network {
        type: internal | public | hybrid
        agent: local_required        # test must run on an agent inside the network
        proxy: none | http | socks5
        tunnel: reverse_outbound     # outbound-only tunnel (firewall-friendly)
        tls: required(min: 1.3)
    }
}
```

This is critical because approximately 60% of enterprise applications are internal-only. Most testing platforms cannot reach them. QTML's network context allows agents to declare their network requirements, and executing agents that are deployed behind the firewall can fulfill them without exposing application code to external services.

**Risk levels and their implications:**

| Risk Level | Agent Behavior |
|------------|----------------|
| `critical` | Maximum coverage: all variations, edge cases, negative paths, load implications |
| `high` | Thorough: all stated variations + agent-generated edge cases |
| `medium` | Standard: stated variations only |
| `low` | Smoke test: happy path + one negative case |

Risk is a signal, not a command. Agents use it to calibrate their thoroughness but are free to override based on their own assessment.

### 3.4 Intents

An intent is a declaration of a testing goal. It is the atomic unit of QTML.

```qtml
intent <name> {
    # Optional human-readable description
    describe: "Verify that authenticated users can complete checkout"

    # Preconditions
    given: <precondition_expression>

    # Action(s) to perform
    when: <action_expression>

    # Expected outcomes
    then: <assertion_expression>

    # Optional blocks
    constraints { ... }
    variations [ ... ]
    tags: [smoke, regression, p1]

    # Test type classification
    type: e2e | api | unit | visual | performance | security | accessibility
}
```

Intent identifiers use `snake_case` and must be unique within a contract.

Expressions in `given`, `when`, and `then` use a simple, composable syntax:

```qtml
# Preconditions (given)
given: persona.registered_user AND cart.has_items(count >= 1)

# Actions (when)
when: navigate(/checkout) THEN fill(shipping_form) THEN click(place_order)

# Assertions (then)
then: order.confirmed AND email.sent(to: persona.email) AND inventory.decremented
```

**Operators:**

| Operator | Meaning |
|----------|---------|
| `AND` | Both conditions must hold |
| `OR` | At least one condition must hold |
| `NOT` | Negation |
| `THEN` | Sequential ordering (actions only) |
| `WITHIN` | Temporal bound: `action WITHIN 3s` |
| `->` | Maps input to expected output (variations) |

### 3.5 Constraints

Constraints are non-functional requirements attached to intents.

```qtml
constraints {
    # Performance
    latency < 3s
    ttfb < 500ms
    lcp < 2.5s

    # Reliability
    no_console_errors
    no_network_errors
    http_status: 200..299

    # Accessibility
    accessibility: wcag-aa | wcag-aaa

    # Security
    no_mixed_content
    csp_compliant
    no_sensitive_data_in_url

    # Visual
    no_layout_shift
    screenshot_baseline: "checkout_v2"

    # Custom (agents may interpret or ignore)
    custom.max_dom_nodes < 1500
}
```

Constraints are **advisory by default**. Agents report constraint violations in results but don't necessarily fail tests. Use `!` to mark a constraint as **mandatory**:

```qtml
constraints {
    latency < 3s         # advisory: reported but not a failure
    !no_console_errors   # mandatory: test fails if violated
}
```

### 3.6 Variations

Variations express test scenarios that share the same structure but differ in input/output.

```qtml
intent verify_login {
    given: persona.registered_user
    when: authenticate(email, password)
    then: session.active AND dashboard.visible

    variations [
        # Shorthand: input -> expected_output
        invalid_password -> error.visible("Invalid credentials"),
        expired_session -> redirect(/login),
        mfa_enabled -> prompt(mfa_code) THEN session.active,
        locked_account -> error.visible("Account locked") AND no_session,
        empty_email -> validation.error(field: email, msg: "Required"),
        sql_injection("' OR 1=1 --") -> error.visible("Invalid credentials"),
    ]
}
```

Each variation is independently identifiable: `verify_login[invalid_password]`

Variations can also use **expanded form** for complex scenarios:

```qtml
variations [
    concurrent_sessions {
        given: persona.user_on_device(mobile) AND persona.user_on_device(desktop)
        when: authenticate(email, password) ON device(mobile)
        then: session.active ON device(mobile) AND session.invalidated ON device(desktop)
    }
]
```

### 3.7 Personas

Personas define reusable user archetypes with authentication context, permissions, and behaviors.

```qtml
persona registered_user {
    auth: email_password
    attributes {
        email: "test+{unique}@example.com"
        password: env(TEST_PASSWORD)
        role: customer
        locale: de-DE
    }
    state {
        has_profile: true
        has_payment_method: true
        cart: empty
    }
}

persona admin {
    auth: sso
    extends: registered_user
    attributes {
        role: admin
        permissions: [manage_users, manage_products, view_analytics]
    }
}
```

**Dynamic values:**

| Syntax | Description |
|--------|-------------|
| `{unique}` | Generate unique value per test run |
| `{timestamp}` | Current ISO timestamp |
| `env(VAR)` | Read from environment variable |
| `secret(KEY)` | Read from secure vault (never logged) |
| `fixture(path)` | Load from data fixture |

### 3.8 Data Fixtures

Fixtures provide test data that intents can reference.

```qtml
fixture products {
    format: json
    source: inline
    data: [
        { sku: "WIDGET-001", name: "Blue Widget", price: 29.99, stock: 100 },
        { sku: "WIDGET-002", name: "Red Widget", price: 34.99, stock: 0 },
    ]
}

fixture large_catalog {
    format: csv
    source: file("data/catalog.csv")
    # or
    source: url("https://internal.api/test-data/catalog")
}
```

Referenced in intents:

```qtml
given: cart.contains(fixture.products[sku="WIDGET-001"])
```

### 3.9 Dependencies & Ordering

Intents can declare dependencies to establish execution order.

```qtml
intent create_account {
    when: register(persona.new_user)
    then: account.created
}

intent verify_login {
    requires: create_account
    given: persona.new_user
    when: authenticate(email, password)
    then: session.active
}

intent checkout {
    requires: [verify_login, add_to_cart]
    # ...
}
```

**Dependency rules:**

1. A `requires` dependency means the required intent must pass before this intent executes
2. Circular dependencies are a validation error
3. Agents MAY parallelize intents without dependencies
4. An intent with `independent: true` explicitly declares no ordering constraints

### 3.10 Annotations & Metadata

Annotations provide machine-readable metadata.

```qtml
@author("ruslan@qualitymax.io")
@created("2026-02-10")
@jira("QM-1234")
@ci_trigger(on: push, branches: [main, develop])
@schedule(cron: "0 6 * * *")
@retention(days: 90)
contract PaymentFlow @app("https://staging.shop.com") {
    # ...
}
```

Custom annotations use namespaced prefixes:

```qtml
@linear("QM-456")
@datadog.monitor("checkout-latency")
@pagerduty.escalate(on: failure, team: "payments")
```

### 3.11 Triggers

Triggers define when a contract should be evaluated. This is critical for integrating QTML into CI/CD pipelines and AI code generation platforms.

```qtml
contract CheckoutFlow @app("https://staging.shop.com") {
    triggers {
        # CI/CD triggers
        on_deploy(provider: vercel, branch: [main, staging])
        on_pr(provider: github, action: [opened, synchronize])
        on_schedule(cron: "0 6 * * *")

        # AI code generation triggers
        on_codegen(provider: lovable, event: app_created)
        on_codegen(provider: codex, event: pr_generated)
        on_codegen(provider: cursor, event: file_changed, path: "src/**")

        # Manual / on-demand
        on_request(via: mcp | api | cli)
    }
    # ... context, intents
}
```

**Trigger types:**

| Trigger | Description | Use Case |
|---------|-------------|----------|
| `on_deploy` | Fires when code is deployed to a target environment | Vercel, Railway, Netlify deploy hooks |
| `on_pr` | Fires on pull request events | GitHub/GitLab PR verification |
| `on_codegen` | Fires when AI generates code | Lovable app creation, Codex PR, Cursor file changes |
| `on_schedule` | Fires on a cron schedule | Nightly regression suites |
| `on_request` | Fires on explicit request via MCP, API, or CLI | Conversational testing ("test the checkout flow") |
| `on_change` | Fires when the target app's content changes | Monitoring for unexpected UI changes |

When a trigger fires, the executing agent receives the contract plus trigger metadata:

```qtml
trigger_context {
    trigger: on_deploy
    provider: vercel
    deployment_id: "dpl_abc123"
    branch: main
    commit: "a1b2c3d"
    author: "ruslan@qualitymax.io"
    timestamp: 2026-02-10T15:00:00Z
    previous_result: sha256:x1y2z3   # last execution result for diffing
}
```

### 3.12 Healing Directives

QTML includes first-class support for self-healing — the ability for agents to automatically recover from test failures caused by UI changes, not actual bugs.

```qtml
intent verify_login {
    given: persona.registered_user
    when: authenticate(email, password)
    then: session.active

    healing {
        strategy: semantic_retry -> locator_repair -> ai_suggestion
        max_attempts: 3
        confidence_threshold: 0.85   # minimum confidence to auto-heal

        # What to do when healed
        on_heal: log | notify | update_contract

        # What to do when healing fails
        on_heal_failure: fail | skip | escalate(to: human)

        # Learning: report heals back to generator for future improvement
        report_heals: true
    }
}
```

**Healing strategies:**

| Strategy | Description |
|----------|-------------|
| `semantic_retry` | Find the element by understanding its purpose, not its selector |
| `locator_repair` | Try alternative locator strategies (data-testid, aria-label, text content) |
| `ai_suggestion` | Use AI to analyze the page and suggest a new interaction path |
| `visual_match` | Use screenshot comparison to find the element visually |
| `none` | Disable healing — strict execution only |

Healing results are included in the results format (see Section 4.3).

### 3.13 Zero-Day Discovery

QTML supports the `discover` directive for generating contracts from applications that have no prior test history and zero user traffic.

```qtml
discover @app("https://my-new-lovable-app.com") {
    # How deep should the agent crawl?
    depth: full | shallow | targeted([/checkout, /login])

    # What to look for
    analyze: [
        functional,     # forms, navigation, CRUD flows
        accessibility,  # WCAG compliance
        performance,    # Core Web Vitals
        security,       # OWASP Top 10
        i18n,           # internationalization issues
    ]

    # Risk calibration
    default_risk: medium
    risk_overrides {
        auth_flows: critical
        payment_flows: critical
        static_pages: low
    }

    # Output
    output: contract              # generate a QTML contract from discovery
    output_path: "generated/my-app.qtml"
}
```

This is the mechanism by which AI code generation platforms integrate with QTML: a Lovable app is generated → a discover directive is sent to a QTML agent → the agent crawls the app, understands it, and produces a full QTML contract → the contract is executed → results are reported back to the developer.

The entire flow from "AI generates code" to "comprehensive test results" requires zero manual test authoring.

---

## 4. Agent Exchange Protocol (QTML-AXP)

QTML-AXP defines how agents communicate using QTML. While QTML describes *what* to test, AXP describes *how agents talk about it*.

### 4.1 Message Envelope

Every AXP message has this structure:

```qtml
QTML-AXP/1.0
from: agent/<name>@<version>
to: agent/<name>@<version> | broadcast
timestamp: <ISO-8601>
message_id: <uuid>
correlation_id: <uuid>           # links request to response

contract_hash: sha256:<hex>
action: <action_type>
priority: p0 | p1 | p2 | p3
ttl: <duration>                  # message expires after this

payload: <QTML contract or results>
```

### 4.2 Actions

| Action | Direction | Description |
|--------|-----------|-------------|
| `generate` | Request | Ask an agent to generate test implementations from a QTML contract |
| `execute` | Request | Ask an agent to execute tests for a QTML contract |
| `validate` | Request | Ask an agent to validate a QTML contract (syntax, semantics) |
| `analyze` | Request | Ask an agent to analyze an application and produce a QTML contract |
| `discover` | Request | Crawl an application (zero-day) and auto-generate a comprehensive contract |
| `negotiate` | Request | Propose modifications to a contract |
| `result` | Response | Return execution results |
| `healed` | Response | Report that a test was auto-healed (includes old/new locator, confidence) |
| `coverage` | Response | Return coverage analysis |
| `suggestion` | Response | Suggest additional intents or variations |
| `trigger_fired` | Event | Notify that a trigger condition was met (deploy, PR, codegen) |

### 4.3 Results Format

```qtml
results @contract_hash("sha256:a1b2c3...") {
    agent: ci-executor@v1.3
    environment: staging
    timestamp: 2026-02-10T14:35:00Z
    duration: 45s

    summary {
        total: 12
        passed: 9
        healed: 1      # passed after self-healing
        failed: 1
        skipped: 1
    }

    intent verify_login: pass {
        duration: 1.2s
        constraints {
            latency: 0.8s (pass)
            no_console_errors: pass
        }
    }

    intent verify_login[mfa_enabled]: fail {
        duration: 3.5s
        reason: "MFA prompt not rendered within timeout"
        evidence {
            screenshot: sha256:x1y2z3
            trace: sha256:a4b5c6
            console_log: "TypeError: Cannot read property 'show' of undefined"
            network_log: [
                { url: "/api/mfa/challenge", status: 500, duration: 2.8s }
            ]
        }
        suggestion: "MFA service returned 500 — may be infrastructure issue, not test defect"
        confidence: 0.85   # agent's confidence this is a real bug vs flaky/infra
    }

    intent verify_checkout: healed {
        duration: 2.1s
        original_failure: "Button 'Place Order' not found by selector #submit-btn"
        healing_applied {
            strategy: semantic_retry
            attempt: 1
            old_locator: "#submit-btn"
            new_locator: "button:has-text('Place Order')"
            confidence: 0.95
            reasoning: "Button ID changed but text content and ARIA role unchanged"
        }
        # The test passed after healing — result is still PASS
        final_status: pass
        recommendation: update_contract   # suggest updating the contract with new element info
    }

    intent verify_rate_limiting: skip {
        reason: "Staging environment lacks rate-limit configuration"
        prerequisite_missing: "rate_limit_config"
    }
}
```

### 4.4 Evidence & Provenance

All evidence is content-addressed using SHA-256 hashes. This enables:

1. **Deduplication** — Same screenshot across runs is stored once
2. **Verification** — Results can be independently verified
3. **Chain of custody** — Track which agent produced which evidence
4. **Tamper detection** — Evidence integrity can be verified

```qtml
evidence {
    id: sha256:a1b2c3...
    type: screenshot | trace | log | har | video | report
    produced_by: agent/ci-executor@v1.3
    timestamp: 2026-02-10T14:35:12Z
    content_type: image/png
    size: 245760
    storage: local | s3 | inline_base64
    retention: 90d
}
```

### 4.5 Negotiation

Agents can negotiate contract modifications. This is critical for multi-agent workflows where one agent discovers something another should test differently.

```qtml
QTML-AXP/1.0
from: agent/security-scanner@v2.0
to: agent/qualitymax-generator@v2.1
action: negotiate

proposal {
    contract_hash: sha256:a1b2c3...
    add_variation: verify_login {
        timing_attack("admin@example.com") -> response_time.consistent(
            valid_user_time ≈ invalid_user_time,
            tolerance: 50ms
        )
    }
    increase_risk: verify_login -> critical
    reason: "Detected potential timing oracle in authentication endpoint"
}
```

The receiving agent can `accept`, `reject`, or `counter` the proposal.

---

## 5. Type System

QTML uses a lightweight type system for expressions:

| Type | Examples |
|------|----------|
| `string` | `"Hello"`, `"user@test.com"` |
| `number` | `42`, `3.14`, `1_000` |
| `boolean` | `true`, `false` |
| `duration` | `3s`, `500ms`, `2m`, `1h` |
| `url` | `https://example.com/path` |
| `pattern` | `/regex/flags` |
| `range` | `200..299`, `1..10` |
| `list` | `[a, b, c]` |
| `map` | `{ key: value, key2: value2 }` |
| `enum` | Defined in domain vocabularies |
| `ref` | References to intents, personas, fixtures |

**Type inference:** QTML parsers should infer types from context. Explicit typing is only needed for ambiguous cases:

```qtml
# Inferred as number
latency < 3s

# Explicit typing for custom constraints
custom.threshold: number(42)
```

---

## 6. Domain Vocabularies

QTML core is intentionally minimal. Domain-specific concepts are provided through vocabularies — importable modules that add types, actions, and constraints.

### Built-in Vocabularies

| Vocabulary | Prefix | Description |
|------------|--------|-------------|
| web | `web.*` | Browser interactions: navigate, click, fill, scroll, etc. |
| api | `api.*` | HTTP methods, status codes, headers, request/response |
| auth | `auth.*` | Authentication patterns: oauth2, jwt, basic, mfa |
| data | `data.*` | Database operations, data validation, CRUD |
| perf | `perf.*` | Performance metrics: latency, throughput, load patterns |
| a11y | `a11y.*` | Accessibility: WCAG levels, screen reader, keyboard nav |
| security | `sec.*` | Security checks: XSS, CSRF, injection, headers |
| visual | `visual.*` | Visual regression: screenshot comparison, layout |
| mobile | `mobile.*` | Mobile-specific: gestures, orientation, deep links |

### Custom Vocabularies

Teams and organizations can create custom vocabularies:

```qtml
# file: vocabularies/fintech.vocab
vocabulary fintech/v1 {
    actions {
        transfer(from: account, to: account, amount: money, currency: currency_code)
        verify_balance(account: account, expected: money)
        check_compliance(transaction: transaction_id, rules: [aml, kyc, pep])
    }
    types {
        account: string matching /^[A-Z]{2}\d{2}[A-Z0-9]{4}\d{7}([A-Z0-9]?){0,16}$/  # IBAN
        money: number(precision: 2, min: 0)
        currency_code: enum [EUR, USD, GBP, CHF, ...]
    }
    constraints {
        settlement_time < duration
        double_spend_safe
        idempotent
    }
}
```

Usage:

```qtml
import "fintech.vocab" as fin

contract PaymentTransfer @app("https://api.bank.com/v2") {
    intent verify_sepa_transfer {
        when: fin.transfer(
            from: "DE89370400440532013000",
            to: "FR7630006000011234567890189",
            amount: 100.00,
            currency: EUR
        )
        then: fin.verify_balance(from, expected: previous_balance - 100.00)
        constraints {
            fin.settlement_time < 1d
            fin.idempotent
        }
    }
}
```

---

## 7. Security Model

QTML treats security as a first-class concern, not an afterthought.

### 7.1 Trust Levels

Every agent operates at a declared trust level:

| Level | Description | Allowed Actions |
|-------|-------------|-----------------|
| `public` | Open-source agents, community tools | Read contracts, execute, report results |
| `team` | Organization-internal agents | Above + access personas, fixtures, internal URLs |
| `privileged` | Trusted CI/CD agents | Above + access secrets, production environments |
| `admin` | Platform-level agents | Above + modify contracts, manage trust levels |

### 7.2 Redaction

Sensitive data is automatically redacted in QTML exchange:

```qtml
persona admin {
    attributes {
        password: secret(ADMIN_PASSWORD)        # never transmitted in QTML messages
        api_key: secret(INTERNAL_API_KEY)       # resolved locally by executing agent
    }
}
```

**Redaction rules:**

1. `secret()` values are NEVER included in QTML messages or results
2. `env()` values are resolved locally by the executing agent
3. Evidence (screenshots, traces) should be scanned for sensitive data before transmission
4. Contract hashes are computed AFTER redaction to ensure consistency

### 7.3 Scope Control

Contracts can limit which agents may interact with them:

```qtml
contract InternalPaymentAPI @app("https://internal.api.bank.com") {
    security {
        trust_level: privileged
        allowed_agents: [
            "qualitymax-generator@*",
            "ci-executor@>=1.0"
        ]
        denied_agents: ["*-community@*"]
        network: internal_only          # agent must be inside network
        evidence_retention: 30d
        evidence_encryption: aes-256
    }
    # ... intents
}
```

### 7.4 Audit Trail

All AXP messages are signed by the sending agent and form an immutable audit trail:

```
signature: ed25519:<base64-encoded-signature>
agent_cert: <agent-certificate-fingerprint>
```

---

## 8. Transport Bindings

QTML-AXP is transport-agnostic. The specification defines bindings for common protocols:

### 8.1 MCP (Model Context Protocol)

QTML is natively compatible with MCP, making it ideal for conversational AI testing workflows.

```json
{
    "tool": "qtml_execute",
    "arguments": {
        "contract": "<QTML contract as string>",
        "action": "execute",
        "priority": "p1"
    }
}
```

### 8.2 REST/HTTP

```http
POST /qtml/v1/execute HTTP/1.1
Content-Type: application/qtml
X-QTML-Agent: qualitymax-generator@v2.1
X-QTML-Contract-Hash: sha256:a1b2c3...

<QTML contract body>
```

### 8.3 gRPC

```protobuf
service QTMLAgent {
    rpc Execute (QTMLRequest) returns (QTMLResult);
    rpc Generate (QTMLContract) returns (stream QTMLResult);
    rpc Negotiate (QTMLProposal) returns (QTMLResponse);
}
```

### 8.4 Message Queue (AMQP/Kafka)

```
Topic: qtml.contracts.execute
Key: <contract_hash>
Headers: {
    "qtml-version": "1.0",
    "qtml-action": "execute",
    "qtml-from": "agent/qualitymax-generator@v2.1"
}
Payload: <QTML contract>
```

### 8.5 File Exchange

For offline or air-gapped environments, QTML documents are simply `.qtml` files exchanged via filesystem, USB, or secure transfer.

---

## 9. Comparison with Existing Formats

| Dimension | Gherkin | OpenAPI | JUnit XML | QTML |
|-----------|---------|---------|-----------|------|
| Primary audience | Business analysts | API developers | CI/CD tools | AI agents + humans |
| Semantic model | Behavioral (Given/When/Then) | Structural (paths/schemas) | Results only | Intent + context + results |
| Risk awareness | No | No | No | Built-in (critical→low) |
| Agent routing | No | No | No | Yes (trust levels, capabilities) |
| Multi-agent | No | No | No | Yes (negotiation, delegation) |
| Variation support | Scenario Outline | Schema-based | N/A | Declarative with edge cases |
| Evidence model | No | No | Basic (stdout/stderr) | Content-addressed with provenance |
| Security model | None | Basic (securitySchemes) | None | Trust levels, redaction, scoping |
| Extensibility | Tags only | Extensions | Properties | Domain vocabularies |
| Transport | File only | File/URL | File only | MCP, gRPC, REST, MQ, file |
| Content-addressable | No | No | No | Yes (SHA-256 hashes) |
| Self-healing | No | No | No | Built-in (strategies, confidence, learning) |
| Zero-day testing | No | No | No | Yes (discover from URL, no prior traffic needed) |
| Platform triggers | No | No | No | Yes (deploy hooks, codegen events, CI/CD) |
| Pattern Learning | No | No | No | Yes (match team coding conventions) |
| Internal network | No | No | No | Yes (firewall-aware agent routing) |

---

## 10. Reference Implementation

The reference implementation consists of four components, all open-source under Apache 2.0:

### 10.1 Parser (`qtml-parser`)

A fast, streaming QTML parser with bindings for multiple languages.

**Primary implementation:** Rust (for speed)
**Bindings:** Python, JavaScript/TypeScript, Go, Java

```bash
# Install
cargo install qtml-parser
pip install qtml
npm install -g @qtml/parser
```

```python
# Python usage
from qtml import parse, validate

contract = parse("path/to/contract.qtml")
errors = validate(contract)
for intent in contract.intents:
    print(f"{intent.name}: {intent.risk_level}")
    print(f"  Hash: {intent.content_hash}")
```

### 10.2 Transpilers (`qtml-transpile`)

Convert QTML intents to executable test code:

```bash
# QTML → Playwright
qtml transpile contract.qtml --target playwright --output tests/

# QTML → Cypress
qtml transpile contract.qtml --target cypress --output cypress/e2e/

# QTML → k6 (performance)
qtml transpile contract.qtml --target k6 --output load-tests/

# QTML → REST/API test
qtml transpile contract.qtml --target rest --output api-tests/
```

**Pattern Learning integration:** When used with QualityMax, transpilers apply team-specific patterns:

```bash
qtml transpile contract.qtml --target playwright --patterns .qtml/patterns.json
```

### 10.3 CLI (`qtml-cli`)

```bash
# Validate a contract
qtml validate contract.qtml

# Compute contract hash
qtml hash contract.qtml

# Diff two contracts
qtml diff old.qtml new.qtml

# Analyze an app and generate a contract
qtml analyze https://staging.app.com --output contract.qtml

# Execute via a configured agent
qtml execute contract.qtml --agent local

# View results
qtml results contract.qtml --latest
```

### 10.4 VS Code Extension (`qtml-vscode`)

- Syntax highlighting for `.qtml` files
- Auto-completion for keywords, vocabularies, and persona references
- Inline validation and error reporting
- Quick navigation between intents and dependencies
- Contract hash display

---

## 11. Extension Mechanism

QTML is designed to evolve through community extensions.

### 11.1 Extension Points

| Extension Type | Description | Example |
|----------------|-------------|---------|
| Vocabularies | Domain-specific types, actions, constraints | `fintech.vocab`, `healthcare.vocab` |
| Transpiler targets | New framework outputs | `playwright`, `cypress`, `k6`, `selenium` |
| Transport bindings | New communication protocols | `websocket`, `mqtt` |
| Evidence types | New evidence formats | `har`, `lighthouse`, `axe-report` |
| Annotations | New metadata types | `@datadog.monitor`, `@linear.issue` |

### 11.2 Extension Registry

Extensions are published to the QTML Registry:

```bash
qtml registry publish my-vocabulary.vocab
qtml registry install fintech.vocab
qtml registry search "e-commerce"
```

---

## 12. Governance & Roadmap

### 12.1 Governance Model

| Phase | Timeline | Governance |
|-------|----------|------------|
| Phase 1: Draft | Q1 2026 | QualityMax stewards the spec, community feedback via GitHub |
| Phase 2: Community | Q2-Q3 2026 | RFC process, working groups for domains (web, API, mobile) |
| Phase 3: Foundation | 2027+ | Transfer to neutral foundation (Linux Foundation or similar) |

### 12.2 Specification Roadmap

| Version | Target | Focus |
|---------|--------|-------|
| 0.1 | Feb 2026 | Core language, basic intents, file-based exchange |
| 0.2 | Apr 2026 | Agent Exchange Protocol, results format, MCP binding |
| 0.3 | Jun 2026 | Domain vocabularies (web, API, perf), security model |
| 0.4 | Sep 2026 | Negotiation protocol, multi-agent orchestration |
| 1.0 | Dec 2026 | Stable specification, reference implementations, conformance tests |

### 12.3 Contributing

1. **Spec changes:** Submit an RFC via GitHub Pull Request
2. **Vocabularies:** Publish to the extension registry
3. **Transpilers:** Implement the `qtml-transpile` interface
4. **Feedback:** GitHub Issues or Discussions

---

## 13. Examples

### 13.1 E-Commerce Checkout (Full Example)

```qtml
QTML/1.0

import "web.vocab" as web
import "auth.vocab" as auth

@author("ruslan@qualitymax.io")
@created("2026-02-10")
@tags([e-commerce, checkout, p1])

contract CheckoutFlow @app("https://staging.shop.example.com") @version("1.0.0") {
    context {
        domain: e-commerce
        auth: oauth2
        risk: high
        locale: [en-US, de-DE]
        environment: staging
        compliance: [pci-dss, gdpr]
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
            has_payment_method: true
            cart: empty
        }
    }

    persona guest {
        auth: none
        state {
            cart: empty
        }
    }

    fixture products {
        format: json
        source: inline
        data: [
            { sku: "WIDGET-001", name: "Blue Widget", price: 29.99, stock: 100 },
            { sku: "WIDGET-002", name: "Red Widget", price: 34.99, stock: 0 },
        ]
    }

    # --- Intents ---

    intent add_to_cart {
        describe: "User can add in-stock products to their cart"
        type: e2e
        given: persona.shopper AND web.page(/products)
        when: web.click(product[sku="WIDGET-001"]) THEN web.click(button.add_to_cart)
        then: cart.count == 1 AND cart.total == 29.99
        constraints {
            !latency < 2s
            !no_console_errors
            accessibility: wcag-aa
        }
        variations [
            out_of_stock {
                given: persona.shopper AND web.page(/products)
                when: web.click(product[sku="WIDGET-002"])
                then: button.add_to_cart.disabled AND message.visible("Out of stock")
            },
            guest_user -> cart.count == 1,
            multiple_items -> cart.count == 3 AND cart.total == 124.97,
        ]
    }

    intent complete_checkout {
        describe: "Authenticated user can complete purchase with saved payment"
        type: e2e
        requires: add_to_cart
        given: persona.shopper AND cart.has_items(count >= 1)
        when: web.navigate(/checkout)
            THEN web.fill(shipping_form, persona.shopper.address)
            THEN web.select(payment: saved_card)
            THEN web.click(button.place_order)
        then: order.confirmed
            AND email.sent(to: persona.shopper.email, template: "order_confirmation")
            AND inventory.decremented(sku: "WIDGET-001", by: 1)
        constraints {
            !latency < 5s
            !no_console_errors
            !sec.no_sensitive_data_in_url
            perf.lcp < 2.5s
        }
        variations [
            payment_declined -> error.visible("Payment declined") AND order.not_created,
            address_validation_fail -> validation.error(field: zip_code),
            session_expired_mid_checkout -> redirect(/login) AND cart.preserved,
            concurrent_purchase_last_item -> error.visible("Item no longer available"),
        ]
    }

    intent verify_order_email {
        describe: "Order confirmation email contains correct details"
        type: api
        requires: complete_checkout
        given: order.confirmed
        when: api.get(/api/orders/{order_id}/email)
        then: email.subject CONTAINS "Order Confirmation"
            AND email.body CONTAINS order.total
            AND email.body CONTAINS order.items[0].name
    }

    intent checkout_performance {
        describe: "Checkout page meets performance budgets under load"
        type: performance
        given: 50 concurrent_users
        when: web.navigate(/checkout) WITHIN 10s
        then: perf.p95_latency < 3s
            AND perf.error_rate < 1%
            AND perf.throughput > 20 rps
    }

    intent checkout_accessibility {
        describe: "Checkout is fully accessible"
        type: accessibility
        given: web.page(/checkout)
        then: a11y.wcag_aa_pass
            AND a11y.keyboard_navigable
            AND a11y.screen_reader_compatible
            AND a11y.color_contrast >= 4.5
    }
}
```

### 13.2 API Testing

```qtml
QTML/1.0

import "api.vocab" as api

contract UserAPI @app("https://api.example.com/v2") {
    context {
        domain: saas
        auth: api-key
        risk: high
    }

    intent create_user {
        type: api
        when: api.post(/users, {
            name: "Test User",
            email: "test+{unique}@example.com"
        })
        then: api.status(201)
            AND api.response.id EXISTS
            AND api.response.created_at EXISTS
        constraints {
            !latency < 500ms
            !api.response_schema("schemas/user.json")
            api.idempotent
        }
        variations [
            duplicate_email -> api.status(409) AND api.error("Email already exists"),
            invalid_email("not-an-email") -> api.status(422),
            missing_name -> api.status(422) AND api.error(field: "name"),
            sql_injection("'; DROP TABLE users; --") -> api.status(422),
            xss_payload("<script>alert(1)</script>") -> api.status(422) AND api.response NOT CONTAINS "<script>",
        ]
    }
}
```

### 13.3 Multi-Agent Workflow

```qtml
QTML/1.0

# This contract is designed for a multi-agent workflow:
# 1. Generator agent creates the contract from requirements
# 2. Security agent reviews and adds variations
# 3. Performance agent adds load intents
# 4. Executor agent runs everything
# 5. Reporter agent compiles results

@workflow([generate, security_review, perf_review, execute, report])

contract UserRegistration @app("https://staging.app.com") {
    context {
        domain: saas
        risk: critical
        agents {
            generator: qualitymax@v2
            security: qualitymax-security@v1
            performance: qualitymax-perf@v1
            executor: ci-runner@v3
            reporter: qualitymax-reporter@v1
        }
    }

    # Intents added by generator agent
    intent register_user { ... }

    # Intents added by security agent (via negotiation)
    @added_by("qualitymax-security@v1")
    intent register_user[brute_force_protection] { ... }

    # Intents added by performance agent (via negotiation)
    @added_by("qualitymax-perf@v1")
    intent register_performance_under_load { ... }
}
```

### 13.4 AI Code Generation Platform Integration

This is the killer use case: AI generates code → QTML provides instant QA → developer gets confidence on day zero.

**Lovable → QTML flow:**

```qtml
QTML/1.0

# Triggered automatically when Lovable generates a new app
@trigger(on_codegen, provider: lovable, event: app_created)
@generated_by("qualitymax-discovery@v2")
@source(lovable_project: "proj_abc123", prompt: "Build me a SaaS dashboard")

discover @app("https://proj-abc123.lovable.app") {
    depth: full
    analyze: [functional, accessibility, security, performance]
    default_risk: high   # AI-generated code deserves thorough testing
    patterns {
        source: none     # new app, no existing tests to learn from
        naming: camelCase
        page_objects: false   # keep it simple for generated apps
        selectors: [data-testid, aria-label, text]
    }
}

# The discovery agent crawls the app and generates this contract:
contract LovableDashboard @app("https://proj-abc123.lovable.app") @version("auto") {
    context {
        domain: saas
        auth: none
        risk: high
        generated_by: lovable
        codegen {
            platform: lovable
            prompt_hash: sha256:d4e5f6...
            framework: react + vite
            generated_at: 2026-02-10T15:00:00Z
        }
    }

    intent navigation_works {
        describe: "All navigation links lead to valid pages"
        type: e2e
        when: web.crawl(all_links, depth: 2)
        then: NO page.status(404) AND NO page.status(500)
    }

    intent dashboard_loads {
        describe: "Main dashboard renders with data"
        type: e2e
        given: web.page(/)
        then: web.element(dashboard_container).visible
            AND web.element(chart).rendered
            AND NO console.errors
        constraints {
            !perf.lcp < 2.5s
            !accessibility: wcag-aa
        }
    }

    intent responsive_layout {
        describe: "App works across device sizes"
        type: visual
        given: web.page(/)
        variations [
            mobile(375x667) -> NO horizontal_scroll AND all_elements.visible,
            tablet(768x1024) -> NO horizontal_scroll AND sidebar.collapsed,
            desktop(1440x900) -> sidebar.visible AND content.full_width,
        ]
    }

    intent no_dead_code_paths {
        describe: "All interactive elements have working handlers"
        type: functional
        when: web.interact(all_buttons) AND web.interact(all_forms)
        then: NO unhandled_errors AND NO console.errors
    }
}
```

**Vercel deploy → QTML flow:**

```qtml
QTML/1.0

# Fires on every Vercel deployment to main branch
@trigger(on_deploy, provider: vercel, branch: main)

contract DeploymentValidation @app("{deploy_url}") {
    context {
        risk: high
        environment: preview
        deploy {
            provider: vercel
            deployment_id: "{vercel_deployment_id}"
            commit: "{git_commit_sha}"
            previous_deployment: "{previous_deploy_url}"
        }
    }

    # Smoke test: does the deployment work at all?
    intent deployment_healthy {
        type: e2e
        when: web.navigate(/)
        then: page.status(200) AND NO console.errors AND perf.lcp < 3s
    }

    # Regression: compare against previous deployment
    intent no_visual_regression {
        type: visual
        given: web.pages([/, /about, /pricing, /login])
        then: visual.diff(baseline: "{previous_deploy_url}") < 0.5%
    }

    # If regression detected, block the deployment
    healing {
        on_failure: block_deploy(provider: vercel, deployment_id: "{vercel_deployment_id}")
        notify: [slack(channel: "#deploys"), github(commit: "{git_commit_sha}")]
    }
}
```

**OpenAI Codex PR → QTML validation:**

```qtml
QTML/1.0

@trigger(on_codegen, provider: codex, event: pr_generated)
@trigger(on_pr, provider: github, action: opened, label: "ai-generated")

contract CodexPRValidation @app("{pr_preview_url}") {
    context {
        risk: critical   # AI-generated code needs extra scrutiny
        codegen {
            platform: codex
            pr_number: "{github_pr_number}"
            files_changed: "{changed_files}"
            ai_confidence: "{codex_confidence_score}"
        }
        patterns {
            source: repo("{github_repo}")   # learn from existing test patterns
            naming: auto
            page_objects: auto
            selectors: auto
        }
    }

    # Test the specific changes in the PR
    intent changed_flows_work {
        describe: "All flows affected by the PR still function correctly"
        type: e2e
        given: web.pages(affected_by: "{changed_files}")
        then: all_interactions.functional AND NO console.errors
    }

    # Security review of AI-generated code
    intent no_security_regressions {
        describe: "AI-generated code doesn't introduce vulnerabilities"
        type: security
        then: sec.no_xss AND sec.no_open_redirects AND sec.csp_compliant
            AND sec.no_sensitive_data_in_source
    }

    # Report results as a GitHub PR comment
    healing {
        on_complete: github.comment(pr: "{github_pr_number}", template: "qa_report")
        on_failure: github.request_changes(pr: "{github_pr_number}")
        on_pass: github.approve(pr: "{github_pr_number}")
    }
}
```

---

## 14. Glossary

| Term | Definition |
|------|------------|
| **Contract** | A QTML document declaring testing requirements for an application or service |
| **Intent** | An atomic testing goal within a contract |
| **Variation** | An alternative scenario for an intent with different input/output |
| **Persona** | A reusable user archetype with authentication and state context |
| **Constraint** | A non-functional requirement attached to an intent |
| **Vocabulary** | A domain-specific extension providing types, actions, and constraints |
| **Agent** | Any software system that can produce or consume QTML |
| **AXP** | Agent Exchange Protocol — the communication protocol for QTML agents |
| **Evidence** | Content-addressed artifacts produced during test execution |
| **Negotiation** | The process by which agents propose modifications to contracts |
| **Contract Hash** | A deterministic SHA-256 hash uniquely identifying a contract's content |
| **Trust Level** | A security classification controlling what an agent can access |
| **Transpiler** | A tool that converts QTML intents to executable test code |
| **Trigger** | An event that causes a contract to be evaluated (deploy, PR, codegen, schedule) |
| **Healing** | Automatic recovery from test failures caused by UI changes, not bugs |
| **Discovery** | Auto-generation of a QTML contract from a bare URL with no prior test history |
| **Pattern Learning** | Analysis of existing test code to generate new tests matching team conventions |
| **Codegen Context** | Metadata about the AI platform that generated the code being tested |
| **Network Context** | Declaration of network requirements for testing internal/firewalled applications |

---

## Appendix A: EBNF Grammar (Simplified)

```ebnf
document        = version_decl { import_decl } { annotation } ( contract | discover ) { contract | discover } ;

version_decl    = "QTML/" version_number ;
import_decl     = "import" string "as" identifier ;
annotation      = "@" identifier "(" value ")" ;

contract        = "contract" identifier "@app(" string ")" [ "@version(" string ")" ] "{"
                  [ context_block ]
                  [ triggers_block ]
                  { persona_block | fixture_block | intent_block }
                  "}" ;

discover        = "discover" "@app(" string ")" "{" { key_value } "}" ;

context_block   = "context" "{" { key_value | patterns_block | network_block | codegen_block } "}" ;
patterns_block  = "patterns" "{" { key_value } "}" ;
network_block   = "network" "{" { key_value } "}" ;
codegen_block   = "codegen" "{" { key_value } "}" ;

triggers_block  = "triggers" "{" { trigger_decl } "}" ;
trigger_decl    = identifier "(" { key_value } ")" ;

persona_block   = "persona" identifier "{" { section } "}" ;
fixture_block   = "fixture" identifier "{" { key_value } "}" ;

intent_block    = "intent" identifier "{"
                  [ describe ]
                  [ given ]
                  [ when ]
                  [ then ]
                  [ constraints_block ]
                  [ variations_block ]
                  [ healing_block ]
                  { key_value }
                  "}" ;

healing_block   = "healing" "{" { key_value } "}" ;

given           = "given:" expression ;
when            = "when:" expression ;
then            = "then:" expression ;

expression      = term { ("AND" | "OR" | "THEN" | "WITHIN") term } ;
term            = [ "NOT" ] ( atom | "(" expression ")" ) ;
atom            = identifier [ "." identifier ] [ "(" arg_list ")" ] [ comparator value ] ;

constraints_block = "constraints" "{" { [ "!" ] constraint } "}" ;
variations_block  = "variations" "[" { variation "," } "]" ;

variation       = identifier [ "(" value ")" ] "->" expression
                | identifier "{" intent_body "}" ;

comparator      = "<" | ">" | "<=" | ">=" | "==" | "!=" | "CONTAINS" | "MATCHES" ;
```

## Appendix B: Proposed Media Type

| | |
|---|---|
| **Type name** | application |
| **Subtype name** | qtml |
| **File extension** | `.qtml` |
| **Encoding** | UTF-8 |

---

QTML is an open specification. Contributions welcome at [github.com/Quality-Max/qtml](https://github.com/Quality-Max/qtml)

Copyright 2026 QualityMax. Licensed under Apache License 2.0.

## Implementation compatibility

The draft version and `QTML/1.0` header are distinct from package versions. Two constructs shown in this draft are not modeled by the 0.1.x reference implementation and are rejected by the strict interchange reader: multi-line expression literals (continue with THEN/AND/OR lines instead) and the `deploy { … }` Context block. For package 0.1.2 portable transport, strict negotiation, semantic identity and legacy API limits, see [interchange v1](interchange-v1.md).
