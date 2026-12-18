"""Versioned QTML interchange and semantic identity (never an authorization token).

The reference text parser and AST remain QTML/1.0. The AST is the common
representation; JSON is an explicit lossless transport when its text generator
cannot represent a model without changing it.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any, get_args

SCHEMA = "qtml-interchange/1"
PROFILE = "qtml/1.0"
DIGEST_VERSION = "qtml-semantic/1"
FEATURES = {"context", "contracts", "constraints", "variations", "metadata", "assertions"}


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def semantic_digest(value: Any) -> str:
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")
    return f"{DIGEST_VERSION}:sha256:{hashlib.sha256(canonical(value).encode()).hexdigest()}"


def _transport(transport):
    transport = transport or {}
    result = {}
    if transport.get("required_features"):
        result["required_features"] = sorted(set(transport["required_features"]))
    if transport.get("extensions"):
        result["extensions"] = transport["extensions"]
    return result


def identities(doc, transport=None) -> dict:
    transport = _transport(transport)
    return {
        "semantic_digest": semantic_digest(
            {"document": doc.model_dump(mode="json"), **transport} if transport else doc
        ),
        "digest_version": DIGEST_VERSION,
        "legacy_contract_hashes": [c.contract_hash for c in doc.contracts],
        "legacy_intent_hashes": [[i.content_hash for i in c.intents] for c in doc.contracts],
    }


def matches_identity(doc, digest: str, transport=None) -> bool:
    """Read compatibility for existing sha256 hashes; caller must authorize access."""
    ids = identities(doc, transport)
    return (
        digest == ids["semantic_digest"]
        or digest in ids["legacy_contract_hashes"]
        or any(digest in hashes for hashes in ids["legacy_intent_hashes"])
    )


def _reject_unknown(value, model, path="document"):
    """Pydantic's default extra=ignore must never silently discard interchange data."""
    from pydantic import BaseModel

    if not isinstance(value, dict):
        return
    unknown = value.keys() - model.model_fields.keys()
    if unknown and model.model_config.get("extra") != "allow":
        raise ValueError(f"Unsupported field at {path}; put optional data in extensions or use a supported schema")
    for key, field in model.model_fields.items():
        raw = value.get(key)
        if raw is None:
            continue
        pending = [field.annotation]
        while pending:
            annotation = pending.pop()
            if isinstance(annotation, type) and issubclass(annotation, BaseModel):
                for index, item in enumerate(raw if isinstance(raw, list) else [raw]):
                    _reject_unknown(item, annotation, f"{path}.{key}[{index}]")
            else:
                pending.extend(get_args(annotation))


