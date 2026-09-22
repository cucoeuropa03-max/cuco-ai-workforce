"""Exceptions raised by the WeKnora integration layer.

The service layer catches these and maps them to safe degradation states — it
never fabricates a successful result when WeKnora misbehaves.
"""


class WeKnoraError(Exception):
    """Base class for every WeKnora integration error."""


class WeKnoraConfigurationError(WeKnoraError):
    """Raised when WeKnora is not (or is badly) configured."""


class WeKnoraUnavailableError(WeKnoraError):
    """Raised when WeKnora is unreachable, timed out, or otherwise down."""


class WeKnoraContractError(WeKnoraError):
    """Raised when the WeKnora API returns a shape that does not match the
    assumed contract. The caller must NOT fake success — this must surface."""


class UnsupportedOperationError(WeKnoraError):
    """Raised when the current mode/backend does not support a capability."""
