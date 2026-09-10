"""QTML generator — produces .qtml files from Python models."""

from __future__ import annotations

from .exceptions import QTMLGeneratorError
from .models import (
    Context,
    Contract,
    Discover,
    Fixture,
    Healing,
    Intent,
    Persona,
    QTMLDocument,
    SecurityConfig,
    Trigger,
)


class QTMLGenerator:
    """Generate QTML document strings from model objects."""

    def __init__(self, indent: str = "    "):
        self.indent = indent

    def generate(self, obj: QTMLDocument | Contract | Discover) -> str:
        """Generate a QTML string from a model object."""
        if isinstance(obj, QTMLDocument):
            return self._gen_document(obj)
        if isinstance(obj, Contract):
            doc = QTMLDocument(contracts=[obj])
            return self._gen_document(doc)
        if isinstance(obj, Discover):
            doc = QTMLDocument(discovers=[obj])
            return self._gen_document(doc)
        raise QTMLGeneratorError(f"Cannot generate QTML from {type(obj).__name__}")

    def _gen_document(self, doc: QTMLDocument) -> str:
        parts: list[str] = []

        # Version
        parts.append(f"QTML/{doc.version}")
        parts.append("")

        # Imports
        if doc.imports:
            for imp in doc.imports:
                parts.append(f'import "{imp.path}" as {imp.alias}')
            parts.append("")

        # Document-level annotations
        if doc.annotations:
            for ann in doc.annotations:
                parts.append(self._gen_annotation(ann.name, ann.value))
            parts.append("")

        # Contracts
        for contract in doc.contracts:
            parts.append(self._gen_contract(contract))
            parts.append("")

        # Discovers
        if doc.discovers:
            for discover in doc.discovers:
                parts.append(self._gen_discover(discover))
                parts.append("")

        return "\n".join(parts).rstrip() + "\n"

    def _gen_contract(self, c: Contract) -> str:
        header = f'contract {c.name} @app("{c.app}")'
        if c.version:
            header += f' @version("{c.version}")'
        if c.tags:
            header += f' @tags([{", ".join(c.tags)}])'
        header += " {"

        lines: list[str] = [header]

        # Annotations
        if c.annotations:
            for ann in c.annotations:
                lines.append(self._gen_annotation(ann.name, ann.value, level=1))

        # Context
        if c.context:
            lines.append(self._gen_context(c.context))

        # Triggers
        if c.triggers:
            lines.append(self._gen_triggers(c.triggers))

        # Security
        if c.security:
            lines.append(self._gen_security(c.security))

        # Personas
        if c.personas:
            for persona in c.personas:
                lines.append(self._gen_persona(persona))

        # Fixtures
        if c.fixtures:
            for fixture in c.fixtures:
                lines.append(self._gen_fixture(fixture))

        # Intents
        for intent in c.intents:
            lines.append(self._gen_intent(intent))

        lines.append("}")
        return "\n".join(lines)

    def _gen_context(self, ctx: Context) -> str:
        i = self.indent
        lines = [f"{i}context {{"]

        if ctx.domain:
            lines.append(f"{i}{i}domain: {ctx.domain}")
        if ctx.auth:
            lines.append(f"{i}{i}auth: {ctx.auth}")
        if ctx.risk:
            lines.append(f"{i}{i}risk: {ctx.risk.value}")
        if ctx.locale:
            lines.append(f"{i}{i}locale: [{', '.join(ctx.locale)}]")
        if ctx.environment:
            lines.append(f"{i}{i}environment: {ctx.environment}")
        if ctx.framework_hint:
            lines.append(f"{i}{i}framework_hint: {ctx.framework_hint}")
        if ctx.compliance:
            lines.append(f"{i}{i}compliance: [{', '.join(ctx.compliance)}]")
        if ctx.api_version:
            lines.append(f"{i}{i}api_version: {ctx.api_version}")
        if ctx.feature_flags:
            flags = ", ".join(f"{k}: {str(v).lower()}" for k, v in ctx.feature_flags.items())
            lines.append(f"{i}{i}feature_flags: [{flags}]")

        # Patterns
        if ctx.patterns:
            lines.append(f"{i}{i}patterns {{")
            p = ctx.patterns
            if p.source:
                lines.append(f"{i}{i}{i}source: {p.source}")
            if p.naming:
                lines.append(f"{i}{i}{i}naming: {p.naming}")
            if p.page_objects is not None:
                lines.append(f"{i}{i}{i}page_objects: {str(p.page_objects).lower()}")
            if p.selectors:
                lines.append(f"{i}{i}{i}selectors: [{', '.join(p.selectors)}]")
            if p.assertions:
                lines.append(f"{i}{i}{i}assertions: {p.assertions}")
            if p.utilities:
                lines.append(f"{i}{i}{i}utilities: {p.utilities}")
            lines.append(f"{i}{i}}}")

        # Network
        if ctx.network:
            n = ctx.network
            lines.append(f"{i}{i}network {{")
            lines.append(f"{i}{i}{i}type: {n.type.value}")
            if n.agent:
                lines.append(f"{i}{i}{i}agent: {n.agent}")
            if n.proxy:
                lines.append(f"{i}{i}{i}proxy: {n.proxy}")
            if n.tunnel:
                lines.append(f"{i}{i}{i}tunnel: {n.tunnel}")
            if n.tls:
                lines.append(f"{i}{i}{i}tls: {n.tls}")
            lines.append(f"{i}{i}}}")

        # Codegen
        if ctx.codegen:
            cg = ctx.codegen
            lines.append(f"{i}{i}codegen {{")
            if cg.platform:
                lines.append(f"{i}{i}{i}platform: {cg.platform}")
            if cg.prompt_hash:
                lines.append(f"{i}{i}{i}prompt_hash: {cg.prompt_hash}")
            if cg.framework:
                lines.append(f"{i}{i}{i}framework: {cg.framework}")
            if cg.generated_at:
                lines.append(f"{i}{i}{i}generated_at: {cg.generated_at}")
            lines.append(f"{i}{i}}}")

        # Extra fields
        for key, val in ctx.extra.items():
            if isinstance(val, dict):
                lines.append(f"{i}{i}{key} {{")
                for k, v in val.items():
                    lines.append(f"{i}{i}{i}{k}: {v}")
                lines.append(f"{i}{i}}}")
            else:
                lines.append(f"{i}{i}{key}: {val}")

        lines.append(f"{i}}}")
        return "\n".join(lines)

    def _gen_triggers(self, triggers: list[Trigger]) -> str:
        i = self.indent
        lines = [f"{i}triggers {{"]
        for t in triggers:
            params = []
            if t.provider:
                params.append(f"provider: {t.provider}")
            for k, v in t.params.items():
                if isinstance(v, list):
                    params.append(f"{k}: [{', '.join(str(x) for x in v)}]")
                else:
                    params.append(f"{k}: {v}")
            lines.append(f"{i}{i}{t.type}({', '.join(params)})")
        lines.append(f"{i}}}")
        return "\n".join(lines)

    def _gen_security(self, sec: SecurityConfig) -> str:
        i = self.indent
        lines = [f"{i}security {{"]
        lines.append(f"{i}{i}trust_level: {sec.trust_level.value}")
        if sec.allowed_agents:
            agents = ", ".join(f'"{a}"' for a in sec.allowed_agents)
            lines.append(f"{i}{i}allowed_agents: [{agents}]")
        if sec.denied_agents:
            agents = ", ".join(f'"{a}"' for a in sec.denied_agents)
            lines.append(f"{i}{i}denied_agents: [{agents}]")
        if sec.network:
            lines.append(f"{i}{i}network: {sec.network}")
        if sec.evidence_retention:
            lines.append(f"{i}{i}evidence_retention: {sec.evidence_retention}")
        if sec.evidence_encryption:
            lines.append(f"{i}{i}evidence_encryption: {sec.evidence_encryption}")
        lines.append(f"{i}}}")
        return "\n".join(lines)

    def _gen_persona(self, p: Persona) -> str:
        i = self.indent
        lines = [f"{i}persona {p.name} {{"]
        if p.auth:
            lines.append(f"{i}{i}auth: {p.auth}")
        if p.extends:
            lines.append(f"{i}{i}extends: {p.extends}")
        if p.attributes:
            lines.append(f"{i}{i}attributes {{")
            a = p.attributes
            if a.email:
                lines.append(f'{i}{i}{i}email: "{a.email}"')
            if a.password:
                lines.append(f"{i}{i}{i}password: {a.password}")
            if a.role:
                lines.append(f"{i}{i}{i}role: {a.role}")
            if a.locale:
                lines.append(f"{i}{i}{i}locale: {a.locale}")
            if a.permissions:
                lines.append(f"{i}{i}{i}permissions: [{', '.join(a.permissions)}]")
            for k, v in a.extra.items():
                lines.append(f"{i}{i}{i}{k}: {v}")
            lines.append(f"{i}{i}}}")
        if p.state:
            lines.append(f"{i}{i}state {{")
            for k, v in p.state.extra.items():
                if isinstance(v, bool):
                    lines.append(f"{i}{i}{i}{k}: {str(v).lower()}")
                else:
                    lines.append(f"{i}{i}{i}{k}: {v}")
            lines.append(f"{i}{i}}}")
        lines.append(f"{i}}}")
        return "\n".join(lines)

    def _gen_fixture(self, f: Fixture) -> str:
        i = self.indent
        lines = [f"{i}fixture {f.name} {{"]
        lines.append(f"{i}{i}format: {f.format}")
        if f.source == "file" and f.file_path:
            lines.append(f'{i}{i}source: file("{f.file_path}")')
        elif f.source == "url" and f.url:
            lines.append(f'{i}{i}source: url("{f.url}")')
        else:
            lines.append(f"{i}{i}source: {f.source}")
        if f.data:
            lines.append(f"{i}{i}data: [")
            for item in f.data:
                entries = ", ".join(f"{k}: {_format_value(v)}" for k, v in item.items())
                lines.append(f"{i}{i}{i}{{ {entries} }},")
            lines.append(f"{i}{i}]")
        lines.append(f"{i}}}")
        return "\n".join(lines)

    def _gen_intent(self, intent: Intent) -> str:
        i = self.indent
        lines = [f"{i}intent {intent.name} {{"]

        if intent.describe:
            lines.append(f'{i}{i}describe: "{intent.describe}"')
        if intent.type:
            lines.append(f"{i}{i}type: {intent.type.value}")
        if intent.requires:
            if isinstance(intent.requires, list) and len(intent.requires) > 1:
                lines.append(f"{i}{i}requires: [{', '.join(intent.requires)}]")
            elif isinstance(intent.requires, list):
                lines.append(f"{i}{i}requires: {intent.requires[0]}")
            else:
                lines.append(f"{i}{i}requires: {intent.requires}")
        if intent.independent:
            lines.append(f"{i}{i}independent: true")
        if intent.given:
            lines.append(f"{i}{i}given: {intent.given}")
        if intent.when:
            lines.append(f"{i}{i}when: {intent.when}")
        if intent.then:
            lines.append(f"{i}{i}then: {intent.then}")
        if intent.tags:
            lines.append(f"{i}{i}tags: [{', '.join(intent.tags)}]")

        # Constraints
        if intent.constraints:
            lines.append(f"{i}{i}constraints {{")
            for c in intent.constraints:
                prefix = "!" if c.mandatory else ""
                lines.append(f"{i}{i}{i}{prefix}{c.expression}")
            lines.append(f"{i}{i}}}")

        # Variations
        if intent.variations:
            lines.append(f"{i}{i}variations [")
            for v in intent.variations:
                if v.given or v.when or v.then:
                    # Expanded form
                    lines.append(f"{i}{i}{i}{v.name} {{")
                    if v.given:
                        lines.append(f"{i}{i}{i}{i}given: {v.given}")
                    if v.when:
                        lines.append(f"{i}{i}{i}{i}when: {v.when}")
                    if v.then:
                        lines.append(f"{i}{i}{i}{i}then: {v.then}")
                    lines.append(f"{i}{i}{i}}},")
                elif v.expression:
                    head = f"{v.name}({v.argument})" if v.argument is not None else v.name
                    lines.append(f"{i}{i}{i}{head} -> {v.expression},")
            lines.append(f"{i}{i}]")

        # Healing
        if intent.healing:
            lines.append(self._gen_healing(intent.healing, level=2))

        lines.append(f"{i}}}")
        return "\n".join(lines)

    def _gen_healing(self, h: Healing, level: int = 1) -> str:
        i = self.indent * level
        ii = self.indent * (level + 1)
        lines = [f"{i}healing {{"]
        if h.strategy:
            if isinstance(h.strategy, list):
                lines.append(f"{ii}strategy: {' -> '.join(h.strategy)}")
            else:
                lines.append(f"{ii}strategy: {h.strategy}")
        lines.append(f"{ii}max_attempts: {h.max_attempts}")
        lines.append(f"{ii}confidence_threshold: {h.confidence_threshold}")
        if h.on_heal:
            lines.append(f"{ii}on_heal: {h.on_heal}")
        if h.on_heal_failure:
            lines.append(f"{ii}on_heal_failure: {h.on_heal_failure}")
        lines.append(f"{ii}report_heals: {str(h.report_heals).lower()}")
        lines.append(f"{i}}}")
        return "\n".join(lines)

    def _gen_discover(self, d: Discover) -> str:
        i = self.indent
        lines = [f'discover @app("{d.app}") {{']
        lines.append(f"{i}depth: {d.depth.value}")
        if d.analyze:
            lines.append(f"{i}analyze: [{', '.join(d.analyze)}]")
        lines.append(f"{i}default_risk: {d.default_risk.value}")
        if d.risk_overrides:
            lines.append(f"{i}risk_overrides {{")
            for k, v in d.risk_overrides.items():
                lines.append(f"{i}{i}{k}: {v.value}")
            lines.append(f"{i}}}")
        if d.patterns:
            p = d.patterns
            lines.append(f"{i}patterns {{")
            if p.source:
                lines.append(f"{i}{i}source: {p.source}")
            if p.naming:
                lines.append(f"{i}{i}naming: {p.naming}")
            if p.page_objects is not None:
                lines.append(f"{i}{i}page_objects: {str(p.page_objects).lower()}")
            if p.selectors:
                lines.append(f"{i}{i}selectors: [{', '.join(p.selectors)}]")
            lines.append(f"{i}}}")
        lines.append(f"{i}output: {d.output}")
        if d.output_path:
            lines.append(f'{i}output_path: "{d.output_path}"')
        lines.append("}")
        return "\n".join(lines)

    def _gen_annotation(self, name: str, value, level: int = 0) -> str:
        i = self.indent * level
        if isinstance(value, list):
            return f'{i}@{name}([{", ".join(str(v) for v in value)}])'
        if isinstance(value, str) and not value.startswith("["):
            return f'{i}@{name}("{value}")'
        return f"{i}@{name}({value})"


def _format_value(v) -> str:
    """Format a Python value for QTML output."""
    if isinstance(v, str):
        return f'"{v}"'
    if isinstance(v, bool):
        return str(v).lower()
    return str(v)


# --- Public convenience function ---


def generate(obj: QTMLDocument | Contract | Discover, indent: str = "    ") -> str:
    """Generate a QTML string from a model object."""
    return QTMLGenerator(indent=indent).generate(obj)
