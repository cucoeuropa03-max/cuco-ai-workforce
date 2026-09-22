"""KnowledgePublication — the controlled write performed after human approval.

A publication is NOT an approval. It records the WeKnora write that a human may
trigger once the associated KNOWLEDGE_APPROVAL has been APPROVED by a human.
"""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import KnowledgeOperationType, KnowledgePublicationStatus


class KnowledgePublication(BaseModel):
    __tablename__ = "knowledge_publications"

    publication_number: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )
    approval_id: Mapped[int | None] = mapped_column(
        ForeignKey("approvals.id"), nullable=True, index=True
    )
    lesson_reference: Mapped[str | None] = mapped_column(String(200), nullable=True)
    target_scope_code: Mapped[str] = mapped_column(String(100), nullable=False)
    operation_type: Mapped[KnowledgeOperationType] = mapped_column(
        Enum(KnowledgeOperationType, native_enum=False, length=30), nullable=False
    )
    payload_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    external_operation_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[KnowledgePublicationStatus] = mapped_column(
        Enum(KnowledgePublicationStatus, native_enum=False, length=30),
        default=KnowledgePublicationStatus.PENDING,
        nullable=False,
    )
    requested_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    published_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<KnowledgePublication {self.publication_number} {self.status.value}>"
