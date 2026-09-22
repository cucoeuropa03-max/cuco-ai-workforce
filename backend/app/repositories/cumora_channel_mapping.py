"""CumoraChannelMapping persistence."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.cumora_channel_mapping import CumoraChannelMapping


class CumoraChannelMappingRepository(ABC):
    @abstractmethod
    def list(self, db: Session) -> list[CumoraChannelMapping]: ...

    @abstractmethod
    def get_by_code(self, db: Session, code: str) -> CumoraChannelMapping | None: ...

    @abstractmethod
    def upsert(self, db: Session, mapping: CumoraChannelMapping) -> CumoraChannelMapping: ...


class SQLAlchemyCumoraChannelMappingRepository(CumoraChannelMappingRepository):
    def list(self, db: Session) -> list[CumoraChannelMapping]:
        return list(db.scalars(select(CumoraChannelMapping).where(CumoraChannelMapping.deleted_at.is_(None)).order_by(CumoraChannelMapping.id)))

    def get_by_code(self, db: Session, code: str) -> CumoraChannelMapping | None:
        return db.scalar(select(CumoraChannelMapping).where(
            CumoraChannelMapping.channel_code == code, CumoraChannelMapping.deleted_at.is_(None)))

    def upsert(self, db: Session, mapping: CumoraChannelMapping) -> CumoraChannelMapping:
        existing = self.get_by_code(db, mapping.channel_code)
        if existing is None:
            db.add(mapping)
            db.flush()
            return mapping
        existing.display_name = mapping.display_name
        existing.description = mapping.description
        existing.read_only = mapping.read_only
        existing.write_enabled = mapping.write_enabled
        existing.auto_create = mapping.auto_create
        db.add(existing)
        db.flush()
        return existing
