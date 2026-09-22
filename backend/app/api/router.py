"""Aggregates all API routers."""
from fastapi import APIRouter

from app.api.endpoints import (
    agents,
    approvals,
    audit,
    cases,
    dashboard,
    employees,
    health,
    knowledge,
    learning,
    settings,
    tasks,
)

api_router = APIRouter()

# Health check and Phase 0 placeholder routes (future phases).
api_router.include_router(health.router)
api_router.include_router(dashboard.router)
api_router.include_router(employees.router)
api_router.include_router(knowledge.router)
api_router.include_router(learning.router)
api_router.include_router(settings.router)

# Phase 1: Case Management Engine.
api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(cases.router)
api_v1.include_router(tasks.router)
api_v1.include_router(audit.router)
# Phase 2: AI Organization Layer.
api_v1.include_router(agents.router)
# Phase 3: Approval Center.
api_v1.include_router(approvals.router)
api_router.include_router(api_v1)
