# QTML — Quality Testing Meta Language

**Specification v0.1 (Draft)** | **Status: RFC** | **License: Apache 2.0**

> "Testing has Gherkin for humans. Where's the language for AI agents?"

QTML is an open specification for describing, exchanging, and orchestrating software testing intents between AI agents, human engineers, and automated systems.

QTML is not a test framework. It is a protocol layer — a way for any testing agent, tool, or human to declare *what* needs to be tested and *why*, without prescribing *how*.

## Quick Example

```qtml
QTML/1.0

contract CheckoutFlow @app("https://staging.shop.com") {
    context {
        domain: e-commerce
        risk: high
        auth: oauth2
    }

    persona shopper {
        auth: email_password
        attributes {
            email: "test+{unique}@example.com"
            password: env(TEST_PASSWORD)
        }
    }

    intent add_to_cart {
        given: persona.shopper AND web.page(/products)
        when: web.click(product) THEN web.click(button.add_to_cart)
        then: cart.count == 1
        constraints {
            !latency < 2s
            accessibility: wcag-aa
        }
    }
}
```

## Installation

```bash
pip install qtml-lang
```

## Usage

### Parse a QTML file

```python
from qtml import parse, validate

contract = parse("path/to/contract.qtml")
errors = validate(contract)

for intent in contract.intents:
    print(f"{intent.name}: {intent.type}")
```

### Generate QTML from Python

```python
from qtml.generator import QTMLGenerator
from qtml.models import Contract, Intent, Context

contract = Contract(
    name="CheckoutFlow",
    app="https://staging.shop.com",
    context=Context(domain="e-commerce", risk="high"),
    intents=[
        Intent(
            name="add_to_cart",
            given="persona.shopper AND web.page(/products)",
            when="web.click(button.add_to_cart)",
            then="cart.count == 1",
        )
    ],
)

generator = QTMLGenerator()
print(generator.generate(contract))
```

## Project Structure

```
qtml/
  spec/
    QTML-v0.1.md          # Full specification
  src/qtml/
    __init__.py            # Public API
    models.py              # Pydantic data models
    parser.py              # QTML parser
    generator.py           # QTML generator
    validator.py           # Contract validation
    exceptions.py          # QTML-specific exceptions
  examples/
    e-commerce.qtml        # E-commerce checkout example
    api-testing.qtml       # API testing example
    saucedemo.qtml         # Saucedemo.com example
  tests/
    test_parser.py
    test_generator.py
    test_validator.py
    test_models.py
```

## Editor Support

### VS Code

A VS Code extension with full syntax highlighting is available in [`editors/vscode/`](editors/vscode/).

To install locally:

```bash
cd editors/vscode
npx @vscode/vsce package
code --install-extension qtml-0.1.0.vsix
```

### Prism.js (web)

A [Prism.js](https://prismjs.com/) language definition for rendering highlighted QTML in documentation and web apps is available at [`editors/prism/prism-qtml.js`](editors/prism/prism-qtml.js).

```html
<script src="prism-qtml.js"></script>
<pre><code class="language-qtml">...</code></pre>
```

## Specification

The full QTML v0.1 specification is available at [spec/QTML-v0.1.md](spec/QTML-v0.1.md).

## License

Copyright 2026 QualityMax. Licensed under [Apache License 2.0](LICENSE).

## Lossless interchange (0.1.2)

For portable import/export, use `qtml.interchange.decode/encode` and versioned semantic identity. See [interchange v1 and compatibility limits](spec/interchange-v1.md). The legacy parser/generator/CLI APIs retain their text-only compatibility behavior.
