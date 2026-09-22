"""CaseRoom persistence."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.case_room import CaseRoom
from app.models.enums import CaseRoomStatus, SyncStatus


class CaseRoomRepository(ABC):
    @abstractmethod
    def create(self, db: Session, room: CaseRoom) -> CaseRoom: ...

    @abstractmethod
    def get(self, db: Session, room_id: int) -> CaseRoom | None: ...

    @abstractmethod
    def get_by_case(self, db: Session, case_id: int) -> CaseRoom | None: ...

    @abstractmethod
    def get_by_code(self, db: Session, room_code: str) -> CaseRoom | None: ...

    @abstractmethod
    def update(self, db: Session, room: CaseRoom) -> CaseRoom: ...

    @abstractmethod
    def list(self, db: Session, *, skip: int, limit: int, case_id: int | None, status: CaseRoomStatus | None, sync_status: SyncStatus | None) -> tuple[list[CaseRoom], int]: ...


class SQLAlchemyCaseRoomRepository(CaseRoomRepository):
    def create(self, db: Session, room: CaseRoom) -> CaseRoom:
        db.add(room)
        db.flush()
        return room

    def get(self, db: Session, room_id: int) -> CaseRoom | None:
        return db.scalar(select(CaseRoom).where(CaseRoom.id == room_id, CaseRoom.deleted_at.is_(None)))

    def get_by_case(self, db: Session, case_id: int) -> CaseRoom | None:
        return db.scalar(select(CaseRoom).where(CaseRoom.case_id == case_id, CaseRoom.deleted_at.is_(None)))

    def get_by_code(self, db: Session, room_code: str) -> CaseRoom | None:
        return db.scalar(select(CaseRoom).where(CaseRoom.room_code == room_code, CaseRoom.deleted_at.is_(None)))

    def update(self, db: Session, room: CaseRoom) -> CaseRoom:
        db.add(room)
        db.flush()
        return room

    def list(self, db: Session, *, skip: int = 0, limit: int = 50, case_id: int | None = None, status: CaseRoomStatus | None = None, sync_status: SyncStatus | None = None) -> tuple[list[CaseRoom], int]:
        conditions = [CaseRoom.deleted_at.is_(None)]
        if case_id is not None:
            conditions.append(CaseRoom.case_id == case_id)
        if status is not None:
            conditions.append(CaseRoom.status == status)
        if sync_status is not None:
            conditions.append(CaseRoom.sync_status == sync_status)
        total = db.scalar(select(func.count()).select_from(CaseRoom).where(*conditions)) or 0
        stmt = select(CaseRoom).where(*conditions).order_by(CaseRoom.id.desc()).offset(skip).limit(limit)
        return list(db.scalars(stmt)), total
