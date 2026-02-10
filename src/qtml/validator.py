"""QTML validator — validates QTML documents against the specification."""

from __future__ import annotations

from .models import Contract, Intent, QTMLDocument


def validate(doc: QTMLDocument) -> list[str]:
    """Validate a QTMLDocument and return a list of error messages. Empty list means valid."""
    errors: list[str] = []

    # Version check
    if not doc.version:
        errors.append("Missing QTML version")
    elif doc.version not in ("1.0",):
        errors.append(f"Unsupported QTML version: {doc.version}")

    # Must have at least one contract or discover
    if not doc.contracts and not doc.discovers:
        errors.append("Document must contain at least one contract or discover directive")

    # Validate contracts
    for contract in doc.contracts:
        errors.extend(_validate_contract(contract))

    # Validate discovers
    if doc.discovers:
        for discover in doc.discovers:
            if not discover.app:
                errors.append("Discover directive missing @app target")

    return errors


def _validate_contract(contract: Contract) -> list[str]:
    """Validate a single contract."""
    errors: list[str] = []
    prefix = f"Contract '{contract.name}'"

    if not contract.name:
        errors.append("Contract missing name")
    elif not contract.name[0].isupper():
        errors.append(f"{prefix}: name should be PascalCase (got '{contract.name}')")

    if not contract.app:
        errors.append(f"{prefix}: missing @app target")

    if not contract.intents:
        errors.append(f"{prefix}: must contain at least one intent")

    # Validate intents
    intent_names = set()
    for intent in contract.intents:
        if intent.name in intent_names:
            errors.append(f"{prefix}: duplicate intent name '{intent.name}'")
        intent_names.add(intent.name)
        errors.extend(_validate_intent(intent, intent_names, prefix))

    return errors


def _validate_intent(intent: Intent, all_names: set[str], prefix: str) -> list[str]:
    """Validate a single intent."""
    errors: list[str] = []
    ip = f"{prefix} > intent '{intent.name}'"

    if not intent.name:
        errors.append(f"{prefix}: intent missing name")

    # Intent names should be snake_case
    if intent.name and not _is_snake_case(intent.name):
        errors.append(f"{ip}: name should be snake_case (got '{intent.name}')")

    # Must have at least one of given/when/then
    if not intent.given and not intent.when and not intent.then:
        errors.append(f"{ip}: must have at least one of given/when/then")

    # Validate requires references
    if intent.requires:
        requires_list = intent.requires if isinstance(intent.requires, list) else [intent.requires]
        for req in requires_list:
            if req == intent.name:
                errors.append(f"{ip}: cannot require itself")

    # Validate variations
    if intent.variations:
        var_names = set()
        for var in intent.variations:
            if var.name in var_names:
                errors.append(f"{ip}: duplicate variation name '{var.name}'")
            var_names.add(var.name)

    # Validate healing
    if intent.healing:
        h = intent.healing
        if h.confidence_threshold < 0 or h.confidence_threshold > 1:
            errors.append(f"{ip}: healing confidence_threshold must be between 0 and 1")
        if h.max_attempts < 1:
            errors.append(f"{ip}: healing max_attempts must be >= 1")

    return errors


def _is_snake_case(s: str) -> bool:
    """Check if a string is snake_case."""
    return s == s.lower() and " " not in s and "-" not in s


def check_circular_dependencies(contract: Contract) -> list[str]:
    """Check for circular dependencies between intents in a contract."""
    errors: list[str] = []

    # Build dependency graph
    graph: dict[str, set[str]] = {}
    for intent in contract.intents:
        deps = set()
        if intent.requires:
            if isinstance(intent.requires, list):
                deps = set(intent.requires)
            else:
                deps = {intent.requires}
        graph[intent.name] = deps

    # DFS for cycles
    visited: set[str] = set()
    path: set[str] = set()

    def dfs(node: str) -> bool:
        if node in path:
            return True  # cycle found
        if node in visited:
            return False
        visited.add(node)
        path.add(node)
        for dep in graph.get(node, set()):
            if dfs(dep):
                errors.append(f"Circular dependency detected involving intent '{node}'")
                return True
        path.discard(node)
        return False

    for name in graph:
        if name not in visited:
            dfs(name)

    return errors
