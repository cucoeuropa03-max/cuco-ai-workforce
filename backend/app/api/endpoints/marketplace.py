"""Marketplace Interaction API — /api/v1/marketplace/*."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import (
    MarketplaceChangeType,
    MarketplaceEventType,
    MarketplacePlatform,
    MarketplaceStateKind,
)
from app.services.marketplace_service import MarketplaceInteractionService
from app.services.marketplace_twin import (
    MarketplaceEventBus,
    MarketplaceTwinService,
    SelectorRegistryService,
    environment,
)
from app.services.marketplace_ops import SessionPoolService, FileExchangeService

router = APIRouter(prefix="/marketplace", tags=["marketplace"])


class InvokeBody(BaseModel):
    case_id: int | None = None
    agent_id: int | None = None
    target_reference: str | None = None
    input_payload: dict | None = None


class ChangeBody(BaseModel):
    platform: MarketplacePlatform
    change_type: MarketplaceChangeType
    description: str
    page_url: str | None = None
    severity: str = "HIGH"


class EventBody(BaseModel):
    event_type: MarketplaceEventType
    platform: MarketplacePlatform
    aggregate_type: str | None = None
    aggregate_id: str | None = None
    payload: dict | None = None


class SessionBody(BaseModel):
    platform: str
    agent_id: int | None = None
    case_id: int | None = None


@router.get("/profiles")
def list_profiles(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {"platform": p.platform.value, "profile_code": p.profile_code, "status": p.status,
         "allowed_actions": p.allowed_actions, "allowed_domains": p.allowed_domains}
        for p in MarketplaceInteractionService().list_profiles(db)
    ]


@router.get("/skills")
def list_skills(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {"skill_code": s.skill_code, "platform": s.platform.value, "domain": s.domain.value,
         "action_code": s.action_code, "description": s.description, "enabled": s.enabled}
        for s in MarketplaceInteractionService().list_skills(db)
    ]


@router.post("/skills/{skill_code}/invoke")
def invoke_skill(skill_code: str, body: InvokeBody, db: Session = Depends(get_db)) -> dict:
    return MarketplaceInteractionService().invoke_skill(
        db, skill_code=skill_code, case_id=body.case_id, agent_id=body.agent_id,
        target_reference=body.target_reference, input_payload=body.input_payload,
    )


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    return MarketplaceInteractionService().health(db)


@router.post("/changes")
def record_change(body: ChangeBody, db: Session = Depends(get_db)) -> dict:
    event = MarketplaceInteractionService().record_change(
        db, platform=body.platform, change_type=body.change_type,
        description=body.description, page_url=body.page_url, severity=body.severity,
    )
    return {"id": event.id, "platform": event.platform.value,
            "change_type": event.change_type.value, "severity": event.severity}


@router.get("/changes")
def list_changes(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {"id": e.id, "platform": e.platform.value, "change_type": e.change_type.value,
         "description": e.description, "severity": e.severity}
        for e in MarketplaceInteractionService().list_changes(db)
    ]


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)) -> dict:
    service = MarketplaceInteractionService()
    profiles = service.list_profiles(db)
    skills = service.list_skills(db)
    changes = service.list_changes(db)
    twin = MarketplaceTwinService()
    return {
        "profiles": len(profiles),
        "skills": len(skills),
        "change_alerts": len(changes),
        "platforms": [p.platform.value for p in profiles],
        "environment": environment().value,
        "twin_states": len(twin.list(db)),
        "sync_lag_seconds": twin.sync_lag(db),
    }


# ---- Digital Twin ---------------------------------------------------------

@router.get("/twin")
def list_twin(platform: str | None = None, state_kind: str | None = None,
              db: Session = Depends(get_db)) -> list[dict]:
    return [
        {"id": s.id, "platform": s.platform.value, "state_kind": s.state_kind.value,
         "reference": s.reference, "status": s.status, "payload": s.payload}
        for s in MarketplaceTwinService().list(db, platform=platform, state_kind=state_kind)
    ]


@router.get("/twin/sync-lag")
def twin_sync_lag(db: Session = Depends(get_db)) -> dict:
    return {"sync_lag_seconds": MarketplaceTwinService().sync_lag(db)}


@router.get("/environment")
def get_environment() -> dict:
    return {"environment": environment().value}


# ---- Event Bus ------------------------------------------------------------

@router.post("/events")
def publish_event(body: EventBody, db: Session = Depends(get_db)) -> dict:
    event = MarketplaceEventBus().publish(
        db, event_type=body.event_type, platform=body.platform,
        aggregate_type=body.aggregate_type, aggregate_id=body.aggregate_id,
        payload=body.payload,
    )
    return {"event_id": event.event_id, "event_type": event.event_type.value, "processed": event.processed}


@router.get("/events")
def list_events(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {"id": e.id, "event_type": e.event_type.value, "platform": e.platform.value,
         "aggregate_id": e.aggregate_id, "processed": e.processed}
        for e in MarketplaceEventBus().list(db)
    ]


# ---- Selector Registry ----------------------------------------------------

@router.get("/selectors")
def list_selectors(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {"id": s.id, "platform": s.platform.value, "page": s.page,
         "selector_key": s.selector_key, "version": s.version, "status": s.status}
        for s in SelectorRegistryService().list(db)
    ]


@router.post("/selectors/refresh")
def refresh_selectors(db: Session = Depends(get_db)) -> dict:
    count = SelectorRegistryService().register_all(db)
    return {"registered": count}


# ---- Session Pool ---------------------------------------------------------

@router.post("/sessions")
def create_session(body: SessionBody, db: Session = Depends(get_db)) -> dict:
    session = SessionPoolService().create_session(
        db, platform=body.platform, agent_id=body.agent_id, case_id=body.case_id)
    return {"id": session.id, "session_code": session.session_code, "status": session.status.value}


@router.get("/sessions")
def list_sessions(db: Session = Depends(get_db)) -> list[dict]:
    from app.repositories.execution import BrowserSessionRepository

    return [
        {"id": s.id, "session_code": s.session_code, "platform": s.platform,
         "status": s.status.value, "case_id": s.case_id}
        for s in BrowserSessionRepository().list(db)
    ]


# ---- File Exchange --------------------------------------------------------

@router.post("/files/validate")
def validate_file(body: dict, db: Session = Depends(get_db)) -> dict:
    return FileExchangeService().validate_import(body.get("filename", ""), body.get("content_hash"))
