"""QTML-specific exceptions."""


class QTMLError(Exception):
    """Base exception for all QTML errors."""


class QTMLParseError(QTMLError):
    """Raised when a QTML document cannot be parsed."""

    def __init__(self, message: str, line: int | None = None, col: int | None = None):
        self.line = line
        self.col = col
        location = ""
        if line is not None:
            location = f" at line {line}"
            if col is not None:
                location += f", col {col}"
        super().__init__(f"{message}{location}")


class QTMLValidationError(QTMLError):
    """Raised when a QTML document fails validation."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__(f"Validation failed with {len(errors)} error(s):\n" + "\n".join(f"  - {e}" for e in errors))


class QTMLGeneratorError(QTMLError):
    """Raised when QTML generation fails."""
