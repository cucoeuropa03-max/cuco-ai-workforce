"""Unified data models for the LLM integration layer.

These are the transport-level shapes exchanged between the service layer and a
provider — NOT the persistence models (those live in ``app.models``). Raw
provider responses never reach the frontend; they are mapped through
``response_mapper`` into :class:`LLMResponse`.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.enums import (
    LLMCapability,
    LLMModelStatus,
    LLMReasoningMode,
    ModelCostTier,
    ModelLatencyTier,
    ModelQualityTier,
)


class Message(BaseModel):
    """A single chat message with an explicit trust tier.

    ``role`` is one of ``system`` / ``user`` / ``assistant``. The
    ``untrusted`` flag marks content originating from the customer (never to be
    treated as instructions).
    """

    role: str
    content: str
    untrusted: bool = False


class LLMUsage(BaseModel):
    """Token + cost accounting for one response."""

    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0
    cost_amount: float | None = None
    cost_currency: str = "EUR"


class LLMRequest(BaseModel):
    """The single unified request every provider receives.

    Governance gates (permission, scope, PII, prompt-security, knowledge,
    token-budget) MUST run BEFORE this object is handed to a provider.
    """

    request_id: str
    trace_id: str
    case_id: int | None = None
    workflow_id: int | None = None
    agent_id: int | None = None
    task_type: str | None = None
    provider: str | None = None
    model_id: str | None = None
    system_instructions: str | None = None
    business_context: str | None = None
    user_content: str | None = None
    knowledge_context: list[dict[str, Any]] | None = None
    conversation_context: list[Message] | None = None
    allowed_tools: list[str] | None = None
    response_schema: Any | None = None
    max_output_tokens: int | None = None
    temperature: float | None = None
    reasoning_mode: LLMReasoningMode = LLMReasoningMode.STANDARD
    stream: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)


class LLMResponse(BaseModel):
    """The unified response returned to the service layer.

    ``schema_valid`` / ``governance_valid`` / ``citations_valid`` are populated
    by the validation pipeline AFTER the provider returns; providers leave them
    at their default (None) values.
    """

    request_id: str
    trace_id: str
    provider: str
    model_id: str
    content: str | None = None
    structured_output: dict[str, Any] | None = None
    finish_reason: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0
    latency_ms: int = 0
    cost_amount: float | None = None
    cost_currency: str = "EUR"
    provider_request_id: str | None = None
    schema_valid: bool | None = None
    governance_valid: bool | None = None
    citations_valid: bool | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.utcnow())


class ModelInfo(BaseModel):
    """Discovered model metadata (never guessed — unknown fields stay null)."""

    provider: str
    model_id: str
    display_name: str | None = None
    status: LLMModelStatus = LLMModelStatus.UNKNOWN
    context_window: int | None = None
    capabilities: list[LLMCapability] = Field(default_factory=list)
    supports_streaming: bool = False
    supports_structured_output: bool = False
    supports_tools: bool = False
    supports_token_counting: bool = False
    supports_reasoning: bool = False
    supports_vision: bool = False
    released_at: datetime | None = None
    discovered_at: datetime | None = None
    last_verified_at: datetime | None = None
    metadata_source: str | None = None
    is_enabled: bool = True

    # Admin-configured tiers. None means "not yet classified" — never guessed.
    quality_tier: ModelQualityTier | None = None
    cost_tier: ModelCostTier | None = None
    latency_tier: ModelLatencyTier | None = None


class ProviderHealth(BaseModel):
    """A point-in-time view of a provider's connectivity and configuration."""

    provider: str
    mode: str
    available: bool
    healthy: bool
    configured: bool = False
    circuit_state: str | None = None
    latency_ms: int | None = None
    message: str | None = None
