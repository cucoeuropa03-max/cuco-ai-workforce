"""CaseDiscussion + DiscussionMessage — collaboration threads (Phase 7)."""
from sqlalchemy import JSON, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import AuthorType, DiscussionThreadType, MessageType, SyncStatus


class CaseDiscussion(BaseModel):
    __tablename__ = "case_discussions"

    case_id: Mapped[int] = mapped_column(ForeignKey("cases.id"), nullable=False, index=True)
    case_room_id: Mapped[int | None] = mapped_column(ForeignKey("case_rooms.id"), nullable=True, index=True)
    thread_type: Mapped[DiscussionThreadType] = mapped_column(
        Enum(DiscussionThreadType, native_enum=False, length=30), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    external_thread_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(100), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<CaseDiscussion {self.id} {self.thread_type.value}>"


class DiscussionMessage(BaseModel):
    __tablename__ = "discussion_messages"

    discussion_id: Mapped[int] = mapped_column(
        ForeignKey("case_discussions.id"), nullable=False, index=True
    )
    author_type: Mapped[AuthorType] = mapped_column(
        Enum(AuthorType, native_enum=False, length=10), default=AuthorType.SYSTEM, nullable=False
    )
    author_agent_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), nullable=True)
    author_human_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    message_type: Mapped[MessageType] = mapped_column(
        Enum(MessageType, native_enum=False, length=30), default=MessageType.COMMENT, nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    structured_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    external_message_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    sync_status: Mapped[SyncStatus] = mapped_column(
        Enum(SyncStatus, native_enum=False, length=20), default=SyncStatus.PENDING, nullable=False
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<DiscussionMessage {self.id} {self.message_type.value}>"
