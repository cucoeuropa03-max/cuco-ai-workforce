"""Marketplace Interaction Service (Phase 11).

Generic platform abstraction. A skill invocation creates a structured execution
request that routes through the Phase 10 Execution Governance layer — the
marketplace layer NEVER executes an action directly.
"""
from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import yaml
from sqlalchemy.orm import Session

from app.models.enums import MarketplaceChangeType, MarketplaceHealthStatus, MarketplacePlatform
from app.models.marketplace_change_event import MarketplaceChangeEvent
from app.repositories.marketplace import (
    MarketplaceChangeEventRepository,
    MarketplaceProfileRepository,
    MarketplaceSkillRepository,
)
from app.services.audit import AuditService
from app.services.errors import NotFoundError
from app.services.execution_governance_service import ExecutionGovernanceService

_CONFIG_DIR = Path(__file__).resolve().parents[3] / "knowledge" / "config"


@lru_cache(maxsize=1)
def _marketplace_config() -> dict:
    with open(_CONFIG_DIR / "marketplace.yaml", "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


class MarketplaceInteractionService:
    def __init__(
        self,
        profile_repo: MarketplaceProfileRepository | None = None,
        skill_repo: MarketplaceSkillRepository | None = None,
        change_repo: MarketplaceChangeEventRepository | None = None,
        governance: ExecutionGovernanceService | None = None,
        audit_service: AuditService | None = None,
    ) -> None:
        self._profiles = profile_repo or MarketplaceProfileRepository()
        self._skills = skill_repo or MarketplaceSkillRepository()
        self._changes = change_repo or MarketplaceChangeEventRepository()
        self._governance = governance or ExecutionGovernanceService()
        self._audit = audit_service or AuditService()

    # ---- profiles / skills ------------------------------------------------

    def list_profiles(self, db: Session) -> list:
        return self._profiles.list(db)

    def list_skills(self, db: Session) -> list:
        return self._skills.list(db)

    def get_profile(self, db: Session, profile_code: str):
        profile = self._profiles.get_by_code(db, profile_code)
        if profile is None:
            raise NotFoundError("MarketplaceProfile", 0)
        return profile

    # ---- skill invocation (routes through governance) ---------------------

    def invoke_skill(
        self, db: Session, *, skill_code: str, case_id: int | None,
        agent_id: int | None, target_reference: str | None, input_payload: dict | None = None,
    ) -> dict:
        skill = self._skills.get_by_code(db, skill_code)
        if skill is None:
            raise NotFoundError("MarketplaceSkill", 0)

        request = self._governance.create_request(
            db, action_code=skill.action_code, case_id=case_id, agent_id=agent_id,
            platform=skill.platform.value, target_reference=target_reference,
            input_payload=input_payload,
        )
        request = self._governance.evaluate(db, request.id)
        self._audit.record(db, entity_type="marketplace_skill", entity_id=skill.id,
                           action="MARKETPLACE_SKILL_INVOKED",
                           after={"skill_code": skill_code, "action_code": skill.action_code,
                                  "request_id": request.id, "status": request.status.value})
        db.commit()
        return {"skill_code": skill_code, "action_code": skill.action_code,
                "execution_request_id": request.id, "status": request.status.value,
                "risk_level": request.risk_level.value}

    # ---- health ------------------------------------------------------------

    def health(self, db: Session, platform: MarketplacePlatform | None = None) -> dict:
        profiles = self._profiles.list(db)
        result = []
        for profile in profiles:
            if platform is not None and profile.platform != platform:
                continue
            result.append({
                "platform": profile.platform.value,
                "profile_code": profile.profile_code,
                "status": profile.status,
                "health": MarketplaceHealthStatus.HEALTHY.value,
                "skill_count": sum(1 for s in self._skills.list(db) if s.platform == profile.platform),
            })
        return {"profiles": result}

    # ---- change detection --------------------------------------------------

    def record_change(self, db: Session, *, platform: MarketplacePlatform,
                      change_type: MarketplaceChangeType, description: str,
                      page_url: str | None = None, severity: str = "HIGH") -> MarketplaceChangeEvent:
        event = self._changes.create(db, MarketplaceChangeEvent(
            platform=platform, change_type=change_type, description=description,
            page_url=page_url, severity=severity,
            detected_at=datetime.now(timezone.utc),
        ))
        self._audit.record(db, entity_type="marketplace_change_event", entity_id=event.id,
                           action="MARKETPLACE_CHANGE_DETECTED",
                           after={"platform": platform.value, "change_type": change_type.value})
        db.commit()
        return event

    def list_changes(self, db: Session) -> list:
        return self._changes.list(db)