def _check_text(source: str):
    """Reject constructs the reference parser otherwise silently ignores.

    This is a guard for its line-oriented grammar, not a second QTML parser.
    Arbitrary extensions are supported only in Context scalars, annotations,
    or the explicit JSON extensions object.
    """
    fields = {
        "intent": {"describe", "type", "given", "when", "then", "requires", "independent", "tags"},
        "variation": {"given", "when", "then"},
        "patterns": {"source", "naming", "page_objects", "selectors", "assertions", "utilities"},
        "network": {"type", "agent", "proxy", "tunnel", "tls"},
        "codegen": {"platform", "prompt_hash", "framework", "generated_at"},
        "security": {
            "trust_level",
            "allowed_agents",
            "denied_agents",
            "network",
            "evidence_retention",
            "evidence_encryption",
        },
        "healing": {"strategy", "max_attempts", "confidence_threshold", "on_heal", "on_heal_failure", "report_heals"},
        "persona": {"auth", "extends"},
        "fixture": {"format", "source", "data"},
        "discover": {"depth", "analyze", "default_risk", "output", "output_path"},
    }
    children = {
        "document": {"contract", "discover"},
        "contract": {"context", "triggers", "security", "persona", "fixture", "intent"},
        "context": {"patterns", "network", "codegen", "agents"},
        "persona": {"attributes", "state"},
        "intent": {"constraints", "variations", "healing"},
        "fixture": set(),
        "discover": {"patterns", "risk_overrides"},
    }
    # The text grammar is deliberately line-oriented. Strip comments using the
    # parser itself so validation and parsing agree on the accepted source.
    from qtml.parser import QTMLParser, _delimiter_delta

    reader = QTMLParser()
    reader._lines = source.splitlines()
    cleaned = []
    for index in range(len(reader._lines)):
        reader._pos = index
        cleaned.append(reader._current_line() or "")
    if reader._in_block_comment:
        raise ValueError("Unclosed QTML block comment")
    stack = ["document"]
    seen = [set()]
    closers = [None]
    data_depth = []
    version_seen = False
    continuation = False
    for number, raw in enumerate(cleaned, 1):
        line = raw.strip()
        if not line:
            continue
        scope = stack[-1]
        if scope == "data":
            # Inline fixture rows: the parser converts and validates them as JSON.
            data_depth[-1] += _delimiter_delta(line, "[{", "]}")
            if data_depth[-1] < 0:
                stack.pop()
                seen.pop()
                closers.pop()
                data_depth.pop()
                if line.rstrip(",") != "]":
                    raise ValueError(f"Mismatched delimiter at line {number}")
            continue
        is_continuation = scope in {"intent", "variation"} and line.startswith(("THEN ", "AND ", "OR "))
        if is_continuation:
            if not continuation:
                raise ValueError(f"Orphan expression continuation at line {number}")
            continue
        continuation = False
        if line in {"}", "]", "},", "],"}:
            if len(stack) == 1:
                raise ValueError(f"Unexpected closing delimiter at line {number}")
            if line.rstrip(",") != closers[-1]:
                raise ValueError(f"Mismatched delimiter at line {number}")
            stack.pop()
            seen.pop()
            closers.pop()
            continue
        if scope == "document" and line.startswith("QTML/"):
            if version_seen or not re.fullmatch(r"QTML/\d+\.\d+", line):
                raise ValueError(f"Invalid or duplicate QTML version at line {number}")
            version_seen = True
            continue
        if scope == "document" and line.startswith("import "):
            if not re.fullmatch(r'import\s+"[^"\n]+"\s+as\s+\w+', line):
                raise ValueError(f"Malformed import at line {number}")
            continue
        if line.startswith("@") and scope in {"document", "contract"}:
            if not re.fullmatch(r"@\w[\w.]*\(.+\)", line):
                raise ValueError(f"Malformed annotation at line {number}")
            continue
        if scope == "constraints":
            if _delimiter_delta(line, "{", "}") or _delimiter_delta(line, "[", "]"):
                raise ValueError(f"Unbalanced expression at line {number}")
            continue
        if scope == "variations" and re.fullmatch(r"\w+(?:\(.*?\))?\s*->\s*.+,?", line):
            if _delimiter_delta(line, "(", ")"):
                raise ValueError(f"Unbalanced variation argument at line {number}")
            continue
        block = re.match(r"^(\w+)(?:\s+.*)?[\{\[]$", line)
        if block:
            kind = block.group(1)
            patterns = {
                "contract": (
                    r'contract\s+\w+\s+@app\("[^"\n]+"\)' r'(?:\s+@version\("[^"\n]+"\))?(?:\s+@tags\(\[.*\]\))?\s*\{'
                ),
                "discover": r'discover\s+@app\("[^"\n]+"\)\s*\{',
                "intent": r"intent\s+\w+\s*\{",
                "persona": r"persona\s+\w+\s*\{",
                "fixture": r"fixture\s+\w+\s*\{",
            }
            pattern = patterns.get(kind, rf"{kind}\s*" + (r"\[" if kind == "variations" else r"\{"))
            if not re.fullmatch(pattern, line):
                raise ValueError(f"Malformed block header at line {number}")
            if scope == "variations":
                kind = "variation"
            elif kind not in children.get(scope, set()):
                raise ValueError(
                    f"Unsupported required block at line {number}; use the JSON extensions object for optional data"
                )
            if kind not in {"contract", "intent", "persona", "fixture", "variation", "discover"} and kind in seen[-1]:
                raise ValueError(f"Duplicate block at line {number}")
            seen[-1].add(kind)
            stack.append(kind)
            seen.append(set())
            closers.append("]" if line.endswith("[") else "}")
            continue
        kv = re.match(r"^(\w[\w.]*)\s*:\s*(.+)$", line)
        if kv and scope == "fixture" and kv.group(1) == "data":
            if kv.group(2).strip() != "[":
                raise ValueError(f"Inline fixture data must open with a bare '[' at line {number}")
            if "data" in seen[-1]:
                raise ValueError(f"Duplicate field at line {number}")
            seen[-1].add("data")
            stack.append("data")
            seen.append(set())
            closers.append("]")
            data_depth.append(0)
            continue
        if kv:
            key, val = kv.groups()
            if scope in {"intent", "variation"} and key in {"given", "when", "then"}:
                if _delimiter_delta(val, "([{", ")]}") != 0:
                    raise ValueError(
                        f"Unbalanced expression at line {number}; text expressions continue only with THEN/AND/OR "
                        "lines, use JSON transport for multi-line literals"
                    )
            if val.startswith('"') and not re.fullmatch(r'"(?:\\.|[^"\\])*"', val):
                raise ValueError(f"Malformed quoted value at line {number}")
            if scope == "discover" and key == "depth" and "(" in val:
                raise ValueError(f"Targeted discovery arguments are unsupported at line {number}; use JSON extensions")
            continuation = scope in {"intent", "variation"} and key in {"given", "when", "then"}
            if scope not in {"context", "attributes", "state", "agents", "risk_overrides"} and key not in fields.get(
                scope, set()
            ):
                raise ValueError(
                    f"Unsupported required field at line {number}; use a supported profile or optional extensions"
                )
            if key in seen[-1]:
                raise ValueError(f"Duplicate field at line {number}")
            seen[-1].add(key)
            if scope == "intent" and key == "type":
                from qtml.models import IntentType

                if val not in {t.value for t in IntentType}:
                    raise ValueError(f"Unsupported intent type at line {number}")
            if scope == "network" and key == "type":
                from qtml.models import NetworkType

                if val.strip('"') not in {t.value for t in NetworkType}:
                    raise ValueError(f"Unsupported network type at line {number}")
            if (scope, key) in {
                ("intent", "independent"),
                ("patterns", "page_objects"),
                ("healing", "report_heals"),
            } and val.lower() not in {
                "true",
                "false",
                "yes",
                "no",
            }:
                raise ValueError(f"Invalid boolean at line {number}")
            if scope == "context" and key == "feature_flags":
                if not re.fullmatch(r"\[.*\]", val):
                    raise ValueError(f"Invalid feature flags at line {number}")
                flags = val[1:-1].split(",") if val[1:-1].strip() else []
                names = set()
                for flag in flags:
                    match = re.fullmatch(r"\s*(\w+)\s*:\s*([^:,]+)\s*", flag)
                    if not match or match.group(1) in names:
                        raise ValueError(f"Invalid or duplicate feature flag at line {number}")
                    names.add(match.group(1))
            continue
        if scope == "triggers":
            from qtml.parser import _split_params

            match = re.fullmatch(r"on_\w+\((.+)\)", line)
            if not match:
                raise ValueError(f"Malformed trigger at line {number}")
            names = set()
            try:
                params = _split_params(match.group(1))
            except Exception:
                raise ValueError(f"Malformed trigger at line {number}") from None
            for param in params:
                pair = re.fullmatch(r"\s*(\w+)\s*:\s*(.+)", param)
                if not pair or pair.group(1) in names:
                    raise ValueError(f"Invalid or duplicate trigger parameter at line {number}")
                names.add(pair.group(1))
            continue
        raise ValueError(f"Unsupported syntax at line {number}; use the documented line-oriented QTML grammar")
    if len(stack) != 1:
        raise ValueError("Unclosed QTML block")


