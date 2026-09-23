"""Marketplace Interaction API — /api/v1/marketplace/*."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import MarketplaceChangeType, MarketplacePlatform
from app.services.marketplace_service import MarketplaceInteractionService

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
    return {
        "profiles": len(profiles),
        "skills": len(skills),
        "change_alerts": len(changes),
        "platforms": [p.platform.value for p in profiles],
    }
