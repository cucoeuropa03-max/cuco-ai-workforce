"""Agent Office — channels, case rooms, discussions, activity, permissions.

Cumora is the collaboration layer; CUCO's database stays the source of truth.
Room creation is queued through the transactional outbox so a Cumora outage
never blocks core case business.
"""
from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import yaml
from sqlalchemy.orm import Session

from app.integrations.cumora.base_client import CumoraClient
from app.integrations.cumora.factory import get_cumora_client
from app.models.case import Case
from app.models.case_discussion import CaseDiscussion, DiscussionMessage
from app.models.case_room import CaseRoom
from app.models.cumora_channel_mapping import CumoraChannelMapping
from app.models.enums import AuthorType, CaseRoomStatus, MessageType, SyncStatus
from app.repositories.case_discussion import (
    CaseDiscussionRepository,
    DiscussionMessageRepository,
    SQLAlchemyCaseDiscussionRepository,
    SQLAlchemyDiscussionMessageRepository,
)
from app.repositories.case_room import CaseRoomRepository, SQLAlchemyCaseRoomRepository
from app.repositories.cumora_channel_mapping import (
    CumoraChannelMappingRepository,
    SQLAlchemyCumoraChannelMappingRepository,
)
from app.services.audit import AuditService
from app.services.case import CaseService
from app.services.errors import GovernanceViolationException, NotFoundError
from app.services.outbox_engine import OutboxEngine

_CHANNELS_PATH = Path(__file__).resolve().parents[3] / "knowledge" / "config" / "cumora_channels.yaml"


@lru_cache(maxsize=1)
def _channels_config() -> list[dict]:
    with open(_CHANNELS_PATH, "r", encoding="utf-8") as fh:
        return (yaml.safe_load(fh) or {}).get("channels", [])


