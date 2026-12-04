"""LLM service facade — the application layer for the Phase 8 API.

Thin delegation over the integration layer (provider registry, discovery,
routing) and the persistence repositories. Secrets are never read here: only
configured/not-configured booleans are exposed.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.integrations.llm.health import summarize_health
from app.integrations.llm.model_discovery import ModelDiscoveryService
from app.integrations.llm.model_router import ModelRouter
from app.integrations.llm.provider_registry import ProviderRegistry
from app.models.agent_model_policy import AgentModelPolicy
from app.models.enums import (
    LLMProviderCode,
    LLMReasoningMode,
    PromptTemplateStatus,
)
from app.models.prompt_template import PromptTemplate
from app.repositories.llm import (
    AgentModelPolicyRepository,
    LLMModelConfigurationRepository,
    LLMPricingRepository,
    LLMProviderConfigurationRepository,
    LLMSafetyEventRepository,
    LLMTraceRepository,
    LLMUsageRepository,
    PromptTemplateRepository,
)
from app.schemas.llm import (
    LLMHealthSummaryRead,
    LLMModelRead,
    LLMProviderRead,
    LLMSafetyEventRead,
    LLMTraceRead,
    LLMUsageRead,
    LLMUsageSummary,
    PromptTemplateRead,
    RoutingPolicyRead,
)
from app.services.errors import NotFoundError


class LLMService:
    def __init__(self, registry: ProviderRegistry | None = None) -> None:
        from app.integrations.llm.provider_registry import get_provider_registry

        self._registry = registry or get_provider_registry()
        self._discovery = ModelDiscoveryService(self._registry)
        self._providers = LLMProviderConfigurationRepository()
        self._models = LLMModelConfigurationRepository()
        self._policies = AgentModelPolicyRepository()
        self._prompts = PromptTemplateRepository()
        self._traces = LLMTraceRepository()
        self._usage = LLMUsageRepository()
        self._safety = LLMSafetyEventRepository()

    # ---- providers --------------------------------------------------------

    def list_providers(self, db: Session) -> list[LLMProviderRead]:
        result: list[LLMProviderRead] = []
        for code in self._registry.list_codes():
            health = self._registry.health(code)
            db_config = self._providers.get_by_code(db, code.value)
            result.append(
                LLMProviderRead(
                    provider=code.value,
                    mode=health.mode,
                    available=health.available,
                    healthy=health.healthy,
                    configured=health.configured,
                    enabled=db_config.enabled if db_config else True,
                    circuit_state=health.circuit_state,
                    base_url_configured=self._base_url_configured(code),
                    api_key_configured=self._api_key_configured(code),
                    priority=db_config.priority if db_config else 0,
                    last_health_check_at=db_config.last_health_check_at if db_config else None,
                    last_error_code=db_config.last_error_code if db_config else None,
                    message=health.message,
                )
            )
        return result

    def provider_health(self, provider_code: str) -> LLMProviderRead:
        code = self._coerce_provider(provider_code)
        health = self._registry.health(code)
        return LLMProviderRead(
            provider=code.value,
            mode=health.mode,
            available=health.available,
            healthy=health.healthy,
            configured=health.configured,
            circuit_state=health.circuit_state,
            base_url_configured=self._base_url_configured(code),
            api_key_configured=self._api_key_configured(code),
            message=health.message,
        )

    def test_provider(self, provider_code: str) -> LLMProviderRead:
        return self.provider_health(provider_code)

    def health_summary(self) -> LLMHealthSummaryRead:
        summary = summarize_health(self._registry)
        return LLMHealthSummaryRead(
            providers=[
                LLMProviderRead(
                    provider=h["provider"], mode=h["mode"], available=h["available"],
                    healthy=h["healthy"], configured=h["configured"],
                    circuit_state=h.get("circuit_state"), message=h.get("message"),
                )
                for h in summary.providers
            ],
            open_circuit_count=summary.open_circuit_count,
            total_providers=summary.total_providers,
            healthy_providers=summary.healthy_providers,
        )

    # ---- models -----------------------------------------------------------

    def list_models(self, db: Session) -> list[LLMModelRead]:
        return [self._model_read(m) for m in self._models.list(db)]

    def get_model(self, db: Session, model_pk: int) -> LLMModelRead:
        model = self._models.get(db, model_pk)
        if model is None:
            raise NotFoundError("LLMModelConfiguration", model_pk)
        return self._model_read(model)

    def refresh_models(self, db: Session, provider_code: str | None = None) -> dict:
        codes = [self._coerce_provider(provider_code)] if provider_code else self._registry.list_codes()
        results = []
        for code in codes:
            r = self._discovery.discover(db, code)
            results.append(r.model_dump())
        return {"providers": results}

    def update_model(self, db: Session, model_pk: int, **fields) -> LLMModelRead:
        model = self._models.get(db, model_pk)
        if model is None:
            raise NotFoundError("LLMModelConfiguration", model_pk)
        for key, value in fields.items():
            if value is not None:
                setattr(model, key, value)
        self._models.update(db, model)
        return self._model_read(model)

    # ---- routing policies -------------------------------------------------

    def list_policies(self, db: Session) -> list[RoutingPolicyRead]:
        return [self._policy_read(p) for p in self._policies.list(db)]

    def create_policy(self, db: Session, data) -> RoutingPolicyRead:
        policy = AgentModelPolicy(
            agent_id=data.agent_id,
            task_type=data.task_type,
            primary_provider=data.primary_provider,
            primary_model_id=data.primary_model_id,
            fallback_provider=data.fallback_provider,
            fallback_model_id=data.fallback_model_id,
            required_capabilities=data.required_capabilities,
            max_input_tokens=data.max_input_tokens,
            max_output_tokens=data.max_output_tokens,
            temperature=data.temperature,
            reasoning_mode=LLMReasoningMode.STANDARD,
            structured_output_required=data.structured_output_required,
            knowledge_required=data.knowledge_required,
            human_review_required=data.human_review_required,
            enabled=data.enabled,
        )
        self._policies.create(db, policy)
        return self._policy_read(policy)

    def update_policy(self, db: Session, policy_id: int, data) -> RoutingPolicyRead:
        policy = self._policies.get(db, policy_id)
        if policy is None:
            raise NotFoundError("AgentModelPolicy", policy_id)
        for field in ("primary_provider", "primary_model_id", "fallback_provider",
                      "fallback_model_id", "required_capabilities", "max_input_tokens",
                      "max_output_tokens", "temperature", "structured_output_required",
                      "knowledge_required", "human_review_required", "enabled"):
            value = getattr(data, field)
            if value is not None:
                setattr(policy, field, value)
        self._policies.update(db, policy)
        return self._policy_read(policy)

    def route(self, db: Session, *, agent_id: int | None, task_type: str,
              risk_level: str | None = None) -> dict:
        router = ModelRouter(self._registry, self._policies, self._models)
        result = router.route(db, agent_id=agent_id, task_type=task_type,
                              risk_level=risk_level)
        return result.model_dump()

    # ---- prompt templates -------------------------------------------------

    def list_prompt_templates(self, db: Session) -> list[PromptTemplateRead]:
        return [self._prompt_read(t) for t in self._prompts.list(db)]

    def get_prompt_template(self, db: Session, template_id: int) -> PromptTemplateRead:
        template = self._prompts.get(db, template_id)
        if template is None:
            raise NotFoundError("PromptTemplate", template_id)
        return self._prompt_read(template)

    def create_prompt_template(self, db: Session, data) -> PromptTemplateRead:
        template = PromptTemplate(
            template_code=data.template_code,
            name=data.name,
            description=data.description,
            task_type=data.task_type,
            language=data.language,
            template_version="1",
            status=PromptTemplateStatus.DRAFT,
            system_template=data.system_template,
            output_schema=data.output_schema,
            is_demo=data.is_demo,
            created_by="admin",
        )
        self._prompts.create(db, template)
        return self._prompt_read(template)

    def update_prompt_template(self, db: Session, template_id: int, data) -> PromptTemplateRead:
        template = self._prompts.get(db, template_id)
        if template is None:
            raise NotFoundError("PromptTemplate", template_id)
        if data.name is not None:
            template.name = data.name
        if data.description is not None:
            template.description = data.description
        if data.system_template is not None:
            template.system_template = data.system_template
        if data.output_schema is not None:
            template.output_schema = data.output_schema
        self._prompts.update(db, template)
        return self._prompt_read(template)

    def submit_prompt_review(self, db: Session, template_id: int) -> PromptTemplateRead:
        template = self._prompts.get(db, template_id)
        if template is None:
            raise NotFoundError("PromptTemplate", template_id)
        if template.status != PromptTemplateStatus.DRAFT:
            raise ValueError("only DRAFT templates can be submitted for review")
        template.status = PromptTemplateStatus.UNDER_REVIEW
        self._prompts.update(db, template)
        return self._prompt_read(template)

    def approve_prompt_template(self, db: Session, template_id: int,
                                approved_by: str) -> PromptTemplateRead:
        template = self._prompts.get(db, template_id)
        if template is None:
            raise NotFoundError("PromptTemplate", template_id)
        template.status = PromptTemplateStatus.APPROVED
        template.approved_by = approved_by
        template.effective_at = datetime.now(timezone.utc)
        self._prompts.update(db, template)
        return self._prompt_read(template)

    # ---- traces / usage / safety ------------------------------------------

    def list_traces(self, db: Session, *, skip: int = 0, limit: int = 50) -> list[LLMTraceRead]:
        return [self._trace_read(t) for t in self._traces.list(db, skip=skip, limit=limit)]

    def get_trace(self, db: Session, trace_id: int) -> LLMTraceRead:
        trace = self._traces.get(db, trace_id)
        if trace is None:
            raise NotFoundError("LLMTrace", trace_id)
        return self._trace_read(trace)

    def list_usage(self, db: Session, *, skip: int = 0, limit: int = 50) -> list[LLMUsageRead]:
        return [self._usage_read(u) for u in self._usage.list(db, skip=skip, limit=limit)]

    def usage_summary(self, db: Session) -> LLMUsageSummary:
        agg = self._usage.aggregate(db)
        return LLMUsageSummary(
            requests=agg["requests"],
            input_tokens=agg["input_tokens"],
            output_tokens=agg["output_tokens"],
            estimated_cost=agg["estimated_cost"] if agg["estimated_cost"] else None,
        )

    def list_safety_events(self, db: Session, *, skip: int = 0,
                           limit: int = 50) -> list[LLMSafetyEventRead]:
        return [self._safety_event_read(e) for e in self._safety.list(db, skip=skip, limit=limit)]

    # ---- helpers ----------------------------------------------------------

    def _coerce_provider(self, provider_code: str) -> LLMProviderCode:
        try:
            return LLMProviderCode(provider_code.strip().lower())
        except ValueError as exc:
            raise ValueError(f"unknown provider: {provider_code}") from exc

    def _base_url_configured(self, code: LLMProviderCode) -> bool:
        if code == LLMProviderCode.ANTHROPIC:
            return bool(settings.ANTHROPIC_BASE_URL)
        if code == LLMProviderCode.DEEPSEEK:
            return bool(settings.DEEPSEEK_BASE_URL)
        return False

    def _api_key_configured(self, code: LLMProviderCode) -> bool:
        if code == LLMProviderCode.ANTHROPIC:
            return bool(settings.ANTHROPIC_API_KEY)
        if code == LLMProviderCode.DEEPSEEK:
            return bool(settings.DEEPSEEK_API_KEY)
        return True  # mock needs no key

    @staticmethod
    def _model_read(m) -> LLMModelRead:
        return LLMModelRead(
            id=m.id,
            provider_code=m.provider_code,
            model_id=m.model_id,
            display_name=m.display_name,
            enabled=m.enabled,
            quality_tier=m.quality_tier,
            cost_tier=m.cost_tier,
            latency_tier=m.latency_tier,
            max_input_tokens=m.max_input_tokens,
            max_output_tokens=m.max_output_tokens,
            supports_structured_output=m.supports_structured_output,
            supports_tools=m.supports_tools,
            supports_streaming=m.supports_streaming,
            fallback_model_id=m.fallback_model_id,
            allowed_agents=m.allowed_agents,
            allowed_task_types=m.allowed_task_types,
            priority=m.priority,
        )

    @staticmethod
    def _policy_read(p) -> RoutingPolicyRead:
        return RoutingPolicyRead(
            id=p.id,
            version=p.version,
            agent_id=p.agent_id,
            task_type=p.task_type,
            primary_provider=p.primary_provider,
            primary_model_id=p.primary_model_id,
            fallback_provider=p.fallback_provider,
            fallback_model_id=p.fallback_model_id,
            required_capabilities=p.required_capabilities or [],
            max_input_tokens=p.max_input_tokens,
            max_output_tokens=p.max_output_tokens,
            temperature=p.temperature,
            reasoning_mode=p.reasoning_mode.value,
            structured_output_required=p.structured_output_required,
            knowledge_required=p.knowledge_required,
            human_review_required=p.human_review_required,
            enabled=p.enabled,
        )

    @staticmethod
    def _prompt_read(t) -> PromptTemplateRead:
        return PromptTemplateRead(
            id=t.id,
            template_code=t.template_code,
            name=t.name,
            description=t.description,
            task_type=t.task_type,
            language=t.language,
            template_version=t.template_version,
            status=t.status,
            system_template=t.system_template,
            output_schema=t.output_schema,
            is_demo=t.is_demo,
            approved_by=t.approved_by,
            effective_at=t.effective_at,
            created_at=t.created_at,
            version=t.version,
        )

    @staticmethod
    def _trace_read(t) -> LLMTraceRead:
        return LLMTraceRead(
            id=t.id,
            trace_id=t.trace_id,
            request_id=t.request_id,
            case_id=t.case_id,
            agent_id=t.agent_id,
            task_type=t.task_type,
            provider=t.provider,
            model_id=t.model_id,
            prompt_template_version=t.prompt_template_version,
            schema_valid=t.schema_valid,
            governance_valid=t.governance_valid,
            citations_valid=t.citations_valid,
            security_flags=t.security_flags,
            fallback_chain=t.fallback_chain,
            started_at=t.started_at,
            completed_at=t.completed_at,
            status=t.status,
            error_code=t.error_code,
        )

    @staticmethod
    def _usage_read(u) -> LLMUsageRead:
        return LLMUsageRead(
            id=u.id,
            request_id=u.request_id,
            trace_id=u.trace_id,
            provider=u.provider,
            model_id=u.model_id,
            agent_id=u.agent_id,
            case_id=u.case_id,
            task_type=u.task_type,
            input_tokens=u.input_tokens,
            output_tokens=u.output_tokens,
            cached_tokens=u.cached_tokens,
            estimated_cost=u.estimated_cost,
            currency=u.currency,
            latency_ms=u.latency_ms,
            status=u.status.value,
            fallback_used=u.fallback_used,
        )

    @staticmethod
    def _safety_event_read(e) -> LLMSafetyEventRead:
        return LLMSafetyEventRead(
            id=e.id,
            trace_id=e.trace_id,
            request_id=e.request_id,
            case_id=e.case_id,
            agent_id=e.agent_id,
            event_type=e.event_type.value,
            severity=e.severity,
            description=e.description,
            created_at=e.created_at,
        )
