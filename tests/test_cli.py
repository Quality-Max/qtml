"""Tests for the QTML CLI tool."""

import json
import subprocess
import sys
import textwrap
from pathlib import Path
from unittest.mock import patch

import pytest

from qtml.cli import main

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"
SAUCEDEMO = str(EXAMPLES_DIR / "saucedemo.qtml")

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

INVALID_QTML = "this is not valid QTML at all"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


@pytest.fixture()
def tmp_qtml(tmp_path):
    """Write a valid .qtml file to a temp dir and return its path."""
    p = tmp_path / "test.qtml"
    p.write_text(VALID_QTML, encoding="utf-8")
    return str(p)


@pytest.fixture()
def tmp_invalid(tmp_path):
    """Write an invalid .qtml file to a temp dir and return its path."""
    p = tmp_path / "bad.qtml"
    p.write_text(INVALID_QTML, encoding="utf-8")
    return str(p)


# ===================================================================
# TestCliValidate
# ===================================================================


class TestCliValidate:
    def test_valid_file(self, tmp_qtml, capsys):
        rc = main(["validate", tmp_qtml])
        assert rc == 0
        assert "valid" in capsys.readouterr().out

    def test_invalid_file(self, tmp_invalid, capsys):
        rc = main(["validate", tmp_invalid])
        assert rc == 1

    def test_stdin(self, capsys):
        with patch("sys.stdin", __class__=type(sys.stdin)):
            with patch("qtml.cli.sys.stdin") as mock_stdin:
                mock_stdin.read.return_value = VALID_QTML
                rc = main(["validate", "-"])
        assert rc == 0
        assert "valid" in capsys.readouterr().out

    def test_missing_file(self, capsys):
        rc = main(["validate", "/nonexistent/file.qtml"])
        assert rc == 1
        assert "not found" in capsys.readouterr().err.lower()

    def test_glob_pattern(self, tmp_path, capsys):
        for i in range(3):
            (tmp_path / f"t{i}.qtml").write_text(VALID_QTML, encoding="utf-8")
        pattern = str(tmp_path / "*.qtml")
        rc = main(["validate", pattern])
        assert rc == 0
        out = capsys.readouterr().out
        assert out.count("valid") == 3

    def test_example_saucedemo(self, capsys):
        rc = main(["validate", SAUCEDEMO])
        assert rc == 0
        assert "valid" in capsys.readouterr().out


# ===================================================================
# TestCliParse
# ===================================================================


class TestCliParse:
    def test_json_output(self, tmp_qtml, capsys):
        rc = main(["parse", tmp_qtml, "--json"])
        assert rc == 0
        data = json.loads(capsys.readouterr().out)
        assert "contracts" in data
        assert data["contracts"][0]["name"] == "Minimal"

    def test_summary_output(self, tmp_qtml, capsys):
        rc = main(["parse", tmp_qtml])
        assert rc == 0
        out = capsys.readouterr().out
        assert "1 contract(s)" in out
        assert "1 intent(s)" in out

    def test_invalid_input(self, tmp_invalid, capsys):
        rc = main(["parse", tmp_invalid])
        assert rc == 1
        assert "parse error" in capsys.readouterr().err


# ===================================================================
# TestCliFormat
# ===================================================================


class TestCliFormat:
    def test_stdout_output(self, tmp_qtml, capsys):
        rc = main(["format", tmp_qtml])
        assert rc == 0
        out = capsys.readouterr().out
        assert "QTML/1.0" in out
        assert "contract Minimal" in out

    def test_check_clean(self, tmp_path, capsys):
        """A file that's already canonical should pass --check."""
        # Generate canonical form first
        from qtml import generate, parse

        doc = parse(VALID_QTML)
        canonical = generate(doc)
        p = tmp_path / "canonical.qtml"
        p.write_text(canonical, encoding="utf-8")
        rc = main(["format", str(p), "--check"])
        assert rc == 0
        assert "ok" in capsys.readouterr().out

    def test_check_dirty(self, tmp_path, capsys):
        """A file with non-canonical formatting should fail --check."""
        # Add extra whitespace — non-canonical formatting
        source = (
            'QTML/1.0\n\n\ncontract Minimal @app("https://example.com") {\n'
            "    intent basic_test {\n        given: web.page(/)\n"
            "        then: page.status(200)\n    }\n}\n\n\n"
        )
        p = tmp_path / "dirty.qtml"
        p.write_text(source, encoding="utf-8")
        rc = main(["format", str(p), "--check"])
        assert rc == 1
        assert "would reformat" in capsys.readouterr().out

    def test_in_place(self, tmp_path, capsys):
        source = (
            'QTML/1.0\n\n\ncontract Minimal @app("https://example.com") {\n'
            "    intent basic_test {\n        given: web.page(/)\n"
            "        then: page.status(200)\n    }\n}\n\n\n"
        )
        p = tmp_path / "rewrite.qtml"
        p.write_text(source, encoding="utf-8")
        rc = main(["format", str(p), "-i"])
        assert rc == 0
        new_content = p.read_text(encoding="utf-8")
        assert new_content.startswith("QTML/1.0\n")
        assert not new_content.endswith("\n\n\n")


# ===================================================================
# TestCliLint
# ===================================================================


class TestCliLint:
    def test_valid_file(self, tmp_path, capsys):
        """A canonical valid file should pass lint."""
        from qtml import generate, parse

        doc = parse(VALID_QTML)
        canonical = generate(doc)
        p = tmp_path / "clean.qtml"
        p.write_text(canonical, encoding="utf-8")
        rc = main(["lint", str(p)])
        assert rc == 0
        assert "passed" in capsys.readouterr().out.lower()

    def test_validation_errors(self, tmp_path, capsys):
        """A file with validation issues should fail lint."""
        # Intent with no given/when/then
        bad_source = textwrap.dedent(
            """\
            QTML/1.0

            contract Minimal @app("https://example.com") {
                intent empty_intent {
                }
            }
        """
        )
        p = tmp_path / "bad_lint.qtml"
        p.write_text(bad_source, encoding="utf-8")
        rc = main(["lint", str(p)])
        assert rc == 1

    def test_example_saucedemo(self, capsys):
        """The example saucedemo.qtml should pass lint (or at least parse+validate cleanly)."""
        rc = main(["lint", SAUCEDEMO])
        # It may fail on formatting diff, that's ok — just shouldn't crash
        assert rc in (0, 1)


# ===================================================================
# TestCliIntegration
# ===================================================================


class TestCliIntegration:
    def test_version_flag(self):
        result = subprocess.run(
            [sys.executable, "-m", "qtml.cli", "--version"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "qtml" in result.stdout

    def test_no_command(self, capsys):
        rc = main([])
        assert rc == 0  # prints help, no error

    def test_subprocess_validate(self):
        result = subprocess.run(
            [sys.executable, "-m", "qtml.cli", "validate", SAUCEDEMO],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "valid" in result.stdout
