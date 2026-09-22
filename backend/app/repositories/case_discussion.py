"""CaseDiscussion + DiscussionMessage persistence."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.case_discussion import CaseDiscussion, DiscussionMessage


class CaseDiscussionRepository(ABC):
    @abstractmethod
    def create(self, db: Session, discussion: CaseDiscussion) -> CaseDiscussion: ...

    @abstractmethod
    def list_by_case(self, db: Session, case_id: int) -> list[CaseDiscussion]: ...

    @abstractmethod
    def list_by_room(self, db: Session, room_id: int) -> list[CaseDiscussion]: ...

    @abstractmethod
    def get(self, db: Session, discussion_id: int) -> CaseDiscussion | None: ...


class DiscussionMessageRepository(ABC):
    @abstractmethod
    def create(self, db: Session, message: DiscussionMessage) -> DiscussionMessage: ...

    @abstractmethod
    def list_by_discussion(self, db: Session, discussion_id: int) -> list[DiscussionMessage]: ...


class SQLAlchemyCaseDiscussionRepository(CaseDiscussionRepository):
    def create(self, db: Session, discussion: CaseDiscussion) -> CaseDiscussion:
        db.add(discussion)
        db.flush()
        return discussion

    def list_by_case(self, db: Session, case_id: int) -> list[CaseDiscussion]:
        return list(db.scalars(select(CaseDiscussion).where(
            CaseDiscussion.case_id == case_id, CaseDiscussion.deleted_at.is_(None)).order_by(CaseDiscussion.id.desc())))

    def list_by_room(self, db: Session, room_id: int) -> list[CaseDiscussion]:
        return list(db.scalars(select(CaseDiscussion).where(
            CaseDiscussion.case_room_id == room_id, CaseDiscussion.deleted_at.is_(None)).order_by(CaseDiscussion.id.desc())))

    def get(self, db: Session, discussion_id: int) -> CaseDiscussion | None:
        return db.scalar(select(CaseDiscussion).where(
            CaseDiscussion.id == discussion_id, CaseDiscussion.deleted_at.is_(None)))


class SQLAlchemyDiscussionMessageRepository(DiscussionMessageRepository):
    def create(self, db: Session, message: DiscussionMessage) -> DiscussionMessage:
        db.add(message)
        db.flush()
        return message

    def list_by_discussion(self, db: Session, discussion_id: int) -> list[DiscussionMessage]:
        return list(db.scalars(select(DiscussionMessage).where(
            DiscussionMessage.discussion_id == discussion_id,
            DiscussionMessage.deleted_at.is_(None)).order_by(DiscussionMessage.id)))
