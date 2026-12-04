"""Aggregates all API routers."""
from fastapi import APIRouter

from app.core.config import settings as app_settings
from app.api.endpoints import (
    agent_office,
    agents,
    approvals,
    audit,
    cases,
    cumora,
    customer_service,
    dashboard,
    dashboard_v1,
    employees,
    execution,
    health,
    human_hub,
    integrations_weknora,
    knowledge,
    knowledge_admin,
    knowledge_proposals,
    learning,
    learning_metrics,
    lessons,
    llm,
    llm_cases,
    marketplace,
    operations,
    outbox,
    settings,
    sla,
    tasks,
    workflows,
)

api_router = APIRouter()
_FULL_PLATFORM = app_settings.module_enabled("all")

# Health check is always public so container health probes work.
api_router.include_router(health.router)

# Customer-service workbench — the only module exposed on agent.tiojose.es.
api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(customer_service.router)

if _FULL_PLATFORM:
    api_router.include_router(dashboard.router)
    api_router.include_router(employees.router)
    api_router.include_router(settings.router)

    # Phase 1: Case Management Engine.
    api_v1.include_router(cases.router)
    api_v1.include_router(tasks.router)
    api_v1.include_router(audit.router)
    # Phase 2: AI Organization Layer.
    api_v1.include_router(agents.router)
    # Phase 3: Approval Center.
    api_v1.include_router(approvals.router)
    # Phase 4: WeKnora Knowledge Integration.
    api_v1.include_router(knowledge.router)
    api_v1.include_router(knowledge_admin.router)
    api_v1.include_router(integrations_weknora.router)
    # Phase 5: AI Workflow Engine.
    api_v1.include_router(workflows.router)
    api_v1.include_router(sla.router)
    # Phase 6: Controlled Learning System.
    api_v1.include_router(learning.router)
    api_v1.include_router(lessons.router)
    api_v1.include_router(knowledge_proposals.router)
    api_v1.include_router(learning_metrics.router)
    # Phase 7: Cumora Agent Office & Executive Dashboard.
    api_v1.include_router(cumora.router)
    api_v1.include_router(agent_office.router)
    api_v1.include_router(dashboard_v1.router)
    api_v1.include_router(outbox.router)
    # Phase 8: LLM Intelligence Layer.
    api_v1.include_router(llm.router)
    api_v1.include_router(llm_cases.router)
    # Phase 9: Human Interaction Hub.
    api_v1.include_router(human_hub.router)
    # Phase 10: Execution Governance Layer.
    api_v1.include_router(execution.router)
    # Phase 11: Marketplace Interaction Layer.
    api_v1.include_router(marketplace.router)
    # Phase 12: Autonomous Operations Center.
    api_v1.include_router(operations.router)

api_router.include_router(api_v1)
