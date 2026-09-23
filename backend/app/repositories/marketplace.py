"""Persistence for the Phase 11 Marketplace Interaction Layer."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.marketplace_change_event import MarketplaceChangeEvent
from app.models.marketplace_profile import MarketplaceProfile
from app.models.marketplace_skill import MarketplaceSkill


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
