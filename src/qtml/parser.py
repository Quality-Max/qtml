"""QTML parser — reads .qtml files and produces QTMLDocument models."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .exceptions import QTMLParseError
from .models import (
    Annotation,
    Constraint,
    Context,
    Contract,
    Discover,
    DiscoverDepth,
    Fixture,
    Healing,
    Import,
    Intent,
    IntentType,
    NetworkContext,
    NetworkType,
    Patterns,
    Persona,
    PersonaAttributes,
    PersonaState,
    QTMLDocument,
    RiskLevel,
    SecurityConfig,
    Trigger,
    TrustLevel,
    Variation,
)

# Token patterns
_VERSION_RE = re.compile(r"^QTML/(\d+\.\d+)\s*$")
_IMPORT_RE = re.compile(r'^import\s+"([^"]+)"\s+as\s+(\w+)\s*$')
_ANNOTATION_RE = re.compile(r"^@(\w[\w.]*)\((.+)\)\s*$")
_CONTRACT_RE = re.compile(
    r'^contract\s+(\w+)\s+@app\("([^"]+)"\)' r'(?:\s+@version\("([^"]+)"\))?' r"(?:\s+@tags\((\[.*?\])\))?" r"\s*\{"
)
_DISCOVER_RE = re.compile(r'^discover\s+@app\("([^"]+)"\)\s*\{')
_INTENT_RE = re.compile(r"^intent\s+(\w+)\s*\{")
_PERSONA_RE = re.compile(r"^persona\s+(\w+)\s*\{")
_FIXTURE_RE = re.compile(r"^fixture\s+(\w+)\s*\{")
_KEY_VALUE_RE = re.compile(r"^(\w[\w.]*)\s*:\s*(.+)$")
_BLOCK_OPEN_RE = re.compile(r"^(\w+)\s*\{")
_COMMENT_RE = re.compile(r"#.*$")
_BLOCK_COMMENT_START = re.compile(r"/\*")
_BLOCK_COMMENT_END = re.compile(r"\*/")


class QTMLParser:
    """Parse QTML documents into structured models."""

    def __init__(self):
        self._lines: list[str] = []
        self._pos: int = 0
        self._in_block_comment: bool = False

    def parse(self, source: str) -> QTMLDocument:
        """Parse a QTML string into a QTMLDocument."""
        self._lines = source.split("\n")
        self._pos = 0
        self._in_block_comment = False

        version = None
        imports: list[Import] = []
        annotations: list[Annotation] = []
        contracts: list[Contract] = []
        discovers: list[Discover] = []

        while self._pos < len(self._lines):
            line = self._current_line()
            if not line:
                self._pos += 1
                continue

            # Version declaration
            m = _VERSION_RE.match(line)
            if m:
                version = m.group(1)
                self._pos += 1
                continue

            # Import
            m = _IMPORT_RE.match(line)
            if m:
                imports.append(Import(path=m.group(1), alias=m.group(2)))
                self._pos += 1
                continue

            # Annotation (document-level)
            m = _ANNOTATION_RE.match(line)
            if m:
                annotations.append(Annotation(name=m.group(1), value=_parse_value(m.group(2))))
                self._pos += 1
                continue

            # Contract
            m = _CONTRACT_RE.match(line)
            if m:
                contract = self._parse_contract(m)
                contracts.append(contract)
                continue

            # Discover
            m = _DISCOVER_RE.match(line)
            if m:
                discover = self._parse_discover(m)
                discovers.append(discover)
                continue

            self._pos += 1

        if version is None:
            raise QTMLParseError("Missing QTML version declaration (expected QTML/1.0)", line=1)

        return QTMLDocument(
            version=version,
            imports=imports or None,
            annotations=annotations or None,
            contracts=contracts,
            discovers=discovers or None,
        )

    def parse_file(self, path: str | Path) -> QTMLDocument:
        """Parse a QTML file."""
        path = Path(path)
        if not path.exists():
            raise QTMLParseError(f"File not found: {path}")
        return self.parse(path.read_text(encoding="utf-8"))

    def _current_line(self) -> str | None:
        """Get the current line, stripped of comments and whitespace."""
        if self._pos >= len(self._lines):
            return None

        line = self._lines[self._pos]

        result = []
        quote = None
        escaped = False
        index = 0
        while index < len(line):
            char = line[index]
            if self._in_block_comment:
                if line[index : index + 2] == "*/":
                    self._in_block_comment = False
                    index += 2
                else:
                    index += 1
                continue
            if quote:
                result.append(char)
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == quote:
                    quote = None
            elif char in {"'", '"'}:
                quote = char
                result.append(char)
            elif char == "#":
                break
            elif line[index : index + 2] == "/*":
                self._in_block_comment = True
                index += 2
                continue
            else:
                result.append(char)
            index += 1
        stripped = "".join(result).strip()
        return stripped or None

    def _collect_block(self) -> list[str]:
        """Collect all lines within a brace-delimited block, handling nesting."""
        depth = 1
        self._pos += 1  # skip opening line
        lines: list[str] = []

        while self._pos < len(self._lines):
            line = self._current_line()
            depth += _delimiter_delta(line or "", "{", "}")

            if depth <= 0:
                self._pos += 1
                break

            if line:
                lines.append(line)
            self._pos += 1

        return lines

    def _parse_contract(self, m: re.Match) -> Contract:
        """Parse a contract block."""
        name = m.group(1)
        app = m.group(2)
        version = m.group(3)
        tags_str = m.group(4)
        tags = _parse_list(tags_str) if tags_str else None

        block_lines = self._collect_block()

        context = None
        triggers: list[Trigger] = []
        security = None
        personas: list[Persona] = []
        fixtures: list[Fixture] = []
        intents: list[Intent] = []
        annotations: list[Annotation] = []

        i = 0
        while i < len(block_lines):
            line = block_lines[i]

            # Annotation inside contract
            am = _ANNOTATION_RE.match(line)
            if am:
                annotations.append(Annotation(name=am.group(1), value=_parse_value(am.group(2))))
                i += 1
                continue

            # Context block
            if line.startswith("context") and "{" in line:
                end = _find_block_end(block_lines, i)
                context = _parse_context(block_lines[i + 1 : end])
                i = end + 1
                continue

            # Triggers block
            if line.startswith("triggers") and "{" in line:
                end = _find_block_end(block_lines, i)
                triggers = _parse_triggers(block_lines[i + 1 : end])
                i = end + 1
                continue

            # Security block
            if line.startswith("security") and "{" in line:
                end = _find_block_end(block_lines, i)
                security = _parse_security(block_lines[i + 1 : end])
                i = end + 1
                continue

            # Persona
            pm = _PERSONA_RE.match(line)
            if pm:
                end = _find_block_end(block_lines, i)
                persona = _parse_persona(pm.group(1), block_lines[i + 1 : end])
                personas.append(persona)
                i = end + 1
                continue

            # Fixture
            fm = _FIXTURE_RE.match(line)
            if fm:
                end = _find_block_end(block_lines, i)
                fixture = _parse_fixture(fm.group(1), block_lines[i + 1 : end])
                fixtures.append(fixture)
                i = end + 1
                continue

            # Intent
            im = _INTENT_RE.match(line)
            if im:
                end = _find_block_end(block_lines, i)
                intent = _parse_intent(im.group(1), block_lines[i + 1 : end])
                intents.append(intent)
                i = end + 1
                continue

            i += 1

        return Contract(
            name=name,
            app=app,
            version=version,
            tags=tags,
            annotations=annotations or None,
            context=context,
            triggers=triggers or None,
            security=security,
            personas=personas or None,
            fixtures=fixtures or None,
            intents=intents,
        )

    def _parse_discover(self, m: re.Match) -> Discover:
        """Parse a discover block."""
        app = m.group(1)
        block_lines = self._collect_block()

        depth = DiscoverDepth.FULL
        analyze = None
        default_risk = RiskLevel.MEDIUM
        risk_overrides = None
        patterns = None
        output = "contract"
        output_path = None

        i = 0
        while i < len(block_lines):
            line = block_lines[i]
            kv = _KEY_VALUE_RE.match(line)
            if kv:
                key, val = kv.group(1), kv.group(2).strip()
                if key == "depth":
                    if val.startswith("targeted"):
                        depth = DiscoverDepth.TARGETED
                    else:
                        depth = DiscoverDepth(val)
                elif key == "analyze":
                    analyze = _parse_list(val)
                elif key == "default_risk":
                    default_risk = RiskLevel(val)
                elif key == "output":
                    output = val
                elif key == "output_path":
                    output_path = val.strip('"')
            elif line.startswith("risk_overrides") and "{" in line:
                end = _find_block_end(block_lines, i)
                risk_overrides = {}
                for rl in block_lines[i + 1 : end]:
                    rkv = _KEY_VALUE_RE.match(rl)
                    if rkv:
                        risk_overrides[rkv.group(1)] = RiskLevel(rkv.group(2).strip())
                i = end + 1
                continue
            elif line.startswith("patterns") and "{" in line:
                end = _find_block_end(block_lines, i)
                patterns = _parse_patterns(block_lines[i + 1 : end])
                i = end + 1
                continue
            i += 1

        return Discover(
            app=app,
            depth=depth,
            analyze=analyze,
            default_risk=default_risk,
            risk_overrides=risk_overrides,
            patterns=patterns,
            output=output,
            output_path=output_path,
        )


# --- Helper parsing functions ---


def _delimiter_delta(line: str, opening: str, closing: str) -> int:
    # Delimiters in quoted selectors/assertions are literal text.
    unquoted = re.sub(r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'", "", line)
    return sum(unquoted.count(c) for c in opening) - sum(unquoted.count(c) for c in closing)


def _find_block_end(lines: list[str], start: int) -> int:
    """Find the matching closing brace for a block starting at `start`."""
    depth = 0
    for i in range(start, len(lines)):
        line = lines[i]
        depth += _delimiter_delta(line, "{", "}")
        if depth <= 0:
            return i
    return len(lines) - 1


def _parse_value(raw: str) -> str | list | dict:
    """Parse a raw value string into a Python type."""
    raw = raw.strip()
    if raw.startswith('"') and raw.endswith('"'):
        return raw[1:-1]
    if raw.startswith("[") and raw.endswith("]"):
        return _parse_list(raw)
    return raw


def _parse_list(raw: str) -> list[str]:
    """Parse a QTML list: [a, b, c] or [a, b, c]."""
    raw = raw.strip()
    if raw.startswith("["):
        raw = raw[1:]
    if raw.endswith("]"):
        raw = raw[:-1]
    if raw.endswith(")"):
        raw = raw[:-1]
    items = []
    for item in _split_params(raw):
        item = item.strip()
        if len(item) >= 2 and item[0] in ('"', "'") and item[-1] == item[0]:
            items.append(item[1:-1])
        elif item:
            items.append(item)
    return items


def _parse_context(lines: list[str]) -> Context:
    """Parse a context block."""
    ctx = Context()
    i = 0
    while i < len(lines):
        line = lines[i]

        if re.fullmatch(r"patterns\s*\{", line):
            end = _find_block_end(lines, i)
            ctx.patterns = _parse_patterns(lines[i + 1 : end])
            i = end + 1
            continue

        if re.fullmatch(r"network\s*\{", line):
            end = _find_block_end(lines, i)
            ctx.network = _parse_network(lines[i + 1 : end])
            i = end + 1
            continue

        if re.fullmatch(r"codegen\s*\{", line):
            end = _find_block_end(lines, i)
            ctx.codegen = _parse_codegen(lines[i + 1 : end])
            i = end + 1
            continue

        if re.fullmatch(r"agents\s*\{", line):
            end = _find_block_end(lines, i)
            # agents block stored in extra
            agents = {}
            for al in lines[i + 1 : end]:
                akv = _KEY_VALUE_RE.match(al)
                if akv:
                    agents[akv.group(1)] = akv.group(2).strip().strip('"')
            ctx.extra["agents"] = agents
            i = end + 1
            continue

        kv = _KEY_VALUE_RE.match(line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip()
            if key == "domain":
                ctx.domain = val
            elif key == "auth":
                ctx.auth = val
            elif key == "risk":
                ctx.risk = RiskLevel(val)
            elif key == "locale":
                ctx.locale = _parse_list(val)
            elif key == "environment":
                ctx.environment = val
            elif key == "framework_hint":
                ctx.framework_hint = val
            elif key == "compliance":
                ctx.compliance = _parse_list(val)
            elif key == "api_version":
                ctx.api_version = val
            elif key == "feature_flags":
                ctx.feature_flags = _parse_feature_flags(val)
            elif key == "generated_by":
                ctx.extra["generated_by"] = val
            else:
                ctx.extra[key] = _parse_value(val)
        i += 1

    return ctx


def _parse_patterns(lines: list[str]) -> Patterns:
    """Parse a patterns block."""
    p = Patterns()
    for line in lines:
        kv = _KEY_VALUE_RE.match(line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip().strip('"')
            if key == "source":
                p.source = val
            elif key == "naming":
                p.naming = val
            elif key == "page_objects":
                p.page_objects = val.lower() in ("true", "yes", "1")
            elif key == "selectors":
                p.selectors = _parse_list(val)
            elif key == "assertions":
                p.assertions = val
            elif key == "utilities":
                p.utilities = val
    return p


def _parse_network(lines: list[str]) -> NetworkContext:
    """Parse a network block."""
    n = NetworkContext()
    for line in lines:
        kv = _KEY_VALUE_RE.match(line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip().strip('"')
            if key == "type":
                try:
                    n.type = NetworkType(val)
                except ValueError:
                    n.type = NetworkType.PUBLIC
            elif key == "agent":
                n.agent = val
            elif key == "proxy":
                n.proxy = val
            elif key == "tunnel":
                n.tunnel = val
            elif key == "tls":
                n.tls = val
    return n


def _parse_codegen(lines: list[str]) -> dict[str, str]:
    """Parse a codegen block."""
    from .models import CodegenContext

    c = CodegenContext()
    for line in lines:
        kv = _KEY_VALUE_RE.match(line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip().strip('"')
            if key == "platform":
                c.platform = val
            elif key == "prompt_hash":
                c.prompt_hash = val
            elif key == "framework":
                c.framework = val
            elif key == "generated_at":
                c.generated_at = val
    return c


def _parse_feature_flags(raw: str) -> dict[str, Any]:
    """Parse feature flags: [flag1: true, flag2: false]."""
    raw = raw.strip("[]")
    flags = {}
    for item in raw.split(","):
        parts = item.strip().split(":")
        if len(parts) == 2:
            key = parts[0].strip()
            val = parts[1].strip()
            if val.lower() == "true":
                flags[key] = True
            elif val.lower() == "false":
                flags[key] = False
            else:
                flags[key] = val
    return flags


def _parse_triggers(lines: list[str]) -> list[Trigger]:
    """Parse a triggers block."""
    triggers = []
    trigger_re = re.compile(r"^(\w+)\((.+)\)\s*$")
    for line in lines:
        m = trigger_re.match(line)
        if m:
            trigger_type = m.group(1)
            params_str = m.group(2)
            params = {}
            for param in _split_params(params_str):
                kv = param.strip().split(":", 1)
                if len(kv) == 2:
                    params[kv[0].strip()] = _parse_value(kv[1])
            triggers.append(Trigger(type=trigger_type, provider=params.pop("provider", None), params=params))
    return triggers


def _split_params(s: str) -> list[str]:
    """Split parameters while preserving quoted commas and nested delimiters."""
    parts, current = [], []
    stack = []
    quote = None
    escaped = False
    for ch in s:
        if quote:
            current.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            continue
        if ch in ('"', "'"):
            quote = ch
        elif ch in "([{":
            stack.append(ch)
        elif ch in ")]}":
            if not stack or {")": "(", "]": "[", "}": "{"}[ch] != stack.pop():
                raise QTMLParseError("Mismatched parameter delimiter")
        elif ch == "," and not stack:
            parts.append("".join(current))
            current = []
            continue
        current.append(ch)
    if quote or stack:
        raise QTMLParseError("Unclosed parameter quote or delimiter")
    if "".join(current).strip():
        parts.append("".join(current))
    return parts


def _parse_security(lines: list[str]) -> SecurityConfig:
    """Parse a security block."""
    sec = SecurityConfig()
    for line in lines:
        kv = _KEY_VALUE_RE.match(line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip()
            if key == "trust_level":
                sec.trust_level = TrustLevel(val)
            elif key == "allowed_agents":
                sec.allowed_agents = _parse_list(val)
            elif key == "denied_agents":
                sec.denied_agents = _parse_list(val)
            elif key == "network":
                sec.network = val
            elif key == "evidence_retention":
                sec.evidence_retention = val
            elif key == "evidence_encryption":
                sec.evidence_encryption = val
    return sec


def _parse_persona(name: str, lines: list[str]) -> Persona:
    """Parse a persona block."""
    auth = None
    extends = None
    attributes = None
    state = None

    i = 0
    while i < len(lines):
        line = lines[i]

        if line.startswith("attributes") and "{" in line:
            end = _find_block_end(lines, i)
            attributes = _parse_persona_attributes(lines[i + 1 : end])
            i = end + 1
            continue

        if line.startswith("state") and "{" in line:
            end = _find_block_end(lines, i)
            state = _parse_persona_state(lines[i + 1 : end])
            i = end + 1
            continue

        kv = _KEY_VALUE_RE.match(line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip()
            if key == "auth":
                auth = val
            elif key == "extends":
                extends = val
        i += 1

    return Persona(name=name, auth=auth, extends=extends, attributes=attributes, state=state)


def _parse_persona_attributes(lines: list[str]) -> PersonaAttributes:
    """Parse persona attributes."""
    attrs = PersonaAttributes()
    for line in lines:
        kv = _KEY_VALUE_RE.match(line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip().strip('"')
            if key == "email":
                attrs.email = val
            elif key == "password":
                attrs.password = val
            elif key == "role":
                attrs.role = val
            elif key == "locale":
                attrs.locale = val
            elif key == "permissions":
                attrs.permissions = _parse_list(val)
            else:
                attrs.extra[key] = val
    return attrs


def _parse_persona_state(lines: list[str]) -> PersonaState:
    """Parse persona state."""
    state = PersonaState()
    for line in lines:
        kv = _KEY_VALUE_RE.match(line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip()
            if val.lower() in ("true", "yes"):
                state.extra[key] = True
            elif val.lower() in ("false", "no"):
                state.extra[key] = False
            else:
                state.extra[key] = val
    return state


def _parse_fixture(name: str, lines: list[str]) -> Fixture:
    """Parse a fixture block."""
    fmt = "json"
    source = "inline"
    data = None
    file_path = None
    url = None

    i = 0
    while i < len(lines):
        line = lines[i]
        kv = _KEY_VALUE_RE.match(line)
        if kv and kv.group(1) == "data" and kv.group(2).strip().startswith("["):
            # Inline rows are the fixture's test data; drop nothing.
            depth = 0
            collected = []
            for j in range(i, len(lines)):
                collected.append(lines[j] if j > i else kv.group(2).strip())
                depth += _delimiter_delta(lines[j] if j > i else kv.group(2), "[{", "]}")
                if depth <= 0:
                    break
            data = _parse_fixture_data(" ".join(collected))
            i = j + 1
            continue
        i += 1
        if kv:
            key, val = kv.group(1), kv.group(2).strip().strip('"')
            if key == "format":
                fmt = val
            elif key == "source":
                if val.startswith("file("):
                    source = "file"
                    file_path = val[5:].rstrip(")")
                elif val.startswith("url("):
                    source = "url"
                    url = val[4:].rstrip(")")
                else:
                    source = val

    return Fixture(name=name, format=fmt, source=source, data=data, file_path=file_path, url=url)


_FIXTURE_TOKEN_RE = re.compile(r'"(?:\\.|[^"\\])*"|([A-Za-z_]\w*)(\s*):|,(\s*[\]}])')


def _parse_fixture_data(text: str) -> list[dict]:
    """Convert QTML inline fixture rows (bare keys, trailing commas) to JSON rows."""

    def normalise(m: re.Match) -> str:
        if m.group(1) is not None:
            return f'"{m.group(1)}"{m.group(2)}:'
        if m.group(3) is not None:
            return m.group(3)
        return m.group(0)

    try:
        rows = json.loads(_FIXTURE_TOKEN_RE.sub(normalise, text))
    except ValueError:
        raise QTMLParseError("Malformed inline fixture data") from None
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise QTMLParseError("Inline fixture data must be a list of objects")
    return rows


def _parse_intent(name: str, lines: list[str]) -> Intent:
    """Parse an intent block."""
    describe = None
    intent_type = None
    given = None
    when_expr = None
    then_expr = None
    requires = None
    independent = False
    constraints = None
    variations = None
    healing = None
    tags = None

    i = 0
    while i < len(lines):
        line = lines[i]

        # Sub-blocks
        if line.startswith("constraints") and "{" in line:
            end = _find_block_end(lines, i)
            constraints = _parse_constraints(lines[i + 1 : end])
            i = end + 1
            continue

        if line.startswith("variations") and "[" in line:
            end = _find_variations_end(lines, i)
            variations = _parse_variations(lines[i + 1 : end])
            i = end + 1
            continue

        if line.startswith("healing") and "{" in line:
            end = _find_block_end(lines, i)
            healing = _parse_healing(lines[i + 1 : end])
            i = end + 1
            continue

        kv = _KEY_VALUE_RE.match(line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip()
            if key == "describe":
                describe = val.strip('"')
            elif key == "type":
                try:
                    intent_type = IntentType(val)
                except ValueError:
                    intent_type = None
            elif key == "given":
                given = _collect_multiline_expr(lines, i, "given")
            elif key == "when":
                when_expr = _collect_multiline_expr(lines, i, "when")
            elif key == "then":
                then_expr = _collect_multiline_expr(lines, i, "then")
            elif key == "requires":
                if val.startswith("["):
                    requires = _parse_list(val)
                else:
                    requires = val
            elif key == "independent":
                independent = val.lower() in ("true", "yes")
            elif key == "tags":
                tags = _parse_list(val)
        i += 1

    return Intent(
        name=name,
        describe=describe,
        type=intent_type,
        given=given,
        when=when_expr,
        then=then_expr,
        requires=[requires] if isinstance(requires, str) else requires,
        independent=independent,
        constraints=constraints,
        variations=variations,
        healing=healing,
        tags=tags,
    )


def _collect_multiline_expr(lines: list[str], start: int, prefix: str) -> str:
    """Collect a potentially multi-line expression (given/when/then)."""
    kv = _KEY_VALUE_RE.match(lines[start])
    if not kv:
        return ""
    result = kv.group(2).strip()

    # Check subsequent lines for THEN / AND / OR continuations
    j = start + 1
    while j < len(lines):
        next_line = lines[j].strip()
        if next_line.startswith(("THEN ", "AND ", "OR ")) or next_line.startswith(("THEN\t", "AND\t", "OR\t")):
            result += " " + next_line
            j += 1
        else:
            break

    return result


def _parse_constraints(lines: list[str]) -> list[Constraint]:
    """Parse a constraints block."""
    constraints = []
    for line in lines:
        mandatory = False
        expr = line.strip()
        if expr.startswith("!"):
            mandatory = True
            expr = expr[1:].strip()
        if expr:
            constraints.append(Constraint(expression=expr, mandatory=mandatory))
    return constraints


def _find_variations_end(lines: list[str], start: int) -> int:
    """Find the end of a variations block (bracket-delimited)."""
    depth = 0
    for i in range(start, len(lines)):
        line = lines[i]
        depth += _delimiter_delta(line, "[{", "]}")
        if depth <= 0:
            return i
    return len(lines) - 1


def _parse_variations(lines: list[str]) -> list[Variation]:
    """Parse a variations block."""
    variations = []
    i = 0
    while i < len(lines):
        line = lines[i].strip().rstrip(",")
        if not line or line in ("]", "}"):
            i += 1
            continue

        # Expanded form: name { ... }
        bm = re.match(r"^(\w+)\s*\{", line)
        if bm:
            var_name = bm.group(1)
            end = _find_block_end(lines, i)
            var_lines = lines[i + 1 : end]
            given = when = then = None
            var_lines = [vl.strip() for vl in var_lines]
            for j, vl in enumerate(var_lines):
                vkv = _KEY_VALUE_RE.match(vl)
                if vkv and vkv.group(1) in ("given", "when", "then"):
                    # Continuation lines (THEN / AND / OR) belong to the preceding field.
                    value = _collect_multiline_expr(var_lines, j, vkv.group(1))
                    if vkv.group(1) == "given":
                        given = value
                    elif vkv.group(1) == "when":
                        when = value
                    else:
                        then = value
            variations.append(Variation(name=var_name, given=given, when=when, then=then))
            i = end + 1
            continue

        # Shorthand form: name -> expression  or  name("arg") -> expression
        arrow_m = re.match(r"^(\w+)(?:\((.*?)\))?\s*->\s*(.+)$", line)
        if arrow_m:
            var_name = arrow_m.group(1)
            expression = arrow_m.group(3).strip()
            # The argument is the variation's input data; keep it verbatim.
            variations.append(Variation(name=var_name, argument=arrow_m.group(2), expression=expression))
            i += 1
            continue

        i += 1

    return variations


def _parse_healing(lines: list[str]) -> Healing:
    """Parse a healing block."""
    h = Healing()
    for line in lines:
        kv = _KEY_VALUE_RE.match(line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip()
            if key == "strategy":
                # strategy: semantic_retry -> locator_repair -> ai_suggestion
                strategies = [s.strip() for s in val.replace("->", ",").split(",")]
                h.strategy = strategies
            elif key == "max_attempts":
                h.max_attempts = int(val)
            elif key == "confidence_threshold":
                h.confidence_threshold = float(val)
            elif key == "on_heal":
                h.on_heal = val
            elif key == "on_heal_failure":
                h.on_heal_failure = val
            elif key == "report_heals":
                h.report_heals = val.lower() in ("true", "yes")
    return h


# --- Public convenience functions ---


def parse(source_or_path: str | Path) -> QTMLDocument:
    """Parse a QTML string or file path.

    If the input looks like a file path (no newlines, short enough), tries to open it.
    Otherwise, treats it as QTML source code.
    """
    parser = QTMLParser()
    source = str(source_or_path)
    # If it contains newlines or is very long, it's source code, not a path
    if "\n" not in source and len(source) < 500:
        path = Path(source)
        if path.exists() and path.is_file():
            return parser.parse_file(path)
    return parser.parse(source)