class AgentOfficeService:
    def __init__(
        self,
        client: CumoraClient | None = None,
        room_repo: CaseRoomRepository | None = None,
        discussion_repo: CaseDiscussionRepository | None = None,
        message_repo: DiscussionMessageRepository | None = None,
        channel_repo: CumoraChannelMappingRepository | None = None,
        case_service: CaseService | None = None,
        outbox: OutboxEngine | None = None,
        audit_service: AuditService | None = None,
    ) -> None:
        self._client = client or get_cumora_client()
        self._room_repo = room_repo or SQLAlchemyCaseRoomRepository()
        self._discussion_repo = discussion_repo or SQLAlchemyCaseDiscussionRepository()
        self._message_repo = message_repo or SQLAlchemyDiscussionMessageRepository()
        self._channel_repo = channel_repo or SQLAlchemyCumoraChannelMappingRepository()
        self._cases = case_service or CaseService()
        self._outbox = outbox or OutboxEngine()
        self._audit = audit_service or AuditService()

    def health(self) -> dict:
        return self._client.health_check().model_dump()

    def list_channels(self) -> list[dict]:
        return _channels_config()

    def ensure_channel_mappings(self, db: Session) -> list[CumoraChannelMapping]:
        for ch in _channels_config():
            self._channel_repo.upsert(
                db,
                CumoraChannelMapping(
                    channel_code=ch["channel_code"],
                    display_name=ch["display_name"],
                    description=ch.get("description"),
                    read_only=bool(ch.get("read_only", False)),
                    write_enabled=bool(ch.get("write_enabled", False)),
                    auto_create=bool(ch.get("auto_create", True)),
                    sync_status=SyncStatus.PENDING,
                ),
            )
        db.commit()
        return self._channel_repo.list(db)

    # ---- case rooms ------------------------------------------------------

    def create_case_room(self, db: Session, case_id: int) -> CaseRoom:
        case = self._cases.get(db, case_id)
        existing = self._room_repo.get_by_case(db, case_id)
        if existing is not None:
            return existing
        room = self._room_repo.create(db, CaseRoom(
            case_id=case_id,
            room_code=f"CASE-{case.case_number}",
            display_name=f"Case {case.case_number}",
            room_type="CASE",
            status=CaseRoomStatus.ACTIVE,
            sync_status=SyncStatus.PENDING,
            created_by="system",
            last_activity_at=datetime.now(timezone.utc),
        ))
        # Queue the Cumora side-effect through the outbox (same transaction).
        self._outbox.enqueue(
            db, aggregate_type="case_room", aggregate_id=room.id,
            event_type="case_room_create",
            payload={"room_code": room.room_code, "display_name": room.display_name, "case_number": case.case_number},
        )
        self._audit.record(db, entity_type="case_room", entity_id=room.id,
                           action="CASE_ROOM_CREATE_REQUESTED", after={"room_code": room.room_code})
        db.commit()
        db.refresh(room)
        return room

    def get_room(self, db: Session, room_id: int) -> CaseRoom:
        room = self._room_repo.get(db, room_id)
        if room is None:
            raise NotFoundError("CaseRoom", room_id)
        return room

    def list_rooms(self, db: Session, *, case_id: int | None = None, status=None, sync_status=None, skip: int = 0, limit: int = 50):
        return self._room_repo.list(db, case_id=case_id, status=status, sync_status=sync_status, skip=skip, limit=limit)

    def set_read_only(self, db: Session, room_id: int) -> CaseRoom:
        room = self.get_room(db, room_id)
        room.status = CaseRoomStatus.READ_ONLY
        room = self._room_repo.update(db, room)
        self._audit.record(db, entity_type="case_room", entity_id=room.id,
                           action="CASE_ROOM_SET_READ_ONLY", after={"status": room.status.value})
        db.commit()
        db.refresh(room)
        return room

    def archive_room(self, db: Session, room_id: int) -> CaseRoom:
        room = self.get_room(db, room_id)
        room.status = CaseRoomStatus.ARCHIVED
        room.archived_at = datetime.now(timezone.utc)
        room = self._room_repo.update(db, room)
        if room.external_room_id:
            self._outbox.enqueue(db, aggregate_type="case_room", aggregate_id=room.id,
                                 event_type="case_room_archive", payload={"room_id": room.external_room_id})
        self._audit.record(db, entity_type="case_room", entity_id=room.id,
                           action="CASE_ROOM_ARCHIVED", after={"status": room.status.value})
        db.commit()
        db.refresh(room)
        return room

    # ---- permissions -----------------------------------------------------

    def can_access_room(self, db: Session, agent_code: str | None, room: CaseRoom) -> bool:
        if agent_code == "AGT-COO":
            return True
        case = self._cases.get(db, room.case_id)
        return case.assigned_agent == agent_code

    def assert_can_access(self, db: Session, agent_code: str | None, room: CaseRoom) -> None:
        if not self.can_access_room(db, agent_code, room):
            self._audit.record(db, entity_type="case_room", entity_id=room.id,
                               action="AGENT_OFFICE_ACCESS_DENIED", after={"agent": agent_code})
            db.commit()
            raise GovernanceViolationException("agent_office_room_access")

    # ---- discussions -----------------------------------------------------

    def create_thread(self, db: Session, case_id: int, thread_type: str, title: str, created_by: str | None = None) -> CaseDiscussion:
        discussion = self._discussion_repo.create(db, CaseDiscussion(
            case_id=case_id, thread_type=thread_type, title=title, created_by=created_by,
        ))
        db.commit()
        db.refresh(discussion)
        return discussion

    def post_message(self, db: Session, discussion_id: int, *, author_type: AuthorType, content: str, message_type: MessageType = MessageType.COMMENT, author_agent_id: int | None = None) -> DiscussionMessage:
        message = self._message_repo.create(db, DiscussionMessage(
            discussion_id=discussion_id, author_type=author_type, author_agent_id=author_agent_id,
            message_type=message_type, content=content, sync_status=SyncStatus.PENDING,
        ))
        db.commit()
        db.refresh(message)
        return message

    def list_threads(self, db: Session, room_id: int) -> list[CaseDiscussion]:
        return self._discussion_repo.list_by_room(db, room_id)

    def list_messages(self, db: Session, discussion_id: int) -> list[DiscussionMessage]:
        return self._message_repo.list_by_discussion(db, discussion_id)
