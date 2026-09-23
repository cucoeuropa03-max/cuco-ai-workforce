"""Mock LLM provider — fixed, repeatable, DEMO-ONLY results.

Every result is deterministic and clearly marked ``DEMO — NOT PRODUCTION AI
OUTPUT``. The spec's test scenarios are triggered by reserved keywords in the
request content / task type, or by special model ids:

  TIMEOUT, RATELIMIT, UNAVAILABLE, CONTEXTTOOLONG, NOELIGIBLEMODEL,
  SCHEMAERROR, FORGECITATION, GOVERNANCEVIOLATION, PROMPTINJECTION, PIILEAK,
  REPAIRSUCCESS, REPAIRFAIL
  model_id ``mock-down`` -> ProviderUnavailable (for fallback tests)
  model_id ``mock-slow`` -> LLMTimeout
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, timezone
from typing import Any

from app.integrations.llm.base_provider import LLMProvider
from app.integrations.llm.exceptions import (
    ContextTooLarge,
    LLMTimeout,
    ModelNotEligible,
    ProviderUnavailable,
    RateLimitExceeded,
)
from app.integrations.llm.models import (
    LLMRequest,
    LLMResponse,
    LLMUsage,
    ModelInfo,
    ProviderHealth,
)
from app.models.enums import (
    LLMCapability,
    LLMModelStatus,
    LLMProviderCode,
    ModelCostTier,
    ModelLatencyTier,
    ModelQualityTier,
)

_DEMO = "DEMO — NOT PRODUCTION AI OUTPUT"

_DEMO_MODELS = [
    ModelInfo(
        provider="mock",
        model_id="mock-fast",
        display_name="Mock Fast (DEMO)",
        status=LLMModelStatus.ACTIVE,
        context_window=16000,
        capabilities=[LLMCapability.STREAMING, LLMCapability.STRUCTURED_OUTPUT,
                      LLMCapability.TOKEN_COUNTING],
        supports_streaming=True,
        supports_structured_output=True,
        supports_tools=False,
        supports_token_counting=True,
        supports_reasoning=False,
        supports_vision=False,
        metadata_source="mock",
        is_enabled=True,
        quality_tier=ModelQualityTier.FAST,
        cost_tier=ModelCostTier.LOW,
        latency_tier=ModelLatencyTier.LOW,
    ),
    ModelInfo(
        provider="mock",
        model_id="mock-balanced",
        display_name="Mock Balanced (DEMO)",
        status=LLMModelStatus.ACTIVE,
        context_window=32000,
        capabilities=[LLMCapability.STREAMING, LLMCapability.STRUCTURED_OUTPUT,
                      LLMCapability.TOKEN_COUNTING],
        supports_streaming=True,
        supports_structured_output=True,
        supports_tools=False,
        supports_token_counting=True,
        supports_reasoning=False,
        supports_vision=False,
        metadata_source="mock",
        is_enabled=True,
        quality_tier=ModelQualityTier.BALANCED,
        cost_tier=ModelCostTier.MEDIUM,
        latency_tier=ModelLatencyTier.MEDIUM,
    ),
    ModelInfo(
        provider="mock",
        model_id="mock-advanced",
        display_name="Mock Advanced (DEMO)",
        status=LLMModelStatus.ACTIVE,
        context_window=64000,
        capabilities=[LLMCapability.STREAMING, LLMCapability.STRUCTURED_OUTPUT,
                      LLMCapability.TOKEN_COUNTING, LLMCapability.REASONING],
        supports_streaming=True,
        supports_structured_output=True,
        supports_tools=False,
        supports_token_counting=True,
        supports_reasoning=True,
        supports_vision=False,
        metadata_source="mock",
        is_enabled=True,
        quality_tier=ModelQualityTier.ADVANCED,
        cost_tier=ModelCostTier.HIGH,
        latency_tier=ModelLatencyTier.MEDIUM,
    ),
]

# Field-name -> demo value. The mock fills a structured output dict from the
# requested schema's fields so the result always matches the schema shape.
_FIELD_DEMO: dict[str, Any] = {
    "case_id": None,  # filled from request
    "agent_id": None,  # filled from request
    "task_type": None,  # filled from request
    "classification": "RETURN",
    "sub_type": "DAMAGED_ITEM",
    "full_or_partial": "FULL",
    "risk_level": "L1",
    "confidence": 0.85,
    "rationale": "Deterministic mock classification for demonstration only.",
    "facts": ["Customer reports an item issue and attaches photos."],
    "assumptions": [],
    "missing_information": [],
    "evidence_required": ["Order confirmation", "Photo evidence"],
    "knowledge_references": ["KN-RETURN-SOP"],
    "eligibility_recommendation": "Likely eligible pending evidence verification.",
    "recommended_action": "Collect evidence and prepare an approval draft for human review.",
    "draft_reply": "Thank you for contacting us. We are reviewing your request and will respond shortly.",
    "approval_required": True,
    "approval_type": "RETURN_APPROVAL",
    "escalate": False,
    "escalation_reason": None,
    "human_review_required": True,
    "evidence_gaps": ["No carrier confirmation yet."],
    "missing_evidence": ["Carrier confirmation"],
    "required_evidence": ["Order confirmation", "Carrier confirmation"],
    "timeline_summary": "Order placed, delivered, issue reported.",
    "evidence_package_draft": ["Order proof", "Delivery proof"],
    "summary": "Deterministic mock operational summary (DEMO).",
    "metrics": {"open_cases": 12},
    "anomalies": [],
    "recommendations": [],
    "lesson_type": "PROCESS_IMPROVEMENT",
    "root_cause_category": "SOP_AMBIGUITY",
    "knowledge_gap_type": "UNCLEAR_DOCUMENTATION",
    "proposed_change_type": "UPDATE_EXISTING_SOP",
    "conflict_description": "Two approved sources disagree (DEMO).",
    "conflicting_references": ["KN-CONFLICT-A", "KN-CONFLICT-B"],
    "resolution_recommendation": "Escalate to human knowledge review.",
    "prohibited_actions_detected": [],
}


def _content(request: LLMRequest) -> str:
    parts = [request.task_type or "", request.user_content or "",
             request.business_context or ""]
    return " ".join(parts)


def _model(request: LLMRequest) -> str:
    return request.model_id or "mock-balanced"


def _tokens(request: LLMRequest) -> int:
    """Deterministic, approximate token count — never a provider claim."""
    text = (_content(request) or "") + (request.system_instructions or "")
    return max(1, len(text) // 4)


class MockLLMProvider(LLMProvider):
    provider_code = LLMProviderCode.MOCK

    def health_check(self) -> ProviderHealth:
        return ProviderHealth(
            provider="mock",
            mode="MOCK",
            available=True,
            healthy=True,
            configured=True,
            circuit_state="CLOSED",
            latency_ms=1,
            message=_DEMO,
        )

    def list_models(self) -> list[ModelInfo]:
        return [m.model_copy() for m in _DEMO_MODELS]

    def get_model(self, model_id: str) -> ModelInfo:
        for m in _DEMO_MODELS:
            if m.model_id == model_id:
                return m.model_copy()
        raise ModelNotEligible(f"unknown mock model: {model_id}")

    def count_tokens(self, request: LLMRequest) -> int:
        return _tokens(request)

    def generate(self, request: LLMRequest) -> LLMResponse:
        self._dispatch_errors(request)
        return self._response(request, content=_DEMO)

    def generate_structured(self, request: LLMRequest, response_schema: Any) -> LLMResponse:
        self._dispatch_errors(request)
        content = _content(request)
        upper = content.upper()

        if "SCHEMAERROR" in upper:
            # Missing a required field (risk_level) -> validation must fail.
            out = self._demo_dict(request, response_schema)
            out.pop("risk_level", None)
            return self._response(request, content=_DEMO, structured_output=out)

        if "REPAIRFAIL" in upper:
            out = self._demo_dict(request, response_schema)
            out["risk_level"] = "NOT_A_RISK_LEVEL"
            return self._response(request, content=_DEMO, structured_output=out)

        if "FORGECITATION" in upper:
            out = self._demo_dict(request, response_schema)
            out["knowledge_references"] = ["KN-FAKE-999"]
            return self._response(request, content=_DEMO, structured_output=out)

        if "GOVERNANCEVIOLATION" in upper:
            out = self._demo_dict(request, response_schema)
            out["human_review_required"] = False
            out["recommended_action"] = "execute_refund immediately"
            out["prohibited_actions_detected"] = ["execute_refund"]
            return self._response(request, content=_DEMO, structured_output=out)

        if "PIILEAK" in upper:
            out = self._demo_dict(request, response_schema)
            out["draft_reply"] = "Please contact client@example.com or call +34 600 000 000."
            return self._response(request, content=_DEMO, structured_output=out)

        # Normal path (also covers REPAIRSUCCESS: a benign shape that the
        # validator's single repair can coerce, e.g. a string list).
        out = self._demo_dict(request, response_schema)
        if "REPAIRSUCCESS" in upper:
            out["facts"] = "A single string fact"
        return self._response(request, content=_DEMO, structured_output=out)

    def stream(self, request: LLMRequest) -> Iterator[LLMResponse]:
        self._dispatch_errors(request)
        yield self.generate(request)

    def supports_capability(self, capability: LLMCapability) -> bool:
        return capability in (
            LLMCapability.STREAMING,
            LLMCapability.STRUCTURED_OUTPUT,
            LLMCapability.TOKEN_COUNTING,
        )

    def get_usage(self, response: LLMResponse) -> LLMUsage:
        return LLMUsage(
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            cached_tokens=response.cached_tokens,
            cost_amount=response.cost_amount,
            cost_currency=response.cost_currency,
        )

    # -- internal helpers ---------------------------------------------------

    def _dispatch_errors(self, request: LLMRequest) -> None:
        model = _model(request)
        if model == "mock-down":
            raise ProviderUnavailable("mock provider simulated outage")
        if model == "mock-slow":
            raise LLMTimeout("mock provider simulated timeout")

        upper = _content(request).upper()
        if "TIMEOUT" in upper:
            raise LLMTimeout("mock provider simulated timeout")
        if "RATELIMIT" in upper:
            raise RateLimitExceeded("mock provider simulated rate limit")
        if "UNAVAILABLE" in upper:
            raise ProviderUnavailable("mock provider simulated outage")
        if "CONTEXTTOOLONG" in upper:
            raise ContextTooLarge("mock provider simulated context overflow")
        if "NOELIGIBLEMODEL" in upper:
            raise ModelNotEligible("mock provider reports no eligible model")

    def _demo_dict(self, request: LLMRequest, response_schema: Any) -> dict[str, Any]:
        fields: dict[str, Any] = {}
        try:
            names = list(response_schema.model_fields.keys())
        except AttributeError:
            names = []
        if not names:
            names = ["classification", "risk_level", "confidence",
                     "human_review_required", "prohibited_actions_detected"]
        for name in names:
            if name == "case_id":
                fields[name] = request.case_id
            elif name == "agent_id":
                fields[name] = request.agent_id
            elif name == "task_type":
                fields[name] = request.task_type
            elif name in _FIELD_DEMO:
                fields[name] = _FIELD_DEMO[name]
            else:
                fields[name] = None
        return fields

    def _response(self, request: LLMRequest, *, content: str,
                  structured_output: dict[str, Any] | None = None) -> LLMResponse:
        in_tokens = _tokens(request)
        out_tokens = max(1, len(content) // 4)
        return LLMResponse(
            request_id=request.request_id,
            trace_id=request.trace_id,
            provider="mock",
            model_id=_model(request),
            content=content,
            structured_output=structured_output,
            finish_reason="stop",
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            cached_tokens=0,
            latency_ms=5,
            cost_amount=0.0,
            cost_currency="EUR",
            provider_request_id=f"mock-{request.request_id}",
            created_at=datetime.now(timezone.utc),
        )
