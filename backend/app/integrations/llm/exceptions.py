"""Exceptions raised by the LLM integration layer.

The service layer catches these and maps them to safe degradation states — it
never fabricates a successful result when a provider misbehaves, and it never
surfaces raw provider secrets to the browser.
"""
from __future__ import annotations


class LLMError(Exception):
    """Base class for every LLM integration error."""


class LLMConfigurationError(LLMError):
    """Raised when the LLM layer is not (or is badly) configured."""


class ProviderUnavailable(LLMError):
    """Raised when a provider is unreachable, down, or otherwise unavailable."""


class ModelUnavailable(LLMError):
    """Raised when a specific model does not exist or is not currently served."""


class ModelNotEligible(LLMError):
    """Raised when a model exists but is not eligible for the requested task."""


class RateLimitExceeded(LLMError):
    """Raised on provider 429 / rate-limit responses."""


class LLMTimeout(LLMError):
    """Raised when a provider call exceeds the configured timeout."""


class SchemaValidationFailed(LLMError):
    """Raised when a structured output fails schema validation."""


class CitationValidationFailed(LLMError):
    """Raised when a model cites a knowledge reference it must not / cannot."""


class GovernanceViolation(LLMError):
    """Raised when a model output attempts a forbidden business action."""


class PromptInjectionDetected(LLMError):
    """Raised when untrusted content attempts to override system policy."""


class PIIValidationFailed(LLMError):
    """Raised when sensitive data remains in a payload that must be minimized."""


class BudgetLimitExceeded(LLMError):
    """Raised when a configured budget policy blocks a request."""


class ContextTooLarge(LLMError):
    """Raised when a request exceeds the model's context window."""


class UnsupportedCapability(LLMError):
    """Raised when a provider/model does not support a requested capability."""


class NoReliableKnowledge(LLMError):
    """Raised when no approved knowledge is available to ground reasoning."""


class KnowledgeConflict(LLMError):
    """Raised when retrieved approved knowledge sources conflict."""
