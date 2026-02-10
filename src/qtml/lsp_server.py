"""QTML Language Server Protocol implementation using pygls."""

from __future__ import annotations

import re
import sys

try:
    from lsprotocol import types as lsp
    from pygls.lsp.server import LanguageServer
except ImportError:
    # Only exit if running as main entry point, not when imported in tests
    if __name__ == "__main__":
        print(
            "qtml-lsp requires the 'pygls' package. Install with:\n  pip install qtml-lang[lsp]",
            file=sys.stderr,
        )
        sys.exit(1)
    raise

from . import __version__
from .exceptions import QTMLParseError
from .generator import generate
from .parser import parse
from .validator import check_circular_dependencies, validate

# ---------------------------------------------------------------------------
# Keyword documentation for hover & completion
# ---------------------------------------------------------------------------

QTML_KEYWORDS: dict[str, str] = {
    "contract": (
        "Defines a test contract — a named collection of intents, personas, "
        "and context for a target application."
    ),
    "discover": "Directs an AI agent to crawl an application and auto-generate test contracts.",
    "import": 'Imports external QTML modules or vocabularies (e.g. `import "web.vocab" as web`).',
    "context": "Defines the execution context for a contract: domain, auth, risk level, patterns, etc.",
    "persona": "Declares a test persona with credentials, role, and state for authentication scenarios.",
    "fixture": "Defines test data fixtures (inline JSON, file, or URL source).",
    "intent": "A single test intent with given/when/then steps, constraints, and variations.",
    "given": "Precondition — the initial state before the test action.",
    "when": "Action — the steps to execute during the test.",
    "then": "Assertion — the expected outcome after the action.",
    "type": "The intent type: e2e, api, unit, visual, performance, security, accessibility, functional.",
    "requires": "Declares that this intent depends on another intent completing first.",
    "independent": "When true, this intent can run in parallel with others (no ordering dependency).",
    "constraints": "Hard or soft constraints on execution (e.g. latency, no console errors).",
    "variations": "Alternative scenarios for the same intent (different inputs, expected outcomes).",
    "healing": "Self-healing configuration: strategy chain, retry limits, confidence threshold.",
    "triggers": "CI/CD trigger definitions: on_deploy, on_pr, on_schedule, on_codegen.",
    "security": "Security configuration: trust level, allowed/denied agents, evidence retention.",
    "describe": "Human-readable description of what the intent tests.",
    "tags": "Labels for filtering and organizing contracts or intents.",
    "domain": "The application domain (e.g. e-commerce, fintech, healthcare).",
    "auth": "Authentication type: oauth2, basic, api-key, email_password, sso, none.",
    "risk": "Risk level: critical, high, medium, low.",
    "environment": "Target environment (e.g. production, staging, development).",
    "framework_hint": "Hint for code generation (e.g. playwright, cypress, selenium).",
    "patterns": "Code generation patterns: naming convention, selectors, assertions style.",
    "strategy": "Healing strategy chain: semantic_retry -> locator_repair -> ai_suggestion -> visual_match.",
    "max_attempts": "Maximum number of healing retry attempts (default: 3).",
    "confidence_threshold": "Minimum confidence score (0.0–1.0) for accepting a healed locator.",
    "depth": "Discovery depth: full, shallow, or targeted.",
    "attributes": "Persona attributes: email, password, role, locale, permissions.",
    "state": "Persona state: arbitrary key-value pairs for session/context setup.",
}

# Intent type values for completion after "type:"
_INTENT_TYPES = ["e2e", "api", "unit", "visual", "performance", "security", "accessibility", "functional"]

# Completion items by context depth
_TOP_LEVEL_KEYWORDS = ["contract", "discover", "import"]
_CONTRACT_KEYWORDS = ["context", "persona", "fixture", "intent", "triggers", "security", "tags"]
_INTENT_KEYWORDS = [
    "describe",
    "type",
    "given",
    "when",
    "then",
    "requires",
    "independent",
    "constraints",
    "variations",
    "healing",
    "tags",
]

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

server = LanguageServer("qtml-lsp", __version__)


def _get_brace_depth(lines: list[str], up_to_line: int) -> int:
    """Count net brace depth from start of document up to (not including) the given line.

    Strips comments and quoted strings to avoid false counts.
    """
    depth = 0
    for i in range(min(up_to_line, len(lines))):
        line = lines[i]
        # Strip line comments
        line = re.sub(r"#.*$", "", line)
        # Strip quoted strings (simple — handles most cases)
        line = re.sub(r'"[^"]*"', "", line)
        depth += line.count("{") - line.count("}")
    return max(depth, 0)


def _publish_diagnostics(ls: LanguageServer, uri: str, source: str) -> None:
    """Parse, validate, and publish diagnostics for a document."""
    diagnostics: list[lsp.Diagnostic] = []

    try:
        doc = parse(source)
    except QTMLParseError as exc:
        line = (exc.line or 1) - 1  # LSP is 0-indexed
        col = (exc.col or 1) - 1
        diagnostics.append(
            lsp.Diagnostic(
                range=lsp.Range(
                    start=lsp.Position(line=line, character=col),
                    end=lsp.Position(line=line, character=col + 1),
                ),
                message=str(exc),
                severity=lsp.DiagnosticSeverity.Error,
                source="qtml",
            )
        )
        ls.text_document_publish_diagnostics(lsp.PublishDiagnosticsParams(uri=uri, diagnostics=diagnostics))
        return

    # Validation errors
    errors = validate(doc)
    for contract in doc.contracts:
        errors.extend(check_circular_dependencies(contract))

    for err in errors:
        diagnostics.append(
            lsp.Diagnostic(
                range=lsp.Range(
                    start=lsp.Position(line=0, character=0),
                    end=lsp.Position(line=0, character=1),
                ),
                message=err,
                severity=lsp.DiagnosticSeverity.Warning,
                source="qtml",
            )
        )

    ls.text_document_publish_diagnostics(lsp.PublishDiagnosticsParams(uri=uri, diagnostics=diagnostics))


# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------


@server.feature(lsp.TEXT_DOCUMENT_DID_OPEN)
def did_open(ls: LanguageServer, params: lsp.DidOpenTextDocumentParams) -> None:
    _publish_diagnostics(ls, params.text_document.uri, params.text_document.text)


@server.feature(lsp.TEXT_DOCUMENT_DID_CHANGE)
def did_change(ls: LanguageServer, params: lsp.DidChangeTextDocumentParams) -> None:
    doc = ls.workspace.get_text_document(params.text_document.uri)
    _publish_diagnostics(ls, params.text_document.uri, doc.source)


@server.feature(lsp.TEXT_DOCUMENT_DID_SAVE)
def did_save(ls: LanguageServer, params: lsp.DidSaveTextDocumentParams) -> None:
    doc = ls.workspace.get_text_document(params.text_document.uri)
    _publish_diagnostics(ls, params.text_document.uri, doc.source)


# ---------------------------------------------------------------------------
# Completion
# ---------------------------------------------------------------------------


def _compute_completions(source: str, line_num: int, col: int) -> lsp.CompletionList:
    """Compute completions for a given source and cursor position (testable)."""
    lines = source.split("\n")

    # Get the current line text up to cursor
    current_line = lines[line_num] if line_num < len(lines) else ""
    text_before = current_line[:col].strip()

    # Check if we're completing after "type:"
    if re.match(r".*type\s*:\s*\w*$", text_before):
        return lsp.CompletionList(
            is_incomplete=False,
            items=[
                lsp.CompletionItem(
                    label=t,
                    kind=lsp.CompletionItemKind.EnumMember,
                    documentation=f"Intent type: {t}",
                )
                for t in _INTENT_TYPES
            ],
        )

    depth = _get_brace_depth(lines, line_num)

    if depth == 0:
        keywords = _TOP_LEVEL_KEYWORDS
    elif depth == 1:
        keywords = _CONTRACT_KEYWORDS
    else:
        keywords = _INTENT_KEYWORDS

    items = []
    for kw in keywords:
        doc_text = QTML_KEYWORDS.get(kw, "")
        items.append(
            lsp.CompletionItem(
                label=kw,
                kind=lsp.CompletionItemKind.Keyword,
                documentation=doc_text,
            )
        )

    return lsp.CompletionList(is_incomplete=False, items=items)


@server.feature(lsp.TEXT_DOCUMENT_COMPLETION)
def completion(ls: LanguageServer, params: lsp.CompletionParams) -> lsp.CompletionList:
    doc = ls.workspace.get_text_document(params.text_document.uri)
    return _compute_completions(doc.source, params.position.line, params.position.character)


# ---------------------------------------------------------------------------
# Hover
# ---------------------------------------------------------------------------


def _compute_hover(source: str, line_num: int, col: int) -> lsp.Hover | None:
    """Compute hover info for a given source and cursor position (testable)."""
    lines = source.split("\n")

    if line_num >= len(lines):
        return None

    line = lines[line_num]

    # Extract word under cursor
    word_start = col
    while word_start > 0 and (line[word_start - 1].isalnum() or line[word_start - 1] == "_"):
        word_start -= 1
    word_end = col
    while word_end < len(line) and (line[word_end].isalnum() or line[word_end] == "_"):
        word_end += 1

    word = line[word_start:word_end]

    if word in QTML_KEYWORDS:
        return lsp.Hover(
            contents=lsp.MarkupContent(
                kind=lsp.MarkupKind.Markdown,
                value=f"**{word}**\n\n{QTML_KEYWORDS[word]}",
            ),
            range=lsp.Range(
                start=lsp.Position(line=line_num, character=word_start),
                end=lsp.Position(line=line_num, character=word_end),
            ),
        )

    return None


@server.feature(lsp.TEXT_DOCUMENT_HOVER)
def hover(ls: LanguageServer, params: lsp.HoverParams) -> lsp.Hover | None:
    doc = ls.workspace.get_text_document(params.text_document.uri)
    return _compute_hover(doc.source, params.position.line, params.position.character)


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------


def _compute_formatting(source: str) -> list[lsp.TextEdit] | None:
    """Compute formatting edits for a given source (testable)."""
    try:
        parsed = parse(source)
    except QTMLParseError:
        return None

    formatted = generate(parsed)

    # Replace entire document
    lines = source.split("\n")
    last_line = len(lines) - 1
    last_col = len(lines[last_line]) if lines else 0

    return [
        lsp.TextEdit(
            range=lsp.Range(
                start=lsp.Position(line=0, character=0),
                end=lsp.Position(line=last_line, character=last_col),
            ),
            new_text=formatted,
        )
    ]


@server.feature(lsp.TEXT_DOCUMENT_FORMATTING)
def formatting(ls: LanguageServer, params: lsp.DocumentFormattingParams) -> list[lsp.TextEdit] | None:
    doc = ls.workspace.get_text_document(params.text_document.uri)
    return _compute_formatting(doc.source)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    """Start the QTML language server (stdio transport)."""
    server.start_io()


if __name__ == "__main__":
    main()
