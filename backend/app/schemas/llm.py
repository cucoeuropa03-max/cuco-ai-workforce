"""Pydantic schemas for the Phase 8 LLM API. No schema ever carries an API key
or any other secret."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.enums import (
    LLMTraceStatus,
    ModelCostTier,
    ModelLatencyTier,
    ModelQualityTier,
    PromptTemplateStatus,
)


class LLMProviderRead(BaseModel):
    provider: str
    mode: str
    available: bool
    healthy: bool
    configured: bool
    enabled: bool = True
    circuit_state: str | None = None
    base_url_configured: bool = False
    api_key_configured: bool = False
    priority: int = 0
    last_health_check_at: datetime | None = None
    last_error_code: str | None = None
    message: str | None = None


class LLMModelRead(BaseModel):
    id: int
    provider_code: str
    model_id: str
    display_name: str | None = None
    enabled: bool
    quality_tier: ModelQualityTier | None = None
    cost_tier: ModelCostTier | None = None
    latency_tier: ModelLatencyTier | None = None
    max_input_tokens: int | None = None
    max_output_tokens: int | None = None
    supports_structured_output: bool = False
    supports_tools: bool = False
    supports_streaming: bool = False
    fallback_model_id: str | None = None
    allowed_agents: list[str] | None = None
    allowed_task_types: list[str] | None = None
    priority: int = 0


class LLMModelUpdate(BaseModel):
    enabled: bool | None = None
    quality_tier: ModelQualityTier | None = None
    cost_tier: ModelCostTier | None = None
    latency_tier: ModelLatencyTier | None = None
    fallback_model_id: str | None = None
    allowed_agents: list[str] | None = None
    allowed_task_types: list[str] | None = None
    priority: int | None = None
    max_output_tokens: int | None = None


class RoutingPolicyCreate(BaseModel):
    agent_id: int | None = None
    task_type: str
    primary_provider: str | None = None
    primary_model_id: str | None = None
    fallback_provider: str | None = None
    fallback_model_id: str | None = None
    required_capabilities: list[str] = Field(default_factory=list)
    max_input_tokens: int | None = None
    max_output_tokens: int | None = None
    temperature: float | None = None
    structured_output_required: bool = True
    knowledge_required: bool = True
    human_review_required: bool = True
    enabled: bool = True


class RoutingPolicyUpdate(RoutingPolicyCreate):
    pass


class RoutingPolicyRead(RoutingPolicyCreate):
    id: int
    version: int
    reasoning_mode: str = "STANDARD"


class PromptTemplateCreate(BaseModel):
    template_code: str
    name: str
    description: str | None = None
    task_type: str
    language: str = "es"
    system_template: str
    output_schema: str | None = None
    is_demo: bool = False


class PromptTemplateUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    system_template: str | None = None
    output_schema: str | None = None


class PromptTemplateRead(BaseModel):
    id: int
    template_code: str
    name: str
    description: str | None = None
    task_type: str
    language: str
    template_version: str
    status: PromptTemplateStatus
    system_template: str
    output_schema: str | None = None
    is_demo: bool
    approved_by: str | None = None
    effective_at: datetime | None = None
    created_at: datetime
    version: int


class LLMTraceRead(BaseModel):
    id: int
    trace_id: str
    request_id: str
    case_id: int | None = None
    agent_id: int | None = None
    task_type: str | None = None
    provider: str | None = None
    model_id: str | None = None
    prompt_template_version: str | None = None
    schema_valid: bool | None = None
    governance_valid: bool | None = None
    citations_valid: bool | None = None
    security_flags: list[str] | None = None
    fallback_chain: list[str] | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    status: LLMTraceStatus
    error_code: str | None = None


class LLMUsageRead(BaseModel):
    id: int
    request_id: str
    trace_id: str
    provider: str
    model_id: str
    agent_id: int | None = None
    case_id: int | None = None
    task_type: str | None = None
    input_tokens: int
    output_tokens: int
    cached_tokens: int
    estimated_cost: float | None = None
    currency: str
    latency_ms: int
    status: str
    fallback_used: bool


class LLMUsageSummary(BaseModel):
    requests: int
    input_tokens: int
    output_tokens: int
    estimated_cost: float | None


class LLMSafetyEventRead(BaseModel):
    id: int
    trace_id: str | None = None
    request_id: str | None = None
    case_id: int | None = None
    agent_id: int | None = None
    event_type: str
    severity: str
    description: str
    created_at: datetime


class LLMHealthSummaryRead(BaseModel):
    providers: list[LLMProviderRead]
    open_circuit_count: int
    total_providers: int
    healthy_providers: int
