"""LLM Intelligence Layer API — /api/v1/llm/*."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.llm import (
    LLMHealthSummaryRead,
    LLMModelRead,
    LLMModelUpdate,
    LLMProviderRead,
    LLMSafetyEventRead,
    LLMTraceRead,
    LLMUsageRead,
    LLMUsageSummary,
    PromptTemplateCreate,
    PromptTemplateRead,
    PromptTemplateUpdate,
    RoutingPolicyCreate,
    RoutingPolicyRead,
    RoutingPolicyUpdate,
)
from app.services.llm_service import LLMService

router = APIRouter(prefix="/llm", tags=["llm"])


def _svc() -> LLMService:
    return LLMService()


@router.get("/providers", response_model=list[LLMProviderRead])
def list_providers(db: Session = Depends(get_db)) -> list[LLMProviderRead]:
    return _svc().list_providers(db)


@router.get("/providers/{provider}/health", response_model=LLMProviderRead)
def provider_health(provider: str) -> LLMProviderRead:
    return _svc().provider_health(provider)


@router.post("/providers/{provider}/test", response_model=LLMProviderRead)
def test_provider(provider: str) -> LLMProviderRead:
    return _svc().test_provider(provider)


@router.get("/health", response_model=LLMHealthSummaryRead)
def llm_health() -> LLMHealthSummaryRead:
    return _svc().health_summary()


@router.get("/models", response_model=list[LLMModelRead])
def list_models(db: Session = Depends(get_db)) -> list[LLMModelRead]:
    return _svc().list_models(db)


@router.post("/models/refresh")
def refresh_models(db: Session = Depends(get_db),
                   provider: str | None = Query(default=None)) -> dict:
    return _svc().refresh_models(db, provider)


@router.get("/models/{model_id}", response_model=LLMModelRead)
def get_model(model_id: int, db: Session = Depends(get_db)) -> LLMModelRead:
    return _svc().get_model(db, model_id)


@router.put("/models/{model_id}/configuration", response_model=LLMModelRead)
def update_model(model_id: int, body: LLMModelUpdate,
                 db: Session = Depends(get_db)) -> LLMModelRead:
    return _svc().update_model(db, model_id, **body.model_dump(exclude_none=True))


@router.get("/routing-policies", response_model=list[RoutingPolicyRead])
def list_policies(db: Session = Depends(get_db)) -> list[RoutingPolicyRead]:
    return _svc().list_policies(db)


@router.post("/routing-policies", response_model=RoutingPolicyRead)
def create_policy(body: RoutingPolicyCreate,
                  db: Session = Depends(get_db)) -> RoutingPolicyRead:
    return _svc().create_policy(db, body)


@router.put("/routing-policies/{policy_id}", response_model=RoutingPolicyRead)
def update_policy(policy_id: int, body: RoutingPolicyUpdate,
                  db: Session = Depends(get_db)) -> RoutingPolicyRead:
    return _svc().update_policy(db, policy_id, body)


@router.get("/prompt-templates", response_model=list[PromptTemplateRead])
def list_prompt_templates(db: Session = Depends(get_db)) -> list[PromptTemplateRead]:
    return _svc().list_prompt_templates(db)


@router.get("/prompt-templates/{template_id}", response_model=PromptTemplateRead)
def get_prompt_template(template_id: int,
                        db: Session = Depends(get_db)) -> PromptTemplateRead:
    return _svc().get_prompt_template(db, template_id)


@router.post("/prompt-templates", response_model=PromptTemplateRead)
def create_prompt_template(body: PromptTemplateCreate,
                           db: Session = Depends(get_db)) -> PromptTemplateRead:
    return _svc().create_prompt_template(db, body)


@router.put("/prompt-templates/{template_id}", response_model=PromptTemplateRead)
def update_prompt_template(template_id: int, body: PromptTemplateUpdate,
                           db: Session = Depends(get_db)) -> PromptTemplateRead:
    return _svc().update_prompt_template(db, template_id, body)


@router.post("/prompt-templates/{template_id}/submit-review",
             response_model=PromptTemplateRead)
def submit_prompt_review(template_id: int,
                         db: Session = Depends(get_db)) -> PromptTemplateRead:
    return _svc().submit_prompt_review(db, template_id)


@router.get("/traces", response_model=list[LLMTraceRead])
def list_traces(skip: int = 0, limit: int = 50,
                db: Session = Depends(get_db)) -> list[LLMTraceRead]:
    return _svc().list_traces(db, skip=skip, limit=limit)


@router.get("/traces/{trace_id}", response_model=LLMTraceRead)
def get_trace(trace_id: int, db: Session = Depends(get_db)) -> LLMTraceRead:
    return _svc().get_trace(db, trace_id)


@router.get("/usage", response_model=list[LLMUsageRead])
def list_usage(skip: int = 0, limit: int = 50,
               db: Session = Depends(get_db)) -> list[LLMUsageRead]:
    return _svc().list_usage(db, skip=skip, limit=limit)


@router.get("/usage-summary", response_model=LLMUsageSummary)
def usage_summary(db: Session = Depends(get_db)) -> LLMUsageSummary:
    return _svc().usage_summary(db)


@router.get("/safety-events", response_model=list[LLMSafetyEventRead])
def list_safety_events(skip: int = 0, limit: int = 50,
                       db: Session = Depends(get_db)) -> list[LLMSafetyEventRead]:
    return _svc().list_safety_events(db, skip=skip, limit=limit)