def decode(source: str):
    from qtml import QTMLDocument
    from qtml.parser import QTMLParser

    if source.lstrip().startswith("{"):
        try:

            def unique_object(pairs):
                result = {}
                for key, value in pairs:
                    if key in result:
                        raise ValueError("Duplicate JSON key")
                    result[key] = value
                return result

            def reject_constant(value):
                raise ValueError("Nonfinite JSON number")

            def finite_float(value):
                result = float(value)
                if not math.isfinite(result):
                    raise ValueError("Nonfinite JSON number")
                return result

            envelope = json.loads(
                source, object_pairs_hook=unique_object, parse_constant=reject_constant, parse_float=finite_float
            )
        except ValueError:
            raise ValueError("Malformed QTML JSON interchange") from None
        if not isinstance(envelope, dict):
            raise ValueError("QTML interchange must be an object")
        if envelope.get("version") == "qtml-mobile/1":
            raise ValueError("qtml-mobile/1 requires a mobile profile reader; it is not supported by this reader")
        if envelope.get("schema") != SCHEMA or envelope.get("profile") != PROFILE:
            raise ValueError(f"Unsupported QTML schema/profile; supported: {SCHEMA}, {PROFILE}")
        if envelope.keys() - {"schema", "profile", "required_features", "extensions", "document"}:
            raise ValueError("Unknown interchange field; put optional metadata in extensions")
        features = envelope.get("required_features", [])
        if not isinstance(features, list) or any(not isinstance(f, str) or f not in FEATURES for f in features):
            raise ValueError("Unsupported required feature; negotiate supported_features before importing")
        if not isinstance(envelope.get("extensions", {}), dict):
            raise ValueError("extensions must be an object")
        _reject_unknown(envelope.get("document"), QTMLDocument)
        try:
            doc = QTMLDocument.model_validate_json(json.dumps(envelope.get("document")), strict=True)
        except Exception:
            raise ValueError("Invalid QTML document fields for qtml/1.0") from None
        transport = {k: envelope[k] for k in ("required_features", "extensions") if k in envelope}
    else:
        _check_text(source)
        try:
            # Always parse source, never interpret caller input as a filesystem path.
            doc = QTMLParser().parse(source)
        except Exception as exc:
            line = getattr(exc, "line", None)
            raise ValueError(f"QTML parse error{f' at line {line}' if line else ''}") from None
        transport = {}
    # Reference parser assigns some nested fields after model construction.
    # Revalidate through the same strict JSON contract and reject nonfinite Any values.
    try:
        # Temporary values (e.g. parsed strategy strings) can appear verbatim
        # in serializer warnings. Validate the JSON before reporting any error.
        raw = doc.model_dump(mode="json", warnings=False)
        doc = QTMLDocument.model_validate_json(canonical(raw), strict=True)
    except Exception:
        raise ValueError("Invalid QTML document fields for qtml/1.0; use supported values and finite numbers") from None
    if doc.version != "1.0":
        raise ValueError("Unsupported QTML version; supported text version is QTML/1.0")
    for annotation in (doc.annotations or []) + [a for c in doc.contracts for a in c.annotations or []]:
        if annotation.name in {"required_features", "profile", "schema"}:
            expected = {"profile": PROFILE, "schema": SCHEMA}
            if annotation.name == "required_features":
                if not isinstance(annotation.value, list) or any(
                    not isinstance(f, str) or f not in FEATURES for f in annotation.value
                ):
                    raise ValueError("Unsupported required feature; negotiate supported_features before importing")
            elif annotation.value != expected[annotation.name]:
                raise ValueError(f"Unsupported QTML {annotation.name}; supported: {expected[annotation.name]}")
    return doc, _transport(transport)


def encode(doc, transport=None) -> str:
    from qtml import generate

    transport = _transport(transport)
    # Use the existing text format only when the reference generator proves faithful.
    if not transport:
        try:
            text = generate(doc)
            decoded, _ = decode(text)
            if canonical(decoded.model_dump(mode="json")) == canonical(doc.model_dump(mode="json")):
                return text
        except Exception:
            pass
    return (
        json.dumps(
            {"schema": SCHEMA, "profile": PROFILE, **(transport or {}), "document": doc.model_dump(mode="json")},
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )
        + "\n"
    )


def export_format(source: str) -> dict:
    is_json = source.lstrip().startswith("{")
    return {
        "format": "qtml-json" if is_json else "qtml-text",
        "media_type": "application/json" if is_json else "text/plain",
        "file_extension": ".qtml.json" if is_json else ".qtml",
    }
