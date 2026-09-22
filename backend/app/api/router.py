"""Aggregates all API routers into a single router."""
from fastapi import APIRouter

from app.api.endpoints import (
    approvals,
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

api_router.include_router(health.router)
api_router.include_router(dashboard.router)
api_router.include_router(employees.router)
api_router.include_router(cases.router)
api_router.include_router(approvals.router)
api_router.include_router(tasks.router)
api_router.include_router(knowledge.router)
api_router.include_router(learning.router)
api_router.include_router(settings.router)
