"""QTML command-line interface."""

from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

from . import __version__
from .exceptions import QTMLParseError
from .generator import generate
from .parser import parse
from .validator import check_circular_dependencies, validate


def _resolve_inputs(paths: list[str]) -> list[str]:
    """Expand globs and deduplicate input paths. '-' means stdin."""
    result: list[str] = []
    seen: set[str] = set()
    for p in paths:
        if p == "-":
            if "-" not in seen:
                result.append("-")
                seen.add("-")
            continue
        expanded = sorted(glob.glob(p, recursive=True))
        if not expanded:
            # Not a glob — pass through so we get a proper "file not found" later
            if p not in seen:
                result.append(p)
                seen.add(p)
        else:
            for ep in expanded:
                if ep not in seen:
                    result.append(ep)
                    seen.add(ep)
    return result


def _read_source(path: str) -> tuple[str, str]:
    """Return (label, source_text) for a given path. '-' reads stdin."""
    if path == "-":
        return ("<stdin>", sys.stdin.read())
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"File not found: {path}")
    return (str(p), p.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------


def _cmd_validate(args: argparse.Namespace) -> int:
    """Parse + validate each file. Exit 0 if all valid, 1 if any errors."""
    inputs = _resolve_inputs(args.files)
    if not inputs:
        print("Error: no input files", file=sys.stderr)
        return 1

    had_errors = False
    for path in inputs:
        try:
            label, source = _read_source(path)
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            had_errors = True
            continue

        try:
            doc = parse(source)
        except QTMLParseError as exc:
            print(f"{label}: parse error: {exc}", file=sys.stderr)
            had_errors = True
            continue

        errors = validate(doc)
        if errors:
            for err in errors:
                print(f"{label}: {err}", file=sys.stderr)
            had_errors = True
        else:
            print(f"{label}: valid")

    return 1 if had_errors else 0


def _cmd_parse(args: argparse.Namespace) -> int:
    """Parse files and output JSON AST."""
    inputs = _resolve_inputs(args.files)
    if not inputs:
        print("Error: no input files", file=sys.stderr)
        return 1

    had_errors = False
    for path in inputs:
        try:
            label, source = _read_source(path)
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            had_errors = True
            continue

        try:
            doc = parse(source)
        except QTMLParseError as exc:
            print(f"{label}: parse error: {exc}", file=sys.stderr)
            had_errors = True
            continue

        if args.json:
            print(json.dumps(doc.model_dump(exclude_none=True), indent=2))
        else:
            # Human-readable summary
            nc = len(doc.contracts)
            nd = len(doc.discovers) if doc.discovers else 0
            ni = sum(len(c.intents) for c in doc.contracts)
            print(f"{label}: {nc} contract(s), {nd} discover(s), {ni} intent(s)")

    return 1 if had_errors else 0


def _cmd_format(args: argparse.Namespace) -> int:
    """Parse → generate round-trip. --check exits 1 if output differs. -i rewrites."""
    inputs = _resolve_inputs(args.files)
    if not inputs:
        print("Error: no input files", file=sys.stderr)
        return 1

    would_change = False
    had_errors = False
    for path in inputs:
        try:
            label, source = _read_source(path)
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            had_errors = True
            continue

        try:
            doc = parse(source)
        except QTMLParseError as exc:
            print(f"{label}: parse error: {exc}", file=sys.stderr)
            had_errors = True
            continue

        formatted = generate(doc)

        if args.check:
            if source.rstrip("\n") != formatted.rstrip("\n"):
                print(f"{label}: would reformat")
                would_change = True
            else:
                print(f"{label}: ok")
        elif args.in_place:
            if path == "-":
                print("Error: cannot use --in-place with stdin", file=sys.stderr)
                had_errors = True
                continue
            Path(path).write_text(formatted, encoding="utf-8")
            print(f"{label}: reformatted")
        else:
            sys.stdout.write(formatted)

    if had_errors:
        return 1
    if args.check and would_change:
        return 1
    return 0


def _cmd_lint(args: argparse.Namespace) -> int:
    """Validate + circular deps + style checks."""
    inputs = _resolve_inputs(args.files)
    if not inputs:
        print("Error: no input files", file=sys.stderr)
        return 1

    issues: list[str] = []
    had_errors = False
    for path in inputs:
        try:
            label, source = _read_source(path)
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            had_errors = True
            continue

        try:
            doc = parse(source)
        except QTMLParseError as exc:
            issues.append(f"{label}: parse error: {exc}")
            continue

        # Validation errors
        for err in validate(doc):
            issues.append(f"{label}: {err}")

        # Circular dependency check
        for contract in doc.contracts:
            for err in check_circular_dependencies(contract):
                issues.append(f"{label}: {err}")

        # Style: check round-trip formatting
        formatted = generate(doc)
        if source.rstrip("\n") != formatted.rstrip("\n"):
            issues.append(f"{label}: formatting differs from canonical style (run `qtml format -i`)")

    if had_errors:
        return 1

    if issues:
        for issue in issues:
            print(issue, file=sys.stderr)
        return 1

    print("All files passed lint checks.")
    return 0


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="qtml", description="QTML command-line tool")
    parser.add_argument("--version", action="version", version=f"qtml {__version__}")

    sub = parser.add_subparsers(dest="command")

    # validate
    p_validate = sub.add_parser("validate", help="Validate QTML files")
    p_validate.add_argument("files", nargs="+", help="QTML files (use - for stdin)")

    # parse
    p_parse = sub.add_parser("parse", help="Parse QTML files and show AST")
    p_parse.add_argument("files", nargs="+", help="QTML files (use - for stdin)")
    p_parse.add_argument("--json", action="store_true", help="Output JSON AST")

    # format
    p_format = sub.add_parser("format", help="Format QTML files")
    p_format.add_argument("files", nargs="+", help="QTML files (use - for stdin)")
    p_format.add_argument("--check", action="store_true", help="Check formatting without writing")
    p_format.add_argument("-i", "--in-place", action="store_true", help="Rewrite files in place")

    # lint
    p_lint = sub.add_parser("lint", help="Lint QTML files")
    p_lint.add_argument("files", nargs="+", help="QTML files (use - for stdin)")

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 0

    dispatch = {
        "validate": _cmd_validate,
        "parse": _cmd_parse,
        "format": _cmd_format,
        "lint": _cmd_lint,
    }
    return dispatch[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
