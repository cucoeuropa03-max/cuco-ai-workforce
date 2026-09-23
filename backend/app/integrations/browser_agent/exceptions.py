"""Exceptions raised by the browser agent adapter."""
from __future__ import annotations


class BrowserAgentError(Exception):
    """Base class for browser agent errors."""


class BrowserAgentUnavailable(BrowserAgentError):
    """Raised when the browser agent is not installed or not reachable."""


class BrowserAgentConfigurationError(BrowserAgentError):
    """Raised when the browser agent is misconfigured."""


class CommandValidationError(BrowserAgentError):
    """Raised when a generated command fails deterministic validation."""


class DomainBlockedError(BrowserAgentError):
    """Raised when a navigation targets a non-whitelisted domain."""


class PageIdentityError(BrowserAgentError):
    """Raised when the page identity does not match the execution plan."""


class StopForHuman(BrowserAgentError):
    """Raised when the browser agent must stop and request human handling
    (MFA, captcha, dangerous button, unexpected page)."""
