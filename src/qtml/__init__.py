"""QTML — Quality Testing Meta Language.

An open specification for describing, exchanging, and orchestrating
software testing intents between AI agents, human engineers, and automated systems.
"""

from .exceptions import QTMLError, QTMLGeneratorError, QTMLParseError, QTMLValidationError
from .generator import QTMLGenerator, generate
from .models import (
    Annotation,
    Constraint,
    Context,
    Contract,
    Discover,
    Fixture,
    Healing,
    Import,
    Intent,
    Persona,
    QTMLDocument,
    RiskLevel,
    SecurityConfig,
    Trigger,
    Variation,
)
from .parser import QTMLParser, parse
from .validator import check_circular_dependencies, validate

__version__ = "0.1.0"

__all__ = [
    # Parser
    "parse",
    "QTMLParser",
    # Generator
    "generate",
    "QTMLGenerator",
    # Validator
    "validate",
    "check_circular_dependencies",
    # Models
    "QTMLDocument",
    "Contract",
    "Intent",
    "Context",
    "Persona",
    "Fixture",
    "Constraint",
    "Variation",
    "Healing",
    "Trigger",
    "SecurityConfig",
    "Annotation",
    "Import",
    "Discover",
    "RiskLevel",
    # Exceptions
    "QTMLError",
    "QTMLParseError",
    "QTMLValidationError",
    "QTMLGeneratorError",
]
