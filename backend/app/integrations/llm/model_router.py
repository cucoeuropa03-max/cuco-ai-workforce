"""Model router — decides which provider/model serves a request.

Routing order (spec section 10):

1. AgentModelPolicy  2. Required capabilities  3. Provider health
4. Model enabled     5. Context capacity       6. Risk level (audit only)
7. Budget policy (enforced upstream)           8. Fallback config

A user message can NEVER override the policy. When no eligible model exists the
router returns ``NO_ELIGIBLE_MODEL`` — the caller must NOT fabricate a business
conclusion.
"""
from __future__ import annotations

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.integrations.llm.provider_registry import ProviderRegistry
from app.models.enums import LLMCircuitState, LLMProviderCode, LLMRouteOutcome
from app.repositories.llm import (
    AgentModelPolicyRepository,
    LLMModelConfigurationRepository,
)

_DEFAULT_MOCK = (LLMProviderCode.MOCK.value, "mock-balanced")


class RouteResult(BaseModel):
    provider: str | None = None
    model_id: str | None = None
    route_reason: str
    fallback_chain: list[str] = []
    human_review_required: bool = True
    policy_id: int | None = None
    configuration_version: int | None = None
    outcome: LLMRouteOutcome = LLMRouteOutcome.ROUTED


class ModelRouter:
    def __init__(
        self,
        registry: ProviderRegistry | None = None,
        policy_repo: AgentModelPolicyRepository | None = None,
        model_repo: LLMModelConfigurationRepository | None = None,
    ) -> None:
        from app.integrations.llm.provider_registry import get_provider_registry

        self._registry = registry or get_provider_registry()
        self._policies = policy_repo or AgentModelPolicyRepository()
        self._models = model_repo or LLMModelConfigurationRepository()

    def route(
        self,
        db: Session,
        *,
        agent_id: int | None,
        task_type: str,
        risk_level: str | None = None,
        input_size: int | None = None,
        required_capabilities: list[str] | None = None,
    ) -> RouteResult:
        policy = self._policies.get_by_agent_task(db, agent_id, task_type) if agent_id else None

        human_review = True
        policy_id: int | None = None
        config_version: int | None = None
        required_caps = required_capabilities

        if policy is not None and policy.enabled:
            human_review = policy.human_review_required
            policy_id = policy.id
            config_version = policy.version
            required_caps = required_caps or (policy.required_capabilities or [])
            primary = (policy.primary_provider, policy.primary_model_id)
            fallback = (policy.fallback_provider, policy.fallback_model_id)
        else:
            # No policy: safe baseline — the mock model, always human-reviewed.
            primary = _DEFAULT_MOCK
            fallback = None

        chain: list[str] = []

        if self._is_eligible(db, primary, input_size, required_caps):
            return RouteResult(
                provider=primary[0],
                model_id=primary[1],
                route_reason="agent_model_policy" if policy else "default_policy",
                fallback_chain=chain,
                human_review_required=human_review,
                policy_id=policy_id,
                configuration_version=config_version,
            )

        if primary[0] and primary[1]:
            chain.append(f"{primary[0]}/{primary[1]}")

        if fallback and fallback[0] and fallback[1]:
            chain.append(f"{fallback[0]}/{fallback[1]}")
            if self._is_eligible(db, fallback, input_size, required_caps):
                return RouteResult(
                    provider=fallback[0],
                    model_id=fallback[1],
                    route_reason="fallback",
                    fallback_chain=chain,
                    human_review_required=True,
                    policy_id=policy_id,
                    configuration_version=config_version,
                )

        return RouteResult(
            route_reason="no_eligible_model",
            fallback_chain=chain,
            human_review_required=True,
            policy_id=policy_id,
            configuration_version=config_version,
            outcome=LLMRouteOutcome.NO_ELIGIBLE_MODEL,
        )

    def _is_eligible(
        self,
        db: Session,
        candidate: tuple[str | None, str | None],
        input_size: int | None,
        required_capabilities: list[str] | None,
    ) -> bool:
        provider_code, model_id = candidate
        if not provider_code or not model_id:
            return False

        # Provider health / circuit.
        try:
            code = LLMProviderCode(provider_code)
        except ValueError:
            return False
        provider = self._registry.get(code)
        if provider is None:
            return False
        if self._registry.circuit_state(code) == LLMCircuitState.OPEN:
            return False

        # Required capabilities (structural output, tools, etc.).
        for cap in required_capabilities or []:
            from app.models.enums import LLMCapability

            try:
                capability = LLMCapability(cap)
            except ValueError:
                return False
            if not provider.supports_capability(capability):
                return False

        # Model enabled + context capacity (when the model is registered).
        model = self._models.get_by_provider_model(db, provider_code, model_id)
        if model is not None:
            if not model.enabled:
                return False
            if input_size and model.max_input_tokens and input_size > model.max_input_tokens:
                return False

        return True
