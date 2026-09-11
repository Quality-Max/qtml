"""QTML data models using Pydantic."""

from __future__ import annotations

import hashlib
import json
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

# --- Enums ---


class RiskLevel(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class AuthType(str, Enum):
    OAUTH2 = "oauth2"
    BASIC = "basic"
    API_KEY = "api-key"
    EMAIL_PASSWORD = "email_password"
    SSO = "sso"
    NONE = "none"


class IntentType(str, Enum):
    E2E = "e2e"
    API = "api"
    UNIT = "unit"
    VISUAL = "visual"
    PERFORMANCE = "performance"
    SECURITY = "security"
    ACCESSIBILITY = "accessibility"
    FUNCTIONAL = "functional"


class HealingStrategy(str, Enum):
    SEMANTIC_RETRY = "semantic_retry"
    LOCATOR_REPAIR = "locator_repair"
    AI_SUGGESTION = "ai_suggestion"
    VISUAL_MATCH = "visual_match"
    NONE = "none"


class TrustLevel(str, Enum):
    PUBLIC = "public"
    TEAM = "team"
    PRIVILEGED = "privileged"
    ADMIN = "admin"


class NetworkType(str, Enum):
    INTERNAL = "internal"
    PUBLIC = "public"
    HYBRID = "hybrid"


class DiscoverDepth(str, Enum):
    FULL = "full"
    SHALLOW = "shallow"
    TARGETED = "targeted"


# --- Sub-models ---


class Patterns(BaseModel):
    """Pattern Learning configuration for transpilers."""

    source: str | None = None
    naming: str | None = None  # camelCase | snake_case | auto
    page_objects: bool | None = None
    selectors: list[str] | None = None
    assertions: str | None = None  # expect | assert | should
    utilities: str | None = None  # auto | explicit


class NetworkContext(BaseModel):
    """Network context for internal/firewalled applications."""

    type: NetworkType = NetworkType.PUBLIC
    agent: str | None = None
    proxy: str | None = None
    tunnel: str | None = None
    tls: str | None = None


class CodegenContext(BaseModel):
    """Metadata about the AI platform that generated the code being tested."""

    platform: str | None = None
    prompt_hash: str | None = None
    framework: str | None = None
    generated_at: str | None = None


class Context(BaseModel):
    """Context block providing environmental and domain information."""

    domain: str | None = None
    auth: AuthType | str | None = None
    risk: RiskLevel = RiskLevel.MEDIUM
    locale: list[str] | None = None
    environment: str | None = None
    framework_hint: str | None = None
    patterns: Patterns | None = None
    network: NetworkContext | None = None
    codegen: CodegenContext | None = None
    compliance: list[str] | None = None
    api_version: str | None = None
    feature_flags: dict[str, Any] | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class PersonaAttributes(BaseModel):
    """Persona attribute definitions."""

    email: str | None = None
    password: str | None = None
    role: str | None = None
    locale: str | None = None
    permissions: list[str] | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class PersonaState(BaseModel):
    """Persona initial state."""

    extra: dict[str, Any] = Field(default_factory=dict)

    model_config = {"extra": "allow"}


class Persona(BaseModel):
    """A reusable user archetype with authentication and state context."""

    name: str
    auth: AuthType | str | None = None
    extends: str | None = None
    attributes: PersonaAttributes | None = None
    state: PersonaState | None = None


class Fixture(BaseModel):
    """Test data fixture."""

    name: str
    format: str = "json"
    source: str = "inline"
    data: list[dict[str, Any]] | None = None
    file_path: str | None = None
    url: str | None = None


class Constraint(BaseModel):
    """A non-functional requirement attached to an intent."""

    expression: str
    mandatory: bool = False


class Variation(BaseModel):
    """An alternative scenario for an intent."""

    name: str
    argument: str | None = None  # shorthand input, verbatim text inside name(...)
    expression: str | None = None  # shorthand: name -> expression
    given: str | None = None
    when: str | None = None
    then: str | None = None


class Healing(BaseModel):
    """Self-healing configuration for an intent."""

    strategy: list[HealingStrategy] | str | None = None
    max_attempts: int = 3
    confidence_threshold: float = 0.85
    on_heal: str | None = None  # log | notify | update_contract
    on_heal_failure: str | None = None  # fail | skip | escalate
    report_heals: bool = True


class Trigger(BaseModel):
    """Trigger definition for when a contract should be evaluated."""

    type: str  # on_deploy, on_pr, on_schedule, on_codegen, on_request, on_change
    provider: str | None = None
    params: dict[str, Any] = Field(default_factory=dict)


class SecurityConfig(BaseModel):
    """Security configuration for a contract."""

    trust_level: TrustLevel = TrustLevel.PUBLIC
    allowed_agents: list[str] | None = None
    denied_agents: list[str] | None = None
    network: str | None = None
    evidence_retention: str | None = None
    evidence_encryption: str | None = None


class Annotation(BaseModel):
    """Machine-readable metadata annotation."""

    name: str
    value: str | dict[str, Any] | list[Any]


class Intent(BaseModel):
    """An atomic testing goal — the core unit of QTML."""

    name: str
    describe: str | None = None
    type: IntentType | None = None
    given: str | None = None
    when: str | None = None
    then: str | None = None
    requires: list[str] | str | None = None
    independent: bool = False
    constraints: list[Constraint] | None = None
    variations: list[Variation] | None = None
    healing: Healing | None = None
    tags: list[str] | None = None

    @property
    def content_hash(self) -> str:
        """Compute deterministic SHA-256 hash of intent content."""
        content = json.dumps(
            {
                "name": self.name,
                "given": self.given,
                "when": self.when,
                "then": self.then,
            },
            sort_keys=True,
        )
        return f"sha256:{hashlib.sha256(content.encode()).hexdigest()}"


class Import(BaseModel):
    """Import declaration for vocabularies or shared files."""

    path: str
    alias: str


class Contract(BaseModel):
    """Top-level QTML contract — a declaration of what needs to be tested."""

    name: str
    app: str
    version: str | None = None
    tags: list[str] | None = None
    annotations: list[Annotation] | None = None
    context: Context | None = None
    triggers: list[Trigger] | None = None
    security: SecurityConfig | None = None
    personas: list[Persona] | None = None
    fixtures: list[Fixture] | None = None
    intents: list[Intent] = Field(default_factory=list)

    @property
    def contract_hash(self) -> str:
        """Compute deterministic SHA-256 hash of contract content."""
        content = json.dumps(
            {
                "name": self.name,
                "app": self.app,
                "intents": [{"name": i.name, "given": i.given, "when": i.when, "then": i.then} for i in self.intents],
            },
            sort_keys=True,
        )
        return f"sha256:{hashlib.sha256(content.encode()).hexdigest()}"


class Discover(BaseModel):
    """Zero-day discovery directive."""

    app: str
    depth: DiscoverDepth = DiscoverDepth.FULL
    analyze: list[str] | None = None
    default_risk: RiskLevel = RiskLevel.MEDIUM
    risk_overrides: dict[str, RiskLevel] | None = None
    patterns: Patterns | None = None
    output: str = "contract"
    output_path: str | None = None


class QTMLDocument(BaseModel):
    """A complete QTML document."""

    version: str = "1.0"
    imports: list[Import] | None = None
    annotations: list[Annotation] | None = None
    contracts: list[Contract] = Field(default_factory=list)
    discovers: list[Discover] | None = None
