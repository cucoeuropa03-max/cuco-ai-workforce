"""Customer-service workbench models (agent.tiojose.es).

A conversation is one customer message copied from a marketplace seller backend
(Miravia / AliExpress). The platform drafts a reply, a human sends it inside the
seller backend, then records the final text here. Only that human-approved final
text is ever synced to the WeKnora knowledge base.
"""
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel


class CsConversation(BaseModel):
    __tablename__ = "cs_conversations"

    platform: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    customer_name: Mapped[str] = mapped_column(String(255), nullable=False)
    customer_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    order_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    language: Mapped[str] = mapped_column(String(10), nullable=False, default="es")
    intent: Mapped[str | None] = mapped_column(String(100), nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="OPEN", index=True)
    assigned_to: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_activity_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    replies: Mapped[list["CsReply"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan"
    )


class CsReply(BaseModel):
    __tablename__ = "cs_replies"

    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("cs_conversations.id"), nullable=False, index=True
    )
    draft_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    final_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    knowledge_hits: Mapped[list | None] = mapped_column(JSON, nullable=True)
    model_id: Mapped[str | None] = mapped_column(String(150), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # PENDING -> SYNCED | SKIPPED | FAILED. Never synced from a draft.
    kb_sync_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="PENDING", index=True
    )
    kb_document_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    kb_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    conversation: Mapped[CsConversation] = relationship(back_populates="replies")
