"""Tests for the QTML language server."""

import textwrap

import pytest

# Skip all tests if pygls is not installed
pygls = pytest.importorskip("pygls")
lsp_types = pytest.importorskip("lsprotocol.types")

from qtml.lsp_server import (  # noqa: E402, I001
    QTML_KEYWORDS,
    _compute_completions,
    _compute_formatting,
    _compute_hover,
    _get_brace_depth,
    _publish_diagnostics,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

VALID_QTML = textwrap.dedent(
    """\
    QTML/1.0

    contract Minimal @app("https://example.com") {
        intent basic_test {
            given: web.page(/)
            then: page.status(200)
        }
    }
"""
)

PARSE_ERROR_QTML = "this is not valid QTML"

VALIDATION_ERROR_QTML = textwrap.dedent(
    """\
    QTML/1.0

    contract Minimal @app("https://example.com") {
        intent EmptyIntent {
        }
    }
"""
)


class FakeLS:
    """Minimal stand-in for the LanguageServer, captures published diagnostics."""

    def __init__(self):
        self.published: list = []

    def text_document_publish_diagnostics(self, params):
        self.published.append(params)


# ===================================================================
# TestDiagnostics
# ===================================================================


class TestDiagnostics:
    def test_parse_error_produces_diagnostic(self):
        ls = FakeLS()
        _publish_diagnostics(ls, "file:///test.qtml", PARSE_ERROR_QTML)
        assert len(ls.published) == 1
        diags = ls.published[0].diagnostics
        assert len(diags) >= 1
        assert diags[0].severity == lsp_types.DiagnosticSeverity.Error
        assert "parse" in diags[0].message.lower() or "version" in diags[0].message.lower()

    def test_parse_error_has_location(self):
        ls = FakeLS()
        _publish_diagnostics(ls, "file:///test.qtml", PARSE_ERROR_QTML)
        diag = ls.published[0].diagnostics[0]
        assert diag.range.start.line >= 0

    def test_validation_error_produces_warning(self):
        ls = FakeLS()
        _publish_diagnostics(ls, "file:///test.qtml", VALIDATION_ERROR_QTML)
        assert len(ls.published) == 1
        diags = ls.published[0].diagnostics
        # Should have warnings for snake_case and missing given/when/then
        assert len(diags) >= 1
        assert any(d.severity == lsp_types.DiagnosticSeverity.Warning for d in diags)

    def test_valid_document_no_diagnostics(self):
        ls = FakeLS()
        _publish_diagnostics(ls, "file:///test.qtml", VALID_QTML)
        assert len(ls.published) == 1
        assert len(ls.published[0].diagnostics) == 0


# ===================================================================
# TestCompletionContext
# ===================================================================


class TestCompletionContext:
    def test_top_level_completion(self):
        result = _compute_completions("QTML/1.0\n\n", line_num=1, col=0)
        labels = [item.label for item in result.items]
        assert "contract" in labels
        assert "discover" in labels
        assert "import" in labels
        # Should NOT have intent-level keywords at top level
        assert "given" not in labels

    def test_inside_contract_completion(self):
        source = 'QTML/1.0\n\ncontract Foo @app("x") {\n    \n}'
        result = _compute_completions(source, line_num=3, col=4)
        labels = [item.label for item in result.items]
        assert "intent" in labels
        assert "context" in labels
        assert "persona" in labels

    def test_inside_intent_completion(self):
        source = 'QTML/1.0\n\ncontract Foo @app("x") {\n    intent bar {\n        \n    }\n}'
        result = _compute_completions(source, line_num=4, col=8)
        labels = [item.label for item in result.items]
        assert "given" in labels
        assert "when" in labels
        assert "then" in labels
        assert "type" in labels

    def test_after_type_colon(self):
        source = 'QTML/1.0\n\ncontract Foo @app("x") {\n    intent bar {\n        type: \n    }\n}'
        result = _compute_completions(source, line_num=4, col=14)
        labels = [item.label for item in result.items]
        assert "e2e" in labels
        assert "api" in labels
        assert "performance" in labels


# ===================================================================
# TestCompletionItems
# ===================================================================


class TestCompletionItems:
    def test_all_keywords_have_docs(self):
        """Every keyword in the dictionary should have a non-empty description."""
        for kw, doc in QTML_KEYWORDS.items():
            assert doc, f"Keyword '{kw}' has empty documentation"


# ===================================================================
# TestHover
# ===================================================================


class TestHover:
    def test_known_keyword(self):
        source = 'QTML/1.0\n\ncontract Foo @app("x") {\n}'
        result = _compute_hover(source, line_num=2, col=2)  # cursor on "contract"
        assert result is not None
        assert "contract" in result.contents.value.lower()

    def test_intent_keyword(self):
        source = 'QTML/1.0\n\ncontract Foo @app("x") {\n    intent bar {\n        given: x\n    }\n}'
        result = _compute_hover(source, line_num=3, col=6)  # cursor on "intent"
        assert result is not None
        assert "intent" in result.contents.value.lower()

    def test_unknown_word(self):
        source = 'QTML/1.0\n\ncontract Foo @app("x") {\n    intent bar {\n        given: something\n    }\n}'
        result = _compute_hover(source, line_num=4, col=16)  # cursor on "something"
        assert result is None


# ===================================================================
# TestFormatting
# ===================================================================


class TestFormatting:
    def test_valid_doc_produces_edits(self):
        edits = _compute_formatting(VALID_QTML)
        assert edits is not None
        assert len(edits) == 1
        assert "QTML/1.0" in edits[0].new_text
        assert "contract Minimal" in edits[0].new_text

    def test_invalid_doc_returns_none(self):
        edits = _compute_formatting(PARSE_ERROR_QTML)
        assert edits is None


# ===================================================================
# TestBraceDepth
# ===================================================================


class TestBraceDepth:
    def test_top_level(self):
        lines = ["QTML/1.0", "", ""]
        assert _get_brace_depth(lines, 2) == 0

    def test_inside_contract(self):
        lines = ["QTML/1.0", "", 'contract Foo @app("x") {', "    "]
        assert _get_brace_depth(lines, 3) == 1

    def test_inside_intent(self):
        lines = ["QTML/1.0", "", 'contract Foo @app("x") {', "    intent bar {", "        "]
        assert _get_brace_depth(lines, 4) == 2

    def test_comments_ignored(self):
        lines = ["QTML/1.0", "", '# contract Foo @app("x") {', ""]
        assert _get_brace_depth(lines, 3) == 0

    def test_strings_ignored(self):
        lines = ["QTML/1.0", "", 'contract Foo @app("https://x.com/{path}") {', "    "]
        # The { inside the URL string should be ignored
        assert _get_brace_depth(lines, 3) == 1
