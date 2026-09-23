"""Persistence for the Phase 11 Marketplace Interaction Layer."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.marketplace_change_event import MarketplaceChangeEvent
from app.models.marketplace_event import MarketplaceEvent
from app.models.marketplace_profile import MarketplaceProfile
from app.models.marketplace_selector import MarketplaceSelector
from app.models.marketplace_skill import MarketplaceSkill
from app.models.marketplace_state import MarketplaceState


class MarketplaceProfileRepository:
    def list(self, db: Session) -> list[MarketplaceProfile]:
        return list(db.scalars(select(MarketplaceProfile).where(
            MarketplaceProfile.deleted_at.is_(None)).order_by(MarketplaceProfile.id)))

    def get_by_code(self, db: Session, profile_code: str) -> MarketplaceProfile | None:
        return db.scalar(select(MarketplaceProfile).where(
            MarketplaceProfile.profile_code == profile_code,
            MarketplaceProfile.deleted_at.is_(None)))

    def upsert(self, db: Session, profile_code: str, **fields) -> MarketplaceProfile:
        row = self.get_by_code(db, profile_code)
        if row is None:
            row = MarketplaceProfile(profile_code=profile_code, **fields)
            db.add(row)
        else:
            for key, value in fields.items():
                setattr(row, key, value)
        db.flush()
        return row


class MarketplaceSkillRepository:
    def list(self, db: Session) -> list[MarketplaceSkill]:
        return list(db.scalars(select(MarketplaceSkill).where(
            MarketplaceSkill.deleted_at.is_(None)).order_by(MarketplaceSkill.id)))

    def get_by_code(self, db: Session, skill_code: str) -> MarketplaceSkill | None:
        return db.scalar(select(MarketplaceSkill).where(
            MarketplaceSkill.skill_code == skill_code,
            MarketplaceSkill.deleted_at.is_(None)))

    def upsert(self, db: Session, skill_code: str, **fields) -> MarketplaceSkill:
        row = self.get_by_code(db, skill_code)
        if row is None:
            row = MarketplaceSkill(skill_code=skill_code, **fields)
            db.add(row)
        else:
            for key, value in fields.items():
                setattr(row, key, value)
        db.flush()
        return row


class MarketplaceChangeEventRepository:
    def create(self, db: Session, event: MarketplaceChangeEvent) -> MarketplaceChangeEvent:
        db.add(event)
        db.flush()
        return event

    def list(self, db: Session, *, skip: int = 0, limit: int = 50) -> list[MarketplaceChangeEvent]:
        return list(db.scalars(select(MarketplaceChangeEvent).where(
            MarketplaceChangeEvent.deleted_at.is_(None)).order_by(
            MarketplaceChangeEvent.id.desc()).offset(skip).limit(limit)))


class MarketplaceStateRepository:
    def upsert(self, db: Session, platform: str, state_kind: str, reference: str, **fields) -> MarketplaceState:
        row = db.scalar(select(MarketplaceState).where(
            MarketplaceState.platform == platform,
            MarketplaceState.state_kind == state_kind,
            MarketplaceState.reference == reference,
            MarketplaceState.deleted_at.is_(None)))
        if row is None:
            row = MarketplaceState(platform=platform, state_kind=state_kind, reference=reference, **fields)
            db.add(row)
        else:
            for key, value in fields.items():
                setattr(row, key, value)
        db.flush()
        return row

    def list(self, db: Session, *, platform: str | None = None, state_kind: str | None = None) -> list[MarketplaceState]:
        stmt = select(MarketplaceState).where(MarketplaceState.deleted_at.is_(None))
        if platform:
            stmt = stmt.where(MarketplaceState.platform == platform)
        if state_kind:
            stmt = stmt.where(MarketplaceState.state_kind == state_kind)
        return list(db.scalars(stmt.order_by(MarketplaceState.id.desc())))


class MarketplaceEventRepository:
    def create(self, db: Session, event: MarketplaceEvent) -> MarketplaceEvent:
        db.add(event)
        db.flush()
        return event

    def get_by_event_id(self, db: Session, event_id: str) -> MarketplaceEvent | None:
        return db.scalar(select(MarketplaceEvent).where(
            MarketplaceEvent.event_id == event_id, MarketplaceEvent.deleted_at.is_(None)))

    def list(self, db: Session, *, skip: int = 0, limit: int = 50) -> list[MarketplaceEvent]:
        return list(db.scalars(select(MarketplaceEvent).where(
            MarketplaceEvent.deleted_at.is_(None)).order_by(
            MarketplaceEvent.id.desc()).offset(skip).limit(limit)))


class MarketplaceSelectorRepository:
    def list(self, db: Session) -> list[MarketplaceSelector]:
        return list(db.scalars(select(MarketplaceSelector).where(
            MarketplaceSelector.deleted_at.is_(None)).order_by(MarketplaceSelector.id)))

    def upsert(self, db: Session, platform: str, page: str, selector_key: str, **fields) -> MarketplaceSelector:
        row = db.scalar(select(MarketplaceSelector).where(
            MarketplaceSelector.platform == platform,
            MarketplaceSelector.page == page,
            MarketplaceSelector.selector_key == selector_key,
            MarketplaceSelector.deleted_at.is_(None)))
        if row is None:
            row = MarketplaceSelector(platform=platform, page=page, selector_key=selector_key, **fields)
            db.add(row)
        else:
            for key, value in fields.items():
                setattr(row, key, value)
        db.flush()
        return row
