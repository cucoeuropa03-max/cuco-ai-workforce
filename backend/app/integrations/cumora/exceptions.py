"""Exceptions for the Cumora integration layer."""
from __future__ import annotations


class CumoraError(Exception):
    """Base class for Cumora integration errors."""


class CumoraConfigurationError(CumoraError):
    """Cumora is not (or is badly) configured."""


class CumoraUnavailableError(CumoraError):
    """Cumora is unreachable / timed out / down."""


class CumoraContractError(CumoraError):
    """Cumora returned a shape that does not match the assumed contract."""


class UnsupportedOperationError(CumoraError):
    """The current mode/backend does not support a capability."""


class WebhookSignatureError(CumoraError):
    """Webhook signature verification failed."""
